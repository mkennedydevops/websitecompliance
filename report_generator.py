"""
report_generator.py
───────────────────
Generates ONE consolidated PDF compliance report across ALL scanned websites.

Logic flow (step by step):
    1. format_all_scan_data()  — turns list of SiteStates into a text summary
                                  with per-site data + computed statistics
    2. call_llm()              — sends that summary to Azure OpenAI, gets back
                                  a PortfolioReport (Pydantic model)
    3. render_pdf()            — takes the PortfolioReport and writes a styled PDF
    4. generate_report()       — orchestrates steps 1-3
"""

import json
import os
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from fpdf import FPDF
from openai import AzureOpenAI
from pydantic import BaseModel

from models.sitestate import SiteState


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  config
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

load_dotenv()

ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  pydantic models — shape the llm must return
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class Status(str, Enum):
    PASS = "Pass"  # nosec B105
    FAIL = "Fail"
    NEEDS_REVIEW = "Needs Review"


class ReportSection(BaseModel):
    """One graded section of the portfolio report."""
    status: Status
    narrative: str


class CommonWeakness(BaseModel):
    """A recurring issue found across multiple sites."""
    weakness: str           #short title
    affected_sites: List[str]  #domain names
    detail: str             #1-2 sentence explanation


class PortfolioReport(BaseModel):
    """
    Consolidated compliance report across ALL scanned websites.
    Every field maps to a section in the final PDF.
    """
    executive_summary: str
    overall_posture: ReportSection
    cookie_and_consent: ReportSection
    legal_pages: ReportSection
    language_and_accessibility: ReportSection
    user_engagement: ReportSection
    common_weaknesses: List[CommonWeakness]
    recommendations: List[str]


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  step 1 — format_all_scan_data:  list[sitestate] → text for the llm
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _label(value) -> str:
    if value is True:
        return "Yes"
    if value is False:
        return "No"
    return "N/A"


def _format_one_site(state: SiteState) -> str:
    """Format one SiteState into a compact text block."""
    cookies = ", ".join(state.first_cookies) if state.first_cookies else "None"
    return "\n".join([
        f"  Domain: {state.domain_name or 'N/A'}",
        f"  Country: {state.country or 'N/A'}",
        f"  Operational: {_label(state.site_operational)}",
        f"  Redirection: {state.any_site_redirection or 'None'}",
        f"  Cookies on First Visit: {cookies}",
        f"  Cookie Banner: {_label(state.cookie_banner_popup)}",
        f"  Privacy Policy in Banner: {_label(state.privacy_policy_compliance)}",
        f"  Cookie Policy in Banner: {_label(state.cookie_policy_compliance)}",
        f"  Terms of Use Present: {_label(state.terms_of_use_compliance)}",
        f"  Language Translatable: {_label(state.site_language_translatable)}",
        f"  Online Purchase: {_label(state.online_purchase)}",
        f"  Contact Us Page: {_label(state.contact_us_page)}",
        f"  Social Media Links: {_label(state.social_media_links)}",
        f"  Accessibility Widget: {_label(state.disability_widget)}",
        f"  Chatbot Present: {_label(state.chatbot_presence)}",
        f"  Chatbot Disclosure: {_label(state.chatbot_disclosure)}",
    ])


def _compute_stats(states: List[SiteState]) -> str:
    """Compute simple counts/percentages across all sites for the LLM."""
    n = len(states)
    if n == 0:
        return "No sites scanned."

    def pct(count):
        return f"{count}/{n} ({round(count / n * 100)}%)"

    counts = {
        "Sites operational":            sum(1 for s in states if s.site_operational),
        "Cookie banner present":        sum(1 for s in states if s.cookie_banner_popup),
        "Privacy policy in banner":     sum(1 for s in states if s.privacy_policy_compliance),
        "Cookie policy in banner":      sum(1 for s in states if s.cookie_policy_compliance),
        "Terms of use present":         sum(1 for s in states if s.terms_of_use_compliance),
        "Language translatable":        sum(1 for s in states if s.site_language_translatable),
        "Contact us page":             sum(1 for s in states if s.contact_us_page),
        "Social media links":          sum(1 for s in states if s.social_media_links),
        "Accessibility widget":        sum(1 for s in states if s.disability_widget),
        "Chatbot present":             sum(1 for s in states if s.chatbot_presence),
        "Chatbot disclosure":          sum(1 for s in states if s.chatbot_disclosure),
        "Set cookies before consent":  sum(1 for s in states if s.first_cookies),
    }

    lines = [f"  {k}: {pct(v)}" for k, v in counts.items()]
    return "\n".join(lines)


