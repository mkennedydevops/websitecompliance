from models.session import Session 
from models.sitestate import SiteState

#any site redirection? 
#online purchase? 
#contact us page? 
#social media links 
#Mobile app download link? 

import re
from urllib.parse import urljoin

CONTACT_KEYWORDS = (
    "contact", "contact-us", "contactus"," contact us"
    "support", "help", "customer-service", "get-in-touch"
)

PHONE_REGEX = re.compile(r"\+?\d[\d\s().-]{7,}")


class ContactUsDetector:
    def __init__(self, session):
        self.page = session.page

    def detect(self) -> bool:
        # 1) Try to find and validate a contact page
        contact_url = self._find_contact_link()

        if contact_url and self._page_has_contact_signals(contact_url):
            return True

        # 2) Fallback: homepage has mailto or phone
        if self._current_page_has_contact_signals():
            return True

        return False


    def _find_contact_link(self) -> str | None:
        base_url = self.page.url
        links = self.page.locator("a")

        for i in range(links.count()):
            a = links.nth(i)
            href = (a.get_attribute("href") or "").strip()
            text = (a.inner_text() or "").lower()

            if not href:
                continue

            combined = f"{href} {text}"

            if any(k in combined for k in CONTACT_KEYWORDS):
                return urljoin(base_url, href)

        return None

  
    def _page_has_contact_signals(self, url: str) -> bool:
        try:
            resp = self.page.goto(url, wait_until="domcontentloaded", timeout=8000)
            if resp is None or resp.status >= 400:
                return False

            html = (self.page.content() or "").lower()

            return (
                "<form" in html
                or "mailto:" in html
                or PHONE_REGEX.search(html)
            )
        except Exception:
            return False

 
    def _current_page_has_contact_signals(self) -> bool:
        try:
            html = (self.page.content() or "").lower()
            return "mailto:" in html or PHONE_REGEX.search(html)
        except Exception:
            return False


def run_contact_us(SiteState, Session):
    detector = ContactUsDetector(Session)
    SiteState.contact_us_page = detector.detect()
    

    return SiteState

