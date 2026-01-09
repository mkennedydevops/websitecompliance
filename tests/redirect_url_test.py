from InformationCategories.site_and_business_info import SiteBusinessInfo

crawler = SiteBusinessInfo() 

site = "www.google.com"
active, cookies, redirected_to=  crawler.site_active(site)

print(f""" 
    active value: {active}\n
    cookies value: {cookies} \n
    redirected_to value: {redirected_to}\n
    
""")



