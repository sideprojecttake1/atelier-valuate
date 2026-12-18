"""Weekly Undervalued Finds Email Alert ($4.99/mo).

Covers the /weekly-finds storefront and sample Monday digest preview, the
checkout config exposed in /api/public-config, the digest builder (12–15 finds,
affiliate campid, spread math, signed 1-click unsubscribe), the unsubscribe
endpoint, the protected Monday cron trigger, Resend delivery, the Stripe
webhook subscriber branches, legal pages, sitemap and EN/FR homepage parity.

Run from the repo root:  python3 -m pytest tests/test_weekly_alerts.py -q
"""

import hashlib
import hmac
import json
import os
import re
import sys
import time
from urllib.parse import parse_qs, urlparse

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402
import weekly_alerts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_KEYS = (
    "EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "EBAY_CAMPAIGN_ID",
    "WEEKLY_ALERTS_CHECKOUT_URL", "WEEKLY_ALERTS_PRICE_ID", "WEEKLY_ALERTS_SECRET",
    "WEEKLY_ALERTS_SUBSCRIBERS_FILE", "CRON_SECRET", "ADMIN_TOKEN", "RESEND_API_KEY",
    "STRIPE_WEBHOOK_SECRET", "STRIPE_SECRET_KEY", "SUPABASE_URL", "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY", "PRO_MEMBER_EMAILS",
)
NEW_KEYS = (
    "wfEyebrow", "wfTitle", "wfCopy", "wfAnchor", "wfPrice", "wfMeta", "wfCta",
    "wfFine", "bridgeWeeklyTitle", "bridgeWeeklyPrice", "bridgeWeeklyCopy",
    "bridgeWeeklyCta", "footWeekly",
)
PLACEHOLDER = re.compile(r"\{(\w+)\}")
ENTRY = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')


@pytest.fixture(autouse=True)
def clean_state(monkeypatch, tmp_path):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WEEKLY_ALERTS_SUBSCRIBERS_FILE", str(tmp_path / "weekly_subs.json"))
    server._deals_1k_cache.clear()
    server._pro_user_cache.clear()
    server._pro_verdict_cache.clear()
    server._great_deals_cache.clear()
    server._ebay_liveness_cache.clear()
    weekly_alerts.clear_cache()
    yield
    weekly_alerts.clear_cache()


def fetch(path, **kwargs):
    response = server.app.test_client().get(path, **kwargs)
    return response


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def parse_i18n(html=None):
    html = html if html is not None else read_index()
    start = html.index("const I18N = {")
    block = html[start:html.index("\n};", start)]
    starts = {m.group(1): m.start() for m in re.finditer(r"\n  (en|es|zh|fr|ja|ko): \{", block)}
    ordered = sorted(starts.items(), key=lambda item: item[1])
    dictionaries = {}
    for position, (lang, offset) in enumerate(ordered):
        end = ordered[position + 1][1] if position + 1 < len(ordered) else len(block)
        dictionaries[lang] = {
            key: json.loads('"%s"' % value)
            for key, value in ENTRY.findall(block[offset:end])
        }
    return dictionaries


def ld_nodes(html):
    for match in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        parsed = json.loads(match.group(1))
        if "@graph" in parsed:
            return parsed["@graph"]
        if "@type" in parsed:
            return [parsed]
    return []


def node_of(nodes, node_type):
    return next((n for n in nodes if n.get("@type") == node_type), None)


def post_signed_webhook(client, payload, secret="whsec_test_123"):
    raw = json.dumps(payload).encode("utf-8")
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.".encode("utf-8") + raw, hashlib.sha256).hexdigest()
    return client.post(
        "/api/stripe/webhook", data=raw, headers={"Stripe-Signature": f"t={ts},v1={sig}"}
    )


class FakeResp:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload


