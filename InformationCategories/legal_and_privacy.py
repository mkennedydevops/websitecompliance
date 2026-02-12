
import re
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from models.sitestate import SiteState
from models.session import Session




#NEED TO GET: 
# Cookie Banner Pop up? (done) 
# when does the cookie banner appear (todo) 
# Cookie Policy Compliance? (todo) 
# Privacy Policy Compliance? (todo) 
# does the banner link to privacy policy or cookie policy (todo) 
# Terms of Use Compliance? (done) 
# what information is collected when a user types into the search bar (todo) 
# Privacy Policy Opt-In (todo) 
# Marketing Opt-In Tick Box (todo) 

#list of popular signatures of consent management platform dom selectors 
#onetrust 
#cookiebot 
#didomi 
#TrustArc 
#Quantacast 

CMP_SELECTORS = [
    # OneTrust
    "#onetrust-banner-sdk", "#onetrust-consent-sdk", ".ot-sdk-container",
    # Cookiebot
    "#CybotCookiebotDialog", ".CookiebotDialog", "#CookiebotWidget",
    # Didomi
    "#didomi-host", ".didomi-popup", "#didomiConsentPopup",
    # TrustArc
    "#truste-consent-modal", ".truste_overlay", "#truste-consent-banner",
    # Quantcast
    "#qc-cmp2-container", ".qc-cmp-ui", "#qcCmpUi",
]

COOKIE_REGEX = re.compile(
    r"cookie|cookies|consent|privacy|preferences|accept|reject|decline|agree|allow",
    re.I
)

DIALOG_SELECTOR = "dialog, div[role='dialog'], div[aria-modal='true']"

# ── Privacy policy link keywords (for banner check) ──
PRIVACY_LINK_KEYWORDS = (
    "privacy policy", "privacy notice", "privacy statement",
    "data protection", "data privacy", "data protection policy",
    "personal data", "personal information",
    "information we collect", "how we use your data",
    "gdpr", "ccpa", "cpra", "lgpd",
    "california privacy", "eu privacy",
    "privacy center", "privacy centre",
    "privacy rights", "your privacy",
    "data processing", "data collection",
    "privacy preferences", "privacy settings",
    "datenschutz",             # German
    "politique de confidentialité",  # French
    "política de privacidad",  # Spanish
    "informativa sulla privacy",  # Italian
    "privacybeleid",           # Dutch
)

PRIVACY_HREF_PATTERNS = (
    "/privacy", "/privacy-policy", "/privacy-notice",
    "/privacypolicy", "/data-privacy", "/legal/privacy",
    "/privacy-statement", "/privacynotice", "/privacy_policy",
    "/privacy-center", "/privacy-centre",
    "/data-protection", "/dataprotection",
    "/gdpr", "/ccpa", "/cpra",
    "/your-privacy", "/our-privacy",
    "/datenschutz", "/confidentialite", "/privacidad",
    "/en/privacy", "/us/privacy",
    "/legal/privacy-policy", "/policies/privacy",
    "/about/privacy", "/info/privacy",
)

# ── Cookie policy link keywords (for page-wide check) ──
COOKIE_POLICY_LINK_KEYWORDS = (
    "cookie policy", "cookie notice", "cookie statement",
    "use of cookies", "about cookies", "cookie declaration",
    "cookie preferences", "cookie settings", "manage cookies",
    "cookie consent", "our cookies", "how we use cookies",
    "cookies we use", "cookie information", "cookie info",
    "cookie details", "cookies and tracking",
    "tracking technologies", "similar technologies",
    "web beacons", "pixel tags",
    "cookies",                 # single word
    "cookie-richtlinie",       # German
    "politique de cookies",    # French
    "política de cookies",     # Spanish
    "cookiebeleid",            # Dutch
)

