

import re
from models.sitestate import SiteState
from models.session import Session


# ── Shared helpers ───────────────────────────────────────────────────────────

def _get_html(page) -> str:
    """Return lowercased page HTML, empty string on failure."""
    try:
        return (page.content() or "").lower()
    except Exception:
        return ""


def _html_has_any(html: str, signatures: tuple) -> bool:
    """True if any signature appears in the (already-lowered) html."""
    return any(sig in html for sig in signatures)


def _any_visible(page, selectors: list) -> bool:
    """True if any CSS selector matches a visible element in any frame."""
    for frame in page.frames:
        for sel in selectors:
            try:
                matches = frame.locator(sel)
                count = matches.count()
                for i in range(count):
                    if matches.nth(i).is_visible(timeout=300):
                        return True
            except Exception:
                continue
    return False


def _scroll_and_wait(page, wait_ms=2000):
    """Scroll to bottom and back to trigger lazy-loaded widgets."""
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(wait_ms)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
    except Exception:
        pass


# ── Accessibility Widget ────────────────────────────────────────────────────

# Source signatures (all lowercase for matching)
# Each must be a domain or filename specific to a known accessibility platform.
_A11Y_SIGS = (
    "userway.org", "cdn.userway.org",
    "accessibe.com", "acsbapp.com", "acsb.js",
    "audioeye.com",
    "equalweb.com", "nagich.com",
    "reciteme.com", "recite-me",
    "truabilities.com", "maxaccess.io", "facil-iti.com",
    "monsido.com", "siteimprove.com",
)

# Subset whose widgets include built-in translation
_A11Y_TRANSLATORS = (
    "userway.org", "cdn.userway.org",
    "accessibe.com", "acsbapp.com", "acsb.js",
    "equalweb.com", "nagich.com",
    "reciteme.com", "recite-me",
)

_A11Y_SELECTORS = [
    # Platform-specific
    ".userway", "#userway-s", "[data-userway]", ".uwy",
    ".acsb-trigger", "#acsb-trigger", "[data-acsb]",
    ".audioeye-widget", "[data-audioeye]",
    ".equalweb", ".nagich",
    ".reciteme", "#reciteme",
    # Generic — require widget-specific class patterns (not just the word 'accessibility')
    "div[class*='accessibility-widget']", "div[class*='a11y-widget']",
    "button[class*='accessibility-widget']",
]


def detect_disability_widget(session) -> bool:
    page = session.page
    _scroll_and_wait(page)
    html = _get_html(page)
    if _html_has_any(html, _A11Y_SIGS):
        return True
    return _any_visible(page, _A11Y_SELECTORS)


def _has_translation_widget(session) -> bool:
    return _html_has_any(_get_html(session.page), _A11Y_TRANSLATORS)


# ── Chatbot Detection ───────────────────────────────────────────────────────

# Platform source signatures (lowercase)
_CHAT_SIGS = (
    "drift.com", "js.driftt.com",
    "intercom.io", "intercomcdn.com",
    "zopim.com", "zendesk.com/embeddable", "zdassets.com",
    "livechatinc.com", "cdn.livechatinc.com",
    "tidio.co", "tidiochat.com",
    # NOTE: HubSpot "js.usemessages.com" and "hubspot.com/conversations"
    # removed — these scripts load as part of HubSpot's marketing suite
    # even without an active chat widget. HubSpot chatbots are still
    # detected via HubSpotConversations in _CHAT_JS_RE and
    # #hubspot-messages-iframe-container in _CHAT_SEL_PLATFORM.
    "freshchat.com", "wchat.freshchat.com",
    "crisp.chat", "client.crisp.chat",
    "olark.com",
    "tawk.to", "embed.tawk.to",
    "chatlio.com",
    "liveperson.net", "lpcdn.lpsnmedia.net",
    "salesforceliveagent.com", "service.force.com",
    "ada.support",
    "botpress.com", "cdn.botpress.cloud",
    "web-chat.global.assistant.watson",
    "salesiq.zoho", "zohocdn.com/salesiq",
    "smartsupp.com",
    "jivochat.com", "jivosite.com",
    "chatra.io",
    "beacon-v2.helpscout.net",
    "kayako.com", "comm100.com", "snapengage.com", "purechat.com",
    "podium.com", "connect.podium.com",
    "birdeye.com", "kommunicate.io",
    "gorgias.chat", "reamaze.com",
    "qualified.com", "gladly.com",
    "webchat.botframework.com",
    "verloop.io", "landbot.io",
)

# Single combined regex for JS init globals
_CHAT_JS_RE = re.compile(
    r"Tawk_API|window\.__lc|smartsupp\(|jivo_api|ChatraID"
    r"|HubSpotConversations|driftt\.load|fcWidget\.init"
    r"|\$crisp|olark\.configure|podiumWebChat|GorgiasChat"
    r"|adaEmbed|kommunicate\.init|Intercom\s*\(\s*['\"]boot",
    re.IGNORECASE,
)

# Platform-specific selectors only used as a fast visible-check fallback
_CHAT_SEL_PLATFORM = [
    # Known platforms
    "#drift-widget", "#intercom-container", ".intercom-lightweight-app",
    "#webWidget", "#chat-widget-container", "#tidio-chat",
    ".crisp-client", ".tawk-min-container", "#hubspot-messages-iframe-container",
    ".zsiq_floatmain", "#jivo-iframe-container", "#chatra",
    ".BeaconFabButtonFrame", "#podium-widget", "#gorgias-chat-container",
    # Generic — catches custom/bespoke chat widgets (Svelte, React, etc.)
    # A visible button whose aria-label mentions "chat" is a strong signal
    "button[aria-label*='chat' i]",
]