def make_deal(i, price, benchmark, category="watch", **extra):
    deal = {
        "title": f"Live luxury listing {i} — 2020s",
        "model": f"Model {i}",
        "dealModel": f"Model {i}",
        "category": category,
        "price": f"${price:,}",
        "priceUsd": float(price),
        "currency": "USD",
        "benchmark": float(benchmark),
        "discountPct": int(round((1 - price / benchmark) * 100)),
        "url": f"https://www.ebay.com/itm/{100000 + i}?campid=5339279923",
        "image": f"https://i.ebayimg.com/images/g/{i}/s-l1600.jpg",
        "condition": "Pre-owned",
        "sellerFeedbackPct": 99.4,
        "sellerFeedbackScore": 512,
        "whyGoodDeal": "seller at 99.4% positive feedback (512 ratings)",
        "sellerTier": "top",
        "source": "ebay_live",
    }
    deal.update(extra)
    return deal


# ---------------------------------------------------------------------------
# /weekly-finds storefront + sample Monday digest preview
# ---------------------------------------------------------------------------

def test_weekly_finds_page_renders_sample_digest_and_disclaimers():
    resp = fetch("/weekly-finds")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    # Luxury editorial storefront: travertine, Cormorant Garamond, gold, Noir, GTM.
    assert "Weekly Undervalued Finds" in html
    assert "<h1>Weekly Undervalued Finds</h1>" in html
    assert "$4.99/mo" in html
    assert "Less than one coffee a week" in html
    assert "$200–$1,000+" in html
    assert "#FAF7F2" in html
    assert "Cormorant Garamond" in html
    assert "#A67C52" in html
    assert "body.noir" in html and "av-theme" in html
    assert "GTM-565BJ8TZ" in html
    assert "window.trackAtelierEvent" in html

    # Live sample Monday digest preview: 12–15 finds, ask vs. benchmark & spread.
    assert "Sample Monday Digest Preview" in html
    assert "Ask price" in html and "Resale benchmark" in html and "Est. spread" in html
    assert "View listing on eBay" in html
    listing_links = re.findall(
        r'href="(https://www\.ebay\.com/[^"]+)" target="_blank" rel="sponsored noopener"', html
    )
    assert len(set(listing_links)) == 15
    assert all("campid=5339279923" in url for url in listing_links)
    assert html.count("View listing on eBay") == 15

    # Explicit compliance copy.
    assert "eBay Partner Network" in html
    assert "FTC affiliate disclosure" in html
    assert "at no extra cost to you" in html
    assert "not an authentication service" in html.lower()
    assert "does not verify authenticity" in html.lower()
    assert "does not issue certificates" in html.lower()
    assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in html
    assert "1-click" in html and "unsubscribe" in html.lower()
    assert "Billing, cancellation &amp; refunds" in html
    assert "cancel anytime" in html.lower()


def test_weekly_finds_page_has_product_faq_breadcrumb_jsonld():
    html = fetch("/weekly-finds").get_data(as_text=True)
    nodes = ld_nodes(html)
    product = node_of(nodes, "Product")
    assert product is not None
    assert product["name"] == "Weekly Undervalued Finds Email Alert"
    assert product["offers"]["price"] == "4.99"
    assert product["offers"]["priceCurrency"] == "USD"
    assert product["url"] == f"{server.SITE_URL}/weekly-finds"
    faq = node_of(nodes, "FAQPage")
    assert faq is not None
    assert [q["name"] for q in faq["mainEntity"]] == [q for q, _ in server.WEEKLY_ALERTS_FAQS]
    crumbs = node_of(nodes, "BreadcrumbList")
    assert crumbs is not None and len(crumbs["itemListElement"]) == 2
    assert crumbs["itemListElement"][1]["item"] == f"{server.SITE_URL}/weekly-finds"
    blob = json.dumps(nodes)
    assert "aggregateRating" not in blob and '"review"' not in blob


