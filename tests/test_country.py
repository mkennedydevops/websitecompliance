from InformationCategories.language_and_location import get_registration_country, get_whois


sites = ["www.rpminc.com","www.tremco-europe.com","www.carboline.com"]

for site in sites: 
    print(get_registration_country(site))
    print(get_whois(site))
    




