"""Deals Under $1K — 15 live eBay listings under $1,000, 1 free / 15 paid.

Free / signed-out visitors get the first deal unlocked and 14 locked
placeholders with no title, image, price or URL in the response. Atelier Pro
and Deals Under $1K pass holders get all 15. Pricing shows $9.99/mo struck
through beside the $1.99/mo Early Bird Sale (code EARLYBIRD).

Run from the repo root:  python3 -m pytest -q
"""

import hashlib
import hmac
import json
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_KEYS = (
    "EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "EBAY_CAMPAIGN_ID",
    "PRO_CHECKOUT_URL", "DEALS_1K_CHECKOUT_URL", "DEALS_1K_EARLY_CHECKOUT_URL",
    "PRO_MEMBER_EMAILS", "SUPABASE_URL", "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY", "ALLOW_EMAIL_PRO_OVERRIDE", "STRIPE_WEBHOOK_SECRET",
)


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    server._deals_1k_cache.clear()
    server._deals_1k_verdict_cache.clear()
    server._pro_user_cache.clear()
    server._pro_verdict_cache.clear()
    server._great_deals_cache.clear()
    server._ebay_liveness_cache.clear()
    server._ebay_token_cache["token"] = ""
    server._ebay_token_cache["expires_at"] = 0.0
    server._ebay_call_counter["day"] = ""
    server._ebay_call_counter["count"] = 0
    monkeypatch.setattr(server, "_supabase_profile_is_pro", lambda user: None)
    monkeypatch.setattr(server, "_supabase_profile_has_deals_1k", lambda user: False)
    yield


def ebay_item(title, price, pct="99.5", score=320, currency="USD", **extra):
    item = {
        "title": title,
        "price": {"value": str(price), "currency": currency},
        "image": {"imageUrl": "https://i.ebayimg.com/images/g/test/s-l1600.jpg"},
        "itemAffiliateWebUrl": "https://www.ebay.com/itm/1234567890?campid=5339279923",
        "itemId": "v1|1234567890|0",
        "condition": "Pre-owned",
        "seller": {"username": "trusted_seller", "feedbackPercentage": pct, "feedbackScore": score},
    }
    item.update(extra)
    return item


def entry(model):
    return next(e for e in server.DEALS_1K_SEARCHES if e["model"] == model)


def make_deal(i, price=None):
    price = price if price is not None else 60 + i * 35
    assert price < 1000
    return {
        "title": f"Live luxury listing {i}",
        "model": "Live model",
        "dealModel": "Live model",
        "category": ("watch", "handbag", "jewelry")[i % 3],
        "price": f"${price:,}",
        "priceUsd": float(price),
        "currency": "USD",
        "image": f"https://i.ebayimg.com/images/g/{i}/s-l1600.jpg",
        "url": f"https://www.ebay.com/itm/{100000 + i}?campid=5339279923",
        "ebayItemId": f"v1|{100000 + i}|0",
        "discountPct": 20 + (i % 30),
        "benchmark": 1500,
        "whyGoodDeal": "seller at 99.5% positive feedback (320 ratings)",
        "condition": "Pre-owned",
        "sellerFeedbackPct": 99.5,
        "sellerFeedbackScore": 320,
        "sellerTier": "top",
        "maxDiscountPct": 75,
        "source": "ebay_live",
    }


class FakeResp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


def sign_in(monkeypatch, email, app_metadata=None):
    monkeypatch.setattr(server, "_supabase_user", lambda token: {
        "id": "user-123",
        "email": email,
        "app_metadata": app_metadata or {},
    })
    return {"Authorization": "Bearer " + "t" * 40}


# ---------------------------------------------------------------------------
# Free vs paid gating
# ---------------------------------------------------------------------------


