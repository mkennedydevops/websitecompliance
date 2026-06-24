"""Shared fixtures for the WebsiteComplianceEvaluator test suite."""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Ensure project root is on sys.path so imports work from tests/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ── Reusable mock fixtures ──────────────────────────────────────────────────


@pytest.fixture
def mock_page():
    """A minimal Playwright page mock."""
    page = MagicMock()
    page.url = "https://www.example.com"
    page.content.return_value = "<html><body>Hello</body></html>"
    page.frames = [page.main_frame]
    page.main_frame = page
    page.locator.return_value = MagicMock(count=MagicMock(return_value=0))
    return page


@pytest.fixture
def mock_session(mock_page):
    """A minimal Session mock wrapping a mock page."""
    from models.session import Session

    session = MagicMock(spec=Session)
    session.page = mock_page
    session.context = MagicMock()
    session.browser = MagicMock()
    session.base_url = "https://www.example.com"
    session.initial_status = 200
    return session


@pytest.fixture
def sample_sitestate():
    """A SiteState with typical populated fields for testing."""
    from models.sitestate import SiteState

    return SiteState(
        domain_name="www.example.com",
        account="example",
        group="Consumer Group",
        registration="2020-01-15",
        domain="example",
        country="com",
        site_operational=True,
        first_cookies=["_ga", "_gid"],
        site_language_translatable=True,
        terms_language_translatable=True,
        policies_language_translatable=False,
        any_site_redirection=None,
        online_purchase=True,
        cookie_banner_popup=True,
        cookie_policy_compliance=True,
        privacy_policy_compliance=True,
        terms_of_use_compliance=True,
        disability_widget=False,
        chatbot_presence=True,
        chatbot_disclosure=True,
        social_media_links=True,
        contact_us_page=True,
        privacy_policy_opt_in=True,
        marketing_opt_in_tick_box=False,
        mobile_app_download_link=False,
    )
