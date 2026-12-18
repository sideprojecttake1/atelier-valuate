"""Japan Deals — 15 live eBay listings located in Japan, 3 free previews.

Free / signed-out visitors get the first three deals unlocked and 12 locked
{"locked": true} stubs with no title, image, price or URL in the response.
Atelier Pro members, Weekly Undervalued Finds subscribers and Japan Deals pass
holders get all 15. The checkout falls back to the live Weekly Finds / Atelier
Pro Stripe links already in public-config, so the page monetizes with no extra
Render environment variables. The /japan-deals page carries the free US
landed-cost estimator, EN + FR page chrome, legal disclosures, nav/footer
links and sitemap entries.

Run from the repo root:  python3 -m pytest tests/test_japan_deals.py -q
"""

import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402
import weekly_alerts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_WEEKLY_URL = "https://buy.stripe.com/14A4gsaae0Yo8PfdYs2kw03"
LIVE_PRO_URL = "https://buy.stripe.com/28EfZa96a9uU4yZ6w02kw00"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML_NS = "http://www.w3.org/1999/xhtml"

ENV_KEYS = (
    "EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "EBAY_CAMPAIGN_ID",
    "PRO_CHECKOUT_URL", "WEEKLY_ALERTS_CHECKOUT_URL", "JAPAN_DEALS_CHECKOUT_URL",
    "PRO_MEMBER_EMAILS", "JAPAN_DEALS_MEMBER_EMAILS", "SUPABASE_URL", "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY", "ALLOW_EMAIL_PRO_OVERRIDE", "WEEKLY_ALERTS_SUBSCRIBERS_FILE",
)

JP_TITLES = {
    "Rolex Datejust watch": "Rolex Datejust 31mm 278274 fluted bezel Jubilee steel watch",
    "Rolex Lady Datejust watch": "Rolex Lady-Datejust 28mm 279174 steel watch",
    "Omega Speedmaster watch": "Omega Speedmaster Professional Moonwatch 3861 hesalite watch",
    "Cartier Panthere watch": "Cartier Panthere Small steel watch",
    "Gucci watch": "Gucci G-Timeless steel watch",
    "Louis Vuitton Neverfull MM bag": "Louis Vuitton Neverfull MM Monogram tote bag with pouch",
    "Chanel Classic Flap Medium bag": "Chanel Classic Flap Medium caviar gold hardware double flap bag",
    "Hermes Kelly 28 bag": "Hermes Kelly 28 Sellier Epsom gold hardware bag",
    "Hermes Birkin 25 bag": "Hermes Birkin 25 Togo gold hardware bag",
    "Gucci bag": "Gucci GG Marmont leather shoulder bag",
    "Cartier Love bracelet": "Cartier Love Bracelet Classic 18k yellow gold size 17",
    "Cartier Juste un Clou bracelet": "Cartier Juste un Clou 18k yellow gold bracelet",
    "Van Cleef Alhambra 5 motif bracelet": "Van Cleef & Arpels Alhambra 5 motif bracelet mother of pearl",
    "Van Cleef Alhambra pendant necklace": "Van Cleef & Arpels Alhambra pendant 18k yellow gold mother of pearl necklace",
    "Cartier ring": "Cartier Love ring 18k yellow gold",
}


@pytest.fixture(autouse=True)
def clean_state(monkeypatch, tmp_path):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WEEKLY_ALERTS_SUBSCRIBERS_FILE", str(tmp_path / "weekly_subs.json"))
    server._japan_deals_cache.clear()
    server._japan_deals_verdict_cache.clear()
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
    monkeypatch.setattr(server, "_supabase_profile_has_japan_deals", lambda user: False)
    monkeypatch.setattr(server, "_weekly_finds_subscriber_active", lambda email: False)
    weekly_alerts.clear_cache()
    yield
    weekly_alerts.clear_cache()