def test_free_visitor_gets_1_unlocked_and_14_locked_without_leaks():
    client = server.app.test_client()
    resp = client.get("/api/deals/under-1k")
    assert resp.status_code == 200
    assert resp.headers.get("Cache-Control") == "private, no-store"
    payload = resp.get_json()

    assert payload["entitled"] is False
    assert payload["pro"] is False
    assert payload["totalDeals"] == 15
    assert payload["unlockedCount"] == 1
    assert payload["lockedCount"] == 14
    assert payload["freeUnlocked"] == 1
    assert len(payload["deals"]) == 15

    unlocked = payload["deals"][0]
    assert unlocked["title"]
    assert unlocked["price"].startswith("$")
    assert 0 < unlocked["priceUsd"] < 1000
    assert unlocked["discountPct"] >= server.DEALS_1K_MIN_DISCOUNT
    assert unlocked["image"]
    assert unlocked["url"].startswith("https://www.ebay.com/")
    assert "campid=5339279923" in unlocked["url"]

    locked = payload["deals"][1:]
    assert len(locked) == 14
    for stub in locked:
        assert stub == {"locked": True}
    locked_text = json.dumps(locked)
    for forbidden in ("ebay.com", "http", "title", "image", "url", "price"):
        assert forbidden not in locked_text


def test_paid_pro_member_gets_all_15_unlocked_under_1000(monkeypatch):
    monkeypatch.setenv("PRO_MEMBER_EMAILS", "elaine@ateliervaluate.com")
    auth = sign_in(monkeypatch, "elaine@ateliervaluate.com")
    client = server.app.test_client()
    payload = client.get("/api/deals/under-1k", headers=auth).get_json()

    assert payload["entitled"] is True
    assert payload["pro"] is True
    assert payload["proSource"] == "pro_member_email"
    assert payload["unlockedCount"] == 15
    assert payload["lockedCount"] == 0
    deals = payload["deals"]
    assert len(deals) == 15
    assert all(not deal.get("locked") for deal in deals)
    assert all(deal["priceUsd"] < 1000 for deal in deals)
    assert all(deal["discountPct"] >= server.DEALS_1K_MIN_DISCOUNT for deal in deals)
    assert all(deal["url"].startswith("https://www.ebay.com/") for deal in deals)
    assert all(deal["title"] and deal["image"] for deal in deals)