COOKIE_POLICY_HREF_PATTERNS = (
    "/cookie-policy", "/cookie-notice", "/cookiepolicy",
    "/cookies", "/legal/cookies", "/cookie-statement",
    "/cookie_policy", "/cookie-declaration", "/cookienotice",
    "/cookie-preferences", "/cookie-settings",
    "/cookie-info", "/cookie-information",
    "/cookies-policy", "/about-cookies",
    "/tracking", "/tracking-technologies",
    "/policies/cookies", "/legal/cookie-policy",
    "/en/cookies", "/us/cookies",
    "cookie", # catch-all substring in href
)

# ── Terms of Use link detection ──
TERMS_LINK_KEYWORDS = (
    "terms of use", "terms of service", "terms & conditions",
    "terms and conditions", "terms-of-use", "terms-of-service",
    "terms-and-conditions", "termsofuse", "termsofservice",
    "user agreement", "legal terms", "site terms",
    "conditions of use", "conditions of service",
    "general terms", "general conditions",
    "acceptable use", "acceptable use policy",
    "website terms", "service agreement",
    "end user license", "eula",
    "legal notice", "legal disclaimer",
    "disclaimer", "terms of access",
    "legal & compliance", "legal and compliance",
    "legal",
    "terms",                   # single word
    "nutzungsbedingungen",     # German
    "conditions générales",    # French
    "condiciones de uso",      # Spanish
    "termini di utilizzo",     # Italian
    "gebruiksvoorwaarden",     # Dutch
)

TERMS_HREF_PATTERNS = (
    "/terms", "/tos", "/terms-of-use", "/terms-of-service",
    "/terms-and-conditions", "/termsofuse", "/termsofservice",
    "/legal/terms", "/legal/tos",
    "/terms_of_use", "/terms_of_service", "/terms_and_conditions",
    "/conditions", "/conditions-of-use",
    "/user-agreement", "/service-agreement",
    "/acceptable-use", "/acceptable-use-policy",
    "/website-terms", "/site-terms",
    "/eula", "/end-user-license",
    "/legal-notice", "/legal/disclaimer", "/disclaimer",
    "/policies/terms", "/about/terms",
    "/en/terms", "/us/terms",
    "/legal",  # catch-all for /legal pages
)



def safe_name(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.netloc or parsed.path).lower()
    return re.sub(r"[^a-z0-9._-]+", "_", host) or "site"


def frame_has_banner(frame) -> bool:
    for sel in CMP_SELECTORS:
        try:
            if frame.locator(sel).first.is_visible():
                return True
        except Exception:
            pass

    try:
        if frame.locator(DIALOG_SELECTOR).filter(has_text=COOKIE_REGEX).first.is_visible():
            return True
    except Exception:
        pass

    return False


def detect_cookie_banner_on_loaded_page(session, timeout_ms: int = 30000, settle_ms: int = 5000) -> bool:
    
    page = session.page

    try:
        page.wait_for_timeout(settle_ms)
    except Exception:
        pass

    try:
        for frame in page.frames:
            if frame_has_banner(frame):
                return True
    except (PlaywrightTimeoutError, Exception):
        return False

    return False


def screenshot_page(session, banner_found: bool) -> None:
    
    page = session.page
    base_url = session.base_url

    slug = safe_name(base_url)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    name = f"{slug}__{'TRUE' if banner_found else 'FALSE'}__{ts}.png"
    path = Path.cwd() / "screenshots" / name

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(path), full_page=True)
    except Exception:
        pass




def _find_banner_element(page):
    """
    Returns the first visible cookie-banner element (Locator) or None.
    Checks CMP selectors first, then generic dialog selectors with cookie text.
    """
    for frame in page.frames:
        for sel in CMP_SELECTORS:
            try:
                loc = frame.locator(sel).first
                if loc.is_visible():
                    return loc
            except Exception:
                pass

        try:
            loc = frame.locator(DIALOG_SELECTOR).filter(has_text=COOKIE_REGEX).first
            if loc.is_visible():
                return loc
        except Exception:
            pass

    return None


def _scroll_to_bottom(page):
    """Scroll to bottom to trigger lazy-loaded footer content."""
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1500)
    except Exception:
        pass


