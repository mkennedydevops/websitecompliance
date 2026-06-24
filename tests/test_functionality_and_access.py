"""Unit tests for InformationCategories/ modules — pure-logic helpers only."""


import pytest

from InformationCategories.functionality_and_access import (
    COMMERCE_PLATFORM_REGEX,
    PRICE_REGEX,
    has_app_store_links,
    has_contact_form,
    has_mailto,
    has_phone,
    has_purchase_flow,
    has_social_links,
)

# ── has_contact_form ────────────────────────────────────────────────────────


class TestHasContactForm:
    def test_with_form_and_textarea(self):
        html = "<form><textarea name='msg'></textarea></form>"
        assert has_contact_form(html) is True

    def test_with_form_and_strong_marker(self):
        html = "<form><input>contact form</form>"
        assert has_contact_form(html) is True

    def test_no_form_tag(self):
        html = "<div>textarea message</div>"
        assert has_contact_form(html) is False

    def test_form_with_two_weak_markers(self):
        html = "<form>your name email address</form>"
        assert has_contact_form(html) is True

    def test_form_with_one_weak_marker_only(self):
        html = "<form>your name</form>"
        assert has_contact_form(html) is False

    def test_login_form_not_contact(self):
        html = "<form><input type='password'>login</form>"
        assert has_contact_form(html) is False


# ── has_mailto ──────────────────────────────────────────────────────────────


class TestHasMailto:
    def test_with_mailto(self):
        assert has_mailto('<a href="mailto:test@ex.com">Email</a>') is True

    def test_without_mailto(self):
        assert has_mailto('<a href="https://ex.com">Link</a>') is False


# ── has_phone ───────────────────────────────────────────────────────────────


class TestHasPhone:
    def test_tel_link(self):
        assert has_phone('<a href="tel:+15551234567">Call</a>') is True

    def test_phone_number_in_text(self):
        assert has_phone("Call us: (555) 123-4567") is True

    def test_no_phone(self):
        assert has_phone("No phone here") is False

    def test_international_format(self):
        assert has_phone("+1 555 123 4567") is True


# ── has_social_links ────────────────────────────────────────────────────────


class TestHasSocialLinks:
    def test_facebook(self):
        html = '<a href="https://facebook.com/brand">Facebook</a>'
        assert has_social_links(html) is True

    def test_linkedin(self):
        html = '<a href="https://linkedin.com/company/test">LinkedIn</a>'
        assert has_social_links(html) is True

    def test_no_social(self):
        html = '<a href="https://example.com">Home</a>'
        assert has_social_links(html) is False

    def test_multiple_social(self):
        html = '''
        <a href="https://facebook.com/x">FB</a>
        <a href="https://twitter.com/x">TW</a>
        '''
        assert has_social_links(html) is True


# ── has_app_store_links ─────────────────────────────────────────────────────


class TestHasAppStoreLinks:
    def test_apple_store(self):
        html = '<a href="https://apps.apple.com/us/app/test/id123">App Store</a>'
        assert has_app_store_links(html) is True

    def test_google_play(self):
        html = '<a href="https://play.google.com/store/apps/details?id=com.test">Play</a>'
        assert has_app_store_links(html) is True

    def test_no_app_links(self):
        html = '<a href="https://example.com/app">Our App</a>'
        assert has_app_store_links(html) is False


# ── has_purchase_flow ───────────────────────────────────────────────────────


class TestHasPurchaseFlow:
    def test_shopify_platform(self):
        html = '<script src="https://cdn.shopify.com/s/files/1/shop.js"></script>'
        assert has_purchase_flow(html) is True

    def test_woocommerce(self):
        html = '<link rel="stylesheet" href="/wp-content/plugins/woocommerce/style.css">'
        assert has_purchase_flow(html) is True

    def test_prices_and_cart(self):
        html = 'Price: $29.99 <button class="add-to-cart">Add to Cart</button>'
        assert has_purchase_flow(html) is True

    def test_prices_only_no_cart(self):
        html = "Our product costs $29.99 per unit."
        assert has_purchase_flow(html) is False

    def test_cart_only_no_prices(self):
        html = '<button class="add-to-cart">Add to Cart</button>'
        assert has_purchase_flow(html) is False

    def test_no_commerce(self):
        html = "<div>Just a regular page with no shopping.</div>"
        assert has_purchase_flow(html) is False


# ── PRICE_REGEX ─────────────────────────────────────────────────────────────


class TestPriceRegex:
    @pytest.mark.parametrize("text", [
        "$29.99", "$1,299.00", "€49.95", "£100", "¥5000",
        "USD 50.00", "29.99 EUR", "100 GBP",
    ])
    def test_matches_prices(self, text):
        assert PRICE_REGEX.search(text) is not None

    def test_no_match_plain_number(self):
        assert PRICE_REGEX.search("just 42 items") is None


# ── COMMERCE_PLATFORM_REGEX ─────────────────────────────────────────────────


class TestCommercePlatformRegex:
    @pytest.mark.parametrize("platform", [
        "shopify", "woocommerce", "bigcommerce", "magento",
        "prestashop", "snipcart", "ecwid",
    ])
    def test_detects_platforms(self, platform):
        assert COMMERCE_PLATFORM_REGEX.search(platform) is not None

    def test_no_match(self):
        assert COMMERCE_PLATFORM_REGEX.search("wordpress") is None