def test_weekly_finds_checkout_fallback_and_configured_stripe_link(monkeypatch):
    html = fetch("/weekly-finds").get_data(as_text=True)
    assert "Notify me when it opens" in html
    assert "Launching soon" in html
    assert "mailto:hello@ateliervaluate.com?subject=Weekly%20Undervalued%20Finds" in html
    assert 'data-atelier-event="click_weekly_alerts_checkout"' not in html

    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", "https://buy.stripe.com/test_weekly499")
    html = fetch("/weekly-finds").get_data(as_text=True)
    assert 'href="https://buy.stripe.com/test_weekly499"' in html
    assert "Subscribe — $4.99/mo" in html
    assert 'data-atelier-event="click_weekly_alerts_checkout"' in html
    assert 'data-atelier-param-value="4.99"' in html
    assert "Launching soon" not in html


def test_public_config_exposes_weekly_alerts_checkout(monkeypatch):
    cfg = fetch("/api/public-config").get_json()
    assert cfg["weeklyAlertsPrice"] == "$4.99/mo"
    assert cfg["weeklyAlertsCheckoutReady"] is False
    assert cfg["weeklyAlertsCheckoutUrl"].startswith("mailto:hello@ateliervaluate.com")

    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", "https://buy.stripe.com/test_weekly499")
    cfg = fetch("/api/public-config").get_json()
    assert cfg["weeklyAlertsCheckoutReady"] is True
    assert cfg["weeklyAlertsCheckoutUrl"] == "https://buy.stripe.com/test_weekly499"

    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", "buy.stripe.com/not-a-url")
    cfg = fetch("/api/public-config").get_json()
    assert cfg["weeklyAlertsCheckoutReady"] is False
    assert cfg["weeklyAlertsCheckoutUrl"].startswith("mailto:hello@ateliervaluate.com")


# ---------------------------------------------------------------------------
# Digest builder: selection, campid, spread math, unsubscribe URL
# ---------------------------------------------------------------------------

def test_digest_builder_uses_curated_fallback_with_affiliate_links_and_spread_math():
    digest = weekly_alerts.build_digest(preview=True)
    finds = digest["finds"]
    assert 12 <= len(finds) <= 15
    assert len(finds) == digest["dealCount"]
    assert digest["subject"].startswith("Atelier Valuate · Weekly Undervalued Finds")
    assert "brings" not in digest["subject"]
    assert digest["source"] == "curated_benchmark"

    discounts = [f["discountPct"] for f in finds]
    assert discounts == sorted(discounts, reverse=True)
    for find in finds:
        assert find["url"].startswith("https://www.ebay.com/")
        assert "campid=5339279923" in find["url"]
        assert find["priceUsd"] > 0
        assert find["benchmark"] > find["priceUsd"]
        assert find["spreadUsd"] == round(find["benchmark"] - find["priceUsd"], 2)
        assert find["spreadLabel"] == weekly_alerts._money(find["spreadUsd"])
        assert find["discountPct"] == int(round((1 - find["priceUsd"] / find["benchmark"]) * 100))
        assert find["category"] in ("watch", "handbag", "jewelry")
    assert {f["category"] for f in finds} == {"watch", "handbag", "jewelry"}

    # The sample preview HTML carries the email title, spreads and disclosures.
    html = digest["html"]
    assert "Atelier Valuate · Weekly Undervalued Finds" in html
    assert "Weekly Undervalued Finds" in html
    assert finds[0]["spreadLabel"] in html
    assert f"{finds[0]['discountPct']}% below" in html
    assert "eBay Partner Network" in html
    assert "not an authentication service" in html.lower()
    assert "1-click unsubscribe" in html
    assert "campid=5339279923" in html
    text = digest["text"]
    assert "Atelier Valuate · Weekly Undervalued Finds" in text
    assert finds[0]["url"] in text
    assert "Ask $" in text or "Ask " in text


def test_digest_builder_selects_top_15_from_custom_live_pool():
    pool = {"source": "ebay_live", "deals": [
        make_deal(i, price=1100 + i * 50, benchmark=3000, category=("watch", "handbag", "jewelry")[i % 3])
        for i in range(20)
    ]}
    finds, source = weekly_alerts.select_finds(pool=pool)
    assert source == "ebay_live"
    assert len(finds) == 15
    assert [f["discountPct"] for f in finds] == sorted(
        (f["discountPct"] for f in finds), reverse=True
    )
    # First deal is the cheapest -> steepest discount and largest spread.
    assert finds[0]["priceUsd"] == 1100.0
    assert finds[0]["spreadUsd"] == 1900.0
    assert finds[0]["discountPct"] == int(round((1 - 1100 / 3000) * 100))
    assert finds[0]["sellerFeedbackPct"] == 99.4
    assert "campid=5339279923" in finds[0]["url"]