def _get_element_text_signals(element) -> tuple:
    """
    Extract all text signals from an element: inner_text, aria-label, title, href.
    Returns (text, aria, title, href) all lowercase stripped.
    """
    text = ""
    aria = ""
    title_attr = ""
    href = ""
    try:
        text = (element.inner_text() or "").strip().lower()
    except Exception:
        pass
    try:
        aria = (element.get_attribute("aria-label") or "").strip().lower()
    except Exception:
        pass
    try:
        title_attr = (element.get_attribute("title") or "").strip().lower()
    except Exception:
        pass
    try:
        href = (element.get_attribute("href") or "").strip().lower()
    except Exception:
        pass
    return text, aria, title_attr, href


# Selector that covers links, buttons, and clickable elements
CLICKABLE_SELECTOR = "a, button, [role='link'], [role='button'], [onclick]"


def _search_page_for_keywords(page, text_keywords, href_patterns) -> bool:
    """
    Search ALL frames on the page for any clickable element whose text/aria-label/title
    matches text_keywords OR whose href matches href_patterns.
    """
    for frame in page.frames:
        try:
            elements = frame.locator(CLICKABLE_SELECTOR)
            count = elements.count()
        except Exception:
            continue

        for i in range(count):
            el = elements.nth(i)
            text, aria, title_attr, href = _get_element_text_signals(el)

            # Check all text sources against keywords
            for source in (text, aria, title_attr):
                if source and any(kw in source for kw in text_keywords):
                    return True

            # Check href against patterns
            if href and any(pat in href for pat in href_patterns):
                return True

    return False


def detect_banner_links_to_privacy_policy(session) -> bool:
    """
    Returns True if ANY clickable element on the page (across all frames)
    matches a privacy policy pattern — by text, aria-label, title, or href.
    """
    page = session.page
    _scroll_to_bottom(page)
    return _search_page_for_keywords(page, PRIVACY_LINK_KEYWORDS, PRIVACY_HREF_PATTERNS)


def detect_banner_links_to_cookie_policy(session) -> bool:
    """
    Returns True if ANY clickable element on the page (across all frames)
    matches a cookie policy pattern — by text, aria-label, title, or href.
    """
    page = session.page
    _scroll_to_bottom(page)
    return _search_page_for_keywords(page, COOKIE_POLICY_LINK_KEYWORDS, COOKIE_POLICY_HREF_PATTERNS)


def _navigate_to_base(session) -> None:
    """Navigate back to the base URL if needed."""
    try:
        base = session.base_url
        if session.page.url.rstrip("/") != base.rstrip("/"):
            session.page.goto(base, wait_until="domcontentloaded", timeout=15000)
    except Exception:
        pass


def detect_terms_of_use(session) -> bool:
    """
    Returns True if ANY clickable element on the page (across all frames)
    matches a terms of use / terms of service / terms & conditions pattern
    — by text, aria-label, title, or href.
    """
    page = session.page
    _scroll_to_bottom(page)
    return _search_page_for_keywords(page, TERMS_LINK_KEYWORDS, TERMS_HREF_PATTERNS)


def run_legal_and_privacy(state: SiteState, session) -> SiteState:
    
    banner_found = detect_cookie_banner_on_loaded_page(session)
    state.cookie_banner_popup = banner_found

    # check entire page for privacy policy / cookie policy / terms links
    # (scroll + all frames + all clickable elements + aria-label + title + href)
    state.privacy_policy_compliance = detect_banner_links_to_privacy_policy(session)
    state.cookie_policy_compliance = detect_banner_links_to_cookie_policy(session)

    screenshot_page(session, banner_found)

    _navigate_to_base(session)
    # wait for page to fully settle after navigation before checking terms
    try:
        session.page.wait_for_load_state("domcontentloaded", timeout=10000)
        session.page.wait_for_timeout(2000)
    except Exception:
        pass
    state.terms_of_use_compliance = detect_terms_of_use(session)

    return state
    







