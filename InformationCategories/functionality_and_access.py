from models.session import Session 
from models.sitestate import SiteState
import re
from urllib.parse import urljoin
from typing import Callable, Iterable, Optional



#implmemented through the LinkDetector class, want to test this class with other examples and get a testing unite for it 
#all technically done (done enough for the mvp)
#online purchase? 
#contact us page? (done)
#social media links (done)
#Mobile app download link? 




#  keywords to search for for each link category 

CONTACT_KEYWORDS = (
    "contact", "contact-us", "contact us", "contactus",
    "support", "help", "customer service", "customer-service",
    "get in touch", "get-in-touch",
    "reach us", "reach-us",
    "talk to us", "talk-to-us",
    "feedback",
)

SOCIAL_KEYWORDS = (
    "facebook", "fb.com", "instagram", "insta", "twitter", "x.com",
    "linkedin", "youtube", "youtu.be", "tiktok",
    "threads", "reddit", "pinterest", "snapchat",
    "discord", "telegram", "whatsapp", "weibo", "vk.com", "tumblr",
)

APP_KEYWORDS = (
    "app store", "apple app", "ios app", "download on the app store", "apps.apple.com",
    "google play", "play store", "android app", "download on google play", "play.google.com",
    "mobile app", "get the app", "our app",
)

PURCHASE_KEYWORDS = (
    "shop now", "buy now", "add to cart", "add to bag", "add to basket",
    "checkout", "check out", "shopping cart", "shopping bag",
    "shop online", "online shop", "online store", "e-shop", "eshop",
    "order online", "buy online", "purchase online",
    "shop all", "shop products",
)

# Keywords that cause false positives — if ANY appear in the link text,
# skip the link even if a PURCHASE_KEYWORD also matched.
PURCHASE_EXCLUSIONS = (
    "purchase stock", "buy stock", "stock purchase",
    "investor", "shareholder", "annual report",
    "store locator", "store finder", "find a store", "find store",
    "find a dealer", "dealer locator", "distributor locator",
    "find a location", "find location", "where to buy",
    "order samples", "sample request", "request a sample",
    "careers", "jobs", "employment",
)

#need to make the class reusable for all link types 



PageValidator = Callable[[str], bool]




#regex for hrefs and anchor tags, find social media links, contact us, online purchase, mobile app 

PHONE_REGEX_STRICT = re.compile( r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}")

APP_STORE_HREF_REGEX = re.compile(r'href\s*=\s*["\'][^"\']*(?:apps\.apple\.com|play\.google\.com/store/apps)[^"\']*["\']',re.IGNORECASE)

CHECKOUT_HREF_REGEX = re.compile(
    r'href\s*=\s*["\'][^"\']*(?:/cart\b|/checkout\b|/basket\b|/bag\b)[^"\']*["\']',
    re.IGNORECASE,
)

COMMERCE_PLATFORM_REGEX = re.compile(r"(shopify|woocommerce|bigcommerce|magento|prestashop|snipcart|ecwid)",re.IGNORECASE)


SOCIAL_HREF_REGEX = re.compile(
    r'href\s*=\s*["\'][^"\']*(?:'
    r'facebook\.com|fb\.com|instagram\.com|twitter\.com|x\.com|linkedin\.com|'
    r'youtube\.com|youtu\.be|tiktok\.com|threads\.net|reddit\.com|pinterest\.com|'
    r'snapchat\.com|discord\.gg|discord\.com|t\.me|telegram\.me|whatsapp\.com|'
    r'weibo\.com|vk\.com|tumblr\.com'
    r')[^"\']*["\']',
    re.IGNORECASE)

# Domains used to match social media hrefs when collecting URLs
SOCIAL_DOMAINS = (
    "facebook.com", "fb.com", "instagram.com", "twitter.com", "x.com",
    "linkedin.com", "youtube.com", "youtu.be", "tiktok.com", "threads.net",
    "reddit.com", "pinterest.com", "snapchat.com", "discord.gg", "discord.com",
    "t.me", "telegram.me", "whatsapp.com", "weibo.com", "vk.com", "tumblr.com",
)




