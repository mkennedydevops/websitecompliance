
import re
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse, urljoin

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from models.sitestate import SiteState
from models.session import Session




# TODO: when does the cookie banner appear
# TODO: what information is collected when a user types into the search bar

# ── Consent Management Platform (CMP) selectors ──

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

PRIVACY_LINK_KEYWORDS = (
    "privacy policy", "privacy notice", "privacy statement",
    "data protection", "data privacy", "data protection policy",
    "information we collect", "how we use your data",
    "gdpr", "ccpa", "cpra", "lgpd",
    "california privacy", "eu privacy",
    "privacy center", "privacy centre",
    "privacy rights",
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
)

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
)



def safe_name(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.netloc or parsed.path).lower()
    return re.sub(r"[^a-z0-9._-]+", "_", host) or "site"


# Regex to match visible "Accept Cookies" style button/link text
_ACCEPT_COOKIE_RE = re.compile(
    r"accept\s*(all\s*)?cookie|allow\s*(all\s*)?cookie",
    re.I,
)


def frame_has_banner(frame) -> bool:
    # 1. Known CMP platforms
    for sel in CMP_SELECTORS:
        try:
            if frame.locator(sel).first.is_visible():
                return True
        except Exception:
            pass

    # 2. Dialog / aria-modal elements with cookie text
    try:
        if frame.locator(DIALOG_SELECTOR).filter(has_text=COOKIE_REGEX).first.is_visible():
            return True
    except Exception:
        pass

    # 3. Fallback: visible "Accept Cookies" text anywhere on the page
    try:
        if frame.get_by_text(_ACCEPT_COOKIE_RE).first.is_visible(timeout=300):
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



def _scroll_to_bottom(page):
    """Scroll to bottom to trigger lazy-loaded footer content."""
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(1500)
    except Exception:
        pass


def _get_element_text_signals(element) -> tuple:
    """Return (text, aria, title, href) all lowercase stripped."""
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


CLICKABLE_SELECTOR = "a, button, [role='link'], [role='button'], [onclick]"


def _is_same_site(href: str, page_host: str) -> bool:
    """True if href is relative or points to the same domain as the page."""
    if not href or href.startswith(("/", "#", "javascript:")):
        return True  # relative or non-navigable — treat as same-site
    try:
        link_host = urlparse(href).hostname or ""
        link_host = link_host.lower().removeprefix("www.")
        return link_host == page_host or link_host.endswith(f".{page_host}")
    except Exception:
        return True


def _search_page_for_keywords(page, text_keywords, href_patterns,
                               require_href: bool = True) -> bool:
    """Search all frames for a clickable element matching keywords/href patterns.
    Skips third-party iframe links. require_href=False allows button text matches.
    """
    # Derive the site's own domain for same-site filtering
    try:
        page_host = (urlparse(page.url).hostname or "").lower().removeprefix("www.")
    except Exception:
        page_host = ""

    for frame in page.frames:
        is_iframe = (frame != page.main_frame)

        try:
            elements = frame.locator(CLICKABLE_SELECTOR)
            count = elements.count()
        except Exception:
            continue

        for i in range(count):
            el = elements.nth(i)
            text, aria, title_attr, href = _get_element_text_signals(el)

            has_real_href = bool(
                href and not href.startswith(("#", "javascript:"))
            )

            # Skip third-party links in iframes (e.g. Google Maps privacy link)
            if is_iframe and has_real_href and not _is_same_site(href, page_host):
                continue

            # href pattern match (always needs a real link)
            if has_real_href and any(pat in href for pat in href_patterns):
                return True

            # text/aria/title match — gated by require_href
            if has_real_href or not require_href:
                for source in (text, aria, title_attr):
                    if source and any(kw in source for kw in text_keywords):
                        return True

    return False


def detect_banner_links_to_privacy_policy(session) -> bool:
    page = session.page
    _scroll_to_bottom(page)
    return _search_page_for_keywords(page, PRIVACY_LINK_KEYWORDS, PRIVACY_HREF_PATTERNS)


def detect_banner_links_to_cookie_policy(session) -> bool:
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
    page = session.page
    _scroll_to_bottom(page)
    return _search_page_for_keywords(page, TERMS_LINK_KEYWORDS, TERMS_HREF_PATTERNS)


