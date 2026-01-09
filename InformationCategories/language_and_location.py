import whois
from models.sitestate import SiteState
from models.session import Session
from typing import Optional 


#NEED TO GET: 
#country (done)
#site language translatable? (mvp)
#terms language translatable? (todo)
#policies language translatable? (todo)

class LanguageLocation:
    def __init__(self, state, session):
        self.state = state
        self.session = session
        # NOTE: session.page is available if you later want DOM-based language detection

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



def run_language_and_location(state: SiteState, session: Session) -> SiteState:
    
    crawler = LanguageLocation(state, session)

    state.country = crawler.get_registration_country(state.domain_name)

    return state