def fetch(path, **kwargs):
    return server.app.test_client().get(path, **kwargs)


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
            for key, value in re.findall(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"', block[offset:end])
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


class FakeResp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


def ebay_item(title, price, pct="99.5", score=420, currency="USD", country="JP", **extra):
    item = {
        "title": title,
        "price": {"value": str(price), "currency": currency},
        "image": {"imageUrl": "https://i.ebayimg.com/images/g/test/s-l1600.jpg"},
        "itemAffiliateWebUrl": "https://www.ebay.com/itm/1234567890?campid=5339279923",
        "itemId": "v1|1234567890|0",
        "condition": "Pre-owned",
        "itemLocation": {"country": country, "postalCode": "100-0001"},
        "seller": {"username": "japan_luxury_shop", "feedbackPercentage": pct, "feedbackScore": score},
        "authenticityGuarantee": True,
    }
    item.update(extra)
    return item


def entry(model):
    return next(e for e in server.JAPAN_DEALS_SEARCHES if e["model"] == model)


def make_deal(i, price=None, **extra):
    price = price if price is not None else 600 + i * 120
    deal = {
        "title": f"Live Japan luxury listing {i}",
        "model": "Live model",
        "dealModel": ("Rolex Datejust 31mm", "Louis Vuitton Neverfull MM", "Cartier Love Bracelet Classic")[i % 3],
        "category": ("watch", "handbag", "jewelry")[i % 3],
        "price": f"${price:,}",
        "priceUsd": float(price),
        "currency": "USD",
        "image": f"https://i.ebayimg.com/images/g/{i}/s-l1600.jpg",
        "url": f"https://www.ebay.com/itm/{200000 + i}?campid=5339279923",
        "ebayItemId": f"v1|{200000 + i}|0",
        "discountPct": 15 + (i % 20),
        "benchmark": 12200,
        "whyGoodDeal": "seller at 99.5% positive feedback (420 ratings)",
        "condition": "Pre-owned",
        "sellerFeedbackPct": 99.5,
        "sellerFeedbackScore": 420,
        "sellerTier": "top",
        "maxDiscountPct": 75,
        "itemLocationCountry": "JP",
        "location": "Japan",
        "authenticityGuarantee": True,
        "sellerName": "japan_luxury_shop",
        "source": "ebay_live",
    }
    deal.update(extra)
    return deal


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

def test_free_visitor_gets_3_unlocked_and_12_locked_without_leaks():
    resp = fetch("/api/deals/japan")
    assert resp.status_code == 200
    assert resp.headers.get("Cache-Control") == "private, no-store"
    payload = resp.get_json()

    assert payload["entitled"] is False
    assert payload["pro"] is False
    assert payload["locationCountry"] == "JP"
    assert payload["totalDeals"] == 15
    assert payload["unlockedCount"] == 3
    assert payload["lockedCount"] == 12
    assert payload["freeUnlocked"] == 3
    assert len(payload["deals"]) == 15

    unlocked = payload["deals"][:3]
    for deal in unlocked:
        assert deal["title"]
        assert deal["price"].startswith("$")
        assert 0 < deal["priceUsd"]
        assert deal["discountPct"] >= 1
        assert deal["image"]
        assert deal["url"].startswith("https://www.ebay.com/")
        assert "campid=5339279923" in deal["url"]
        assert deal["itemLocationCountry"] == "JP"
        assert deal["location"] == "Japan"
    # The three previews cover a watch, a handbag and a jewelry shelf.
    assert {d["category"] for d in unlocked} == {"watch", "handbag", "jewelry"}

    locked = payload["deals"][3:]
    assert len(locked) == 12
    for stub in locked:
        assert stub == {"locked": True}
    locked_text = json.dumps(locked)
    for forbidden in ("ebay.com", "http", "title", "image", "url", "price"):
        assert forbidden not in locked_text


def test_paid_pro_member_gets_all_15_unlocked(monkeypatch):
    monkeypatch.setenv("PRO_MEMBER_EMAILS", "elaine@ateliervaluate.com")
    auth = sign_in(monkeypatch, "elaine@ateliervaluate.com")
    payload = fetch("/api/deals/japan", headers=auth).get_json()

    assert payload["entitled"] is True
    assert payload["pro"] is True
    assert payload["unlockedCount"] == 15
    assert payload["lockedCount"] == 0
    assert payload["proEmail"] == "elaine@ateliervaluate.com"
    assert payload["proSource"] == "pro_member_email"
    assert all("locked" not in d for d in payload["deals"])
    assert all(d["itemLocationCountry"] == "JP" for d in payload["deals"])


def test_app_metadata_is_pro_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "member@example.com", {"is_pro": True})
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is True
    assert payload["proSource"] == "supabase_app_metadata"
    assert payload["lockedCount"] == 0


def test_weekly_finds_plan_metadata_unlocks_without_being_pro(monkeypatch):
    auth = sign_in(monkeypatch, "weekly@example.com", {"plan": "weekly_finds"})
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False
    assert payload["proSource"] == "weekly_finds_pass"
    assert payload["lockedCount"] == 0


def test_japan_deals_plan_flag_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "jp@example.com", {"japan_deals": True})
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False
    assert payload["proSource"] == "japan_deals_pass"
    assert payload["unlockedCount"] == 15