def has_contact_form(html: str) -> bool:
    if "<form" not in html:
        return False

    # Strong markers — one of these alone is enough (alongside <form>)
    strong_markers = ("textarea", "message", "your message", "subject",
                      "contact form", "contact us", "get in touch",
                      "send us a message", "send message", "inquiry",
                      "enquiry", "feedback form")

    if any(m in html for m in strong_markers):
        return True

    # Weak markers — need at least 2 to qualify (avoids login/search false positives)
    weak_markers = ("your name", "full name", "first name", "last name",
                    "e-mail", "email address", "phone number",
                    "company", "organization", "how can we help")

    matches = sum(1 for m in weak_markers if m in html)
    return matches >= 2


def has_mailto(html: str) -> bool:
    return "mailto:" in html


def has_phone(html: str) -> bool:
    if "tel:" in html:
        return True
    return bool(PHONE_REGEX_STRICT.search(html))


def has_social_links(html: str) -> bool:
    return bool(SOCIAL_HREF_REGEX.search(html))


def has_app_store_links(html: str) -> bool:
    return bool(APP_STORE_HREF_REGEX.search(html))


def has_cart_or_checkout(html: str) -> bool:
    return bool(CHECKOUT_HREF_REGEX.search(html) or COMMERCE_PLATFORM_REGEX.search(html))


PRICE_REGEX = re.compile(
    r'(?:\$|\u20ac|\u00a3|\u00a5|USD|EUR|GBP)\s*\d+[\d,.]*'
    r'|'
    r'\d+[\d,.]*\s*(?:USD|EUR|GBP|CAD|AUD)',
    re.IGNORECASE,
)

ECOMMERCE_SIGNALS = re.compile(
    r'add[_-]?to[_-]?cart|add[_-]?to[_-]?bag|add[_-]?to[_-]?basket'
    r'|buy[_-]?now|purchase[_-]?now|checkout'
    r'|data-product-id|data-item-id|data-sku'
    r'|class="[^"]*price[^"]*"'
    r'|itemprop="price"'
    r'|schema\.org/Product'
    r'|schema\.org/Offer',
    re.IGNORECASE,
)


def has_purchase_flow(html: str) -> bool:
    """
    Returns True only if the page shows strong e-commerce signals:
    a commerce platform script, OR (price indicators AND cart/buy-now elements).
    """
    # Commerce platform in the source is definitive
    if COMMERCE_PLATFORM_REGEX.search(html):
        return True

    # Need BOTH price-like text AND transactional UI elements
    has_prices = bool(PRICE_REGEX.search(html))
    has_ecommerce_ui = bool(ECOMMERCE_SIGNALS.search(html))

    return has_prices and has_ecommerce_ui


#bundle validators together so we can give to the object
CONTACT_VALIDATORS = (has_contact_form, has_mailto, has_phone)
SOCIAL_VALIDATORS = (has_social_links,)
APP_VALIDATORS = (has_app_store_links,)
PURCHASE_VALIDATORS = (has_purchase_flow,)


def collect_social_media_links(session) -> list[str]:
    """
    Scans all <a> tags on the current page and returns a deduplicated list
    of hrefs that point to known social-media domains.
    """
    page = session.page
    found: list[str] = []
    seen: set[str] = set()

    try:
        links = page.locator("a")
        count = links.count()
    except Exception:
        return found

    for i in range(count):
        try:
            href = (links.nth(i).get_attribute("href") or "").strip()
        except Exception:
            continue

        if not href:
            continue

        low = href.lower()

        # skip anchors / javascript
        if low.startswith("#") or low.startswith("javascript:"):
            continue

        # resolve relative URLs
        full_url = urljoin(page.url, href)
        full_low = full_url.lower()

        if any(domain in full_low for domain in SOCIAL_DOMAINS):
            # deduplicate by normalized URL (strip trailing slash)
            key = full_url.rstrip("/")
            if key not in seen:
                seen.add(key)
                found.append(full_url)

    return found