def test_digest_builder_adds_campid_to_bare_ebay_link_and_drops_locked_or_bad_rows():
    pool = {"source": "ebay_live", "deals": [
        make_deal(1, 800, 1600, url="https://www.ebay.com/itm/555000111"),
        make_deal(2, 900, 1600, url="https://www.ebay.com/itm/555000112?campid=5339279923"),
        {"locked": True},
        make_deal(3, 2000, 1600),  # above benchmark -> not undervalued
        make_deal(4, 500, 1600, url=""),
    ]}
    finds, _ = weekly_alerts.select_finds(pool=pool)
    assert [f["title"] for f in finds] == ["Live luxury listing 1 — 2020s", "Live luxury listing 2 — 2020s"]
    assert "campid=5339279923" in finds[0]["url"]
    assert finds[0]["url"].count("campid=") == 1
    assert finds[1]["url"].count("campid=") == 1


def test_personal_digest_has_signed_1_click_unsubscribe_url():
    digest = weekly_alerts.build_digest(subscriber_email="buyer@example.com", preview=False)
    url = digest["unsubscribeUrl"]
    assert url.startswith(f"{server.SITE_URL}/api/alerts/unsubscribe?token=")
    token = parse_qs(urlparse(url).query)["token"][0]
    assert weekly_alerts.verify_unsubscribe_token(token) == "buyer@example.com"
    assert url in digest["html"]
    assert url in digest["text"]
    assert "Unsubscribe in one click" in digest["html"]
    assert "You are receiving this email because you subscribed" in digest["text"]

    # Tampering with the payload or signature is rejected.
    payload, sig = token.rsplit(".", 1)
    assert weekly_alerts.verify_unsubscribe_token(payload + "." + ("0" * len(sig))) == ""
    assert weekly_alerts.verify_unsubscribe_token("not-a-token") == ""


# ---------------------------------------------------------------------------
# 1-click unsubscribe endpoint
# ---------------------------------------------------------------------------

def test_unsubscribe_endpoint_rejects_invalid_token_and_unsubscribes_valid():
    client = server.app.test_client()
    bad = client.get("/api/alerts/unsubscribe?token=broken.token")
    assert bad.status_code == 400
    assert "not valid" in bad.get_data(as_text=True).lower()

    assert weekly_alerts.record_subscriber("buyer@example.com", True, source="test")
    assert [s["email"] for s in weekly_alerts.active_subscribers()] == ["buyer@example.com"]

    token = weekly_alerts.sign_unsubscribe_token("buyer@example.com")
    good = client.get(f"/api/alerts/unsubscribe?token={token}")
    assert good.status_code == 200
    body = good.get_data(as_text=True)
    assert "unsubscribed" in body.lower()
    assert "You&#x27;re unsubscribed" in body or "You&#39;re unsubscribed" in body
    assert "buyer@example.com" in body
    record = weekly_alerts.get_subscriber("buyer@example.com")
    assert record["active"] is False
    assert record["source"] == "unsubscribe_link"
    assert weekly_alerts.active_subscribers() == []

    # Repeating the same one-click link stays idempotent.
    again = client.get(f"/api/alerts/unsubscribe?token={token}")
    assert again.status_code == 200


def test_unsubscribe_endpoint_accepts_rfc8058_one_click_post():
    weekly_alerts.record_subscriber("poster@example.com", True)
    token = weekly_alerts.sign_unsubscribe_token("poster@example.com")
    client = server.app.test_client()
    resp = client.post(
        f"/api/alerts/unsubscribe?token={token}",
        data="List-Unsubscribe=One-Click",
        content_type="application/x-www-form-urlencoded",
    )
    assert resp.status_code == 200
    assert weekly_alerts.get_subscriber("poster@example.com")["active"] is False


