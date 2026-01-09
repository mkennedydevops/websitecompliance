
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
# Terms of Use Compliance? (mvp) 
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




def run_legal_and_privacy(state: SiteState, session) -> SiteState:
    """
    Node signature for the new architecture:
      - uses shared session/page created by orchestrator
      - updates state
      - returns state
    """
    banner_found = detect_cookie_banner_on_loaded_page(session)
    state.cookie_banner_popup = banner_found

    screenshot_page(session, banner_found)

    return state
    







