"""Scanner credits & the 1-Year Early-Bird Sale.

Free tier: 5 live photo scans per visitor (the 3 static samples stay free and
unlimited), tracked by a signed HTTP-only `av_scan_token` cookie plus a
server-side `scanner_credits` record. Signing in with a verified Supabase
account adds +2 bonus free scans. Past the allowance (the 6th scan):
  - 10-Scan Pack: $4.99 one-time (regular $9.99), "1-Year Early Bird · 50% OFF"
  - Atelier Pro Year 1: $6/mo (regular $12/mo) — Unlimited scans + Vault + ...

Covers: free-scan decrement, 402 paywall, Pro bypass, signed-in bonus,
failed-valuation no-charge, Stripe scan_pack webhook crediting, Pro webhook
activation, checkout URL env/fallbacks, public-config fields, and the pill /
paywall markup in index.html.

Run from the repo root:

    python3 -m pytest tests/test_scanner_credits.py -q
"""

import hashlib
import hmac
import io
import json
import os
import re
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ENV_KEYS = (
    "OPENAI_API_KEY", "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY",
    "PRO_MEMBER_EMAILS", "PRO_CHECKOUT_URL", "ALLOW_EMAIL_PRO_OVERRIDE",
    "SCAN_PACK_CHECKOUT_URL", "PRO_EARLY_BIRD_CHECKOUT_URL", "STRIPE_WEBHOOK_SECRET",
    "STRIPE_SECRET_KEY", "SCAN_TOKEN_SECRET", "GUIDE_DOWNLOAD_SECRET",
    "WEEKLY_ALERTS_SECRET", "CRON_SECRET", "SCANNER_CREDITS_FILE",
)


@pytest.fixture()
def credits(tmp_path, monkeypatch):
    """Isolated scanner_credits store + clean env for every test."""
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("SCANNER_CREDITS_FILE", str(tmp_path / "scanner_credits.json"))
    server._pro_user_cache.clear()
    server._pro_verdict_cache.clear()
    server._rate_windows.clear()
    return tmp_path


def _client():
    return server.app.test_client()


def _scan(client, headers=None, environ=None):
    payload = {"image": (io.BytesIO(b"fake-image-bytes"), "photo.jpg")}
    return client.post(
        "/api/scan", data=payload, content_type="multipart/form-data",
        headers=headers or {},
    )


def _sign_in(monkeypatch, email, app_metadata=None):
    """A verified Supabase token whose server-controlled claims the test sets."""
    monkeypatch.setattr(server, "_supabase_profile_is_pro", lambda user: None)
    monkeypatch.setattr(server, "_supabase_user", lambda token: {
        "id": "user-test",
        "email": email,
        "app_metadata": app_metadata or {},
    })
    return {"Authorization": "Bearer " + "t" * 40}


def _webhook_payload(event_type, obj):
    return json.dumps({"type": event_type, "data": {"object": obj}}).encode("utf-8")


def _post_webhook(client, payload, secret="whsec_test_scanner"):
    ts = int(time.time())
    sig = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + payload,
                   hashlib.sha256).hexdigest()
    return client.post("/api/stripe/webhook", data=payload,
                       headers={"Stripe-Signature": f"t={ts},v1={sig}"})


# ---------------------------------------------------------------------------
# Status endpoint & signed HTTP-only cookie
# ---------------------------------------------------------------------------

