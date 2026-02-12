import re
import whois
from models.sitestate import SiteState
from models.session import Session
from typing import Optional 


#NEED TO GET: 
#country (done)
#site language translatable? (done)
#terms language translatable? (todo)
#policies language translatable? (todo)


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

# Regex: short language-code links in top-level nav (e.g. "/en", "/fr/", "?lang=de")
LANG_URL_PATTERN = re.compile(
    r'href\s*=\s*["\'][^"\']*(?:/(?:en|fr|de|es|it|pt|nl|ja|ko|zh|ru|ar|pl|sv|da|no|fi|cs|tr|el|he|th|vi|id|ms|uk|ro|hu|bg|hr|sk|sl|lt|lv|et|sr)(?:[/"\'?#]|$))',
    re.IGNORECASE,
)


class LanguageLocation:
    def __init__(self, state, session):
        self.state = state
        self.session = session
        self.page = session.page

    def get_whois(self, domain: str):
        """
        Raw WHOIS lookup (helper method).
        """
        return whois.whois(domain)

    def get_registration_country(self, domain: str) -> Optional[str]:
        """
        Returns the registration country from WHOIS, or None.
        """
        try:
            w = self.get_whois(domain)

            country = w.country
            if isinstance(country, list):
                return country[0]

            return country

        except Exception:
            return None


    def _navigate_to_base(self) -> bool:
        """Navigate back to the base URL so detection runs against the homepage."""
        try:
            base = self.session.base_url
            if self.page.url.rstrip("/") != base.rstrip("/"):
                self.page.goto(base, wait_until="domcontentloaded", timeout=15000)
            return True
        except Exception:
            return False


    def site_language_translatable(self) -> bool:
        """
        Returns True if the site provides any mechanism for users to view
        content in more than one language (translation widget, language
        selector, hreflang alternate links, etc.).
        """
        try:
            self._navigate_to_base()
            html = (self.page.content() or "").lower()
        except Exception:
            return False

        # 1. Check for hreflang alternate links (≥2 means multi-language)
        if len(HREFLANG_PATTERN.findall(html)) >= 2:
            return True

        # 2. Check for known translation widget scripts
        for sig in TRANSLATION_WIDGET_SIGNATURES:
            if sig in html:
                return True

        # 3. Check for language-selector UI elements in the DOM
        for selector in LANGUAGE_SELECTOR_CSS:
            try:
                if self.page.locator(selector).first.is_visible(timeout=500):
                    return True
            except Exception:
                continue

        # 4. Check for multiple language-code URLs in navigation (≥2 distinct)
        lang_url_matches = LANG_URL_PATTERN.findall(html)
        if len(set(lang_url_matches)) >= 2:
            return True

        return False



def run_language_and_location(state: SiteState, session: Session) -> SiteState:
    
    crawler = LanguageLocation(state, session)

    state.country = crawler.get_registration_country(state.domain_name)

    state.site_language_translatable = crawler.site_language_translatable()

    return state

