"""Unit tests for InformationCategories/accessibility_and_automation.py — pure logic."""



from InformationCategories.accessibility_and_automation import (
    _A11Y_SELECTORS,
    _A11Y_SIGS,
    _A11Y_TRANSLATORS,
    _CHAT_JS_RE,
    _CHAT_SEL_PLATFORM,
    _CHAT_SIGS,
    _DISCLOSURE_KW,
    _html_has_any,
)

# ── _html_has_any ──────────────────────────────────────────────────────────


class TestHtmlHasAny:
    def test_match_found(self):
        assert _html_has_any("page has userway.org widget", _A11Y_SIGS) is True

    def test_no_match(self):
        assert _html_has_any("plain html page", _A11Y_SIGS) is False

    def test_empty_html(self):
        assert _html_has_any("", _A11Y_SIGS) is False

    def test_partial_match(self):
        assert _html_has_any("cdn.userway.org/script.js", _A11Y_SIGS) is True


# ── Accessibility signatures ───────────────────────────────────────────────


class TestA11ySignatures:
    def test_not_empty(self):
        assert len(_A11Y_SIGS) > 0

    def test_all_lowercase(self):
        for sig in _A11Y_SIGS:
            assert sig == sig.lower(), f"Signature should be lowercase: {sig}"

    def test_translator_subset(self):
        """All translating a11y widgets should be in the main list."""
        for sig in _A11Y_TRANSLATORS:
            assert sig in _A11Y_SIGS, f"Translator {sig} not in main _A11Y_SIGS"

    def test_key_platforms_present(self):
        sigs_str = " ".join(_A11Y_SIGS)
        assert "userway" in sigs_str
        assert "accessibe" in sigs_str
        assert "audioeye" in sigs_str

    def test_selectors_not_empty(self):
        assert len(_A11Y_SELECTORS) > 0


# ── Chatbot signatures ────────────────────────────────────────────────────


class TestChatSignatures:
    def test_not_empty(self):
        assert len(_CHAT_SIGS) > 0

    def test_all_lowercase(self):
        for sig in _CHAT_SIGS:
            assert sig == sig.lower(), f"Signature should be lowercase: {sig}"

    def test_key_platforms_present(self):
        sigs_str = " ".join(_CHAT_SIGS)
        for platform in ("drift", "intercom", "zendesk", "tawk", "tidio", "crisp"):
            assert platform in sigs_str, f"Missing chat platform: {platform}"

    def test_chat_js_regex_matches(self):
        test_cases = [
            "window.Tawk_API = {};",
            "window.__lc = {};",
            "HubSpotConversations.widget.load()",
            "driftt.load('abc')",
            "$crisp.push(['set', 'user:email'])",
            "Intercom('boot', {})",
        ]
        for html in test_cases:
            assert _CHAT_JS_RE.search(html), f"Should match: {html}"

    def test_chat_js_regex_no_false_positive(self):
        benign = ["var x = 1;", "console.log('hello')", "document.getElementById('btn')"]
        for html in benign:
            assert _CHAT_JS_RE.search(html) is None, f"False positive: {html}"

    def test_platform_selectors_not_empty(self):
        assert len(_CHAT_SEL_PLATFORM) > 0


# ── Disclosure keywords ───────────────────────────────────────────────────


class TestDisclosureKeywords:
    def test_not_empty(self):
        assert len(_DISCLOSURE_KW) > 0

    def test_key_phrases_present(self):
        for phrase in ("i am a bot", "ai assistant", "virtual assistant", "chatbot"):
            assert phrase in _DISCLOSURE_KW, f"Missing disclosure keyword: {phrase}"

    def test_all_lowercase(self):
        for kw in _DISCLOSURE_KW:
            assert kw == kw.lower(), f"Keyword should be lowercase: {kw}"

    def test_detection_in_text(self):
        text = "hi! i'm a virtual assistant. how can i help?"
        found = any(kw in text for kw in _DISCLOSURE_KW)
        assert found is True

    def test_no_false_positive(self):
        text = "hello, how can i help you today?"
        found = any(kw in text for kw in _DISCLOSURE_KW)
        assert found is False
