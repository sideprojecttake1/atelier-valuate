"""OpenAI model migration: GPT-4o / GPT-4o mini -> gpt-6-luna (2027-01-14).

GPT-4o and GPT-4o mini retire from the OpenAI API on 2027-01-14; OpenAI's
recommended replacement is `gpt-6-luna`. On Chat Completions that model
rejects `max_tokens`, and its default reasoning effort rejects `temperature`,
so the request must use `max_completion_tokens` and `reasoning_effort: "none"`.

Run from the repo root:

    python3 -m pytest tests/test_openai_model_migration.py -q
"""

import io
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ENV_KEYS = (
    "OPENAI_API_KEY", "SCANNER_CREDITS_FILE", "SUPABASE_URL",
    "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY",
)


@pytest.fixture()
def credits(tmp_path, monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("SCANNER_CREDITS_FILE", str(tmp_path / "scanner_credits.json"))
    server._rate_windows.clear()
    server._pro_user_cache.clear()
    server._pro_verdict_cache.clear()
    return tmp_path


class _Resp:
    ok = True
    status_code = 200
    text = ""

    def __init__(self, content):
        self._content = content

    def json(self):
        return {"choices": [{"message": {"content": self._content, "refusal": None}}]}


VALID_APPRAISAL = json.dumps({
    "brand": "Rolex",
    "model": "Datejust",
    "likely_year": "2019–2022",
    "confidence": "High",
    "avg_retail_price": "$10,000",
    "avg_resale_price": "$8,200",
    "recommended_sell_price": "$8,400",
    "resale_notes": "Fluted bezel.",
    "inspectPoints": ["Check the rehaut engraving.", "Compare the dial layout."],
    "alternatives": [],
})


def _scan(client):
    return client.post(
        "/api/scan",
        data={"image": (io.BytesIO(b"fake-image-bytes"), "photo.jpg")},
        content_type="multipart/form-data",
    )


def test_scan_calls_gpt6_luna_with_supported_parameters(credits, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = server.app.test_client()
    client.get("/api/scan/status")
    calls = []

    def fake_post(url, **kwargs):
        calls.append(kwargs.get("json") or {})
        return _Resp(VALID_APPRAISAL)

    monkeypatch.setattr(server.requests, "post", fake_post)
    res = _scan(client)
    assert res.status_code == 200
    assert len(calls) == 1
    payload = calls[0]
    assert payload["model"] == "gpt-6-luna"
    assert payload["reasoning_effort"] == "none"
    assert payload["max_completion_tokens"] == 1000
    assert "max_tokens" not in payload
    assert payload["temperature"] == 0.1
    assert payload["response_format"] == {"type": "json_object"}


def test_empty_content_retry_also_uses_gpt6_luna(credits, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = server.app.test_client()
    client.get("/api/scan/status")
    calls = []

    def fake_post(url, **kwargs):
        calls.append(kwargs.get("json") or {})
        if len(calls) == 1:
            return _Resp(None)
        return _Resp(VALID_APPRAISAL)

    monkeypatch.setattr(server.requests, "post", fake_post)
    res = _scan(client)
    assert res.status_code == 200
    assert [c["model"] for c in calls] == ["gpt-6-luna", "gpt-6-luna"]
    assert [c["messages"][0]["content"][1]["image_url"]["detail"] for c in calls] == ["high", "auto"]
    for c in calls:
        assert c["reasoning_effort"] == "none"
        assert "max_tokens" not in c
