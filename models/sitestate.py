
from typing import Optional

from pydantic import BaseModel


class SiteState(BaseModel):
    domain_name: Optional[str] = None
    account: Optional[str] = None
    group: Optional[str] = None
    registration: Optional[str] = None
    domain: Optional[str] = None
    country: Optional[str] = None  #tld suffix — target country/region (e.g. 'au', 'id', 'asia')

    site_operational: Optional[bool] = None
    first_cookies: Optional[list[str]] = None
    site_language_translatable: Optional[bool] = None
    terms_language_translatable: Optional[bool] = None
    policies_language_translatable: Optional[bool] = None

    any_site_redirection: Optional[str] = None  #domain name change like redirecting to another site

    online_purchase: Optional[bool] = None

    cookie_banner_popup: Optional[bool] = None
    cookie_policy_compliance: Optional[bool] = None
    privacy_policy_compliance: Optional[bool] = None
    terms_of_use_compliance: Optional[bool] = None
    disability_widget: Optional[bool] = None
    chatbot_presence: Optional[bool] = None

    #these are yes or no
    chatbot_disclosure: Optional[bool] = None
    social_media_links: Optional[bool] = None
    contact_us_page: Optional[bool] = None
    privacy_policy_opt_in: Optional[bool] = None
    marketing_opt_in_tick_box: Optional[bool] = None
    mobile_app_download_link: Optional[bool] = None

    def pretty(self) -> str:
        pass