def test_status_issues_signed_httponly_cookie_and_reports_free_scans(credits):
    client = _client()
    res = client.get("/api/scan/status")
    assert res.status_code == 200
    data = res.get_json()
    assert data["freeRemaining"] == 5
    assert data["freeGranted"] == 5
    assert data["paidCredits"] == 0
    assert data["totalRemaining"] == 5
    assert data["isPro"] is False
    assert data["bonusUnlocked"] is False
    assert data["scanCheckoutRef"]

    cookies = res.headers.getlist("Set-Cookie")
    token_cookie = next((c for c in cookies if c.startswith("av_scan_token=")), "")
    assert token_cookie, cookies
    lowered = token_cookie.lower()
    assert "httponly" in lowered
    assert "samesite=lax" in lowered
    assert "path=/" in lowered

    # A second status call reuses the cookie instead of minting a new token.
    again = client.get("/api/scan/status")
    assert again.status_code == 200
    assert not any(c.startswith("av_scan_token=") for c in again.headers.getlist("Set-Cookie"))
    assert again.get_json()["freeRemaining"] == 5


def test_tampered_scan_token_is_replaced_not_trusted(credits):
    client = _client()
    first = client.get("/api/scan/status")
    assert first.status_code == 200
    raw = first.headers.getlist("Set-Cookie")[0].split(";")[0].split("=", 1)[1]
    token, _, sig = raw.rpartition(".")
    forged = token + "." + ("0" * len(sig))
    client.set_cookie("av_scan_token", forged)
    res = client.get("/api/scan/status")
    assert res.status_code == 200
    assert any(c.startswith("av_scan_token=") for c in res.headers.getlist("Set-Cookie"))
    assert res.get_json()["freeRemaining"] == 5


def test_scan_status_reports_cookie_backed_balance(credits):
    client = _client()
    client.get("/api/scan/status")
    _scan(client)
    data = client.get("/api/scan/status").get_json()
    assert data["freeRemaining"] == 4
    assert data["totalRemaining"] == 4
    assert data["freeUsed"] == 1
    assert data["freeGranted"] == 5


# ---------------------------------------------------------------------------
# Free-scan decrement + 402 paywall
# ---------------------------------------------------------------------------

def test_five_free_scans_decrement_then_402_paywall(credits, monkeypatch):
    monkeypatch.setenv("SCAN_PACK_CHECKOUT_URL", "https://buy.stripe.com/scanpack499")
    monkeypatch.setenv("PRO_EARLY_BIRD_CHECKOUT_URL", "https://buy.stripe.com/proyear1_6")
    client = _client()
    assert client.get("/api/scan/status").get_json()["freeRemaining"] == 5

    for expected in range(4, -1, -1):
        res = _scan(client)
        assert res.status_code == 200
        data = res.get_json()
        assert data["demo"] is True
        assert data["freeRemaining"] == expected
        assert data["isPro"] is False
        assert data["scanStatus"]["freeRemaining"] == expected

    # The 6th scan is refused with the paywall (402).
    blocked = _scan(client)
    assert blocked.status_code == 402
    payload = blocked.get_json()
    assert payload["code"] == "scan_credits_exhausted"
    assert payload["freeRemaining"] == 0
    assert payload["totalRemaining"] == 0
    assert payload["isPro"] is False
    assert payload["scanPackCheckoutUrl"] == "https://buy.stripe.com/scanpack499"
    assert payload["proEarlyBirdCheckoutUrl"] == "https://buy.stripe.com/proyear1_6"
    assert payload["scanPackPrice"] == "$4.99"
    assert payload["scanPackRegPrice"] == "$9.99"
    assert payload["proEarlyBirdPrice"] == "$6/mo"
    assert payload["proEarlyBirdRegPrice"] == "$12/mo"
    assert payload["scanPackCredits"] == 10

    # Exhausted scans are refused before any OpenAI call and do not decrement.
    status = client.get("/api/scan/status").get_json()
    assert status["totalRemaining"] == 0


