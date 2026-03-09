"""Quick probe: check for app store links on RPM sites."""
from playwright.sync_api import sync_playwright
import re

APP_STORE_HREF_REGEX = re.compile(
    r'href\s*=\s*["\'][^"\']*(?:apps\.apple\.com|play\.google\.com/store/apps|'
    r'itunes\.apple\.com/app|appstore\.com)[^"\']*["\']',
    re.IGNORECASE,
)

APP_KEYWORDS_IN_TEXT = re.compile(
    r'app\s*store|google\s*play|play\s*store|download.*app|get\s*the\s*app|'
    r'mobile\s*app|ios\s*app|android\s*app',
    re.IGNORECASE,
)

DOMAINS = [
    "www.rpminc.com",
    "www.dap.com",
    "www.rustoleum.com",
    "www.carboline.com",
    "www.tremcocpg.com",
    "www.rust-oleum.eu",
    "www.watco.co.uk",
    "www.legendbrands.com",
    "www.zinsser.com",
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        viewport={"width": 1920, "height": 1080},
        ignore_https_errors=True,
    )
    page = ctx.new_page()

    for domain in DOMAINS:
        print(f"\n{'='*50}")
        print(f"  {domain}")
        try:
            page.goto(f"https://{domain}", wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(2000)
        except Exception as e:
            print(f"  ERROR: {str(e)[:60]}")
            continue

        html = (page.content() or "").lower()

        # Check href regex
        href_matches = APP_STORE_HREF_REGEX.findall(html)
        print(f"  App store hrefs: {len(href_matches)}")
        for m in href_matches[:3]:
            print(f"    {m[:120]}")

        # Check for app-related text in links
        links = page.locator("a").all()
        app_links = []
        for a in links:
            try:
                text = (a.inner_text(timeout=1000) or "").strip()
                href = (a.get_attribute("href") or "").strip()
                combined = f"{text} {href}".lower()
                if APP_KEYWORDS_IN_TEXT.search(combined):
                    app_links.append((text[:60], href[:80]))
            except:
                continue
        
        if app_links:
            print(f"  App keyword links: {len(app_links)}")
            for t, h in app_links[:5]:
                print(f"    text='{t}' href={h}")
        else:
            print(f"  App keyword links: none")

    browser.close()
print("\nDone.")