def test_app_metadata_is_pro_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "buyer@example.com", {"is_pro": True})
    client = server.app.test_client()
    payload = client.get("/api/deals/under-1k", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["unlockedCount"] == 15
    assert payload["lockedCount"] == 0
    assert payload["proSource"] == "supabase_app_metadata"


def test_deals_1k_pass_plan_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "passholder@example.com", {"plan": "deals_1k"})
    client = server.app.test_client()
    payload = client.get("/api/deals/under-1k", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False  # it is a 1K pass, not full Atelier Pro
    assert payload["proSource"] == "deals_1k_pass"
    assert payload["unlockedCount"] == 15
    assert payload["lockedCount"] == 0
    assert len(payload["deals"]) == 15


def test_profile_deals_1k_flag_unlocks_all_15(monkeypatch):
    monkeypatch.setattr(server, "_supabase_profile_has_deals_1k", lambda user: True)
    auth = sign_in(monkeypatch, "profile@example.com")
    client = server.app.test_client()
    payload = client.get("/api/deals/under-1k", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["unlockedCount"] == 15
    assert payload["lockedCount"] == 0


def test_unauthenticated_email_header_cannot_unlock(monkeypatch):
    monkeypatch.setenv("PRO_MEMBER_EMAILS", "elaine@ateliervaluate.com")
    client = server.app.test_client()
    payload = client.get(
        "/api/deals/under-1k?email=elaine@ateliervaluate.com",
        headers={"X-Atelier-Email": "elaine@ateliervaluate.com"},
    ).get_json()
    assert payload["entitled"] is False
    assert payload["unlockedCount"] == 1
    assert payload["lockedCount"] == 14


def test_cached_pool_is_gated_per_request(monkeypatch):
    client = server.app.test_client()
    free = client.get("/api/deals/under-1k").get_json()
    assert free["lockedCount"] == 14

    monkeypatch.setenv("PRO_MEMBER_EMAILS", "member@example.com")
    auth = sign_in(monkeypatch, "member@example.com")
    paid = client.get("/api/deals/under-1k", headers=auth).get_json()
    assert paid["lockedCount"] == 0
    assert paid["unlockedCount"] == 15
    assert len(paid["deals"]) == 15
    # Same cached pool was reused, but the free response's unlocked card matches.
    assert paid["deals"][0]["url"] == free["deals"][0]["url"]


# ---------------------------------------------------------------------------
# Pricing / checkout config
# ---------------------------------------------------------------------------


def test_pricing_shows_999_struck_to_199_early_bird():
    client = server.app.test_client()
    payload = client.get("/api/deals/under-1k").get_json()
    pricing = payload["pricing"]
    assert pricing["regularPrice"] == "$9.99/mo"
    assert pricing["earlyBirdPrice"] == "$1.99/mo"
    assert pricing["earlyBirdDiscount"] == "80%"
    assert pricing["promoCode"] == "EARLYBIRD"
    assert pricing["checkoutReady"] is False
    assert pricing["checkoutUrl"].startswith("mailto:hello@ateliervaluate.com")
    assert pricing["paymentNote"] == "Cancel anytime · secure Stripe checkout"


def test_checkout_url_env_and_public_config(monkeypatch):
    monkeypatch.setenv("DEALS_1K_CHECKOUT_URL", "https://buy.stripe.com/test_deals1k")
    client = server.app.test_client()
    cfg = client.get("/api/public-config").get_json()
    assert cfg["deals1kPrice"] == "$9.99/mo"
    assert cfg["deals1kEarlyPrice"] == "$1.99/mo"
    assert cfg["deals1kPromoCode"] == "EARLYBIRD"
    assert cfg["deals1kCheckoutUrl"] == "https://buy.stripe.com/test_deals1k"
    assert cfg["deals1kRegularCheckoutUrl"] == "https://buy.stripe.com/test_deals1k"
    assert cfg["deals1kCheckoutReady"] is True
    assert cfg["deals1kUsesProFallback"] is False

    payload = client.get("/api/deals/under-1k").get_json()
    assert payload["pricing"]["checkoutUrl"] == "https://buy.stripe.com/test_deals1k"
    assert payload["pricing"]["checkoutReady"] is True


def test_dedicated_early_bird_link_takes_priority(monkeypatch):
    monkeypatch.setenv("DEALS_1K_EARLY_CHECKOUT_URL", "https://buy.stripe.com/test_early")
    monkeypatch.setenv("DEALS_1K_CHECKOUT_URL", "https://buy.stripe.com/test_regular")
    client = server.app.test_client()
    cfg = client.get("/api/public-config").get_json()
    assert cfg["deals1kCheckoutUrl"] == "https://buy.stripe.com/test_early"
    assert cfg["deals1kRegularCheckoutUrl"] == "https://buy.stripe.com/test_regular"
    assert cfg["deals1kCheckoutReady"] is True
    assert cfg["deals1kUsesProFallback"] is False


def test_checkout_falls_back_to_pro_checkout_url(monkeypatch):
    monkeypatch.setenv("PRO_CHECKOUT_URL", "https://buy.stripe.com/test_pro12")
    client = server.app.test_client()
    cfg = client.get("/api/public-config").get_json()
    assert cfg["deals1kCheckoutUrl"] == "https://buy.stripe.com/test_pro12"
    assert cfg["deals1kRegularCheckoutUrl"] == "https://buy.stripe.com/test_pro12"
    assert cfg["deals1kCheckoutReady"] is True
    assert cfg["deals1kUsesProFallback"] is True

    payload = client.get("/api/deals/under-1k").get_json()
    assert payload["pricing"]["checkoutUrl"] == "https://buy.stripe.com/test_pro12"
    assert payload["pricing"]["usesProFallback"] is True


def test_bad_checkout_url_is_ignored(monkeypatch):
    monkeypatch.setenv("DEALS_1K_CHECKOUT_URL", "buy.stripe.com/not-a-url")
    monkeypatch.setenv("PRO_CHECKOUT_URL", "mailto:wrong@example.com")
    client = server.app.test_client()
    cfg = client.get("/api/public-config").get_json()
    assert cfg["deals1kCheckoutReady"] is False
    assert cfg["deals1kCheckoutUrl"].startswith("mailto:hello@ateliervaluate.com")


# ---------------------------------------------------------------------------
# Live eBay search + strict quality filters
# ---------------------------------------------------------------------------


def test_strict_item_filters_accept_quality_and_reject_bad_listings():
    tissot = entry("Tissot PRX")
    gucci = entry("Gucci handbag")
    tiffany = entry("Tiffany bracelet")

    good = server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Stainless Steel Watch", 600), tissot)
    assert good is not None
    assert good["priceUsd"] == 600
    assert good["discountPct"] == 20
    assert good["category"] == "watch"

    # Seller feedback floor: 98%+ positive and 10+ ratings.
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600, pct="97.9"), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600, score=9), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600, pct="98.0", score=10), tissot) is not None

    # Strictly under $1,000 USD, above the $50 junk/accessory floor.
    longines = entry("Longines")
    longines_title = "Longines Master Collection automatic steel watch"
    assert server._deals_1k_item_to_deal(
        ebay_item(longines_title, 999.99), longines) is not None
    assert server._deals_1k_item_to_deal(
        ebay_item(longines_title, 1000), longines) is None
    assert server._deals_1k_item_to_deal(
        ebay_item(longines_title, 49), longines) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600, currency="EUR"), tissot) is None

    # Must be a real discount (>=10% below benchmark) and plausible for seller tier.
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 700), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 150), tissot) is None  # 80% off

    # Title rules: replicas, parts, boxes, wrong category.
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Replica Watch", 600), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX watch band 40mm leather", 600), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX watch box only empty box", 600), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Rolex Datejust 36mm steel watch", 600), tissot) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600,
                  itemEndDate="2020-01-01T00:00:00Z"), tissot) is None

    # Handbag category needs a bag noun, not a wallet or belt.
    assert server._deals_1k_item_to_deal(
        ebay_item("Gucci GG Marmont Matelasse Leather Shoulder Bag", 800), gucci) is not None
    assert server._deals_1k_item_to_deal(
        ebay_item("Gucci GG Marmont Leather Wallet", 300), gucci) is None
    assert server._deals_1k_item_to_deal(
        ebay_item("Gucci leather belt black", 300), gucci) is None

    # Jewelry category.
    assert server._deals_1k_item_to_deal(
        ebay_item("Tiffany & Co Return to Tiffany Heart Tag Bracelet", 300), tiffany) is not None
    assert server._deals_1k_item_to_deal(
        ebay_item("Tiffany & Co silver ring", 300), tiffany) is None