def test_profile_japan_flag_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "profile@example.com")
    monkeypatch.setattr(server, "_supabase_profile_has_japan_deals", lambda user: True)
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["proSource"] == "japan_deals_pass"


def test_active_weekly_finds_subscriber_unlocks_all_15(monkeypatch):
    auth = sign_in(monkeypatch, "subscriber@example.com")
    monkeypatch.setattr(server, "_weekly_finds_subscriber_active", lambda email: email == "subscriber@example.com")
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False
    assert payload["proSource"] == "weekly_finds_pass"
    assert payload["unlockedCount"] == 15


def test_inactive_weekly_subscriber_is_not_entitled(monkeypatch):
    auth = sign_in(monkeypatch, "lapsed@example.com")
    monkeypatch.setattr(server, "_weekly_finds_subscriber_active", lambda email: False)
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is False
    assert payload["lockedCount"] == 12


def test_japan_member_emails_unlock_only_with_a_verified_email(monkeypatch):
    monkeypatch.setenv("JAPAN_DEALS_MEMBER_EMAILS", "vip@example.com")
    # An unauthenticated header or query string is never an entitlement.
    assert fetch("/api/deals/japan", headers={"X-Atelier-Email": "vip@example.com"}).get_json()["entitled"] is False
    assert fetch("/api/deals/japan?email=vip@example.com").get_json()["entitled"] is False
    auth = sign_in(monkeypatch, "vip@example.com")
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False
    assert payload["proSource"] == "japan_deals_member_email"


def test_cached_pool_is_gated_per_request(monkeypatch):
    pool = server.build_japan_deals()
    server._japan_deals_cache["pool"] = (server.time.time() + 600, pool)
    monkeypatch.setenv("PRO_MEMBER_EMAILS", "elaine@ateliervaluate.com")
    auth = sign_in(monkeypatch, "elaine@ateliervaluate.com")

    free = fetch("/api/deals/japan").get_json()
    paid = fetch("/api/deals/japan", headers=auth).get_json()
    assert free["unlockedCount"] == 3 and free["lockedCount"] == 12
    assert paid["unlockedCount"] == 15 and paid["lockedCount"] == 0
    assert paid["deals"][0]["url"] == free["deals"][0]["url"]


# ---------------------------------------------------------------------------
# Checkout: JAPAN_DEALS_CHECKOUT_URL → live Weekly Finds → live Atelier Pro
# ---------------------------------------------------------------------------

def test_checkout_falls_back_to_live_weekly_finds_link(monkeypatch):
    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", LIVE_WEEKLY_URL)
    monkeypatch.setenv("PRO_CHECKOUT_URL", LIVE_PRO_URL)
    payload = fetch("/api/deals/japan").get_json()
    pricing = payload["pricing"]
    assert pricing["checkoutReady"] is True
    assert pricing["checkoutUrl"] == LIVE_WEEKLY_URL
    assert pricing["checkoutSource"] == "weekly_alerts"
    assert pricing["usesWeeklyFallback"] is True
    assert pricing["weeklyPrice"] == "$4.99/mo"
    assert pricing["proPrice"] == "$12/mo"

    cfg = fetch("/api/public-config").get_json()
    assert cfg["japanDealsCheckoutUrl"] == LIVE_WEEKLY_URL
    assert cfg["japanDealsCheckoutReady"] is True
    assert cfg["japanDealsCheckoutSource"] == "weekly_alerts"
    assert cfg["japanDealsWeeklyFallback"] is True
    assert cfg["japanDealsFreeUnlocked"] == 3
    assert cfg["japanDealsTotal"] == 15

    page = fetch("/japan-deals").get_data(as_text=True)
    assert f'href="{LIVE_WEEKLY_URL}"' in page
    assert "Unlock all 15 Japan deals — $4.99/mo" in page
    assert f'href="{LIVE_PRO_URL}"' in page


def test_dedicated_japan_checkout_url_takes_priority(monkeypatch):
    monkeypatch.setenv("JAPAN_DEALS_CHECKOUT_URL", "https://buy.stripe.com/japan_link_123")
    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", LIVE_WEEKLY_URL)
    monkeypatch.setenv("PRO_CHECKOUT_URL", LIVE_PRO_URL)
    pricing = fetch("/api/deals/japan").get_json()["pricing"]
    assert pricing["checkoutUrl"] == "https://buy.stripe.com/japan_link_123"
    assert pricing["checkoutSource"] == "japan"
    assert pricing["usesWeeklyFallback"] is False
    page = fetch("/japan-deals").get_data(as_text=True)
    assert 'href="https://buy.stripe.com/japan_link_123"' in page
    assert "Unlock all 15 Japan deals" in page


