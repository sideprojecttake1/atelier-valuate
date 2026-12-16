import hashlib
import hmac
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server


def test_field_guide_download_requires_valid_token():
    c = server.app.test_client()
    r = c.get("/field-guide/download?token=bad.token")
    assert r.status_code == 403


def test_field_guide_success_and_download(monkeypatch):
    monkeypatch.setenv("GUIDE_DOWNLOAD_SECRET", "test-secret-key")
    tok = server._mint_verified_guide_token()
    c = server.app.test_client()
    r_ok = c.get(f"/field-guide/success?token={tok}")
    assert r_ok.status_code == 200
    assert b"Download 2027 Field Guide (PDF)" in r_ok.data

    r_pdf = c.get(f"/field-guide/download?token={tok}")
    assert r_pdf.status_code == 200
    assert r_pdf.mimetype == "application/pdf"
    assert r_pdf.data.startswith(b"%PDF")


def test_stripe_webhook_verifies_signature_and_unlocks_pro(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_123")
    called = {}

    def fake_set_pro(email, flag):
        called["email"] = email
        called["flag"] = flag
        return True

    monkeypatch.setattr(server, "_set_supabase_user_pro", fake_set_pro)
    c = server.app.test_client()

    payload = json.dumps({
        "type": "checkout.session.completed",
        "data": {"object": {"mode": "subscription", "customer_details": {"email": "buyer@example.com"}}},
    }).encode("utf-8")

    bad = c.post("/api/stripe/webhook", data=payload, headers={"Stripe-Signature": "t=1,v1=bad"})
    assert bad.status_code == 400

    ts = int(time.time())
    sig = hmac.new(b"whsec_test_123", f"{ts}.".encode("utf-8") + payload, hashlib.sha256).hexdigest()
    good = c.post("/api/stripe/webhook", data=payload, headers={"Stripe-Signature": f"t={ts},v1={sig}"})
    assert good.status_code == 200
    assert good.get_json()["updated"] is True
    assert called == {"email": "buyer@example.com", "flag": True}
