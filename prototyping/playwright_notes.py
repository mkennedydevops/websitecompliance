import re
from playwright.sync_api import Page, expect


# 're' MODULE SUMMARY: 
# 're' is a built in python module for patern matching in strings using regular expressions 
# regular expressions as search patterns that let you find text that matches 
# certain rules, not just exact words.
# Search for text: Does this string contain “Playwright”?
# Match flexible patterns: e.g., any word starting with “Play” and ending with “wright”.
# Extract parts of text: e.g., find all numbers in a sentence.
# Replace text: e.g., replace all spaces with underscores.



# 'Page' is a class object native to playwright 
# 'Page' represents a single browser tab 

# expect 

def test_has_title(page: Page):
    page.goto("https://playwright.dev/") #goes to the playwright url 

    #expect a title "to contain" a substring.
    expect(page).to_have_title(re.compile("Playwright")) #re.compile("Playwright") creates a regex object that matches any string containing “Playwright”.

def test_get_started_link(page: Page):
    page.goto("https://playwright.dev/")

    # Click the get started link.
    page.get_by_role("link", name="Get started").click()

    # Expects page to have a heading with the name of Installation.
    expect(page.get_by_role("heading", name="Installation")).to_be_visible()