def test_checkout_falls_back_to_pro_when_weekly_is_unset(monkeypatch):
    monkeypatch.setenv("PRO_CHECKOUT_URL", LIVE_PRO_URL)
    pricing = fetch("/api/deals/japan").get_json()["pricing"]
    assert pricing["checkoutUrl"] == LIVE_PRO_URL
    assert pricing["checkoutSource"] == "pro"
    assert pricing["usesWeeklyFallback"] is False
    page = fetch("/japan-deals").get_data(as_text=True)
    assert "Unlock all 15 Japan deals — $12/mo" in page


def test_bad_checkout_url_is_ignored_and_page_uses_mailto_fallback(monkeypatch):
    monkeypatch.setenv("JAPAN_DEALS_CHECKOUT_URL", "javascript:alert(1)")
    monkeypatch.setenv("WEEKLY_ALERTS_CHECKOUT_URL", "not-a-url")
    pricing = fetch("/api/deals/japan").get_json()["pricing"]
    assert pricing["checkoutReady"] is False
    assert pricing["checkoutUrl"].startswith("mailto:hello@ateliervaluate.com")
    page = fetch("/japan-deals").get_data(as_text=True)
    assert "mailto:hello@ateliervaluate.com" in page
    assert "javascript:alert" not in page
    assert "Email me the unlock link" in page


# ---------------------------------------------------------------------------
# Live eBay filters: Japan-located, high feedback, strict model match
# ---------------------------------------------------------------------------

def test_item_filter_accepts_quality_japan_listing_and_rejects_bad_ones():
    datejust = entry("Rolex Datejust 31mm")
    title = "Rolex Datejust 31mm 278274 fluted bezel Jubilee steel watch"

    good = server._japan_deals_item_to_deal(ebay_item(title, 9000), datejust)
    assert good is not None
    assert good["priceUsd"] == 9000
    assert good["discountPct"] == 26
    assert good["category"] == "watch"
    assert good["location"] == "Japan"
    assert good["itemLocationCountry"] == "JP"
    assert good["authenticityGuarantee"] is True
    assert good["sellerName"] == "japan_luxury_shop"

    # Japan-located only: the filter asks for JP and the item must confirm it.
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, country="US"), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, country=""), datejust) is None
    assert server._japan_deals_item_to_deal({"title": title, "price": {"value": "9000", "currency": "USD"}}, datejust) is None

    # Reputable, high-feedback sellers: 98%+ positive and 100+ ratings.
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, pct="97.9"), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, score=99), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, pct="98.0", score=100), datejust) is not None

    # Fixed USD only, above the $500 floor, beneath the December 2026 benchmark.
    assert server._japan_deals_item_to_deal(ebay_item(title, 9000, currency="JPY"), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item(title, 400), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item(title, 12200), datejust) is None

    # Title rules: replicas, boxes, parts, wrong model, ended listings.
    assert server._japan_deals_item_to_deal(ebay_item("Rolex Datejust 31mm Replica watch", 9000), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item("Rolex Datejust 31mm watch box only", 9000), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item("Rolex Datejust 31mm watch dial only", 9000), datejust) is None
    assert server._japan_deals_item_to_deal(ebay_item("Omega Speedmaster steel watch", 9000), datejust) is None
    assert server._japan_deals_item_to_deal(
        ebay_item(title, 9000, itemEndDate="2020-01-01T00:00:00Z"), datejust) is None

    # Handbags, jewelry: the bag / bracelet noun is required.
    bag = entry("Louis Vuitton Neverfull MM")
    assert server._japan_deals_item_to_deal(
        ebay_item("Louis Vuitton Neverfull MM Monogram tote bag with pouch", 1300), bag) is not None
    assert server._japan_deals_item_to_deal(
        ebay_item("Louis Vuitton Neverfull MM wallet", 1300), bag) is None
    vca = entry("Van Cleef Alhambra 5-motif bracelet")
    assert server._japan_deals_item_to_deal(
        ebay_item("Van Cleef & Arpels Alhambra 5 motif bracelet mother of pearl", 4200), vca) is not None
    assert server._japan_deals_item_to_deal(
        ebay_item("Van Cleef & Arpels Alhambra 10 motif necklace", 4200), vca) is None
    love = entry("Cartier Love Bracelet Classic")
    assert server._japan_deals_item_to_deal(
        ebay_item("Cartier Love Bracelet Classic 18k yellow gold size 17", 4800), love) is not None
    # A different Love line (the diamond Love Circle) is not the Classic bracelet.
    assert server._japan_deals_item_to_deal(
        ebay_item("Cartier Love Circle 18K Yellow Gold Diamond Bracelet", 2400), love) is None