def test_ebay_search_uses_strict_filters_and_affiliate_campaign(monkeypatch):
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured["params"] = kwargs["params"]
        captured["headers"] = kwargs["headers"]
        return FakeResp(200, {"itemSummaries": [
            ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 600),
            ebay_item("Tissot PRX Powermatic 80 40mm Blue Dial Watch", 550, pct="92.0"),
        ]})

    monkeypatch.setattr(server.requests, "get", fake_get)
    deals = server._ebay_deals_1k_search("token", "5339279923", entry("Tissot PRX"))
    assert len(deals) == 1
    assert deals[0]["priceUsd"] == 600
    filt = captured["params"]["filter"]
    assert "buyingOptions:{FIXED_PRICE}" in filt
    assert "price:[50..999.99]" in filt
    assert "priceCurrency:USD" in filt
    assert captured["headers"]["X-EBAY-C-ENDUSERCTX"] == "affiliateCampaignId=5339279923"
    assert captured["headers"]["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_US"
    assert captured["params"]["limit"] == str(server.DEALS_1K_FETCH_LIMIT)


def test_live_pool_mixes_categories_and_filters_dead(monkeypatch):
    calls = []

    def fake_search(token, campaign_id, e):
        calls.append(e["model"])
        idx = len(calls)
        return [{
            **make_deal(idx, price=400 + idx),
            "dealModel": e["model"],
            "model": e["model"],
            "category": e["category"],
            "url": f"https://www.ebay.com/itm/{9000 + idx}?campid=5339279923",
        }]

    monkeypatch.setattr(server, "_ebay_deals_1k_search", fake_search)
    monkeypatch.setattr(server, "_filter_dead_listings",
                        lambda token, deals, deadline=None: [d for d in deals if "/itm/9002" not in d["url"]])
    pool = server._deals_1k_live_pool("token", "5339279923")
    assert pool
    assert len(pool) == server.DEALS_1K_MAX_SEARCHES - 1  # one dead listing dropped
    assert all("/itm/9002" not in d["url"] for d in pool)
    # The deck mixes categories: the first three cards cover all three shelves.
    assert {d["category"] for d in pool[:3]} == {"watch", "handbag", "jewelry"}
    # Searches stop at the cap.
    assert len(calls) <= server.DEALS_1K_MAX_SEARCHES


def test_live_build_tops_up_to_15_with_fallback(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "cid")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "secret")
    monkeypatch.setattr(server, "_ebay_access_token", lambda cid, secret: "tok")
    monkeypatch.setattr(server, "_deals_1k_live_pool", lambda token, campaign: [make_deal(i) for i in range(5)])

    pool = server.build_deals_under_1k()
    assert pool["source"] == "ebay_live"
    assert len(pool["deals"]) == 15
    assert all(d["priceUsd"] < 1000 for d in pool["deals"])
    assert sum(1 for d in pool["deals"] if d["source"] == "ebay_live") == 5
    assert sum(1 for d in pool["deals"] if d["source"] == "curated_benchmark") == 10
    assert "Price-capped eBay search cards fill" in pool["note"]


