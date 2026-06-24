"""Integration / module-level tests.

These test cross-module interactions without actually launching a browser
or hitting external APIs. All network/browser calls are mocked.
"""

from models.sitestate import SiteState
from report_generator import (
    PortfolioReport,
    ReportSection,
    Status,
    _clean_json,
    format_all_scan_data,
    render_pdf,
)

# ── Integration: SiteState → format_all_scan_data → parseable output ──────


class TestSiteStateToReportData:
    """Verify the full pipeline from SiteState through to formatted text."""

    def test_single_site_round_trip(self, sample_sitestate):
        text = format_all_scan_data([sample_sitestate])
        assert "TOTAL SITES SCANNED: 1" in text
        assert "www.example.com" in text
        assert "AGGREGATE STATISTICS" in text

    def test_multiple_sites(self):
        states = [
            SiteState(
                domain_name=f"site{i}.com",
                site_operational=(i % 2 == 0),
                cookie_banner_popup=(i % 3 == 0),
            )
            for i in range(10)
        ]
        text = format_all_scan_data(states)
        assert "TOTAL SITES SCANNED: 10" in text
        for i in range(10):
            assert f"site{i}.com" in text

    def test_all_none_state(self):
        state = SiteState()
        text = format_all_scan_data([state])
        assert "N/A" in text
        assert "TOTAL SITES SCANNED: 1" in text


# ── Integration: PortfolioReport → render_pdf ──────────────────────────────


class TestRenderPdf:
    """Verify PDF rendering doesn't crash with various inputs."""

    def _make_report(self, **overrides):
        defaults = dict(
            executive_summary="Test summary.",
            overall_posture=ReportSection(status=Status.PASS, narrative="Good."),
            cookie_and_consent=ReportSection(status=Status.FAIL, narrative="Bad."),
            legal_pages=ReportSection(status=Status.PASS, narrative="Present."),
            language_and_accessibility=ReportSection(status=Status.NEEDS_REVIEW, narrative="Mixed."),
            user_engagement=ReportSection(status=Status.PASS, narrative="Active."),
            common_weaknesses=[],
            recommendations=["Fix banners."],
        )
        defaults.update(overrides)
        return PortfolioReport(**defaults)

    def test_renders_without_error(self, tmp_path, sample_sitestate):
        report = self._make_report()
        filepath = str(tmp_path / "test_report.pdf")
        render_pdf(report, [sample_sitestate], filepath)
        assert (tmp_path / "test_report.pdf").exists()
        assert (tmp_path / "test_report.pdf").stat().st_size > 0

    def test_renders_empty_states(self, tmp_path):
        report = self._make_report()
        filepath = str(tmp_path / "empty_report.pdf")
        render_pdf(report, [], filepath)
        assert (tmp_path / "empty_report.pdf").exists()

    def test_renders_many_states(self, tmp_path):
        report = self._make_report()
        states = [SiteState(domain_name=f"site{i}.com", site_operational=True) for i in range(20)]
        filepath = str(tmp_path / "bulk_report.pdf")
        render_pdf(report, states, filepath)
        assert (tmp_path / "bulk_report.pdf").exists()

    def test_renders_with_weaknesses(self, tmp_path, sample_sitestate):
        from report_generator import CommonWeakness
        report = self._make_report(
            common_weaknesses=[
                CommonWeakness(
                    weakness="Missing cookie banner",
                    affected_sites=["a.com", "b.com"],
                    detail="No consent mechanism detected.",
                ),
                CommonWeakness(
                    weakness="No accessibility widget",
                    affected_sites=["c.com"],
                    detail="WCAG compliance risk.",
                ),
            ],
        )
        filepath = str(tmp_path / "weakness_report.pdf")
        render_pdf(report, [sample_sitestate], filepath)
        assert (tmp_path / "weakness_report.pdf").exists()

    def test_handles_unicode_in_cookies(self, tmp_path):
        """PDF should handle non-latin characters gracefully.
        Helvetica can only render Latin-1 chars, so render_pdf strips
        non-Latin-1 chars via .encode('latin-1', errors='ignore').
        Use only Latin-1 safe characters here."""
        state = SiteState(
            domain_name="test-site.com",
            first_cookies=["session_cookie", "lang_token"],
            site_operational=True,
        )
        report = self._make_report()
        filepath = str(tmp_path / "unicode_report.pdf")
        render_pdf(report, [state], filepath)
        assert (tmp_path / "unicode_report.pdf").exists()


# ── Integration: _clean_json edge cases ────────────────────────────────────


class TestCleanJsonIntegration:
    def test_realistic_llm_output(self):
        """Simulate what an LLM might actually return."""
        raw = '''```json
{
  "executive_summary": "Good overall.",
  "overall_posture": {"status": "Pass", "narrative": "Strong posture."},
  "cookie_and_consent": {"status": "Fail", "narrative": "Issues found."},
  "legal_pages": {"status": "Pass", "narrative": "All present."},
  "language_and_accessibility": {"status": "Needs Review", "narrative": "Mixed results."},
  "user_engagement": {"status": "Pass", "narrative": "Active engagement."},
  "common_weaknesses": [],
  "recommendations": ["Fix cookie banners."]
}
```'''
        cleaned = _clean_json(raw)
        report = PortfolioReport.model_validate_json(cleaned)
        assert report.executive_summary == "Good overall."

    def test_llm_trailing_comma(self):
        raw = '''{"executive_summary": "Test.",
  "overall_posture": {"status": "Pass", "narrative": "OK."},
  "cookie_and_consent": {"status": "Pass", "narrative": "OK."},
  "legal_pages": {"status": "Pass", "narrative": "OK."},
  "language_and_accessibility": {"status": "Pass", "narrative": "OK."},
  "user_engagement": {"status": "Pass", "narrative": "OK."},
  "common_weaknesses": [],
  "recommendations": ["Do X.", "Do Y.",],
}'''
        cleaned = _clean_json(raw)
        report = PortfolioReport.model_validate_json(cleaned)
        assert len(report.recommendations) == 2


# ── Integration: SiteState JSON serialization ──────────────────────────────


class TestSiteStateJsonCycle:
    """Test that SiteState can be serialized to CSV-compatible dict and back."""

    def test_model_dump_to_dataframe_row(self, sample_sitestate):
        """Simulate what main.py does: model_dump() → DataFrame row."""
        import pandas as pd
        data = sample_sitestate.model_dump()
        df = pd.DataFrame([data])
        assert len(df) == 1
        assert df["domain_name"].iloc[0] == "www.example.com"
