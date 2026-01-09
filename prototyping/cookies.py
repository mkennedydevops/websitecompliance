import re
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


CMP_SELECTORS = [
    "#onetrust-banner-sdk", "#onetrust-consent-sdk", ".ot-sdk-container",
    "#CybotCookiebotDialog", ".CookiebotDialog", "#CookiebotWidget",
    "#didomi-host", ".didomi-popup", "#didomiConsentPopup",
    "#truste-consent-modal", ".truste_overlay", "#truste-consent-banner",
    "#qc-cmp2-container", ".qc-cmp-ui", "#qcCmpUi",
]

COOKIE_REGEX = re.compile(
    r"cookie|cookies|consent|privacy|preferences|accept|reject|decline|agree|allow",
    re.I
)

DIALOG_SELECTOR = "dialog, div[role='dialog'], div[aria-modal='true']"


def normalize_url(url: str) -> str:
    return url if url.startswith("http") else f"https://{url}"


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


def detect_cookie_banner(url: str,
                         headless: bool = True,
                         timeout_ms: int = 30000,
                         settle_ms: int = 5000) -> bool:

    url = normalize_url(url)
    slug = safe_name(url)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_context().new_page()

        banner_found = False
        navigated = True

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        except (PlaywrightTimeoutError, Exception):
            navigated = False

        if navigated:
            page.wait_for_timeout(settle_ms)
            for frame in page.frames:
                if frame_has_banner(frame):
                    banner_found = True
                    break

        name = f"{slug}__{'TRUE' if banner_found else 'FALSE'}__{ts}.png"
        path = Path.cwd() / name

        try:
            page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass

        browser.close()
        return banner_found


if __name__ == "__main__":
    TRUE_SITES = [
        "https://www.cnn.com",
        "https://www.bbc.com",
        "https://www.nytimes.com",
        "https://www.spotify.com",
        "https://www.ibm.com",
        "https://www.oracle.com",
        "https://www.salesforce.com",
    ]

    FALSE_SITES = [
        "https://example.com",
        "https://neverssl.com",
        "https://info.cern.ch",
        "https://httpstat.us/200",
    ]

    for u in TRUE_SITES:
        print(u, detect_cookie_banner(u))

    for u in FALSE_SITES:
        print(u, detect_cookie_banner(u))
