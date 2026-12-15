"""GA4 / GTM conversion-event wiring.

The site loads GTM-565BJ8TZ (GA4 G-KGMF5346YJ). Every page shares the
trackAtelierEvent() helper, which pushes {event, ...params} to window.dataLayer
for GTM triggers and calls gtag('event', ...) so the same event reaches GA4.
These tests pin the helper, the five event hooks and the /field-guide checkout
attribute that the server renders. Run from the repo root:

    python3 -m unittest discover -s tests -v      # or: pytest
"""

import os
import re
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = (
    "run_valuation",
    "click_ebay_deal",
    "click_pro_checkout",
    "click_guide_checkout",
    "click_auth_partner",
)


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def slice_between(text, start, end):
    """The text from `start` up to (not including) the next `end`."""
    begin = text.index(start)
    stop = text.index(end, begin)
    return text[begin:stop]


class HelperTests(unittest.TestCase):
    def test_index_initializes_the_data_layer(self):
        html = read_index()
        self.assertIn("window.dataLayer = window.dataLayer || [];", html)
        self.assertIn("function gtag(){dataLayer.push(arguments);}", html)
        self.assertIn("gtag('js', new Date());", html)

    def test_helper_is_exposed_globally(self):
        html = read_index()
        self.assertIn("window.trackAtelierEvent = function (eventName, params)", html)

    def test_helper_pushes_event_name_plus_params(self):
        html = read_index()
        self.assertIn("var payload = { event: name };", html)
        self.assertIn("payload[k] = clean[k];", html)
        self.assertIn("window.dataLayer.push(payload)", html)
        # empty / null params are dropped instead of sent as blanks
        self.assertIn('value === undefined || value === null || value === ""', html)

    def test_helper_forwards_to_gtag_when_available(self):
        html = read_index()
        self.assertIn('typeof window.gtag === "function"', html)
        self.assertIn('window.gtag("event", name, clean)', html)

    def test_helper_is_wrapped_so_analytics_cannot_throw(self):
        snippet = server.GOOGLE_TAG_SNIPPET
        self.assertIn("try { window.gtag(\"event\", name, clean); } catch (e) {}", snippet)

    def test_declarative_attribute_parser_matches_the_prefix(self):
        # slice(19) must equal len("data-atelier-param-")
        self.assertEqual(len("data-atelier-param-"), 19)
        for source in (server.GOOGLE_TAG_SNIPPET, read_index()):
            self.assertIn('"data-atelier-param-"', source)
            self.assertIn("attr.name.slice(19)", source)

    def test_server_snippet_and_index_helper_agree(self):
        snippet = server.GOOGLE_TAG_SNIPPET
        html = read_index()
        for signature in (
            "window.dataLayer = window.dataLayer || [];",
            "window.trackAtelierEvent = function (eventName, params)",
            "var payload = { event: name };",
            "window.dataLayer.push(payload);",
            'window.gtag("event", name, clean)',
            'document.addEventListener("click", function (ev)',
        ):
            self.assertIn(signature, snippet)
            self.assertIn(signature, html)

    def test_every_rendered_page_carries_the_helper(self):
        client = server.app.test_client()
        for path in ("/privacy", "/terms", "/about", "/contact",
                     "/guides", "/field-guide"):
            html = client.get(path).get_data(as_text=True)
            self.assertIn("window.trackAtelierEvent", html, path)
            self.assertIn("window.dataLayer = window.dataLayer || [];", html, path)
            self.assertIn("GTM-565BJ8TZ", html, path)


class EventHookTests(unittest.TestCase):
    def test_run_valuation_fires_after_a_successful_scan(self):
        html = read_index()
        block = slice_between(html, 'scanBtn.addEventListener("click"', "/* ── Great Deals")
        self.assertIn('trackEvent("run_valuation"', block)
        self.assertIn("brand: data.brand", block)
        self.assertIn("model: data.model", block)

    def test_click_ebay_deal_fires_from_the_deal_card_cta(self):
        html = read_index()
        block = slice_between(html, "function buildGdCard(deal)", "/* Luxury lock card")
        self.assertIn('trackEvent("click_ebay_deal"', block)
        self.assertIn("model: deal.dealModel || deal.model", block)
        self.assertIn("price:", block)
        self.assertIn("discount_pct:", block)

    def test_click_pro_checkout_fires_only_for_a_live_checkout(self):
        html = read_index()
        block = slice_between(html, "function gdLockCard(", "/* The Vault:")
        self.assertIn('trackEvent("click_pro_checkout"', block)
        self.assertIn("if (!gdPro.checkoutUrl) return;", block)
        self.assertIn('source: isVault ? "vault_lock_card" : "lock_card"', block)

    def test_click_guide_checkout_fires_from_the_homepage_band(self):
        html = read_index()
        block = slice_between(html, "initFieldGuide();", "/* Third-party authentication")
        self.assertIn('trackEvent("click_guide_checkout"', block)
        self.assertIn('source: "homepage_band"', block)
        self.assertIn("if (!/^https?:/i.test(href)) return;", block)

    def test_click_auth_partner_fires_for_both_referrals(self):
        html = read_index()
        block = slice_between(html, "/* Third-party authentication", "async function initAuth()")
        self.assertIn('"linkLegitGrails", "legitgrails"', block)
        self.assertIn('"linkRealAuth", "real_authentication"', block)
        self.assertIn('trackEvent("click_auth_partner"', block)

    def test_handler_wrapper_never_throws(self):
        html = read_index()
        block = slice_between(html, "function trackEvent(name, params)", "/* EARLY75")
        self.assertIn('typeof window.trackAtelierEvent === "function"', block)
        self.assertIn("try {", block)
        self.assertIn("catch (e) {}", block)

    def test_the_five_event_names_are_exactly_the_ones_ga4_expects(self):
        html = read_index()
        found = set(re.findall(r'trackEvent\("([a-z_]+)"', html))
        self.assertEqual(found, set(EVENTS))


class FieldGuideCheckoutEventTests(unittest.TestCase):
    def test_configured_checkout_carries_the_event_hook(self):
        client = server.app.test_client()
        with mock.patch.dict(os.environ, {"GUIDE_CHECKOUT_URL": "https://buy.stripe.com/test_guide"}):
            html = client.get("/field-guide").get_data(as_text=True)
        self.assertIn('href="https://buy.stripe.com/test_guide"', html)
        self.assertIn('data-atelier-event="click_guide_checkout"', html)
        self.assertIn('data-atelier-param-source="field_guide_page"', html)
        self.assertIn(f'data-atelier-param-value="{server.GUIDE_PRICE_NUMBER}"', html)
        self.assertIn('data-atelier-param-currency="USD"', html)

    def test_notify_fallback_is_not_tracked_as_a_checkout(self):
        client = server.app.test_client()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GUIDE_CHECKOUT_URL", None)
            html = client.get("/field-guide").get_data(as_text=True)
        self.assertIn("mailto:hello@ateliervaluate.com", html)
        anchor = re.search(r'<a class="fg-cta" id="fgBuyTop"[^>]*>', html).group(0)
        self.assertNotIn("data-atelier-event", anchor)
        self.assertNotIn("data-atelier-param-", anchor)

    def test_guide_price_number_is_derived_from_the_price(self):
        self.assertEqual(server.GUIDE_PRICE_NUMBER, server.GUIDE_PRICE.lstrip("$"))
        self.assertEqual(server.GUIDE_PRICE_NUMBER, "19")


if __name__ == "__main__":
    unittest.main()