# ---------------------------------------------------------------------------
# Protected cron trigger + Resend delivery
# ---------------------------------------------------------------------------

def test_cron_endpoint_requires_configured_secret_and_bearer_or_header(monkeypatch):
    client = server.app.test_client()
    no_secret = client.post("/api/cron/weekly-alerts", json={"dry_run": True})
    assert no_secret.status_code == 503
    assert "CRON_SECRET" in no_secret.get_json()["error"]

    monkeypatch.setenv("CRON_SECRET", "cron-test-secret")
    missing = client.post("/api/cron/weekly-alerts", json={"dry_run": True})
    assert missing.status_code == 401
    wrong = client.post(
        "/api/cron/weekly-alerts", json={"dry_run": True},
        headers={"Authorization": "Bearer wrong-secret"},
    )
    assert wrong.status_code == 401

    ok = client.post(
        "/api/cron/weekly-alerts?dry_run=1",
        headers={"Authorization": "Bearer cron-test-secret"},
    )
    assert ok.status_code == 200
    payload = ok.get_json()
    assert payload["ok"] is True and payload["dryRun"] is True
    assert payload["sent"] == 0 and payload["failed"] == 0
    assert 12 <= payload["deals"] <= 15
    assert payload["subject"].startswith("Atelier Valuate · Weekly Undervalued Finds")

    header_ok = client.post(
        "/api/cron/weekly-alerts",
        json={"dry_run": True},
        headers={"X-Cron-Secret": "cron-test-secret"},
    )
    assert header_ok.status_code == 200

    monkeypatch.delenv("CRON_SECRET")
    monkeypatch.setenv("ADMIN_TOKEN", "admin-test-token")
    admin_ok = client.post(
        "/api/cron/weekly-alerts",
        json={"dry_run": True},
        headers={"X-Admin-Token": "admin-test-token"},
    )
    assert admin_ok.status_code == 200


def test_cron_without_resend_key_reports_not_configured(monkeypatch):
    monkeypatch.setenv("CRON_SECRET", "cron-test-secret")
    weekly_alerts.record_subscriber("buyer@example.com", True)
    client = server.app.test_client()
    resp = client.post(
        "/api/cron/weekly-alerts",
        headers={"Authorization": "Bearer cron-test-secret"},
    )
    assert resp.status_code == 503
    payload = resp.get_json()
    assert payload["ok"] is False
    assert payload["error"] == "RESEND_API_KEY not configured"
    assert payload["subscribers"] == 1


