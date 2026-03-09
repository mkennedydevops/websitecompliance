import re
from urllib.parse import urljoin, urlparse
from typing import Optional

from models.sitestate import SiteState
from models.session import Session


#NEED TO GET: 
#site language translatable? (done)
#terms language translatable? (done)
#policies language translatable? (done)


# ── Translation widget script signatures ──
# If any of these strings appear in the page HTML, a known translation
# framework is embedded on the site.
TRANSLATION_WIDGET_SIGNATURES = (
    "translate.google.com",
    "translate.googleapis.com",
    "gtranslate.io",
    "cdn.weglot.com",
    "weglot.js",
    "wpml-config",
    "wpml-legacy-dropdown",
    "icl_translation",
    "polylang",
    "translatepress",
    "transifex",
    "crowdin",
    "lokalise",
    "smartling",
    "bablic.com",
    "conveythis.com",
    # Accessibility widgets that include built-in translation
    "cdn.userway.org",
    "userway.org/api",
)

# ── CSS selectors for common language-switcher UI patterns ──
LANGUAGE_SELECTOR_CSS = [
    # explicit language / locale switcher roles & ids
    "[class*='language-switcher']",
    "[class*='lang-switcher']",
    "[class*='language-selector']",
    "[class*='lang-selector']",
    "[class*='locale-switcher']",
    "[id*='language-switcher']",
    "[id*='lang-switcher']",
    "[id*='language-selector']",
    "[id*='lang-selector']",

    # WPML & Polylang dropdowns
    ".wpml-ls",
    ".polylang-switcher",

    # Weglot widget
    ".weglot-container",
    "#weglot-switcher",

    # Google Translate widget
    "#google_translate_element",
    ".goog-te-combo",
    ".skiptranslate",

    # Navigation links whose text is a 2-letter language code (EN, FR, DE …)
    "nav a[hreflang]",
    "a[data-lang]",
]

# Regex: ≥2 hreflang <link> tags in <head> means alternate-language versions exist
HREFLANG_PATTERN = re.compile(
    r'<link[^>]+hreflang\s*=\s*["\'][a-z]{2}',
    re.IGNORECASE,
)

# Regex: short language-code links in top-level nav (e.g. "/en/", "/fr/", "?lang=de")
# Uses word boundaries to avoid matching /enterprise, /design, /index, /identity, etc.
LANG_URL_PATTERN = re.compile(
    r'href\s*=\s*["\'][^"\']*(?:/(?:en|fr|de|es|it|pt|nl|ja|ko|zh|ru|ar|pl|sv|da|no|fi|cs|tr|el|he|th|vi|id|ms|uk|ro|hu|bg|hr|sk|sl|lt|lv|et|sr)(?=[/"\'?#]|$))(?![a-z])',
    re.IGNORECASE,
)


# ── Link keywords / href patterns for navigating to Terms and Privacy pages ──

_TERMS_LINK_KW = (
    "terms of use", "terms of service", "terms & conditions",
    "terms and conditions", "user agreement", "legal terms",
    "conditions of use", "website terms",
)

_TERMS_HREF_PAT = (
    "/terms", "/tos", "/terms-of-use", "/terms-of-service",
    "/terms-and-conditions", "/termsofuse", "/legal/terms",
)

_PRIVACY_LINK_KW = (
    "privacy policy", "privacy notice", "privacy statement",
    "data protection", "data privacy",
)

_PRIVACY_HREF_PAT = (
    "/privacy", "/privacy-policy", "/privacy-notice",
    "/privacypolicy", "/data-privacy", "/legal/privacy",
)