#reusable link detector class 
class LinkDetector:
    def __init__(self, session, keywords: Iterable[str],
                 page_validators: Optional[Iterable[PageValidator]] = None,
                 current_page_validators: Optional[Iterable[PageValidator]] = None,
                 exclusions: Optional[Iterable[str]] = None,
                 timeout_ms: int = 8000):

        self.page = session.page
        self.keywords = tuple(k.lower() for k in keywords)
        self.page_validators = tuple(page_validators or ())
        self.current_page_validators = tuple(current_page_validators or ())
        self.exclusions = tuple(e.lower() for e in exclusions) if exclusions else ()
        self.timeout_ms = timeout_ms




    def detect(self) -> bool:
        url = self._find_link()

        if url and self._page_has_signals(url):
            return True

        if self._current_page_has_signals():
            return True

        return False


    def _find_link(self) -> Optional[str]:
        base_url = self.page.url
        links = self.page.locator("a")

        try:
            count = links.count()
        except Exception:
            return None

        for i in range(count):
            a = links.nth(i)

            try:
                href = (a.get_attribute("href") or "").strip()
                text = (a.inner_text() or "").lower().strip()
            except Exception:
                continue

            if not href:
                continue

            low_href = href.lower()
            if low_href.startswith("#") or low_href.startswith("javascript:"):
                continue

            combined = f"{low_href} {text}"

            # Skip if any exclusion matches
            if self.exclusions and any(ex in combined for ex in self.exclusions):
                continue

            if any(k in combined for k in self.keywords):
                return urljoin(base_url, href)

        return None



    def _page_has_signals(self, url: str) -> bool:
        try:
            resp = self.page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            if resp is None or resp.status >= 400:
                return False

            html = (self.page.content() or "").lower()

            if not self.page_validators:
                return True

            return any(v(html) for v in self.page_validators)

        except Exception:
            return False
        

    def _current_page_has_signals(self) -> bool:
        try:
            html = (self.page.content() or "").lower()

            if not self.current_page_validators:
                return False

            return any(v(html) for v in self.current_page_validators)

        except Exception:
            return False




def _navigate_to_base(session) -> None:
    """Navigate back to the base URL (earlier detectors may have navigated away)."""
    try:
        base = session.base_url
        if session.page.url.rstrip("/") != base.rstrip("/"):
            session.page.goto(base, wait_until="domcontentloaded", timeout=15000)
    except Exception:
        pass


def run_functionality_and_access(SiteState: SiteState, Session: Session):

    # --- Contact Us (may navigate away from homepage) ---
    # current_page_validators removed: a phone/mailto on the homepage alone
    # does not constitute a dedicated "Contact Us" page.
    contact_detector = LinkDetector(session=Session,keywords=CONTACT_KEYWORDS,page_validators=CONTACT_VALIDATORS,)
    SiteState.contact_us_page = contact_detector.detect()

    # --- Social Media Links ---
    _navigate_to_base(Session)
    social_detector = LinkDetector(session=Session,keywords=SOCIAL_KEYWORDS,current_page_validators=SOCIAL_VALIDATORS,)
    SiteState.social_media_links = social_detector.detect()

    # --- App Download ---
    _navigate_to_base(Session)
    app_detector = LinkDetector(session=Session,keywords=APP_KEYWORDS,current_page_validators=APP_VALIDATORS,)
    SiteState.mobile_app_download_link = app_detector.detect()

    # --- Online Purchase ---
    _navigate_to_base(Session)
    purchase_detector = LinkDetector(
        session=Session,
        keywords=PURCHASE_KEYWORDS,
        page_validators=PURCHASE_VALIDATORS,
        current_page_validators=PURCHASE_VALIDATORS,
        exclusions=PURCHASE_EXCLUSIONS,
    )
    SiteState.online_purchase = purchase_detector.detect()

    return SiteState



        




