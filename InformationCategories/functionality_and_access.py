#NEED TO GET: 

#any site redirection? 
#online purchase? 
#contact us page? 
#social media links 
#Mobile app download link? 


#need to test with the playwright instance 
#This has not been implemnted anywhere yet 
#this file has not been connected with the rest of the logic 
#need to fix greater architecture first 
def extract_links(page):
    """
    Returns a list of dicts:
    [{ "href": str, "text": str }]
    """
    links = page.eval_on_selector_all(
        "a[href]",
        """els => els.map(e => ({
            href: e.getAttribute('href'),
            text: e.innerText.trim()
        }))"""
    )

    # Remove junk / empty links
    clean_links = [
        l for l in links
        if l.get("href")
        and not l["href"].startswith("#")
        and not l["href"].lower().startswith("javascript")
    ]

    return clean_links