def test_failed_valuation_does_not_consume_a_credit(credits, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = _client()
    client.get("/api/scan/status")

    class Bad:
        ok = False
        status_code = 401
        text = '{"error":{"message":"bad key"}}'

    monkeypatch.setattr(server.requests, "post", lambda url, **kw: Bad())
    res = _scan(client)
    assert res.status_code == 502
    assert client.get("/api/scan/status").get_json()["freeRemaining"] == 5


def test_unreadable_model_output_does_not_consume_a_credit(credits, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = _client()
    client.get("/api/scan/status")

    class Garbage:
        ok = True
        status_code = 200
        text = ""

        def json(self):
            return {"choices": [{"message": {"content": "Sorry, not JSON."}}]}

    monkeypatch.setattr(server.requests, "post", lambda url, **kw: Garbage())
    res = _scan(client)
    assert res.status_code == 422
    assert client.get("/api/scan/status").get_json()["freeRemaining"] == 5


# ---------------------------------------------------------------------------
# Signed-in +2 bonus free scans
# ---------------------------------------------------------------------------

def test_signed_in_user_gets_two_bonus_free_scans(credits, monkeypatch):
    client = _client()
    auth = _sign_in(monkeypatch, "free-reader@example.com")
    status = client.get("/api/scan/status", headers=auth).get_json()
    assert status["bonusUnlocked"] is True
    assert status["freeGranted"] == 7
    assert status["freeRemaining"] == 7

    for expected in range(6, -1, -1):
        res = _scan(client, headers=auth)
        assert res.status_code == 200
        assert res.get_json()["freeRemaining"] == expected
    blocked = _scan(client, headers=auth)
    assert blocked.status_code == 402


def test_anonymous_progress_carries_into_signed_in_bonus(credits, monkeypatch):
    client = _client()
    _scan(client)
    _scan(client)
    assert client.get("/api/scan/status").get_json()["freeRemaining"] == 3

    auth = _sign_in(monkeypatch, "reader@example.com")
    status = client.get("/api/scan/status", headers=auth).get_json()
    assert status["bonusUnlocked"] is True
    assert status["freeGranted"] == 7
    assert status["freeUsed"] == 2
    assert status["freeRemaining"] == 5


# ---------------------------------------------------------------------------
# Pro bypass
# ---------------------------------------------------------------------------

def test_pro_from_supabase_app_metadata_bypasses_the_allowance(credits, monkeypatch):
    client = _client()
    auth = _sign_in(monkeypatch, "pro@example.com", app_metadata={"is_pro": True, "plan": "pro"})
    for _ in range(5):
        res = _scan(client, headers=auth)
        assert res.status_code == 200
        data = res.get_json()
        assert data["isPro"] is True
        assert data["totalRemaining"] == 7  # 5 free + 2 signed-in bonus, never decremented for Pro
    status = client.get("/api/scan/status", headers=auth).get_json()
    assert status["isPro"] is True
    assert status["paidCredits"] == 0


def test_pro_from_scanner_credits_store_bypasses_the_allowance(credits, monkeypatch):
    # The Stripe webhook activated Pro for the email; Supabase metadata is empty.
    assert server.scanner_record_pro("year1@example.com", True, source="stripe_webhook")
    client = _client()
    auth = _sign_in(monkeypatch, "year1@example.com")
    status = client.get("/api/scan/status", headers=auth).get_json()
    assert status["isPro"] is True
    for _ in range(4):
        assert _scan(client, headers=auth).status_code == 200


def test_pro_status_endpoint_uses_scanner_credits_pro(credits, monkeypatch):
    monkeypatch.setattr(server, "_supabase_profile_is_pro", lambda user: None)
    server.scanner_record_pro("vip@example.com", True)
    # /api/pro-status uses the same pro_status resolver as scanning and deals.
    monkeypatch.setattr(server, "_supabase_user", lambda token: {
        "id": "u1", "email": "vip@example.com", "app_metadata": {},
    })
    res = _client().get("/api/pro-status", headers={"Authorization": "Bearer " + "t" * 40})
    payload = res.get_json()
    assert payload["pro"] is True
    assert payload["proSource"] == "scanner_credits"


# ---------------------------------------------------------------------------
# Stripe webhook: scan_pack crediting (+10) and Pro activation
# ---------------------------------------------------------------------------

def test_stripe_scan_pack_webhook_credits_ten_scans_to_email(credits, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_scanner")
    client = _client()
    payload = _webhook_payload("checkout.session.completed", {
        "mode": "payment",
        "amount_total": 499,
        "currency": "usd",
        "customer_details": {"email": "pack-buyer@example.com"},
        "metadata": {"plan": "scan_pack"},
    })
    res = _post_webhook(client, payload)
    assert res.status_code == 200
    body = res.get_json()
    assert body["updated"] is True
    assert body["plan"] == "scan_pack"

    record = server._scanner_load("email:pack-buyer@example.com")
    assert record["paid_credits"] == 10
    assert record["is_pro"] is False


def test_stripe_scan_pack_webhook_matches_499_cents_without_metadata(credits, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_scanner")
    client = _client()
    payload = _webhook_payload("checkout.session.completed", {
        "mode": "payment",
        "amount_total": 499,
        "currency": "usd",
        "customer_details": {"email": "no-meta@example.com"},
    })
    res = _post_webhook(client, payload)
    assert res.status_code == 200
    assert res.get_json()["plan"] == "scan_pack"
    assert server._scanner_load("email:no-meta@example.com")["paid_credits"] == 10


def test_stripe_scan_pack_webhook_credits_the_browser_record_by_reference(credits, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_scanner")
    client = _client()
    ref = client.get("/api/scan/status").get_json()["scanCheckoutRef"]
    # Use all 5 free scans so the purchased credits are what remains.
    for _ in range(5):
        assert _scan(client).status_code == 200
    assert _scan(client).status_code == 402

    payload = _webhook_payload("checkout.session.completed", {
        "mode": "payment",
        "amount_total": 499,
        "currency": "usd",
        "client_reference_id": ref,
        "metadata": {},
    })
    res = _post_webhook(client, payload)
    assert res.status_code == 200 and res.get_json()["updated"] is True

    status = client.get("/api/scan/status").get_json()
    assert status["paidCredits"] == 10
    assert status["totalRemaining"] == 10

    # The next scan spends a paid credit and succeeds.
    sixth = _scan(client)
    assert sixth.status_code == 200
    assert sixth.get_json()["paidCredits"] == 9


def test_stripe_scan_pack_ignores_other_one_time_amounts(credits, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_scanner")
    client = _client()
    payload = _webhook_payload("checkout.session.completed", {
        "mode": "payment",
        "amount_total": 1900,
        "currency": "usd",
        "customer_details": {"email": "guide-buyer@example.com"},
        "metadata": {"plan": "field_guide"},
    })
    res = _post_webhook(client, payload)
    assert res.status_code == 200
    assert server._scanner_load("email:guide-buyer@example.com") is None


def test_stripe_pro_subscription_webhook_activates_and_cancels_pro(credits, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_scanner")
    called = {}

    def fake_set_pro(email, flag):
        called["email"] = email
        called["flag"] = flag
        return True

    monkeypatch.setattr(server, "_set_supabase_user_pro", fake_set_pro)
    client = _client()

    completed = _webhook_payload("checkout.session.completed", {
        "mode": "subscription",
        "customer": "cus_123",
        "subscription": "sub_123",
        "customer_details": {"email": "pro-year1@example.com"},
        "metadata": {"plan": "pro"},
    })
    res = _post_webhook(client, completed)
    assert res.status_code == 200
    assert res.get_json()["updated"] is True
    assert called == {"email": "pro-year1@example.com", "flag": True}
    record = server._scanner_load("email:pro-year1@example.com")
    assert record["is_pro"] is True
    assert record["stripe_subscription_id"] == "sub_123"
    assert record["stripe_customer_id"] == "cus_123"

    deleted = _webhook_payload("customer.subscription.deleted", {
        "id": "sub_123",
        "customer": "cus_123",
        "status": "canceled",
        "customer_email": "pro-year1@example.com",
        "metadata": {"plan": "pro"},
    })
    res = _post_webhook(client, deleted)
    assert res.status_code == 200
    assert res.get_json()["updated"] is True
    assert server._scanner_load("email:pro-year1@example.com")["is_pro"] is False


# ---------------------------------------------------------------------------
# Checkout URLs & public-config
# ---------------------------------------------------------------------------

def test_checkout_url_env_and_fallbacks(credits, monkeypatch):
    assert server.scan_pack_checkout_href().startswith("mailto:hello@ateliervaluate.com")
    assert server.pro_early_bird_checkout_href().startswith("mailto:hello@ateliervaluate.com")

    monkeypatch.setenv("PRO_CHECKOUT_URL", "https://buy.stripe.com/pro12")
    assert server.scan_pack_checkout_href() == "https://buy.stripe.com/pro12"
    assert server.pro_early_bird_checkout_href() == "https://buy.stripe.com/pro12"
    assert server.scan_pack_checkout_source() == "pro"
    assert server.pro_early_bird_checkout_source() == "pro"

    monkeypatch.setenv("SCAN_PACK_CHECKOUT_URL", "https://buy.stripe.com/scanpack")
    monkeypatch.setenv("PRO_EARLY_BIRD_CHECKOUT_URL", "https://buy.stripe.com/proyear1")
    assert server.scan_pack_checkout_href() == "https://buy.stripe.com/scanpack"
    assert server.pro_early_bird_checkout_href() == "https://buy.stripe.com/proyear1"
    assert server.scan_pack_checkout_source() == "scan_pack"
    assert server.pro_early_bird_checkout_source() == "pro_early_bird"

    # Non-http values are rejected, never rendered into an href.
    monkeypatch.setenv("SCAN_PACK_CHECKOUT_URL", "javascript:alert(1)")
    assert server.scan_pack_checkout_url() == ""


def test_public_config_exposes_early_bird_prices_links_and_scan_status(credits, monkeypatch):
    monkeypatch.setenv("SCAN_PACK_CHECKOUT_URL", "https://buy.stripe.com/scanpack")
    monkeypatch.setenv("PRO_EARLY_BIRD_CHECKOUT_URL", "https://buy.stripe.com/proyear1")
    client = _client()
    cfg = client.get("/api/public-config").get_json()
    assert cfg["scanPackPrice"] == "$4.99"
    assert cfg["scanPackRegPrice"] == "$9.99"
    assert cfg["proEarlyBirdPrice"] == "$6/mo"
    assert cfg["proEarlyBirdRegPrice"] == "$12/mo"
    assert cfg["scanPackCredits"] == 10
    assert cfg["scanPackCheckoutUrl"] == "https://buy.stripe.com/scanpack"
    assert cfg["scanPackCheckoutReady"] is True
    assert cfg["proEarlyBirdCheckoutUrl"] == "https://buy.stripe.com/proyear1"
    assert cfg["proEarlyBirdCheckoutReady"] is True
    assert cfg["freeScans"] == 5
    assert cfg["bonusScans"] == 2
    for key in ("freeRemaining", "paidCredits", "totalRemaining", "isPro", "bonusUnlocked"):
        assert key in cfg, key
    assert cfg["freeRemaining"] == 5
    assert cfg["isPro"] is False


# ---------------------------------------------------------------------------
# Frontend: pill, paywall modal, strikethrough anchors, seven languages
# ---------------------------------------------------------------------------

def _read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def test_homepage_shows_scan_pill_and_early_bird_paywall():
    html = _read_index()
    assert 'id="scanCreditsPill"' in html
    assert 'id="scanCreditsText"' in html
    assert 'data-i18n="scanTopup"' in html
    assert 'id="scanPaywall"' in html
    assert 'id="scanPackCta"' in html and 'id="scanProCta"' in html

    # Strikethrough anchors: $9.99 → $4.99 (10 scans) and $12/mo → $6/mo (Year 1 Pro)
    modal = html[html.index('id="scanPaywall"'):]
    modal = modal[: modal.index("initScanCredits();") if "initScanCredits();" in modal else len(modal)]
    assert "<s id=\"pwPackReg\">$9.99</s>" in modal
    assert '<strong id="pwPackPrice">$4.99</strong>' in modal
    assert "<s id=\"pwProReg\">$12/mo</s>" in modal
    assert '<strong id="pwProPrice">$6/mo</strong>' in modal
    assert 'data-i18n="scanModalEyebrow"' in modal

    # The browser's bootstrap copy carries the 5-scan free allowance.
    assert 'id="scanCreditsText">5 free scans left<' in html
    assert "freeRemaining: 5" in html and "freeGranted: 5" in html
    assert "10 free scans" not in html
    assert "3 free scans" not in html


def test_terms_and_privacy_state_five_free_scans():
    client = _client()
    privacy = client.get("/privacy").get_data(as_text=True)
    terms = client.get("/terms").get_data(as_text=True)
    assert "your 5 free scans (plus 2 bonus free scans when you sign in)" in privacy
    assert "every visitor gets 5 free live photo scans (signing in adds 2 bonus free scans)" in terms
    assert "10 free scans" not in privacy
    assert "10 free live photo scans" not in terms
    assert "3 free scans" not in privacy
    assert "3 free live photo scans" not in terms


def test_frontend_calls_scan_status_with_auth_and_handles_402():
    html = _read_index()
    assert 'fetch("/api/scan/status"' in html
    assert 'code === "scan_credits_exhausted"' in html
    assert "openScanPaywall()" in html
    assert "applyScanCredits(data.scanStatus || data)" in html
    # The scan carry the verified Supabase token so the +2 bonus follows sign-in.
    scan_block = html[html.index("scanBtn.addEventListener(\"click\""):]
    scan_block = scan_block[: scan_block.index("/* ── Great Deals")]
    assert "gdAuthHeaders()" in scan_block
    # Checkout links carry the browser's scan record reference for webhook credit.
    assert 'url.searchParams.set("client_reference_id"' in html


def test_new_scan_keys_ship_in_all_seven_languages():
    html = _read_index()
    start = html.index("const I18N = {")
    block = html[start:html.index("\n};", start)]
    entry = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')
    starts = {m.group(1): m.start() for m in re.finditer(r"\n  (en|es|zh|fr|ja|ko|ar): \{", block)}
    ordered = sorted(starts.items(), key=lambda item: item[1])
    dictionaries = {}
    for position, (lang, offset) in enumerate(ordered):
        end = ordered[position + 1][1] if position + 1 < len(ordered) else len(block)
        dictionaries[lang] = dict(entry.findall(block[offset:end]))
    new_keys = (
        "scanPillPro", "scanPillFree", "scanPillOne", "scanPillPaid", "scanPillMixed",
        "scanPillNone", "scanTopup", "scanBonusHint", "scanBonusApplied",
        "scanModalEyebrow", "scanModalTitle", "scanModalSub", "scanOfferBadge",
        "scanPackName", "scanPackOnce", "scanPackCopy", "scanPackCta", "scanPackNote",
        "scanProName", "scanProCopy", "scanProPer", "scanProCta", "scanProNote",
        "scanOfferRecommended", "scanBonusTitle", "scanBonusCta", "scanModalFine",
        "scanExhaustedMsg",
    )
    for lang in ("en", "es", "zh", "fr", "ja", "ko", "ar"):
        for key in new_keys:
            assert key in dictionaries[lang], f"{lang}.{key} missing"
            assert dictionaries[lang][key].strip(), f"{lang}.{key} empty"
        assert dictionaries[lang]["scanPackCta"] != dictionaries["en"]["scanPackCta"] or lang == "en"