def test_cron_sends_weekly_digest_through_resend_to_active_subscribers(monkeypatch):
    monkeypatch.setenv("CRON_SECRET", "cron-test-secret")
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key_123")
    weekly_alerts.record_subscriber("active@example.com", True)
    weekly_alerts.record_subscriber("gone@example.com", False)

    calls = []

    def fake_post(url, **kwargs):
        calls.append({"url": url, **kwargs})
        return FakeResp(200, {"id": "email_123"})

    monkeypatch.setattr(weekly_alerts.requests, "post", fake_post)
    client = server.app.test_client()
    resp = client.post(
        "/api/cron/weekly-alerts",
        headers={"Authorization": "Bearer cron-test-secret"},
    )
    assert resp.status_code == 200
    summary = resp.get_json()
    assert summary["ok"] is True
    assert summary["subscribers"] == 1
    assert summary["sent"] == 1 and summary["failed"] == 0
    assert 12 <= summary["deals"] <= 15
    assert summary["subject"].startswith("Atelier Valuate · Weekly Undervalued Finds")

    assert len(calls) == 1
    call = calls[0]
    assert call["url"] == "https://api.resend.com/emails"
    assert call["headers"]["Authorization"] == "Bearer re_test_key_123"
    body = call["json"]
    assert body["from"] == "Atelier Valuate <hello@ateliervaluate.com>"
    assert body["to"] == ["active@example.com"]
    assert body["subject"].startswith("Atelier Valuate · Weekly Undervalued Finds")
    assert "Weekly Undervalued Finds" in body["html"]
    assert "not an authentication service" in body["html"].lower()
    assert "eBay Partner Network" in body["html"]
    assert "View listing on eBay" in body["html"]
    assert "View listing on eBay" in body["text"]
    assert "campid=5339279923" in body["html"]
    unsub = body["headers"]["List-Unsubscribe"]
    assert unsub.startswith("<") and unsub.endswith(">")
    unsub_url = unsub[1:-1]
    assert unsub_url.startswith(f"{server.SITE_URL}/api/alerts/unsubscribe?token=")
    token = parse_qs(urlparse(unsub_url).query)["token"][0]
    assert weekly_alerts.verify_unsubscribe_token(token) == "active@example.com"
    assert body["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert unsub_url in body["html"] and unsub_url in body["text"]


# ---------------------------------------------------------------------------
# Stripe webhook subscriber branches
# ---------------------------------------------------------------------------

def test_webhook_weekly_alerts_plan_records_and_deactivates_without_touching_pro(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")

    def no_pro(*args, **kwargs):
        raise AssertionError("pro entitlement path must not run for weekly_alerts")

    monkeypatch.setattr(server, "_set_supabase_user_pro", no_pro)
    monkeypatch.setattr(server, "_set_supabase_user_deals_1k", no_pro)
    client = server.app.test_client()

    checkout = post_signed_webhook(client, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "mode": "subscription",
            "customer_details": {"email": "Reader@Example.com"},
            "customer": "cus_weekly_1",
            "subscription": "sub_weekly_1",
            "metadata": {"plan": "weekly_alerts"},
        }},
    })
    assert checkout.status_code == 200
    assert checkout.get_json()["updated"] is True
    assert checkout.get_json()["plan"] == "weekly_alerts"
    record = weekly_alerts.get_subscriber("reader@example.com")
    assert record["active"] is True
    assert record["stripe_customer_id"] == "cus_weekly_1"
    assert record["stripe_subscription_id"] == "sub_weekly_1"

    deleted = post_signed_webhook(client, {
        "type": "customer.subscription.deleted",
        "data": {"object": {
            "id": "sub_weekly_1",
            "customer": "cus_weekly_1",
            "status": "canceled",
            "metadata": {"plan": "weekly_alerts"},
        }},
    })
    assert deleted.status_code == 200
    assert deleted.get_json()["updated"] is True
    assert weekly_alerts.get_subscriber("reader@example.com")["active"] is False
    assert weekly_alerts.active_subscribers() == []


def test_webhook_matches_weekly_alerts_price_id_in_subscription_items(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")
    monkeypatch.setenv("WEEKLY_ALERTS_PRICE_ID", "price_weekly_499")
    client = server.app.test_client()
    resp = post_signed_webhook(client, {
        "type": "customer.subscription.created",
        "data": {"object": {
            "id": "sub_price_1",
            "customer": "cus_price_1",
            "status": "active",
            "customer_details": {"email": "price@example.com"},
            "items": {"data": [{"price": {"id": "price_weekly_499"}}]},
        }},
    })
    assert resp.status_code == 200
    assert resp.get_json()["updated"] is True
    record = weekly_alerts.get_subscriber("price@example.com")
    assert record["active"] is True
    assert record["stripe_subscription_id"] == "sub_price_1"

    updated = post_signed_webhook(client, {
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": "sub_price_1",
            "customer": "cus_price_1",
            "status": "canceled",
            "items": {"data": [{"price": {"id": "price_weekly_499"}}]},
        }},
    })
    assert updated.status_code == 200
    assert weekly_alerts.get_subscriber("price@example.com")["active"] is False