def test_price_filter_asks_ebay_for_japan_located_fixed_price_usd():
    filt = server._japan_deals_price_filter(1700)
    assert "buyingOptions:{FIXED_PRICE}" in filt
    assert "itemLocationCountry:JP" in filt
    assert "deliveryCountry:US" in filt
    assert "price:[500..1564]" in filt
    assert "priceCurrency:USD" in filt


def test_ebay_search_uses_japan_filters_and_affiliate_campaign(monkeypatch):
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured["params"] = kwargs["params"]
        captured["headers"] = kwargs["headers"]
        return FakeResp(200, {"itemSummaries": [
            ebay_item("Rolex Datejust 31mm 278274 fluted bezel Jubilee steel watch", 9000),
            ebay_item("Rolex Datejust 31mm 278274 fluted bezel Jubilee steel watch", 9000, pct="90.0"),
            ebay_item("Rolex Datejust 31mm 278274 fluted bezel Jubilee steel watch", 9000, country="US"),
        ]})

    monkeypatch.setattr(server.requests, "get", fake_get)
    deals = server._ebay_japan_search("token", "5339279923", entry("Rolex Datejust 31mm"))
    assert len(deals) == 1
    assert deals[0]["priceUsd"] == 9000
    assert deals[0]["itemLocationCountry"] == "JP"
    filt = captured["params"]["filter"]
    assert "itemLocationCountry:JP" in filt and "deliveryCountry:US" in filt
    assert "priceCurrency:USD" in filt
    assert captured["headers"]["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_US"
    assert captured["headers"]["X-EBAY-C-ENDUSERCTX"] == "affiliateCampaignId=5339279923"
    assert captured["params"]["limit"] == str(server.JAPAN_DEALS_FETCH_LIMIT)


def test_priority_key_puts_authenticity_guarantee_and_top_sellers_first():
    plain = make_deal(1, authenticityGuarantee=False, sellerTier="standard", sellerFeedbackScore=200)
    ag = make_deal(2, authenticityGuarantee=True, sellerTier="standard", sellerFeedbackScore=120)
    ag_top = make_deal(3, authenticityGuarantee=True, sellerTier="top", sellerFeedbackScore=900)
    assert sorted([plain, ag, ag_top], key=server._japan_deals_priority_key) == [ag_top, ag, plain]


def test_live_pool_mixes_categories_prioritises_and_filters_dead(monkeypatch):
    calls = []

    def fake_search(token, campaign_id, e):
        calls.append(e["model"])
        idx = len(calls)
        return [make_deal(idx, price=800 + idx * 50, model=e["model"], dealModel=e["model"],
                          category=e["category"], url=f"https://www.ebay.com/itm/{7000 + idx}?campid=5339279923")]

    monkeypatch.setattr(server, "_ebay_japan_search", fake_search)
    monkeypatch.setattr(server, "_filter_dead_listings",
                        lambda token, deals, deadline=None: [d for d in deals if "/itm/7002" not in d["url"]])
    pool = server._japan_deals_live_pool("token", "5339279923")
    assert pool
    assert len(pool) == server.JAPAN_DEALS_MAX_SEARCHES - 1
    assert all("/itm/7002" not in d["url"] for d in pool)
    assert {d["category"] for d in pool[:3]} == {"watch", "handbag", "jewelry"}
    assert len(calls) <= server.JAPAN_DEALS_MAX_SEARCHES


def test_live_build_tops_up_to_15_with_fallback(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "cid")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "secret")
    monkeypatch.setattr(server, "_ebay_access_token", lambda cid, secret: "tok")
    monkeypatch.setattr(server, "_japan_deals_live_pool", lambda token, campaign: [make_deal(i) for i in range(6)])

    pool = server.build_japan_deals()
    assert pool["source"] == "ebay_live"
    assert pool["locationCountry"] == "JP"
    assert len(pool["deals"]) == 15
    assert sum(1 for d in pool["deals"] if d["source"] == "ebay_live") == 6
    assert sum(1 for d in pool["deals"] if d["source"] == "curated_benchmark") == 9
    assert "Japan-located, price-capped eBay search cards fill" in pool["note"]
    assert all(d["itemLocationCountry"] == "JP" for d in pool["deals"])


