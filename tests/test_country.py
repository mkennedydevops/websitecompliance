from InformationCategories.site_and_business_info import SiteBusinessInfo


sites = ["www.rpminc.com", "carboline.id", "tremco.au", "illbruck.ae"]

crawler = SiteBusinessInfo(None, None)
for site in sites:
    print(f"{site:30s} -> country={crawler.tld_country(site)}")
    