# ── Shared helpers ────────────────────────────────────────────────────────

_CHECKBOX_SELECTOR = "input[type='checkbox']"

_CHECKBOX_CONTEXT_JS = """
el => {
    const parts = [];
    const aria = el.getAttribute('aria-label');
    if (aria) parts.push(aria);
    const id = el.id;
    if (id) {
        const label = document.querySelector(`label[for='${id}']`);
        if (label) parts.push(label.innerText);
    }
    if (el.parentElement) parts.push(el.parentElement.innerText || '');
    if (el.nextElementSibling) parts.push(el.nextElementSibling.innerText || '');
    return parts.join(' ');
}
"""


def _scan_checkboxes(page, keywords: tuple) -> bool:
    """True if any checkbox's surrounding text matches a keyword."""
    for frame in page.frames:
        try:
            checkboxes = frame.locator(_CHECKBOX_SELECTOR)
            count = checkboxes.count()
        except Exception:
            continue
        for i in range(count):
            try:
                ctx = (checkboxes.nth(i).evaluate(_CHECKBOX_CONTEXT_JS) or "").lower()
                if ctx.strip() and any(kw in ctx for kw in keywords):
                    return True
            except Exception:
                continue
    return False


def _any_selector_visible(page, selectors: list) -> bool:
    """True if any CSS selector in *selectors* is visible in any frame."""
    for frame in page.frames:
        for sel in selectors:
            try:
                if frame.locator(sel).first.is_visible(timeout=300):
                    return True
            except Exception:
                continue
    return False


_SUBPAGE_LINK_KW = (
    "contact", "contact-us", "newsletter", "subscribe",
    "sign-up", "signup", "register", "create-account",
)
_SUBPAGE_HREF_PAT = (
    "/contact", "/contact-us", "/newsletter", "/subscribe",
    "/sign-up", "/signup", "/register", "/create-account",
)


def _collect_subpage_targets(page, base_url: str, max_targets: int = 3) -> list:
    """Return up to *max_targets* contact/newsletter/signup URLs from the page."""
    try:
        links = page.locator("a")
        count = links.count()
    except Exception:
        return []

    targets = []
    for i in range(count):
        try:
            href = (links.nth(i).get_attribute("href") or "").strip().lower()
            text = (links.nth(i).inner_text(timeout=2000) or "").strip().lower()
        except Exception:
            continue
        if not href or href.startswith(("#", "javascript:")):
            continue
        combined = f"{href} {text}"
        if any(kw in combined for kw in _SUBPAGE_LINK_KW) or \
           any(p in href for p in _SUBPAGE_HREF_PAT):
            full = urljoin(base_url, href)
            if full not in targets:
                targets.append(full)
                if len(targets) >= max_targets:
                    break
    return targets


def _check_subpages(session, detector) -> bool:
    """Visit candidate sub-pages, return True if *detector(session)* finds a match."""
    page = session.page
    _navigate_to_base(session)
    for href in _collect_subpage_targets(page, session.base_url):
        try:
            resp = page.goto(href, wait_until="domcontentloaded", timeout=10000)
            if resp and resp.status < 400:
                page.wait_for_timeout(1500)
                _scroll_to_bottom(page)
                if detector(session):
                    return True
        except Exception:
            continue
    return False


# ── Privacy Policy Opt-In ─────────────────────────────────────────────────

_OPT_IN_TEXT_KW = (
    "manage cookies", "cookie preferences", "cookie settings",
    "manage preferences", "manage my preferences",
    "customize cookies", "customise cookies",
    "cookie options", "manage consent",
    "do not sell", "do not share",
    "do not sell my personal", "do not sell or share",
    "opt out", "opt-out", "opt out of sale",
    "your privacy choices", "your california privacy",
    "manage my data", "data preferences",
    "privacy preferences", "privacy settings",
    "privacy choices", "consent preferences",
    "preference center", "preference centre",
    "privacy center", "privacy centre",
    "withdraw consent", "revoke consent",
    "manage data", "data rights",
)

_OPT_IN_HREF_PAT = (
    "/do-not-sell", "/donotsell", "/opt-out", "/optout",
    "/cookie-preferences", "/cookie-settings",
    "/privacy-preferences", "/privacy-settings",
    "/privacy-choices", "/consent-preferences",
    "/preference-center", "/preference-centre",
    "/manage-cookies", "/data-rights",
    "/ccpa", "/cpra", "/your-privacy-choices",
)