def test_live_build_returns_15_when_ebay_has_more(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "cid")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "secret")
    monkeypatch.setattr(server, "_ebay_access_token", lambda cid, secret: "tok")
    monkeypatch.setattr(server, "_japan_deals_live_pool", lambda token, campaign: [make_deal(i) for i in range(24)])

    pool = server.build_japan_deals()
    assert pool["source"] == "ebay_live"
    assert len(pool["deals"]) == 15
    assert all(d["source"] == "ebay_live" for d in pool["deals"])


def test_live_ebay_end_to_end_returns_japan_located_deals(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "cid")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "secret")
    monkeypatch.setattr(server, "_ebay_access_token", lambda cid, secret: "tok")
    monkeypatch.setattr(server, "_filter_dead_listings", lambda token, deals, deadline=None: deals)

    benchmarks = {server._ebay_query_text(e["query"]): e["benchmark"] for e in server.JAPAN_DEALS_SEARCHES}
    order = list(benchmarks)

    def fake_get(url, **kwargs):
        q = kwargs["params"]["q"]
        benchmark = benchmarks[q]
        price = int(round(benchmark * 0.8))
        n = order.index(q)
        item = ebay_item(
            JP_TITLES[q], price,
            itemAffiliateWebUrl=f"https://www.ebay.com/itm/{300000 + n}?campid=5339279923",
            itemId=f"v1|{300000 + n}|0",
        )
        return FakeResp(200, {"itemSummaries": [item]})

    monkeypatch.setattr(server.requests, "get", fake_get)
    payload = fetch("/api/deals/japan").get_json()
    assert payload["source"] == "ebay_live"
    assert payload["unlockedCount"] == 3
    assert payload["lockedCount"] == 12
    live = [d for d in payload["deals"] if not d.get("locked")]
    assert len(live) >= 3
    for deal in live:
        assert deal["itemLocationCountry"] == "JP"
        assert deal["location"] == "Japan"
        assert "campid=5339279923" in deal["url"]
        if deal.get("source") == "ebay_live":
            assert deal["authenticityGuarantee"] is True

    monkeypatch.setenv("PRO_MEMBER_EMAILS", "elaine@ateliervaluate.com")
    auth = sign_in(monkeypatch, "elaine@ateliervaluate.com")
    full = fetch("/api/deals/japan", headers=auth).get_json()
    assert full["unlockedCount"] == 15
    live_full = [d for d in full["deals"] if d.get("source") == "ebay_live"]
    assert len(live_full) == 15
    assert all(d["authenticityGuarantee"] is True for d in live_full)
    assert {d["category"] for d in full["deals"]} == {"watch", "handbag", "jewelry"}


def test_fallback_pool_is_15_unique_japan_cards_and_mixed():
    pool = server.build_japan_deals()
    assert pool["source"] == "curated_benchmark"
    deals = pool["deals"]
    assert len(deals) == 15
    assert len({d["url"] for d in deals}) == 15
    assert all(d["itemLocationCountry"] == "JP" for d in deals)
    assert all(d["discountPct"] >= 1 for d in deals)
    assert {d["category"] for d in deals} == {"watch", "handbag", "jewelry"}
    assert all(d["image"].endswith("/static/japan-card.svg") for d in deals)
    for deal in deals:
        assert "campid=5339279923" in deal["url"]
        assert "LH_LocatedIn=1" in deal["url"]
        assert "_salic=104" in deal["url"]
        assert "LH_BIN=1" in deal["url"]
    payload = fetch("/api/deals/japan").get_json()
    assert payload["source"] == "curated_benchmark"
    assert payload["deals"][0]["url"] == deals[0]["url"]
    assert payload["lockedCount"] == 12


def test_static_japan_card_svg_is_served():
    resp = fetch("/static/japan-card.svg")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "<svg" in body and "JAPAN DEALS" in body


# ---------------------------------------------------------------------------
# /japan-deals page: estimator, legal, JSON-LD, EN + FR chrome
# ---------------------------------------------------------------------------

