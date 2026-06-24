"""Unit tests for report_generator.py — pure-logic helpers only (no LLM calls)."""


from models.sitestate import SiteState
from report_generator import (
    CommonWeakness,
    PortfolioReport,
    ReportSection,
    Status,
    _clean_json,
    _compute_stats,
    _format_one_site,
    _label,
    format_all_scan_data,
)

# ── _label ──────────────────────────────────────────────────────────────────


class TestLabel:
    def test_true(self):
        assert _label(True) == "Yes"

    def test_false(self):
        assert _label(False) == "No"

    def test_none(self):
        assert _label(None) == "N/A"

    def test_other_truthy(self):
        # Only exact True should return "Yes"
        assert _label("something") == "N/A"

    def test_zero(self):
        assert _label(0) == "N/A"


# ── _format_one_site ───────────────────────────────────────────────────────


class TestFormatOneSite:
    def test_contains_domain(self, sample_sitestate):
        result = _format_one_site(sample_sitestate)
        assert "www.example.com" in result

    def test_contains_all_fields(self, sample_sitestate):
        result = _format_one_site(sample_sitestate)
        assert "Domain:" in result
        assert "Country:" in result
        assert "Operational:" in result
        assert "Cookie Banner:" in result
        assert "Chatbot Present:" in result

    def test_empty_state(self):
        state = SiteState()
        result = _format_one_site(state)
        assert "N/A" in result

    def test_cookies_display(self, sample_sitestate):
        result = _format_one_site(sample_sitestate)
        assert "_ga" in result
        assert "_gid" in result


# ── _compute_stats ─────────────────────────────────────────────────────────


class TestComputeStats:
    def test_empty_list(self):
        assert _compute_stats([]) == "No sites scanned."

    def test_single_site(self, sample_sitestate):
        result = _compute_stats([sample_sitestate])
        assert "1/1" in result
        assert "100%" in result

    def test_mixed_sites(self):
        s1 = SiteState(site_operational=True, cookie_banner_popup=True)
        s2 = SiteState(site_operational=True, cookie_banner_popup=False)
        s3 = SiteState(site_operational=False, cookie_banner_popup=False)
        result = _compute_stats([s1, s2, s3])
        assert "Sites operational: 2/3" in result
        assert "Cookie banner present: 1/3" in result



# ── format_all_scan_data ───────────────────────────────────────────────────


class TestFormatAllScanData:
    def test_contains_header(self, sample_sitestate):
        result = format_all_scan_data([sample_sitestate])
        assert "TOTAL SITES SCANNED: 1" in result
        assert "AGGREGATE STATISTICS" in result
        assert "PER-SITE DATA" in result

    def test_multiple_sites(self):
        states = [SiteState(domain_name=f"site{i}.com") for i in range(5)]
        result = format_all_scan_data(states)
        assert "TOTAL SITES SCANNED: 5" in result
        assert "Site 1" in result
        assert "Site 5" in result


# ── _clean_json ─────────────────────────────────────────────────────────────


class TestCleanJson:
    def test_valid_json_passes_through(self):
        raw = '{"key": "value"}'
        assert _clean_json(raw) == raw

    def test_strips_markdown_fences(self):
        raw = '```json\n{"key": "value"}\n```'
        result = _clean_json(raw)
        assert result == '{"key": "value"}'

    def test_fixes_trailing_commas(self):
        raw = '{"a": 1, "b": 2,}'
        result = _clean_json(raw)
        assert '"b": 2}' in result

    def test_fixes_trailing_comma_in_array(self):
        raw = '{"items": [1, 2, 3,]}'
        result = _clean_json(raw)
        assert "3]" in result

    def test_whitespace_handling(self):
        raw = '  \n  {"key": "value"}  \n  '
        result = _clean_json(raw)
        assert result == '{"key": "value"}'


# ── Pydantic models ───────────────────────────────────────────────────────


class TestReportModels:
    def test_status_enum(self):
        assert Status.PASS.value == "Pass"
        assert Status.FAIL.value == "Fail"
        assert Status.NEEDS_REVIEW.value == "Needs Review"

    def test_report_section(self):
        section = ReportSection(status=Status.PASS, narrative="All good")
        assert section.status == Status.PASS
        assert section.narrative == "All good"

    def test_common_weakness(self):
        w = CommonWeakness(
            weakness="Missing cookie banner",
            affected_sites=["a.com", "b.com"],
            detail="These sites lack cookie consent.",
        )
        assert len(w.affected_sites) == 2

    def test_portfolio_report(self):
        report = PortfolioReport(
            executive_summary="Good overall.",
            overall_posture=ReportSection(status=Status.PASS, narrative="Strong."),
            cookie_and_consent=ReportSection(status=Status.FAIL, narrative="Issues."),
            legal_pages=ReportSection(status=Status.PASS, narrative="All present."),
            language_and_accessibility=ReportSection(status=Status.NEEDS_REVIEW, narrative="Mixed."),
            user_engagement=ReportSection(status=Status.PASS, narrative="Active."),
            common_weaknesses=[],
            recommendations=["Fix cookie banners."],
        )
        assert report.executive_summary == "Good overall."
        assert len(report.recommendations) == 1

    def test_portfolio_report_json_round_trip(self):
        report = PortfolioReport(
            executive_summary="Summary.",
            overall_posture=ReportSection(status=Status.PASS, narrative="OK."),
            cookie_and_consent=ReportSection(status=Status.PASS, narrative="OK."),
            legal_pages=ReportSection(status=Status.PASS, narrative="OK."),
            language_and_accessibility=ReportSection(status=Status.PASS, narrative="OK."),
            user_engagement=ReportSection(status=Status.PASS, narrative="OK."),
            common_weaknesses=[],
            recommendations=[],
        )
        json_str = report.model_dump_json()
        restored = PortfolioReport.model_validate_json(json_str)
        assert restored.executive_summary == "Summary."
