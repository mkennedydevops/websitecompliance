from datetime import datetime 
from models.sitestate import SiteState
from models.session import Session
import re
import whois
import tldextract
import json
import urllib.request
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from typing import List, Dict, Optional



#NEED TO GET: 
#DOMAIN NAME (done)
#ACCOUNT (done)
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
    
    def site_active(self) -> bool:
        """Check if the site is operational using the session's initial response.
        Does NOT re-navigate — avoids corrupting page state for downstream modules.
        Accepts any 2xx or 3xx status as operational."""
        try:
            status = self.session.initial_status
            if status is None:
                return False
            return status < 400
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

        except Exception:
            pass

        # Fallback: RDAP
        return self._rdap_registration(domain)
            

    def extract_domain(self, host_input: str) -> str | None:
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
        

    def account_from_domain(self, host_input: str) -> str | None:
        try:
            registrable = self.extract_domain(host_input)  
            if not registrable:
                return None

            return registrable.split(".")[0] or None       
        except Exception:
            return None

    def _rdap_registration(self, domain: str) -> str | None:
        """Fetch creation date from RDAP (fallback when WHOIS fails)."""
        try:
            if not domain:
                return None
            url = f"https://rdap.org/domain/{domain}"
            req = urllib.request.Request(url, headers={
                "Accept": "application/rdap+json",
                "User-Agent": "Mozilla/5.0",
            })
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read())
            for event in data.get("events", []):
                if event.get("eventAction") == "registration":
                    date_str = event["eventDate"][:10]  # "2014-11-13T03:12:32Z" → "2014-11-13"
                    return date_str
        except Exception:
            pass
        return None

    # Generic TLDs that don't indicate a country — fall back to WHOIS
    _GENERIC_TLDS = {"com", "org", "net", "info", "biz", "io", "co", "dev", "app", "xyz"}

    def tld_country(self, host_input: str) -> str | None:
        """Return the TLD suffix as the target country.
        For generic TLDs (.com, .org, etc.) fall back to WHOIS registrant country."""
        try:
            if not host_input or not isinstance(host_input, str):
                return None
            clean = host_input.strip()
            if "://" not in clean:
                clean = f"//{clean}"
            hostname = urlparse(clean).hostname
            if not hostname:
                return None
            extracted = tldextract.extract(hostname.rstrip(".").lower())
            suffix = extracted.suffix
            if not suffix:
                return None
            # For compound TLDs like com.au, co.nz, co.uk → extract just the country code
            country = suffix.split(".")[-1]
            if country in self._GENERIC_TLDS:
                return self._whois_country(host_input)
            return country
        except Exception:
            return None

    def _whois_country(self, host_input: str) -> str | None:
        """Get the registrant country from WHOIS for generic-TLD domains."""
        try:
            domain = self.extract_domain(host_input)
            if not domain:
                return None
            w = whois.whois(domain)
            country = w.country
            if isinstance(country, list):
                return country[0] if country else None
            return country
        except Exception:
            return None





def run_site_business_info(SiteState: SiteState, Session: Session): 

    crawler = SiteBusinessInfo(Session,SiteState)

    SiteState.site_operational = crawler.site_active()

    # Original domain (strip any parenthetical annotation like "(redirects to: ...)")
    original_domain = re.sub(r"\s*\(.*$", "", SiteState.domain_name or "").strip()

    # domain field keeps the original domain name (without extension)
    orig_full = crawler.extract_domain(original_domain)
    SiteState.domain = orig_full.split(".")[0] if orig_full else None

    # account + registration use the landed URL (captures redirects)
    landed = Session.base_url
    landed_full = crawler.extract_domain(landed)

    SiteState.registration = crawler.registration_check(landed) if landed_full else None
    SiteState.account = crawler.account_from_domain(landed)

    # Resolve RPM group from account name
    from ComplianceData.populate_websites_checklist import group_for_account
    SiteState.group = group_for_account(SiteState.account)

    # Country comes from the original TLD, not the redirect target
    SiteState.country = crawler.tld_country(original_domain)
    
    return SiteState