def test_live_build_returns_15_when_ebay_has_more(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "cid")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "secret")
    monkeypatch.setattr(server, "_ebay_access_token", lambda cid, secret: "tok")
    monkeypatch.setattr(server, "_deals_1k_live_pool", lambda token, campaign: [make_deal(i) for i in range(24)])

    pool = server.build_deals_under_1k()
    assert pool["source"] == "ebay_live"
    assert len(pool["deals"]) == 15
    assert all(d["source"] == "ebay_live" for d in pool["deals"])
    assert all(d["priceUsd"] < 1000 for d in pool["deals"])


def test_fallback_pool_is_15_unique_under_1000_and_mixed():
    pool = server.build_deals_under_1k()
    assert pool["source"] == "curated_benchmark"
    deals = pool["deals"]
    assert len(deals) == 15
    assert len({d["url"] for d in deals}) == 15
    assert all(d["priceUsd"] < 1000 for d in deals)
    assert all(d["discountPct"] >= 1 for d in deals)
    assert {d["category"] for d in deals} == {"watch", "handbag", "jewelry"}
    assert all(d["image"].endswith("/static/under-1k-card.svg") for d in deals)
    assert all("campid=5339279923" in d["url"] for d in deals)
    # The endpoint serves the same 15-card pool with the free gate applied.
    payload = server.app.test_client().get("/api/deals/under-1k").get_json()
    assert payload["source"] == "curated_benchmark"
    assert payload["deals"][0]["url"] == deals[0]["url"]
    assert payload["lockedCount"] == 14


def test_fallback_svg_asset_is_served():
    client = server.app.test_client()
    resp = client.get("/static/under-1k-card.svg")
    assert resp.status_code == 200
    assert b"UNDER $1,000" in resp.data


# ---------------------------------------------------------------------------
# Stripe webhook deals_1k metadata branch
# ---------------------------------------------------------------------------


def _post_signed_webhook(client, payload, secret="whsec_test_123"):
    raw = json.dumps(payload).encode("utf-8")
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.".encode("utf-8") + raw, hashlib.sha256).hexdigest()
    return client.post("/api/stripe/webhook", data=raw,
                       headers={"Stripe-Signature": f"t={ts},v1={sig}"})


