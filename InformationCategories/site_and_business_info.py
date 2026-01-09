from datetime import datetime 
from models.sitestate import SiteState
from models.session import Session
import whois
import tldextract
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from typing import List, Dict, Optional



#NEED TO GET: 
#DOMAIN NAME (done)
#ACCOUNT (todo)
#REGISTRATION (done)
#site operational? (done)
#DOMAIN (done) 
#what cookies are sent immediately upon visiting the webpage (done)
#any_site_redirection (done)


class SiteBusinessInfo:
    def __init__(self,session, state):
        self.state = state 
        self.session = session
        self.page = session.page 
        self.context = session.context
    
    def site_active(self, domain_name: str):

        if not domain_name.startswith("http://") and not domain_name.startswith("https://"):
                url = f"http://{domain_name}"
        else:
            url = domain_name

        try:
            response = self.page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=15000
            )

            if response is None:
                return False

            return response.status == 200

        except Exception:
            return False


    
    def registration_check(self, domain: str) -> str | None:
        
        try:
            domain = self.extract_domain(domain)

            w = whois.whois(domain)
            creation_date = w.creation_date

            if isinstance(creation_date, list):
                creation_date = creation_date[0] if creation_date else None

            if isinstance(creation_date, datetime):
                return creation_date.date().isoformat()

            return None

        except Exception:
            return None
            

    def extract_domain(self, host_input: str) -> str | None:
        """
        Extracts a registrable domain like 'example.com' from:
        - 'example.com'
        - 'www.example.com/path'
        - 'https://sub.example.co.uk/page'
        Returns best-effort hostname if tldextract can't form a registrable domain.
        Returns None if input is invalid.
        """
        try:
            if not host_input or not isinstance(host_input, str):
                return None

            host_input = host_input.strip()
            if not host_input:
                return None

            if "://" not in host_input:
                host_input = f"//{host_input}"

            parsed = urlparse(host_input)
            hostname = parsed.hostname

            if not hostname:
                return None

            hostname = hostname.rstrip(".").lower()

            extracted = tldextract.extract(hostname)

            if extracted.domain and extracted.suffix:
                return f"{extracted.domain}.{extracted.suffix}"

            return hostname

        except Exception:
            return None
        

    #HAS NOT BEEN TESTED OR PUT INTO WORKFLOW YET 
    def account_from_domain(self, host_input: str) -> str | None:
        try:
            registrable = self.extract_domain(host_input)  
            if not registrable:
                return None

            return registrable.split(".")[0] or None       
        except Exception:
            return None





def run_site_business_info(SiteState: SiteState, Session: Session): 

    crawler = SiteBusinessInfo(Session,SiteState)

    SiteState.site_operational = crawler.site_active(SiteState.domain_name)

    SiteState.domain = crawler.extract_domain(SiteState.domain_name)

    SiteState.registration = crawler.registration_check(SiteState.domain_name) if SiteState.domain else None

    SiteState.account = crawler.account_from_domain(SiteState.domain_name)
    
    return SiteState





