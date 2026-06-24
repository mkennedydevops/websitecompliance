"""Unit tests for models/sitestate.py and models/session.py."""

import json

from models.session import Session
from models.sitestate import SiteState

# ── SiteState tests ─────────────────────────────────────────────────────────


class TestSiteStateDefaults:
    """All fields should default to None."""

    def test_empty_init(self):
        state = SiteState()
        assert state.domain_name is None
        assert state.site_operational is None
        assert state.first_cookies is None

    def test_only_domain_name(self):
        state = SiteState(domain_name="example.com")
        assert state.domain_name == "example.com"
        assert state.account is None


class TestSiteStateFields:
    """Field assignment and type validation."""

    def test_bool_fields(self):
        state = SiteState(
            site_operational=True,
            cookie_banner_popup=False,
            chatbot_presence=True,
        )
        assert state.site_operational is True
        assert state.cookie_banner_popup is False
        assert state.chatbot_presence is True

    def test_string_fields(self):
        state = SiteState(
            domain_name="test.com",
            account="test",
            group="Consumer Group",
            registration="2020-01-01",
            country="us",
        )
        assert state.domain_name == "test.com"
        assert state.country == "us"

    def test_list_fields(self):
        cookies = ["_ga", "_gid", "session_id"]
        state = SiteState(first_cookies=cookies)
        assert state.first_cookies == cookies
        assert len(state.first_cookies) == 3


class TestSiteStateSerialization:
    """model_dump / model_validate round-trip."""

    def test_round_trip(self, sample_sitestate):
        data = sample_sitestate.model_dump()
        restored = SiteState.model_validate(data)
        assert restored.domain_name == sample_sitestate.domain_name
        assert restored.first_cookies == sample_sitestate.first_cookies

    def test_model_dump_keys(self, sample_sitestate):
        data = sample_sitestate.model_dump()
        expected_keys = {
            "domain_name", "account", "group", "registration", "domain", "country",
            "site_operational", "first_cookies", "site_language_translatable",
            "terms_language_translatable", "policies_language_translatable",
            "any_site_redirection", "online_purchase", "cookie_banner_popup",
            "cookie_policy_compliance", "privacy_policy_compliance",
            "terms_of_use_compliance", "disability_widget", "chatbot_presence",
            "chatbot_disclosure", "social_media_links", "contact_us_page",
            "privacy_policy_opt_in", "marketing_opt_in_tick_box",
            "mobile_app_download_link",
        }
        assert set(data.keys()) == expected_keys

    def test_json_serialization(self, sample_sitestate):
        json_str = sample_sitestate.model_dump_json()
        restored = SiteState.model_validate_json(json_str)
        assert restored.domain_name == "www.example.com"


class TestSiteStateEdgeCases:
    """Edge-case inputs."""

    def test_empty_cookies_list(self):
        state = SiteState(first_cookies=[])
        assert state.first_cookies == []

    def test_none_vs_false(self):
        """None means 'not checked', False means 'checked and absent'."""
        state = SiteState(cookie_banner_popup=None)
        assert state.cookie_banner_popup is None
        state.cookie_banner_popup = False
        assert state.cookie_banner_popup is False



# ── Session tests ───────────────────────────────────────────────────────────


class TestSession:
    def test_init(self):
        s = Session(browser="b", context="c", page="p", base_url="https://test.com")
        assert s.browser == "b"
        assert s.context == "c"
        assert s.page == "p"
        assert s.base_url == "https://test.com"

    def test_mutable_attributes(self):
        s = Session(browser=None, context=None, page=None, base_url="https://a.com")
        s.base_url = "https://b.com"
        assert s.base_url == "https://b.com"
        s.initial_status = 301
        assert s.initial_status == 301