def format_all_scan_data(states: List[SiteState]) -> str:
    """Build the full text block: stats summary + per-site details."""
    parts = [
        f"TOTAL SITES SCANNED: {len(states)}",
        "",
        "=== AGGREGATE STATISTICS ===",
        _compute_stats(states),
        "",
        "=== PER-SITE DATA ===",
    ]

    for i, state in enumerate(states, 1):
        parts.append(f"\n--- Site {i} ---")
        parts.append(_format_one_site(state))

    return "\n".join(parts)


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  step 2 — call_llm:  text summary → portfolioreport (pydantic)
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SYSTEM_PROMPT = """\
You are a website compliance analyst writing a consolidated internal report \
for the legal and privacy team at RPM International. The audience is \
non-technical business professionals. Your tone must be professional, clear, \
and free of jargon.

You will receive scan data for MULTIPLE websites. Analyze the data as a whole \
portfolio. Identify patterns, common weaknesses, and actionable insights \
across all sites. Do NOT write a per-site report — write about the portfolio.

Return ONLY valid JSON matching this exact schema:

{
  "executive_summary": "3-4 sentence overview of compliance across all sites. Include the most critical finding.",

  "overall_posture": {
    "status": "Pass | Fail | Needs Review",
    "narrative": "Paragraph summarizing the overall compliance health of the portfolio."
  },

  "cookie_and_consent": {
    "status": "Pass | Fail | Needs Review",
    "narrative": "Paragraph on cookie banner adoption, cookies set before consent, and policy links across all sites."
  },

  "legal_pages": {
    "status": "Pass | Fail | Needs Review",
    "narrative": "Paragraph on privacy policy, cookie policy, and terms of use presence across all sites."
  },

  "language_and_accessibility": {
    "status": "Pass | Fail | Needs Review",
    "narrative": "Paragraph on multi-language support and accessibility widget adoption."
  },

  "user_engagement": {
    "status": "Pass | Fail | Needs Review",
    "narrative": "Paragraph on contact pages, social media, chatbots, and chatbot disclosure."
  },

  "common_weaknesses": [
    {
      "weakness": "Short title of the issue",
      "affected_sites": ["domain1.com", "domain2.com"],
      "detail": "1-2 sentence explanation of the risk."
    }
  ],

  "recommendations": [
    "Actionable recommendation prioritized by risk and number of affected sites."
  ]
}

Rules:
- Status applies to the PORTFOLIO, not individual sites.
- "Pass"  = most/all sites meet the requirement.
- "Fail"  = a majority of sites are missing critical signals.
- "Needs Review" = mixed results or incomplete data.
- Narratives: 2-4 sentences each. Reference specific counts or percentages.
- common_weaknesses: list the top issues, name the affected domains.
- Recommendations: concrete, actionable, prioritized by impact.
- Do NOT invent data not in the scan.
- Return ONLY JSON. No markdown fences, no extra text.
"""


def _clean_json(raw: str) -> str:
    """Best-effort cleanup of LLM JSON output."""
    #strip markdown fences
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
    if raw.endswith("```"):
        raw = raw.rsplit("```", 1)[0]
    raw = raw.strip()

    #try parsing as-is first
    try:
        json.loads(raw)
        return raw
    except json.JSONDecodeError:
        pass

    #fix trailing commas before } or ]
    raw = re.sub(r",\s*([}\]])", r"\1", raw)

    #fix unescaped newlines inside strings (replace literal newlines with \n)
    #this handles the common case where the llm puts line breaks in narrative strings
    fixed_chars = []
    in_string = False
    escape_next = False
    for ch in raw:
        if escape_next:
            fixed_chars.append(ch)
            escape_next = False
            continue
        if ch == '\\':
            fixed_chars.append(ch)
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            fixed_chars.append(ch)
            continue
        if in_string and ch == '\n':
            fixed_chars.append('\\n')
            continue
        fixed_chars.append(ch)
    raw = "".join(fixed_chars)

    return raw


