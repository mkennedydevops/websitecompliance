from playwright.sync_api import sync_playwright
from models.sitestate import SiteState
from models.session import Session 


from InformationCategories.site_and_business_info import run_site_business_info
from InformationCategories.legal_and_privacy import run_legal_and_privacy
from InformationCategories.language_and_location import run_language_and_location
from InformationCategories.functionality_and_access import run_functionality_and_access




#function to run one domain, this will be looped on in main.py
def run_domain(domain_name:str): 
    state = SiteState(domain_name=domain_name)
    domain_name = domain_name if domain_name.startswith("http") else f"http://{domain_name}"


    with sync_playwright() as p: 
        browser = p.chromium.launch(headless=True)
        context = browser.new_context() 
        page = context.new_page() 

        session = Session(browser, context, page, domain_name)

        try: 
            page.goto(domain_name, wait_until="domcontentloaded", timeout=15000)

            #site redirection if domain_name != context url 
            state.any_site_redirection = page.url if page.url.rstrip("/") != domain_name.rstrip("/") else False

            #find the initial cookies 
            state.first_cookies = [c["name"] for c in context.cookies()]
             


            #RUN SESSION AND STATE THROUGH THE NODES BELOW: 
            state = run_site_business_info(state, session)
            state = run_legal_and_privacy(state, session)
            state = run_language_and_location(state,session)
            state = run_functionality_and_access(state, session)
            #node5
            #node6

            return state
        

        finally: 
            browser.close()