def test_webhook_deals_1k_metadata_sets_deals_pass(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")
    called = {}
    monkeypatch.setattr(server, "_set_supabase_user_deals_1k",
                        lambda email, flag: called.update(email=email, flag=flag) or True)
    monkeypatch.setattr(server, "_set_supabase_user_pro",
                        lambda email, flag: (_ for _ in ()).throw(AssertionError("pro path used")))
    client = server.app.test_client()
    resp = _post_signed_webhook(client, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "mode": "subscription",
            "customer_details": {"email": "buyer@example.com"},
            "metadata": {"plan": "deals_1k"},
        }},
    })
    assert resp.status_code == 200
    assert resp.get_json()["updated"] is True
    assert called == {"email": "buyer@example.com", "flag": True}


def test_webhook_without_deals_metadata_still_uses_pro(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")
    called = {}
    monkeypatch.setattr(server, "_set_supabase_user_pro",
                        lambda email, flag: called.update(email=email, flag=flag) or True)
    client = server.app.test_client()
    resp = _post_signed_webhook(client, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "mode": "subscription",
            "customer_details": {"email": "pro@example.com"},
        }},
    })
    assert resp.status_code == 200
    assert called == {"email": "pro@example.com", "flag": True}


# ---------------------------------------------------------------------------
# Front end markup checks
# ---------------------------------------------------------------------------


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def test_index_has_deals_under_1k_section_and_paywall_pricing():
    html = read_index()
    assert 'id="under1kSection"' in html
    assert 'id="u1kGrid"' in html
    assert 'id="u1kPaywall"' in html
    assert 'class="u1k-old-price"' in html
    assert "$9.99/mo" in html
    assert "$1.99/mo" in html
    assert "Early Bird Sale" in html
    assert "EARLYBIRD" in html
    assert "→" in html
    assert "/api/deals/under-1k" in html
    assert "buildU1kLockedCard" in html
    assert "Members only" in html
    assert "may earn a commission" in html
    assert "under1kSection" in html and html.index("under1kSection") < html.index("fieldGuide")


def test_index_styles_match_atelier_palette_and_noir():
    html = read_index()
    assert ".u1k-paywall" in html
    assert ".u1k-locked-card" in html
    assert ".u1k-new-price" in html
    assert "Cormorant Garamond" in html
    assert "body.noir .u1k-cta" in html
    assert "body.noir .u1k-lock-overlay" in html
    # Locked cards are blurred and the paywall checkout stays on click_pro_checkout
    assert "filter: blur(7px)" in html
    assert 'source: "under_1k_paywall"' in html
    assert "click_pro_checkout" in html


def test_index_paginates_locked_cards_into_compact_pages():
    html = read_index()
    # A nav bar under the grid, hidden while everything fits on one page.
    assert 'id="u1kPagination"' in html
    assert 'class="gd-pagination u1k-pagination"' in html
    # 14 locked cards -> 3 per page (5 compact pages); 15 unlocked -> 8 per page (2 pages).
    assert "var U1K_LOCKED_PER_PAGE = 3;" in html
    assert "var U1K_UNLOCKED_PER_PAGE = 8;" in html
    assert "Math.ceil(total / u1kPerPage())" in html
    # The one free unlocked deal stays pinned to page 1 instead of being paginated away.
    assert "if (u1kState.page === 1) {" in html
    assert "u1kFreeDeals()" in html
    # Prev/Next plus numbered pills, and the Great Deals pager styles are reused.
    assert "function renderU1kPage(page)" in html
    assert "function goU1kPage(page)" in html
    assert "function renderU1kPagination()" in html
    assert 'nums.className = "gd-page-nums"' in html
    assert '.gd-page-num[aria-current="page"]' in html
    assert 'body.noir .gd-page-num[aria-current="page"]' in html
    # Page labels are localized in all seven dictionaries.
    assert html.count("u1kPageWord:") == 7