def call_llm(states: List[SiteState], max_retries: int = 2) -> PortfolioReport:
    """Send aggregated scan data to Azure OpenAI, return PortfolioReport.
    Retries up to max_retries times if the LLM returns invalid JSON."""

    #2a. build the prompt
    summary = format_all_scan_data(states)
    user_msg = f"Portfolio compliance scan data:\n\n{summary}\n\nGenerate the consolidated report JSON."

    #2b. call the api
    client = AzureOpenAI(
        azure_endpoint=ENDPOINT,
        api_key=API_KEY,
        api_version=API_VERSION,
    )

    last_error = None
    for attempt in range(1, max_retries + 2):  #max_retries + 1 total attempts
        print(f"  LLM call attempt {attempt}...")

        response = client.chat.completions.create(
            model=DEPLOYMENT,
            temperature=0.2,
            max_tokens=3000,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": user_msg},
            ],
        )

        raw = response.choices[0].message.content.strip()

        #2c. clean up the json
        cleaned = _clean_json(raw)

        #2d. parse into pydantic model
        try:
            report = PortfolioReport.model_validate_json(cleaned)
            return report
        except Exception as e:
            last_error = e
            print(f"  Attempt {attempt} failed: {e}")
            #on retry, nudge the llm to fix its output
            user_msg = (
                f"Your previous response had invalid JSON:\n{str(e)[:300]}\n\n"
                f"Original data:\n{summary}\n\n"
                "Please return ONLY valid JSON matching the schema. No markdown fences."
            )

    raise RuntimeError(f"LLM failed to produce valid JSON after {max_retries + 1} attempts: {last_error}")


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  step 3 — render_pdf:  portfolioreport + list[sitestate] → pdf
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