def test_japan_deals_page_renders_estimator_and_disclaimers():
    resp = fetch("/japan-deals")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    # Free estimator hook with the three requested categories.
    assert 'id="landedCost"' in html
    assert 'id="jpEstPrice"' in html
    assert 'data-cat="bag"' in html and 'data-cat="watch"' in html and 'data-cat="jewelry"' in html
    assert "US Landed-Cost Estimator" in html
    assert "4202.21.90" in html and "7113.19" in html and "9102.21" in html
    assert "Informational estimate only" in html
    assert "Section 301" in html and "de minimis" in html
    # Deals grid: 3 free previews promised, 12 locked placeholder tiles SSR.
    assert 'id="jpGrid"' in html
    assert html.count('class="jp-locked-tile"') == 12
    assert "Free preview" in html
    assert "Three preview cards are free" in html
    assert "Three cards are free" in html
    assert "12 more Japan deals are locked" in html
    assert "2 free previews" not in html
    assert "13 more" not in html
    # Legal disclosures: non-affiliation, non-authentication, FTC eBay affiliate, customs.
    assert "not affiliated with, endorsed by, sponsored by" in html
    assert "Not an authentication service" in html
    assert "FTC affiliate disclosure" in html
    assert "eBay Partner Network" in html
    assert "Customs estimate" in html
    # Structured data + canonical + hreflang.
    nodes = ld_nodes(html)
    types = {n.get("@type") for n in nodes}
    assert "BreadcrumbList" in types and "FAQPage" in types
    faq = next(n for n in nodes if n.get("@type") == "FAQPage")
    assert len(faq["mainEntity"]) >= 5
    assert '<link rel="canonical" href="https://ateliervaluate.com/japan-deals">' in html
    assert 'hreflang="en" href="https://ateliervaluate.com/japan-deals"' in html
    assert 'hreflang="fr" href="https://ateliervaluate.com/japan-deals?lang=fr"' in html
    assert 'hreflang="x-default" href="https://ateliervaluate.com/japan-deals"' in html
    # No dark-pattern copy.
    lowered = html.lower()
    for gimmick in ("countdown", "exit-intent", "limited time only", "only 3 left"):
        assert gimmick not in lowered


def test_japan_deals_page_french_chrome_at_lang_fr():
    html = fetch("/japan-deals?lang=fr").get_data(as_text=True)
    assert '<html lang="fr">' in html
    assert "Offres du Japon" in html
    assert "Estimateur de coût rendu aux États-Unis" in html
    assert "Sac en cuir" in html and "Montre" in html and "Joaillerie" in html
    assert "Informations" not in html  # no placeholder text
    assert "pas un service d'authentification" in html.lower()
    assert "Divulgation d'affiliation FTC" in html
    assert "Trois annonces sont offertes" in html
    assert "12 autres offres du Japon sont verrouillées" in html
    assert "2 aperçus gratuits" not in html
    assert "13 autres" not in html
    assert '<link rel="canonical" href="https://ateliervaluate.com/japan-deals?lang=fr">' in html
    # Language toggle keeps both URLs.
    assert 'href="/japan-deals"' in html and 'href="/japan-deals?lang=fr"' in html
    # French FAQ JSON-LD is served too.
    nodes = ld_nodes(html)
    faq = next(n for n in nodes if n.get("@type") == "FAQPage")
    assert any("Offres du Japon" in q["name"] for q in faq["mainEntity"])
    # English chrome is not served on the French page.
    assert "US Landed-Cost Estimator" not in html


def test_japan_deals_text_french_covers_every_english_key():
    en = server.JAPAN_DEALS_TEXT["en"]
    fr = server.JAPAN_DEALS_TEXT["fr"]
    assert sorted(fr) == sorted(en)
    for key, value in fr.items():
        assert value.strip(), key
    # No English copy left behind (prices/names are legitimately distinct).
    leaked = [k for k in en if fr[k] == en[k]]
    assert leaked == [], leaked
    # Placeholders match between the two languages.
    ph = re.compile(r"\{(\w+)\}")
    for key in en:
        assert sorted(ph.findall(en[key])) == sorted(ph.findall(fr[key])), key


def test_japan_deals_page_embeds_customs_model_and_text_for_scripts():
    html = fetch("/japan-deals").get_data(as_text=True)
    assert "jpToggleTheme" in html
    assert "initEstimator" in html
    assert "estimate_japan_landed_cost" in html
    assert "click_japan_deals_checkout" in html
    assert "click_japan_deal_listing" in html
    # The embedded customs JSON keeps the December 2026 duty floors.
    match = re.search(r"var C = (\{.*?\});\n", html, re.S)
    assert match, "customs model JSON missing"
    customs = json.loads(match.group(1))
    assert customs["categories"]["bag"]["dutyPct"] == 10.0
    assert customs["categories"]["watch"]["dutyPct"] == 12.5
    assert customs["categories"]["jewelry"]["dutyLowPct"] == 10.0
    assert customs["categories"]["jewelry"]["dutyHighPct"] == 12.5
    assert customs["carrierFee"] == 17.50
    assert customs["informalMpf"] == 2.77
    assert customs["postalClearance"] == 9.35
    assert customs["deMinimis"] == 0
    for cat in ("bag", "watch", "jewelry"):
        assert customs["categories"][cat]["benchmarks"]


