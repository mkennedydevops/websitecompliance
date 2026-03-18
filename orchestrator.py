import logging
import re
from urllib.parse import urlparse

import requests
from playwright.sync_api import sync_playwright

from InformationCategories.accessibility_and_automation import run_accessibility_and_automation
from InformationCategories.functionality_and_access import run_functionality_and_access
from InformationCategories.language_and_location import run_language_and_location
from InformationCategories.legal_and_privacy import run_legal_and_privacy
from InformationCategories.site_and_business_info import run_site_business_info
from models.session import Session
from models.sitestate import SiteState

logger = logging.getLogger(__name__)


def normalize_domain(raw: str) -> str:
    """
    Clean a raw domain string into a navigable URL.

    Handles all observed formats:
      'www.rpminc.com'                        → 'https://www.rpminc.com'
      'https://www.dap.com/'                  → 'https://www.dap.com/'
      'alphakem.au (new: alphakem.com.au)'    → 'https://alphakem.au'
      'rust-oleum.in '                        → 'https://rust-oleum.in'
      'carboline.id'                          → 'https://carboline.id'
    """
    s = raw.strip()
    #remove parenthetical annotations
    s = re.sub(r"\s*\(.*$", "", s).strip()
    if not s.startswith(("http://", "https://")):
        s = f"https://{s}"
    return s


def _extract_fallback(raw: str):
    """
    Extract a fallback domain from annotations like:
      '(new: alphakem.com.au)'             →  'https://alphakem.com.au'
      '(redirects to: legendbrands.com)'   →  'https://legendbrands.com'
      '(redirects to pactan.com'           →  'https://pactan.com'
      '(rustoleum.com.au)'                 →  'https://rustoleum.com.au'
      '(Carboline Singapore uses carboline.com)' → 'https://carboline.com'
    Returns None if no annotation present.
    """
    #find the parenthetical part
    paren = re.search(r"\((.+?)?\)?$", raw.strip())
    if not paren:
        return None
    inside = paren.group(1) or ""

    #look for a domain-like string (word.word) inside the annotation
    m = re.search(
        r"([a-z0-9][-a-z0-9]*\.(?:com|org|net|co|com?\.[a-z]{2}|[a-z]{2,})(?:\.[a-z]{2})?)",
        inside, re.IGNORECASE,
    )
    if not m:
        return None
    return f"https://{m.group(1)}"


def _bare_host(url: str) -> str:
    """Extract the bare hostname for redirect comparison (strip scheme, www., path, trailing /)."""
    host = urlparse(url).netloc or url
    return host.lower().removeprefix("www.").rstrip("/")


def _clean_host(url: str) -> str:
    """Strip scheme and trailing slash to get a plain hostname for state.domain_name."""
    return url.replace("http://", "").replace("https://", "").rstrip("/")


def _try_goto(page, url: str, timeout: int = 30000):
    """Try navigating to url; on failure retry with www. prefix, then HTTP."""
    try:
        return page.goto(url, wait_until="domcontentloaded", timeout=timeout)
    except Exception:
        #retry 1: add www. prefix
        parsed = urlparse(url)
        host = parsed.hostname or ""
        if not host.startswith("www."):
            www_url = url.replace(f"://{host}", f"://www.{host}", 1)
            print(f"  [RETRY www] trying {_clean_host(www_url)}")
            try:
                return page.goto(www_url, wait_until="domcontentloaded", timeout=timeout)
            except Exception:
                pass

        #retry 2: fall back from https to http (some sites don't support tls)
        if url.startswith("https://"):
            http_url = "http://" + url[8:]
            print(f"  [RETRY http] trying {_clean_host(http_url)}")
            try:
                return page.goto(http_url, wait_until="domcontentloaded", timeout=timeout)
            except Exception:
                pass

            #retry 3: http + www
            if not host.startswith("www."):
                http_www = "http://www." + url[8:]
                print(f"  [RETRY http+www] trying {_clean_host(http_www)}")
                return page.goto(http_www, wait_until="domcontentloaded", timeout=timeout)

        raise


def _discover_redirect(url: str) -> str | None:
    """use a lightweight requests call to discover if a domain redirects
    to a different working site. catches redirects that playwright misses
    due to dns/ssl timeouts on cctld domains."""
    base_host = _bare_host(url)
    variants = [url]
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if not host.startswith("www."):
        variants.append(url.replace(f"://{host}", f"://www.{host}", 1))
    if url.startswith("https://"):
        variants.append("http://" + url[8:])
        if not host.startswith("www."):
            variants.append("http://www." + url[8:])

    for attempt in variants:
        try:
            resp = requests.get(
                attempt, timeout=15, allow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0"},
                verify=False,
            )
            landed = _bare_host(resp.url)
            if landed != base_host and resp.status_code < 400:
                print(f"  [REDIRECT DISCOVERED] {_clean_host(url)} -> {resp.url}")
                return resp.url
        except Exception:
            continue
    return None


def run_domain(domain_name: str):
    url = normalize_domain(domain_name)
    fallback_url = _extract_fallback(domain_name)

    #preserve original annotation (e.g. "dri-eaz.au (redirects to: legendbrands.com)")
    raw_label = domain_name.strip()
    state = SiteState(domain_name=raw_label)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1920, "height": 1080},
            ignore_https_errors=True,
        )
        page = context.new_page()

        session = Session(browser, context, page, url)

        try:
            #try primary domain; on failure, retry with fallback if available
            try:
                response = _try_goto(page, url)
            except Exception as e:
                if fallback_url:
                    print(f"  [RETRY] {_clean_host(url)} failed, trying fallback {_clean_host(fallback_url)}")
                    url = fallback_url
                    session.base_url = url
                    try:
                        response = _try_goto(page, url)
                    except Exception:
                        #fallback also failed, try redirect discovery
                        redirect_target = _discover_redirect(normalize_domain(domain_name))
                        if redirect_target:
                            url = redirect_target
                            session.base_url = url
                            response = _try_goto(page, url)
                        else:
                            raise
                else:
                    #no annotation fallback — try redirect discovery before giving up
                    redirect_target = _discover_redirect(url)
                    if redirect_target:
                        url = redirect_target
                        session.base_url = url
                        response = _try_goto(page, url)
                    else:
                        raise e

            session.initial_status = response.status if response else None
            session.base_url = page.url

            #redirect detection: compare bare hostnames so that
            #www. addition, http→https, and trailing-slash differences
            #are not flagged — only real domain changes count.
            original_host = _bare_host(url)
            landed_host = _bare_host(page.url)
            state.any_site_redirection = page.url if landed_host != original_host else None

            #find the initial cookies
            state.first_cookies = [c["name"] for c in context.cookies()]

            #run session and state through each category module
            state = run_site_business_info(state, session)
            state = run_legal_and_privacy(state, session)
            state = run_language_and_location(state, session)
            state = run_functionality_and_access(state, session)
            state = run_accessibility_and_automation(state, session)

            return state

        finally:
            browser.close()