_OPT_IN_SELECTORS = [
    "[data-optanon-toggle]",
    "#CybotCookiebotDialogBodyButtonDecline",
    "[data-cmp-action='accept']", "[data-cmp-action='reject']",
    ".truste-show-consent", "#truste-consent-button",
    ".didomi-components-button",
    "button[class*='cookie-settings']", "button[class*='cookie-preferences']",
    "a[class*='cookie-settings']", "a[class*='cookie-preferences']",
]

_OPT_IN_CHECKBOX_KW = (
    "i agree to receive", "i consent to receive",
    "i would like to receive", "i want to receive",
    "receive promotional", "receive marketing",
    "promotional and marketing", "marketing communications",
    "marketing emails", "opt in to marketing",
    "send me", "contact me with",
    "consent to the collection", "consent to collect",
    "consent to processing", "consent to process",
    "agree to the processing", "agree to the collection",
    "consent to use my data", "consent to share",
    "opt in", "opt-in",
    "subscribe", "newsletter",
    "keep me updated", "keep me informed",
    "stay informed", "stay updated",
    # Consent acknowledgment checkboxes (privacy/terms acceptance)
    "read and agreed", "read and agree",
    "agreed to our", "agree to our",
    "by checking this box", "by checking",
    "agree to the privacy", "agree to the terms",
    "accept the privacy", "accept the terms",
)


def detect_privacy_policy_opt_in(session) -> bool:
    """True if the page offers any opt in/out mechanism for data collection."""
    page = session.page
    _scroll_to_bottom(page)
    return (
        _search_page_for_keywords(page, _OPT_IN_TEXT_KW, _OPT_IN_HREF_PAT, require_href=False)
        or _any_selector_visible(page, _OPT_IN_SELECTORS)
        or _scan_checkboxes(page, _OPT_IN_CHECKBOX_KW)
    )


# ── Marketing Opt-In Tick Box ─────────────────────────────────────────────

_MARKETING_LABEL_KW = (
    "subscribe", "newsletter", "email updates",
    "email notifications", "email me",
    "sign up for emails", "sign up for email",
    "stay informed", "stay updated",
    "keep me updated", "keep me informed",
    "marketing", "promotional", "promotions",
    "marketing communications", "marketing emails",
    "receive marketing", "opt in to marketing",
    "receive promotional", "receive offers",
    "special offers", "exclusive offers",
    "i agree to receive", "i consent to receive",
    "i would like to receive", "i want to receive",
    "send me", "contact me with",
)


def detect_marketing_opt_in_tick_box(session) -> bool:
    """True if any checkbox on the page matches marketing opt-in keywords."""
    page = session.page
    _scroll_to_bottom(page)
    return _scan_checkboxes(page, _MARKETING_LABEL_KW)


def run_legal_and_privacy(state: SiteState, session) -> SiteState:
    banner_found = detect_cookie_banner_on_loaded_page(session)
    state.cookie_banner_popup = banner_found

    state.privacy_policy_compliance = detect_banner_links_to_privacy_policy(session)
    state.cookie_policy_compliance = detect_banner_links_to_cookie_policy(session)

    # A visible cookie banner with accept/allow buttons implies compliance
    if not state.cookie_policy_compliance and banner_found:
        state.cookie_policy_compliance = True

    screenshot_page(session, banner_found)

    # Navigate once and let the page settle for remaining checks
    _navigate_to_base(session)
    try:
        session.page.wait_for_load_state("domcontentloaded", timeout=10000)
        session.page.wait_for_timeout(2000)
    except Exception:
        pass

    state.terms_of_use_compliance = detect_terms_of_use(session)

    # Privacy opt-in: homepage first, then sub-pages
    state.privacy_policy_opt_in = (
        detect_privacy_policy_opt_in(session)
        or _check_subpages(session, detect_privacy_policy_opt_in)
    )

    # Marketing checkbox: homepage first, then sub-pages
    _navigate_to_base(session)
    state.marketing_opt_in_tick_box = (
        detect_marketing_opt_in_tick_box(session)
        or _check_subpages(session, detect_marketing_opt_in_tick_box)
    )

    return state