class LanguageLocation:
    def __init__(self, state, session):
        self.state = state
        self.session = session
        self.page = session.page

    def _navigate_to_base(self) -> bool:
        """Navigate back to the base URL so detection runs against the homepage."""
        try:
            base = self.session.base_url
            if self.page.url.rstrip("/") != base.rstrip("/"):
                self.page.goto(base, wait_until="domcontentloaded", timeout=15000)
            return True
        except Exception:
            return False


    def _page_is_translatable(self, html: str) -> bool:
        """Check if a page (already loaded) has any translation mechanism."""
        # hreflang alternate links (≥2 means multi-language)
        if len(HREFLANG_PATTERN.findall(html)) >= 2:
            return True

        # Known translation widget scripts
        for sig in TRANSLATION_WIDGET_SIGNATURES:
            if sig in html:
                return True

        # Language-selector UI elements
        for selector in LANGUAGE_SELECTOR_CSS:
            try:
                if self.page.locator(selector).first.is_visible(timeout=500):
                    return True
            except Exception:
                continue

        # Multiple language-code URLs in nav (≥2 distinct)
        if len(set(LANG_URL_PATTERN.findall(html))) >= 2:
            return True

        return False


    @staticmethod
    def _is_same_site(href: str, page_host: str) -> bool:
        """True if href is relative or points to the same domain."""
        if not href or href.startswith(("/", "#", "javascript:")):
            return True
        try:
            link_host = (urlparse(href).hostname or "").lower().removeprefix("www.")
            return link_host == page_host or link_host.endswith(f".{page_host}")
        except Exception:
            return True

    def _find_and_navigate(self, text_kw: tuple, href_pat: tuple) -> bool:
        """Find a same-site link matching text_kw or href_pat, navigate to it."""
        try:
            # Scroll to bottom to expose footer links (terms/privacy often live there)
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            self.page.wait_for_timeout(1500)
        except Exception:
            pass

        try:
            page_host = (urlparse(self.page.url).hostname or "").lower().removeprefix("www.")
        except Exception:
            page_host = ""

        try:
            links = self.page.locator("a")
            count = links.count()
        except Exception:
            return False

        for i in range(count):
            try:
                a = links.nth(i)
                href = (a.get_attribute("href") or "").strip().lower()
                text = (a.inner_text(timeout=2000) or "").strip().lower()
            except Exception:
                continue

            if not href or href.startswith(("#", "javascript:")):
                continue

            # Skip third-party links (e.g. Google Maps iframe privacy/terms)
            if not self._is_same_site(href, page_host):
                continue

            combined = f"{href} {text}"
            if any(kw in combined for kw in text_kw) or any(p in href for p in href_pat):
                try:
                    resp = self.page.goto(urljoin(self.page.url, href),
                                          wait_until="domcontentloaded", timeout=10000)
                    return resp is not None and resp.status < 400
                except Exception:
                    return False

        return False


    def site_language_translatable(self) -> bool:
        """True if the homepage has any translation mechanism."""
        try:
            self._navigate_to_base()
            return self._page_is_translatable((self.page.content() or "").lower())
        except Exception:
            return False


    def _subpage_translatable(self, link_kw: tuple, href_pat: tuple) -> bool:
        """
        Navigate to a sub-page (terms or privacy) and check translation.

        Only JS-based translation widgets (Google Translate, Weglot, etc.)
        can shortcut here — they inject into every page site-wide.

        hreflang tags are NOT shortcutted because they are per-page:
        a homepage may have hreflang alternates while the /privacy page
        has none.  We must actually navigate to the target page and check.
        """
        try:
            self._navigate_to_base()
            home_html = (self.page.content() or "").lower()

            # JS-based widget on homepage → guaranteed on sub-pages too
            if any(sig in home_html for sig in TRANSLATION_WIDGET_SIGNATURES):
                return True

            # Navigate to the target page and run the full check there
            if self._find_and_navigate(link_kw, href_pat):
                return self._page_is_translatable((self.page.content() or "").lower())
        except Exception:
            pass
        return False



def run_language_and_location(state: SiteState, session: Session) -> SiteState:
    
    crawler = LanguageLocation(state, session)

    state.site_language_translatable = crawler.site_language_translatable()

    # Sub-page translation only matters if the homepage is translatable
    if state.site_language_translatable:
        state.terms_language_translatable = crawler._subpage_translatable(_TERMS_LINK_KW, _TERMS_HREF_PAT)
        state.policies_language_translatable = crawler._subpage_translatable(_PRIVACY_LINK_KW, _PRIVACY_HREF_PAT)
    else:
        state.terms_language_translatable = False
        state.policies_language_translatable = False

    return state