STATUS_COLORS = {
    "Pass":         (27, 127, 59),
    "Fail":         (198, 40, 40),
    "Needs Review": (230, 138, 0),
}


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, "RPM Portfolio Compliance Report", align="L")
        self.ln(8)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(140, 140, 140)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def render_pdf(report: PortfolioReport, states: List[SiteState], filepath: str):
    """Build and save a styled PDF from the Pydantic report model."""

    pdf = ReportPDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    #── helpers ──────────────────────────────────────────────────────────

    def section_heading(title: str):
        #ensure at least ~30mm for the heading + status + start of narrative
        space_left = pdf.h - 20 - pdf.get_y()
        if space_left < 30:
            pdf.add_page()
        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(26, 35, 126)
        pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    def status_line(status: str):
        r, g, b = STATUS_COLORS.get(status, (0, 0, 0))
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(r, g, b)
        pdf.cell(0, 7, f"Status: {status}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def body_text(text: str):
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, 6, text)
        pdf.ln(2)

    def thin_line():
        pdf.set_draw_color(200, 200, 200)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(3)

    #── title page ───────────────────────────────────────────────────────
    pdf.add_page()
    pdf.ln(30)

    pdf.set_font("Helvetica", "B", 26)
    pdf.set_text_color(26, 35, 126)
    pdf.cell(0, 14, "Website Compliance Report", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "", 14)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 10, "RPM International Portfolio Review", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(
        0, 8, f"{len(states)} websites scanned",
        align="C", new_x="LMARGIN", new_y="NEXT",
    )
    pdf.cell(
        0, 8, f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        align="C", new_x="LMARGIN", new_y="NEXT",
    )

    #── report body ──────────────────────────────────────────────────────
    pdf.add_page()

    #executive summary
    section_heading("Executive Summary")
    body_text(report.executive_summary)
    thin_line()

    #1. overall posture
    section_heading("1. Overall Compliance Posture")
    status_line(report.overall_posture.status.value)
    body_text(report.overall_posture.narrative)
    thin_line()

    #2. cookie & consent
    section_heading("2. Cookie & Consent Compliance")
    status_line(report.cookie_and_consent.status.value)
    body_text(report.cookie_and_consent.narrative)
    thin_line()

    #3. legal pages
    section_heading("3. Legal Pages")
    status_line(report.legal_pages.status.value)
    body_text(report.legal_pages.narrative)
    thin_line()

    #4. language & accessibility
    section_heading("4. Language & Accessibility")
    status_line(report.language_and_accessibility.status.value)
    body_text(report.language_and_accessibility.narrative)
    thin_line()

    #5. user engagement
    section_heading("5. User Engagement & Communication")
    status_line(report.user_engagement.status.value)
    body_text(report.user_engagement.narrative)
    thin_line()

    #6. common weaknesses
    section_heading("6. Most Common Weaknesses")
    if report.common_weaknesses:
        content_w = pdf.w - pdf.l_margin - pdf.r_margin
        for i, w in enumerate(report.common_weaknesses, 1):
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(198, 40, 40)
            pdf.multi_cell(content_w, 6, f"{i}. {w.weakness}")

            pdf.set_x(pdf.l_margin + 6)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(80, 80, 80)
            affected = ", ".join(w.affected_sites)
            pdf.multi_cell(content_w - 6, 5, f"Affected: {affected}")

            pdf.set_x(pdf.l_margin + 6)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(content_w - 6, 5, w.detail)
            pdf.ln(2)
    else:
        body_text("No recurring weaknesses identified.")
    thin_line()

    #7. recommendations
    section_heading("7. Recommendations")
    if report.recommendations:
        for i, rec in enumerate(report.recommendations, 1):
            pdf.set_font("Helvetica", "", 11)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(0, 6, f"  {i}. {rec}")
            pdf.ln(1)
    else:
        body_text("No recommendations at this time.")
    thin_line()

    #── appendix: per-site scan data ─────────────────────────────────────
    #only add a new page if we're past the halfway mark; avoids a blank page
    #when the previous section already triggered an auto page-break.
    if pdf.get_y() > pdf.h * 0.45:
        pdf.add_page()
    section_heading("Appendix: Per-Site Scan Results")
    body_text(
        "The tables below show the raw signals collected for each website. "
        "These values were used to generate the assessments above."
    )

    checks = [
        ("Country", lambda s: s.country or "N/A"),
        ("Operational", lambda s: _label(s.site_operational)),
        ("Cookies on First Visit", lambda s: ", ".join(s.first_cookies) if s.first_cookies else "None"),
        ("Cookie Banner", lambda s: _label(s.cookie_banner_popup)),
        ("Privacy Policy in Banner", lambda s: _label(s.privacy_policy_compliance)),
        ("Cookie Policy in Banner", lambda s: _label(s.cookie_policy_compliance)),
        ("Terms of Use", lambda s: _label(s.terms_of_use_compliance)),
        ("Language Translatable", lambda s: _label(s.site_language_translatable)),
        ("Contact Us Page", lambda s: _label(s.contact_us_page)),
        ("Social Media Links", lambda s: _label(s.social_media_links)),
        ("Accessibility Widget", lambda s: _label(s.disability_widget)),
        ("Chatbot Present", lambda s: _label(s.chatbot_presence)),
    ]

    content_w = pdf.w - pdf.l_margin - pdf.r_margin
    label_w = content_w * 0.40
    value_w = content_w * 0.60
    line_h = 5  #height per line of text
    bottom_limit = pdf.h - 20  #match the auto-page-break margin

    def _remaining_space() -> float:
        """Vertical space (mm) left before the bottom margin."""
        return bottom_limit - pdf.get_y()

    def _calc_lines(text: str, width: float) -> int:
        """Estimate how many lines a string needs inside a given width."""
        if not text:
            return 1
        text_w = pdf.get_string_width(text)
        usable = max(width, 1)
        return max(1, -(-int(text_w) // int(usable)) if usable else 1)

    def _draw_table_row(label_text: str, value_text: str, fill_color):
        """Draw one table row where both cells wrap and share the same height."""
        #strip characters outside Latin-1 (Helvetica can't render them)
        label_text = label_text.encode("latin-1", errors="ignore").decode("latin-1")
        value_text = value_text.encode("latin-1", errors="ignore").decode("latin-1")
        label_lines = _calc_lines(label_text, label_w - 2)
        value_lines = _calc_lines(value_text, value_w - 2)
        row_lines = max(label_lines, value_lines)
        row_h = max(line_h * row_lines, 7)

        #── page-break guard: if the row won't fit, start a new page ──
        if _remaining_space() < row_h:
            pdf.add_page()

        x_start = pdf.get_x()
        y_start = pdf.get_y()

        #draw filled/bordered rectangles for both cells
        pdf.set_fill_color(*fill_color)
        pdf.rect(x_start, y_start, label_w, row_h, style="DF")
        pdf.rect(x_start + label_w, y_start, value_w, row_h, style="DF")

        #draw borders
        pdf.set_draw_color(180, 180, 180)
        pdf.rect(x_start, y_start, label_w, row_h)
        pdf.rect(x_start + label_w, y_start, value_w, row_h)

        #write label text
        pdf.set_xy(x_start + 1, y_start + 1)
        pdf.multi_cell(label_w - 2, line_h, label_text)

        #write value text
        pdf.set_xy(x_start + label_w + 1, y_start + 1)
        pdf.multi_cell(value_w - 2, line_h, value_text)

        #move to next row
        pdf.set_xy(x_start, y_start + row_h)

    #height of the site name + table header + at least 3 data rows
    min_table_start_h = 8 + 7 + (7 * 3)  #~36 mm

    for state in states:
        #── ensure enough room for the table header; otherwise new page ──
        if _remaining_space() < min_table_start_h:
            pdf.add_page()

        #site header
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(26, 35, 126)
        pdf.cell(0, 8, state.domain_name or "Unknown", new_x="LMARGIN", new_y="NEXT")

        #table header row
        y_hdr = pdf.get_y()
        hdr_h = 7
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(26, 35, 126)
        pdf.set_draw_color(26, 35, 126)
        pdf.set_text_color(255, 255, 255)
        pdf.rect(pdf.l_margin, y_hdr, label_w, hdr_h, style="DF")
        pdf.rect(pdf.l_margin + label_w, y_hdr, value_w, hdr_h, style="DF")
        pdf.set_xy(pdf.l_margin + 1, y_hdr + 1)
        pdf.cell(label_w - 2, 5, "Check")
        pdf.set_xy(pdf.l_margin + label_w + 1, y_hdr + 1)
        pdf.cell(value_w - 2, 5, "Result")
        pdf.set_xy(pdf.l_margin, y_hdr + hdr_h)

        #table data rows
        pdf.set_font("Helvetica", "", 9)
        pdf.set_draw_color(180, 180, 180)
        for idx, (label, getter) in enumerate(checks):
            fill = (240, 240, 245) if idx % 2 == 0 else (255, 255, 255)
            pdf.set_text_color(30, 30, 30)
            _draw_table_row(f" {label}", f" {getter(state)}", fill)

        pdf.ln(2)

    #disclaimer
    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    pdf.multi_cell(
        0, 5,
        "This report was generated by the RPM Website Compliance Evaluator. "
        "Automated findings should be validated by the legal and privacy team "
        "before any remediation decisions are made."
    )

    pdf.output(filepath)


#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  step 4 — generate_report:  orchestrate steps 1-3
#━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def generate_report(states: List[SiteState], output_dir: str = "data/reports", run_id: str | None = None) -> str:
    """
    Full pipeline:
        format_all_scan_data → call_llm → render_pdf → save file
    Returns path to the saved PDF.
    """
    #step 2: call llm (step 1 happens inside)
    report: PortfolioReport = call_llm(states)

    #build output path
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    ts = run_id or datetime.now().strftime("%Y-%m-%d_%H%M%S")
    filepath = out / f"compliance_report_{ts}.pdf"

    #step 3: render pdf
    render_pdf(report, states, str(filepath))

    return str(filepath)