def test_japan_deals_page_faq_jsonld_answers_legal_questions():
    html = fetch("/japan-deals").get_data(as_text=True)
    faq = next(n for n in ld_nodes(html) if n.get("@type") == "FAQPage")
    answers = " ".join(q["acceptedAnswer"]["text"] for q in faq["mainEntity"]).lower()
    assert "authentication" in answers
    assert "commission" in answers
    assert "de minimis" in answers
    assert "itemlocationcountry:jp" in answers


# ---------------------------------------------------------------------------
# Navigation, sitemap, homepage EN/FR parity
# ---------------------------------------------------------------------------

def test_sitemap_lists_japan_deals_with_lastmod_and_french_alternate():
    xml = fetch("/sitemap.xml").get_data(as_text=True)
    root = ET.fromstring(xml)
    locs = {u.find(f"{{{SITEMAP_NS}}}loc").text: u for u in root.findall(f"{{{SITEMAP_NS}}}url")}
    en_loc = "https://ateliervaluate.com/japan-deals"
    fr_loc = "https://ateliervaluate.com/japan-deals?lang=fr"
    assert en_loc in locs and fr_loc in locs
    for loc in (en_loc, fr_loc):
        entry_el = locs[loc]
        assert entry_el.find(f"{{{SITEMAP_NS}}}lastmod").text == "2026-12-18"
        links = {l.attrib["hreflang"]: l.attrib["href"] for l in entry_el.findall(f"{{{XHTML_NS}}}link")}
        assert links == {
            "en": en_loc,
            "fr": fr_loc,
            "x-default": en_loc,
        }


def test_server_rendered_pages_link_japan_deals_in_nav_and_footer():
    for path in ("/guides", "/weekly-finds", "/field-guide", "/about"):
        html = fetch(path).get_data(as_text=True)
        assert 'href="/japan-deals"' in html, path
        assert "Japan Deals" in html, path


def test_french_server_page_chrome_is_translated():
    html = fetch("/japan-deals?lang=fr").get_data(as_text=True)
    assert "Scanner une pièce" in html
    assert "Offres du Japon" in html
    assert "Tous les guides" in html


def test_homepage_links_japan_deals_band_bridge_and_footer():
    html = read_index()
    assert 'id="japanDealsBand"' in html
    assert 'href="/japan-deals"' in html
    assert "3 free · 15 with Weekly Finds" in html
    assert "three free previews" in html
    assert "2 free" not in html
    assert "two free previews" not in html
    assert 'data-i18n="bridgeJapanTitle"' in html
    assert 'data-i18n="jpBandTitle"' in html
    assert 'data-i18n="jpBandPrice"' in html
    assert 'data-i18n="jpBandAnchor"' in html
    assert 'data-i18n="footJapan"' in html
    assert html.index('id="under1kSection"') < html.index('id="japanDealsBand"')
    assert html.index('id="japanDealsBand"') < html.index('id="weeklyFindsBand"')
    lowered = html.lower()
    for gimmick in ("countdown", "exit-intent", "limited time only", "only 3 left"):
        assert gimmick not in lowered


def test_homepage_japan_copy_is_in_english_and_french_with_parity():
    new_keys = (
        "bridgeJapanTitle", "bridgeJapanPrice", "bridgeJapanCopy", "bridgeJapanCta",
        "jpBandEyebrow", "jpBandTitle", "jpBandCopy", "jpBandAnchor",
        "jpBandPrice", "jpBandMeta", "jpBandCta", "jpBandFine", "footJapan",
    )
    dictionaries = parse_i18n()
    en, fr = dictionaries["en"], dictionaries["fr"]
    for key in new_keys:
        assert key in en, key
        assert key in fr, key
        assert fr[key].strip(), key
        assert fr[key] != en[key], key
        assert sorted(re.findall(r"\{(\w+)\}", fr[key])) == sorted(re.findall(r"\{(\w+)\}", en[key])), key
    html = read_index()
    used = set(re.findall(r'data-i18n="([^"]+)"', html))
    for key in new_keys:
        assert key in used, key
    for key in sorted(used):
        assert key in fr, f'data-i18n="{key}" has no French copy'


def test_webhook_weekly_finds_plan_does_not_break_japan_gating(monkeypatch):
    # The Weekly Finds subscriber branch already exists; a Weekly Finds plan
    # metadata on a signed-in user unlocks Japan Deals without making them Pro.
    auth = sign_in(monkeypatch, "reader@example.com", {"plan": "weekly_undervalued_finds"})
    payload = fetch("/api/deals/japan", headers=auth).get_json()
    assert payload["entitled"] is True
    assert payload["pro"] is False
    assert payload["proSource"] == "weekly_finds_pass"
