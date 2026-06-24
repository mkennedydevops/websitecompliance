"""Unit tests for InformationCategories/language_and_location.py — pure logic."""


import pytest

from InformationCategories.language_and_location import (
    HREFLANG_PATTERN,
    LANG_URL_PATTERN,
    LANGUAGE_SELECTOR_CSS,
    TRANSLATION_WIDGET_SIGNATURES,
    LanguageLocation,
)

# ── HREFLANG_PATTERN ───────────────────────────────────────────────────────


class TestHreflangPattern:
    def test_matches_hreflang(self):
        html = '<link rel="alternate" hreflang="en" href="https://a.com/en/">'
        matches = HREFLANG_PATTERN.findall(html)
        assert len(matches) >= 1

    def test_multiple_hreflangs(self):
        html = '''
        <link hreflang="en" href="/en/">
        <link hreflang="fr" href="/fr/">
        <link hreflang="de" href="/de/">
        '''
        matches = HREFLANG_PATTERN.findall(html)
        assert len(matches) >= 2

    def test_no_hreflang(self):
        html = '<link rel="stylesheet" href="/style.css">'
        assert len(HREFLANG_PATTERN.findall(html)) == 0


# ── LANG_URL_PATTERN ───────────────────────────────────────────────────────


class TestLangUrlPattern:
    @pytest.mark.parametrize("html", [
        'href="/en/"', 'href="/fr/"', 'href="/de/"',
        'href="/es/"', 'href="/pt/"',
    ])
    def test_matches_lang_urls(self, html):
        assert LANG_URL_PATTERN.search(html) is not None

    def test_no_match_for_enterprise(self):
        """'/enterprise' should NOT match '/en'."""
        html = 'href="/enterprise/about"'
        match = LANG_URL_PATTERN.search(html)
        # This should not match since 'enterprise' is not a lang code
        # The regex has a word boundary after the code
        if match:
            # If it does match, it should be because of the way boundary works
            # The regex requires the lang code to end at /"'?# or end-of-string
            raise AssertionError(f"Should not match /enterprise: {match.group()}")

    def test_no_match_for_index(self):
        html = 'href="/index.html"'
        # /in should not match since followed by 'dex'
        match = LANG_URL_PATTERN.search(html)
        assert match is None


# ── TRANSLATION_WIDGET_SIGNATURES ──────────────────────────────────────────


class TestTranslationWidgetSignatures:
    def test_not_empty(self):
        assert len(TRANSLATION_WIDGET_SIGNATURES) > 0

    def test_all_lowercase(self):
        for sig in TRANSLATION_WIDGET_SIGNATURES:
            assert sig == sig.lower(), f"Signature should be lowercase: {sig}"

    def test_includes_google_translate(self):
        assert "translate.google.com" in TRANSLATION_WIDGET_SIGNATURES

    def test_includes_weglot(self):
        assert "cdn.weglot.com" in TRANSLATION_WIDGET_SIGNATURES

    def test_includes_userway(self):
        assert "cdn.userway.org" in TRANSLATION_WIDGET_SIGNATURES


# ── LANGUAGE_SELECTOR_CSS ──────────────────────────────────────────────────


class TestLanguageSelectorCss:
    def test_not_empty(self):
        assert len(LANGUAGE_SELECTOR_CSS) > 0

    def test_includes_wpml(self):
        assert ".wpml-ls" in LANGUAGE_SELECTOR_CSS

    def test_includes_google_translate(self):
        assert "#google_translate_element" in LANGUAGE_SELECTOR_CSS

    def test_all_valid_selectors(self):
        for sel in LANGUAGE_SELECTOR_CSS:
            assert sel[0] in (".", "#", "[", "n", "a"), f"Invalid CSS selector: {sel}"


# ── LanguageLocation._is_same_site ─────────────────────────────────────────


class TestIsSameSite:
    @pytest.mark.parametrize("href, page_host, expected", [
        ("/about", "example.com", True),
        ("#section", "example.com", True),
        ("javascript:void(0)", "example.com", True),
        ("", "example.com", True),
        ("https://example.com/page", "example.com", True),
        ("https://www.example.com/page", "example.com", True),
        ("https://sub.example.com/page", "example.com", True),
        ("https://other.com/page", "example.com", False),
    ])
    def test_is_same_site(self, href, page_host, expected):
        assert LanguageLocation._is_same_site(href, page_host) == expected
