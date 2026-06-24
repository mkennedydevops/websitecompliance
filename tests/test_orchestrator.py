"""Unit tests for orchestrator.py — pure-logic helpers only (no browser)."""

import pytest

from orchestrator import (
    _bare_host,
    _clean_host,
    _extract_fallback,
    normalize_domain,
)

# ── normalize_domain ────────────────────────────────────────────────────────


class TestNormalizeDomain:
    @pytest.mark.parametrize("raw, expected", [
        ("www.rpminc.com", "https://www.rpminc.com"),
        ("https://www.dap.com/", "https://www.dap.com/"),
        ("http://example.org", "http://example.org"),
        ("  rust-oleum.in  ", "https://rust-oleum.in"),
        ("carboline.id", "https://carboline.id"),
        ("alphakem.au (new: alphakem.com.au)", "https://alphakem.au"),
        ("dri-eaz.au (redirects to: legendbrands.com)", "https://dri-eaz.au"),
        ("example.com (some annotation)", "https://example.com"),
    ])
    def test_normalize(self, raw, expected):
        assert normalize_domain(raw) == expected

    def test_strips_whitespace(self):
        assert normalize_domain("   example.com   ") == "https://example.com"

    def test_removes_parenthetical(self):
        result = normalize_domain("test.com (note: something)")
        assert "(" not in result
        assert result == "https://test.com"


# ── _extract_fallback ──────────────────────────────────────────────────────


class TestExtractFallback:
    @pytest.mark.parametrize("raw, expected", [
        ("alphakem.au (new: alphakem.com.au)", "https://alphakem.com.au"),
        ("dri-eaz.au (redirects to: legendbrands.com)", "https://legendbrands.com"),
        ("site.au (rustoleum.com.au)", "https://rustoleum.com.au"),
        ("plain-domain.com", None),
        ("no-annotation.org  ", None),
    ])
    def test_extract(self, raw, expected):
        assert _extract_fallback(raw) == expected

    def test_no_parens_returns_none(self):
        assert _extract_fallback("simple.com") is None


# ── _bare_host ──────────────────────────────────────────────────────────────


class TestBareHost:
    @pytest.mark.parametrize("url, expected", [
        ("https://www.example.com/path", "example.com"),
        ("http://example.com", "example.com"),
        ("https://example.com/", "example.com"),
        ("https://www.sub.example.com", "sub.example.com"),
    ])
    def test_bare_host(self, url, expected):
        assert _bare_host(url) == expected


# ── _clean_host ─────────────────────────────────────────────────────────────


class TestCleanHost:
    @pytest.mark.parametrize("url, expected", [
        ("https://www.example.com/", "www.example.com"),
        ("http://example.com/", "example.com"),
        ("https://test.org", "test.org"),
    ])
    def test_clean_host(self, url, expected):
        assert _clean_host(url) == expected