def detect_chatbot(session) -> bool:
    page = session.page
    _scroll_and_wait(page, wait_ms=3000)

    html = _get_html(page)

    # 1. Known platform scripts/URLs in page source
    if _html_has_any(html, _CHAT_SIGS):
        return True
    # 2. JS init patterns (specific global vars / function calls)
    if _CHAT_JS_RE.search(html):
        return True
    # 3. Known platform containers visible on page
    if _any_visible(page, _CHAT_SEL_PLATFORM):
        return True
    return False


# ── Chatbot Disclosure ──────────────────────────────────────────────────────
#
# Per CA SB 1001 & interface.ai best practices, the key signal is:
#   Does the chat disclose that it's a bot / AI / not a human?
# If the chat is with a real human agent, there's no disclosure needed → False.

_DISCLOSURE_KW = (
    # Bot / AI self-identification
    "i am a bot", "i'm a bot",
    "i am a virtual assistant", "i'm a virtual assistant",
    "i am an ai", "i'm an ai",
    "i'm an ai agent", "i am an ai agent",
    "ai agent", "ai assistant", "ai-powered",
    "virtual assistant", "digital assistant",
    "automated assistant", "automated agent",
    "chatbot", "chat bot",
    "not a human", "non-human",
    "powered by ai", "powered by artificial intelligence",
)

# Selectors for clickable elements that open a chat panel
_CHAT_TRIGGER_SEL = [
    'button[aria-label*="chat" i]',
    'button[aria-label*="support" i][aria-label*="chat" i]',
    '[class*="chat-trigger" i]', '[class*="chat-button" i]',
    '[class*="chat-launcher" i]', '[class*="chat-toggle" i]',
    '[class*="chatTrigger"]', '[class*="chatButton"]',
    # Platform-specific launcher elements
    ".intercom-launcher", ".drift-open-chat",
    ".tawk-button", ".crisp-client [data-action='open']",
    "#tidio-chat .tidioChatStart",
]

# Broader selectors for containers to scan after the panel is opened
_CHAT_PANEL_SEL = _CHAT_SEL_PLATFORM + [
    '[role="dialog"]',
    '[class*="chat-panel" i]', '[class*="chat-window" i]',
    '[class*="chat-container" i]', '[class*="chat-body" i]',
    '[class*="chatPanel"]', '[class*="chatWindow"]',
    '[class*="chatContainer"]', '[class*="chatBody"]',
]


def _try_open_chat(page) -> bool:
    """Click a chat trigger to open the panel. Returns True if clicked."""
    for sel in _CHAT_TRIGGER_SEL:
        try:
            matches = page.locator(sel)
            for i in range(matches.count()):
                el = matches.nth(i)
                if el.is_visible(timeout=300):
                    el.click(timeout=3000)
                    page.wait_for_timeout(3000)
                    return True
        except Exception:
            continue
    return False


def _scan_disclosure(page, selectors: list) -> bool:
    """Scan chat containers + child iframes for disclosure keywords."""
    # Check visible chat containers
    for sel in selectors:
        try:
            matches = page.locator(sel)
            for i in range(matches.count()):
                el = matches.nth(i)
                try:
                    if not el.is_visible(timeout=300):
                        continue
                    text = (el.inner_text(timeout=5000) or "").lower()
                    if any(kw in text for kw in _DISCLOSURE_KW):
                        return True
                except Exception:
                    # Stale element or timeout — skip it
                    continue
        except Exception:
            continue

    # Check child iframes (where platform widgets render)
    for frame in page.frames:
        if frame == page.main_frame:
            continue
        try:
            html = (frame.content() or "").lower()
            if any(kw in html for kw in _DISCLOSURE_KW):
                return True
        except Exception:
            continue

    return False


def detect_chatbot_disclosure(session) -> bool:
    """
    Returns True if the chat identifies itself as a bot / AI / not human.
    Returns False if the chat is with a real human or says nothing about being automated.

    Strategy:
      1. Scan existing visible containers (some chats auto-open).
      2. If nothing found, click the chat trigger to expand the panel.
      3. Scan again with broader panel selectors + any new iframes.
    """
    page = session.page

    # 1. Scan before clicking (auto-opened or already-expanded chats)
    if _scan_disclosure(page, _CHAT_SEL_PLATFORM):
        return True

    # 2. Try opening the chat panel
    if _try_open_chat(page):
        # 3. Scan again with broader selectors (panel + new iframes)
        if _scan_disclosure(page, _CHAT_PANEL_SEL):
            return True

    return False


# ── Runner ──────────────────────────────────────────────────────────────────

def _navigate_to_base(session):
    try:
        base = session.base_url
        if session.page.url.rstrip("/") != base.rstrip("/"):
            session.page.goto(base, wait_until="domcontentloaded", timeout=15000)
    except Exception:
        pass


def run_accessibility_and_automation(state: SiteState, session: Session) -> SiteState:
    # ── Disability widget (isolated) ──
    try:
        _navigate_to_base(session)
        state.disability_widget = detect_disability_widget(session)
        if not state.site_language_translatable and _has_translation_widget(session):
            state.site_language_translatable = True
    except Exception:
        pass  # keep prior values

    # ── Chatbot presence + disclosure (isolated) ──
    try:
        _navigate_to_base(session)
        state.chatbot_presence = detect_chatbot(session)
        state.chatbot_disclosure = (
            detect_chatbot_disclosure(session) if state.chatbot_presence else None
        )
    except Exception:
        pass  # keep prior values

    return state