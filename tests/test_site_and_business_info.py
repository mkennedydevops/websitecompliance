"""Unit tests for InformationCategories/site_and_business_info.py — pure logic."""

from unittest.mock import patch

import pytest

from InformationCategories.site_and_business_info import SiteBusinessInfo
from models.sitestate import SiteState


@pytest.fixture
def business_info(mock_session):
    state = SiteState(domain_name="www.example.com")
    return SiteBusinessInfo(mock_session, state)


# ── site_active ─────────────────────────────────────────────────────────────


class TestSiteActive:
    def test_200_is_active(self, business_info, mock_session):
        mock_session.initial_status = 200
        assert business_info.site_active() is True

    def test_301_is_active(self, business_info, mock_session):
        mock_session.initial_status = 301
        assert business_info.site_active() is True

    def test_404_is_not_active(self, business_info, mock_session):
        mock_session.initial_status = 404
        assert business_info.site_active() is False

    def test_500_is_not_active(self, business_info, mock_session):
        mock_session.initial_status = 500
        assert business_info.site_active() is False

    def test_none_is_not_active(self, business_info, mock_session):
        mock_session.initial_status = None
        assert business_info.site_active() is False


# ── extract_domain ──────────────────────────────────────────────────────────


class TestExtractDomain:
    @pytest.mark.parametrize("input_val, expected", [
        ("www.example.com", "example.com"),
        ("https://www.example.com/path", "example.com"),
        ("http://sub.example.co.uk", "example.co.uk"),
        ("example.org", "example.org"),
        ("https://test.com", "test.com"),
    ])
    def test_extracts_domain(self, business_info, input_val, expected):
        assert business_info.extract_domain(input_val) == expected

    def test_none_input(self, business_info):
        assert business_info.extract_domain(None) is None

    def test_empty_string(self, business_info):
        assert business_info.extract_domain("") is None

    def test_whitespace_only(self, business_info):
        assert business_info.extract_domain("   ") is None

    def test_non_string(self, business_info):
        assert business_info.extract_domain(12345) is None


# ── account_from_domain ────────────────────────────────────────────────────


class TestAccountFromDomain:
    @pytest.mark.parametrize("input_val, expected", [
        ("www.example.com", "example"),
        ("https://test.org", "test"),
        ("sub.domain.co.uk", "domain"),
    ])
    def test_extracts_account(self, business_info, input_val, expected):
        assert business_info.account_from_domain(input_val) == expected

    def test_none_input(self, business_info):
        assert business_info.account_from_domain(None) is None


# ── tld_country ─────────────────────────────────────────────────────────────


class TestTldCountry:
    @pytest.mark.parametrize("input_val, expected", [
        ("example.au", "au"),
        ("example.co.uk", "uk"),
        ("example.com.au", "au"),
        ("example.id", "id"),
        ("example.de", "de"),
    ])
    def test_country_tld(self, business_info, input_val, expected):
        assert business_info.tld_country(input_val) == expected

    def test_generic_tld_falls_back_to_whois(self, business_info):
        with patch.object(business_info, "_whois_country", return_value="US"):
            result = business_info.tld_country("example.com")
        assert result == "US"

    def test_none_input(self, business_info):
        assert business_info.tld_country(None) is None

    def test_empty_input(self, business_info):
        assert business_info.tld_country("") is None


# ── _rdap_registration ─────────────────────────────────────────────────────


class TestRdapRegistration:
    def test_invalid_domain_chars(self, business_info):
        """Domains with invalid characters should be rejected (SSRF protection)."""
        result = business_info._rdap_registration("evil.com/../../etc/passwd")
        assert result is None

    def test_none_domain(self, business_info):
        assert business_info._rdap_registration(None) is None

    def test_empty_domain(self, business_info):
        assert business_info._rdap_registration("") is None
