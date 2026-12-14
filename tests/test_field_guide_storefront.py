"""Tests for the 2027 Resale Field Guide storefront.

Covers the checkout-URL configuration, the /field-guide landing page and the
sitemap entry. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


class GuideCheckoutConfigTests(unittest.TestCase):
    def test_defaults_to_notify_mailto(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GUIDE_CHECKOUT_URL", None)
            self.assertEqual(server.guide_checkout_url(), "")
            cta = server.guide_cta()
        self.assertFalse(cta["ready"])
        self.assertTrue(cta["href"].startswith("mailto:hello@ateliervaluate.com"))
        self.assertIn("2027%20Resale%20Field%20Guide", cta["href"])

    def test_uses_configured_checkout(self):
        with mock.patch.dict(os.environ, {"GUIDE_CHECKOUT_URL": "https://gumroad.com/l/field-guide"}):
            self.assertEqual(server.guide_checkout_url(), "https://gumroad.com/l/field-guide")
            cta = server.guide_cta()
        self.assertTrue(cta["ready"])
        self.assertEqual(cta["href"], "https://gumroad.com/l/field-guide")
        self.assertIn(server.GUIDE_PRICE, cta["label"])

    def test_blank_env_is_not_a_checkout(self):
        with mock.patch.dict(os.environ, {"GUIDE_CHECKOUT_URL": "   "}):
            self.assertEqual(server.guide_checkout_url(), "")
            self.assertFalse(server.guide_cta()["ready"])

    def test_public_config_exposes_the_checkout(self):
        client = server.app.test_client()
        with mock.patch.dict(os.environ, {"GUIDE_CHECKOUT_URL": "https://buy.stripe.com/test_123"}):
            payload = client.get("/api/public-config").get_json()
        self.assertEqual(payload["guideCheckoutUrl"], "https://buy.stripe.com/test_123")
        self.assertEqual(payload["guidePrice"], server.GUIDE_PRICE)
        self.assertEqual(payload["guideCover"], server.GUIDE_COVER)

    def test_public_config_exposes_the_early75_promo(self):
        client = server.app.test_client()
        payload = client.get("/api/public-config").get_json()
        self.assertEqual(payload["promoCode"], server.PROMO_CODE)
        self.assertEqual(payload["promoDiscount"], server.PROMO_DISCOUNT)
        self.assertEqual(payload["promoProPrice"], server.PROMO_PRO_PRICE)
        self.assertEqual(payload["promoGuidePrice"], server.PROMO_GUIDE_PRICE)


class GuidePageTests(unittest.TestCase):
    def test_page_renders_with_notify_fallback(self):
        client = server.app.test_client()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GUIDE_CHECKOUT_URL", None)
            html = client.get("/field-guide").get_data(as_text=True)
        self.assertIn("2027 Luxury Resale Pricing", html)
        self.assertIn(server.GUIDE_PRICE, html)
        self.assertIn("mailto:hello@ateliervaluate.com", html)
        self.assertIn("/static/guides/field-guide-cover.jpg", html)
        self.assertIn("authentication opinion", html.lower())

    def test_page_uses_configured_checkout(self):
        client = server.app.test_client()
        with mock.patch.dict(os.environ, {"GUIDE_CHECKOUT_URL": "https://gumroad.com/l/field-guide"}):
            html = client.get("/field-guide").get_data(as_text=True)
        self.assertIn("https://gumroad.com/l/field-guide", html)
        self.assertNotIn("Notify me when it", html)

    def test_page_shows_the_early75_promo_pill(self):
        client = server.app.test_client()
        html = client.get("/field-guide").get_data(as_text=True)
        self.assertIn("EARLY75", html)
        self.assertIn(server.PROMO_GUIDE_PRICE, html)
        self.assertIn("75% off", html)
        self.assertIn(server.GUIDE_PRICE, html)  # the full price stays visible

    def test_sitemap_lists_the_guide(self):
        client = server.app.test_client()
        xml = client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/field-guide</loc>", xml)


if __name__ == "__main__":
    unittest.main()
