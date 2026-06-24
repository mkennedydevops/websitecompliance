"""Unit tests for InformationCategories/legal_and_privacy.py — pure-logic helpers."""

import pytest

from InformationCategories.legal_and_privacy import (
    _ACCEPT_COOKIE_RE,
    CMP_SELECTORS,
    COOKIE_POLICY_HREF_PATTERNS,
    COOKIE_POLICY_LINK_KEYWORDS,
    PRIVACY_HREF_PATTERNS,
    PRIVACY_LINK_KEYWORDS,
    TERMS_HREF_PATTERNS,
    TERMS_LINK_KEYWORDS,
    safe_name,
)

# ── safe_name ──────────────────────────────────────────────────────────────


class TestSafeName:
    def test_simple_domain(self):
        assert safe_name("https://www.example.com") == "www.example.com"

    def test_domain_with_path(self):
        result = safe_name("https://www.example.com/path/page")
        assert result == "www.example.com"

    def test_domain_without_scheme(self):
        result = safe_name("example.com")
        assert result == "example.com"

    def test_special_chars_replaced(self):
        result = safe_name("https://special chars.com")
        assert " " not in result

    def test_empty_string(self):
        result = safe_name("")
        assert result == "site"


# ── _ACCEPT_COOKIE_RE ──────────────────────────────────────────────────────


class TestAcceptCookieRegex:
    @pytest.mark.parametrize("text", [
        "Accept Cookies", "Accept All Cookies", "accept cookie",
        "Allow Cookies", "Allow All Cookies",
    ])
    def test_matches(self, text):
        assert _ACCEPT_COOKIE_RE.search(text) is not None

    def test_no_match(self):
        assert _ACCEPT_COOKIE_RE.search("Click here to continue") is None


# ── Keywords/patterns tuples ────────────────────────────────────────────────


class TestKeywordTuples:
    """Ensure keyword tuples are well-formed and non-empty."""

    def test_privacy_keywords_nonempty(self):
        assert len(PRIVACY_LINK_KEYWORDS) > 0
        assert all(isinstance(kw, str) for kw in PRIVACY_LINK_KEYWORDS)

    def test_privacy_href_patterns_nonempty(self):
        assert len(PRIVACY_HREF_PATTERNS) > 0
        assert all(p.startswith("/") for p in PRIVACY_HREF_PATTERNS)

    def test_cookie_keywords_nonempty(self):
        assert len(COOKIE_POLICY_LINK_KEYWORDS) > 0

    def test_cookie_href_patterns_nonempty(self):
        assert len(COOKIE_POLICY_HREF_PATTERNS) > 0
        assert all(p.startswith("/") for p in COOKIE_POLICY_HREF_PATTERNS)

    def test_terms_keywords_nonempty(self):
        assert len(TERMS_LINK_KEYWORDS) > 0

    def test_terms_href_patterns_nonempty(self):
        assert len(TERMS_HREF_PATTERNS) > 0
        assert all(p.startswith("/") for p in TERMS_HREF_PATTERNS)

    def test_no_duplicate_privacy_keywords(self):
        assert len(PRIVACY_LINK_KEYWORDS) == len(set(PRIVACY_LINK_KEYWORDS))

    def test_no_duplicate_terms_keywords(self):
        assert len(TERMS_LINK_KEYWORDS) == len(set(TERMS_LINK_KEYWORDS))

    def test_cmp_selectors_are_css(self):
        """All CMP selectors should start with valid CSS selector chars."""
        for sel in CMP_SELECTORS:
            assert sel[0] in ("#", ".", "[", "d"), f"Unexpected CMP selector: {sel}"


# ── Keyword coverage ───────────────────────────────────────────────────────


class TestKeywordCoverage:
    """Spot-check that important keywords are present."""

    def test_privacy_includes_gdpr(self):
        assert "gdpr" in PRIVACY_LINK_KEYWORDS

    def test_privacy_includes_ccpa(self):
        assert "ccpa" in PRIVACY_LINK_KEYWORDS

    def test_terms_includes_terms_of_service(self):
        assert "terms of service" in TERMS_LINK_KEYWORDS

    def test_terms_includes_disclaimer(self):
        assert "disclaimer" in TERMS_LINK_KEYWORDS

    def test_cookie_includes_manage_cookies(self):
        assert "manage cookies" in COOKIE_POLICY_LINK_KEYWORDS

    def test_privacy_includes_multilingual(self):
        """Should include non-English keywords."""
        assert "datenschutz" in PRIVACY_LINK_KEYWORDS  # German