def test_webhook_checkout_with_price_line_item_also_matches(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")
    monkeypatch.setenv("WEEKLY_ALERTS_PRICE_ID", "price_weekly_499")
    client = server.app.test_client()
    resp = post_signed_webhook(client, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "mode": "subscription",
            "customer_details": {"email": "line@example.com"},
            "customer": "cus_line_1",
            "subscription": "sub_line_1",
            "line_items": {"data": [{"price": {"id": "price_weekly_499"}}]},
        }},
    })
    assert resp.status_code == 200
    assert resp.get_json()["updated"] is True
    assert weekly_alerts.get_subscriber("line@example.com")["active"] is True


# ---------------------------------------------------------------------------
# Homepage integration + EN/FR parity
# ---------------------------------------------------------------------------

def test_homepage_has_weekly_finds_band_link_and_footer():
    html = read_index()
    assert 'id="weeklyFindsBand"' in html
    assert 'href="/weekly-finds"' in html
    assert 'data-i18n="wfTitle"' in html
    assert 'data-i18n="wfPrice"' in html
    assert 'data-i18n="wfAnchor"' in html
    assert 'data-i18n="bridgeWeeklyTitle"' in html
    assert 'data-i18n="footWeekly"' in html
    assert html.index('id="under1kSection"') < html.index('id="weeklyFindsBand"')
    assert html.index('id="weeklyFindsBand"') < html.index('id="fieldGuide"')
    assert ".wf-band" in html and "body.noir .wf-band-cta" in html
    assert "min-height: 44px" in html
    # No dark-pattern copy sneaks in with the new band.
    lowered = html.lower()
    for gimmick in ("countdown", "exit-intent", "limited time only", "only 3 left"):
        assert gimmick not in lowered


def test_homepage_weekly_finds_copy_is_in_english_and_french_with_parity():
    dictionaries = parse_i18n()
    en, fr = dictionaries["en"], dictionaries["fr"]
    for key in NEW_KEYS:
        assert key in en, key
        assert key in fr, key
        assert fr[key].strip(), key
        assert fr[key] != en[key], key
        assert sorted(PLACEHOLDER.findall(fr[key])) == sorted(PLACEHOLDER.findall(en[key])), key
    assert "$4.99/mo" in en["wfPrice"]
    assert "4,99 $/mois" in fr["wfPrice"]
    assert "200 $ à 1 000 $+" in fr["wfAnchor"]
    assert "moins qu'un café" in fr["wfAnchor"].lower()
    html = read_index()
    used = set(re.findall(r'data-i18n="([^"]+)"', html))
    for key in NEW_KEYS:
        assert key in used, key
    for key in sorted(used):
        assert key in fr, f'data-i18n="{key}" has no French copy'


def test_homepage_weekly_band_does_not_add_new_ga4_trackevent_names():
    html = read_index()
    found = set(re.findall(r'trackEvent\("([a-z_]+)"', html))
    assert found == {
        "run_valuation", "click_ebay_deal", "click_pro_checkout",
        "click_guide_checkout", "click_auth_partner",
    }


# ---------------------------------------------------------------------------
# Legal, sitemap, nav
# ---------------------------------------------------------------------------

def test_terms_and_privacy_cover_weekly_undervalued_finds():
    terms = fetch("/terms").get_data(as_text=True)
    assert "Weekly Undervalued Finds Email Alert" in terms
    assert "$4.99" in terms
    assert "renews automatically" in terms
    # Existing cancellation sentence for Pro / Deals 1K stays intact.
    assert "cancel either subscription at any time" in terms
    assert "1-click unsubscribe" in terms

    privacy = fetch("/privacy").get_data(as_text=True)
    assert "Weekly Undervalued Finds Email Alert" in privacy
    assert "Resend" in privacy
    assert "resend.com" in privacy
    assert "1-click unsubscribe" in privacy


def test_sitemap_and_nav_list_weekly_finds():
    xml = fetch("/sitemap.xml").get_data(as_text=True)
    assert f"{server.SITE_URL}/weekly-finds</loc><lastmod>2026-12-18</lastmod>" in xml
    home = fetch("/").get_data(as_text=True)
    assert 'href="/weekly-finds"' in home
    guide = fetch("/guides").get_data(as_text=True)
    assert 'href="/weekly-finds"' in guide
