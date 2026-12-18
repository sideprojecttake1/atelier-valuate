"""Weekly Undervalued Finds Email Alert ($4.99/mo).

Subscriber store, digest builder and Resend delivery for Atelier Valuate's
weekly email. The product is a recurring $4.99/month subscription: every Monday
a subscriber receives the top 12–15 undervalued watches, handbags and jewelry
from the live eBay Browse pool (or the curated benchmark pool when eBay
credentials are absent), showing ask price vs. the Atelier Valuate resale
benchmark and the estimated spread.

Storage: Supabase (table ``weekly_alert_subscribers`` via the service-role key)
when configured, with a local JSON file fallback for development and tests.
Render's free tier wipes local files on redeploy, so Supabase is the durable
store in production.
"""

import base64
import hashlib
import hmac
import html as _html
import json
import logging
import os
import tempfile
import threading
import time
from datetime import datetime, timezone
from urllib.parse import quote, quote_plus

import requests

logger = logging.getLogger("atelier.weekly_alerts")

WEEKLY_ALERTS_PRODUCT_NAME = "Weekly Undervalued Finds Email Alert"
WEEKLY_ALERTS_EMAIL_TITLE = "Atelier Valuate · Weekly Undervalued Finds"
WEEKLY_ALERTS_PRICE = "$4.99/mo"
WEEKLY_ALERTS_PRICE_NUMBER = "4.99"
WEEKLY_ALERTS_FROM = "Atelier Valuate <hello@ateliervaluate.com>"
WEEKLY_ALERTS_FROM_ADDRESS = "hello@ateliervaluate.com"
WEEKLY_ALERTS_REPLY_TO = "hello@ateliervaluate.com"
WEEKLY_ALERTS_SUBJECT_PREFIX = "Atelier Valuate · Weekly Undervalued Finds"
WEEKLY_ALERTS_MIN_ITEMS = 12
WEEKLY_ALERTS_MAX_ITEMS = 15
WEEKLY_ALERTS_POOL_TTL = 30 * 60
WEEKLY_ALERTS_SUBSCRIBERS_FILE_ENV = "WEEKLY_ALERTS_SUBSCRIBERS_FILE"
WEEKLY_ALERTS_TABLE = "weekly_alert_subscribers"
WEEKLY_ALERTS_RESEND_URL = "https://api.resend.com/emails"
WEEKLY_ALERTS_SECRET_ENVS = (
    "WEEKLY_ALERTS_SECRET",
    "CRON_SECRET",
    "STRIPE_WEBHOOK_SECRET",
    "GUIDE_DOWNLOAD_SECRET",
)
WEEKLY_ALERTS_FALLBACK_SECRET = "atelier-weekly-alerts-fallback-secret"
WEEKLY_ALERTS_DEFAULT_CAMPAIGN_ID = "5339279923"

DISCLAIMER_NOT_AUTH = (
    "Atelier Valuate provides automated market-price benchmarks and editorial resale "
    "reference only. It is not an authentication service, does not verify authenticity, "
    "and does not issue certificates, authentication opinions or appraisals. It gives no "
    "warranty and accepts no liability for any buying or selling decision; for "
    "authentication, consult an independent specialist."
)
DISCLAIMER_AFFILIATE = (
    "Atelier Valuate participates in the eBay Partner Network, Sovrn Commerce and other "
    "affiliate programs. We may earn a commission from qualifying purchases made through "
    "links in this email, at no extra cost to you."
)
DISCLAIMER_BENCHMARK = (
    "Ask prices come from live eBay fixed-price listings and are compared with Atelier "
    "Valuate's December 2026 resale benchmarks. Benchmarks are editorial estimates for "
    "research and education, not appraisals, offers or guarantees of value; verify "
    "condition, completeness and authenticity independently before buying."
)

_store_lock = threading.RLock()
_weekly_pool_cache = {"payload": None, "expires_at": 0.0}


def _env_clean(name, default=""):
    return "".join(os.environ.get(name, default).split())


def clear_cache():
    """Drop the short-lived digest pool cache (used by tests and manual refreshes)."""
    _weekly_pool_cache["payload"] = None
    _weekly_pool_cache["expires_at"] = 0.0


# ---------------------------------------------------------------------------
# Subscriber store: Supabase first, local JSON file fallback
# ---------------------------------------------------------------------------

def _normalize_email(value):
    email = str(value or "").strip().lower()
    if not email or "@" not in email or " " in email or "\n" in email or "\r" in email:
        return ""
    local, _, domain = email.partition("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        return ""
    return email


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _store_path():
    configured = os.environ.get(WEEKLY_ALERTS_SUBSCRIBERS_FILE_ENV, "").strip()
    if configured:
        return configured
    return os.path.join(tempfile.gettempdir(), "atelier_valuate_weekly_alerts_subscribers.json")


def _read_local_store():
    path = _store_path()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("subscribers"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"subscribers": {}}


def _write_local_store(data):
    path = _store_path()
    directory = os.path.dirname(path) or "."
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix="weekly-alerts-", suffix=".json", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
    except OSError as err:
        logger.warning("Weekly Alerts: local subscriber store write failed: %s", err)
        return False
    return True


def local_subscribers():
    """Every locally stored subscriber keyed by email (read-only snapshot)."""
    with _store_lock:
        return dict(_read_local_store().get("subscribers") or {})


def _supabase_admin():
    base = _env_clean("SUPABASE_URL").rstrip("/")
    service_key = _env_clean("SUPABASE_SERVICE_ROLE_KEY")
    if not base or not service_key:
        return "", {}
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }
    return f"{base}/rest/v1/{WEEKLY_ALERTS_TABLE}", headers


def _supabase_upsert(row):
    url, headers = _supabase_admin()
    if not url:
        return False
    headers = dict(headers)
    headers["Prefer"] = "resolution=merge-duplicates,return=representation"
    try:
        resp = requests.post(
            url,
            headers=headers,
            params={"on_conflict": "email"},
            json=row,
            timeout=10,
        )
        return resp.status_code in (200, 201, 204)
    except requests.RequestException as err:
        logger.warning("Weekly Alerts: Supabase upsert failed: %s", err)
        return False


def _supabase_select(params):
    url, headers = _supabase_admin()
    if not url:
        return None
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=10)
        if resp.status_code != 200:
            return None
        data = resp.json()
        return data if isinstance(data, list) else None
    except (requests.RequestException, ValueError) as err:
        logger.warning("Weekly Alerts: Supabase select failed: %s", err)
        return None


def _supabase_patch(params_filter, payload):
    url, headers = _supabase_admin()
    if not url:
        return False
    try:
        resp = requests.patch(url, headers=headers, params=params_filter, json=payload, timeout=10)
        return resp.status_code in (200, 204)
    except requests.RequestException as err:
        logger.warning("Weekly Alerts: Supabase patch failed: %s", err)
        return False


def record_subscriber(email, active, *, stripe_customer_id="", stripe_subscription_id="",
                      source="stripe_webhook"):
    """Create or update a subscriber's email and active status."""
    email = _normalize_email(email)
    if not email:
        return False
    row = {
        "email": email,
        "active": bool(active),
        "stripe_customer_id": (stripe_customer_id or "").strip(),
        "stripe_subscription_id": (stripe_subscription_id or "").strip(),
        "source": source or "stripe_webhook",
        "updated_at": _now_iso(),
    }
    if _supabase_upsert(row):
        return True
    with _store_lock:
        data = _read_local_store()
        subscribers = data.setdefault("subscribers", {})
        existing = subscribers.get(email) if isinstance(subscribers.get(email), dict) else {}
        merged = dict(existing)
        merged.update({k: v for k, v in row.items() if v not in ("", None) or k in ("active", "email")})
        merged.setdefault("created_at", _now_iso())
        merged["active"] = bool(active)
        merged["updated_at"] = row["updated_at"]
        subscribers[email] = merged
        return _write_local_store(data)


def get_subscriber(email):
    """The stored record for one email, or None."""
    email = _normalize_email(email)
    if not email:
        return None
    rows = _supabase_select({"email": f"eq.{email}", "select": "*"})
    if rows:
        return rows[0]
    with _store_lock:
        row = (_read_local_store().get("subscribers") or {}).get(email)
        return dict(row) if isinstance(row, dict) else None


def active_subscribers():
    """Every subscriber whose status is active, newest first."""
    rows = _supabase_select(
        {"active": "eq.true", "select": "email,active,stripe_customer_id,stripe_subscription_id,updated_at"}
    )
    if rows is not None:
        cleaned = [r for r in rows if _normalize_email(r.get("email"))]
    else:
        with _store_lock:
            cleaned = [
                dict(row) for row in (_read_local_store().get("subscribers") or {}).values()
                if isinstance(row, dict) and row.get("active") and _normalize_email(row.get("email"))
            ]
    cleaned.sort(key=lambda r: str(r.get("updated_at") or ""), reverse=True)
    return cleaned


def set_inactive_by_stripe(*, stripe_subscription_id="", stripe_customer_id=""):
    """Deactivate the subscriber matching a Stripe subscription or customer id."""
    sub_id = (stripe_subscription_id or "").strip()
    cust_id = (stripe_customer_id or "").strip()
    if not sub_id and not cust_id:
        return False
    payload = {"active": False, "updated_at": _now_iso()}
    updated = False
    if sub_id:
        updated = _supabase_patch({"stripe_subscription_id": f"eq.{sub_id}"}, payload) or updated
    if cust_id:
        updated = _supabase_patch({"stripe_customer_id": f"eq.{cust_id}"}, payload) or updated
    with _store_lock:
        data = _read_local_store()
        subscribers = data.get("subscribers") or {}
        local_changed = False
        for record in subscribers.values():
            if not isinstance(record, dict):
                continue
            if (sub_id and str(record.get("stripe_subscription_id") or "") == sub_id) or (
                cust_id and str(record.get("stripe_customer_id") or "") == cust_id
            ):
                record["active"] = False
                record["updated_at"] = payload["updated_at"]
                local_changed = True
                updated = True
        if local_changed:
            _write_local_store(data)
    return updated


# ---------------------------------------------------------------------------
# Signed 1-click unsubscribe tokens
# ---------------------------------------------------------------------------

def _signing_secret():
    for name in WEEKLY_ALERTS_SECRET_ENVS:
        value = _env_clean(name)
        if value:
            return value
    return WEEKLY_ALERTS_FALLBACK_SECRET


def _token_signature(email):
    message = ("unsubscribe:" + email).encode("utf-8")
    return hmac.new(_signing_secret().encode("utf-8"), message, hashlib.sha256).hexdigest()[:32]


def sign_unsubscribe_token(email):
    email = _normalize_email(email)
    if not email:
        return ""
    payload = base64.urlsafe_b64encode(email.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{payload}.{_token_signature(email)}"


def verify_unsubscribe_token(token):
    """The signed email for a valid token, else an empty string."""
    token = str(token or "").strip()
    if not token or "." not in token:
        return ""
    payload, sig = token.rsplit(".", 1)
    padding = "=" * (-len(payload) % 4)
    try:
        email = base64.urlsafe_b64decode(payload + padding).decode("utf-8")
    except Exception:  # noqa: BLE001 - malformed token is just invalid
        return ""
    email = _normalize_email(email)
    if not email:
        return ""
    if not hmac.compare_digest(_token_signature(email), sig):
        return ""
    return email


def _site_url():
    import server  # lazy: server imports this module at startup
    return (getattr(server, "SITE_URL", "") or "https://ateliervaluate.com").rstrip("/")


def build_unsubscribe_url(email):
    token = sign_unsubscribe_token(email)
    if not token:
        return ""
    return f"{_site_url()}/api/alerts/unsubscribe?token={quote(token, safe='')}"


# ---------------------------------------------------------------------------
# Deal selection: live eBay pool first, curated benchmark pool fallback
# ---------------------------------------------------------------------------

def _parse_price(deal):
    try:
        value = float(deal.get("priceUsd"))
        if value > 0:
            return round(value, 2)
    except (TypeError, ValueError):
        pass
    raw = str(deal.get("price") or "").replace("$", "").replace(",", "").strip()
    try:
        value = float(raw)
        return round(value, 2) if value > 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def _ensure_affiliate_url(url, campaign_id):
    url = str(url or "").strip()
    if not url.startswith(("http://", "https://")):
        return ""
    if "campid=" in url:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}campid={campaign_id}"


def _get_pool(pool=None, use_cache=True):
    """The deal payload to select from: passed pool, live/curated builder, or cache."""
    if pool is not None:
        return pool
    now = time.time()
    if use_cache and _weekly_pool_cache["payload"] and _weekly_pool_cache["expires_at"] > now:
        return _weekly_pool_cache["payload"]

    import server
    payload = None
    cached = getattr(server, "_deals_1k_cache", {}).get("pool")
    if cached and cached[0] > now:
        payload = cached[1]
    if payload is None:
        try:
            payload = server.build_deals_under_1k()
        except Exception as err:  # noqa: BLE001 - any feed failure falls back
            logger.warning("Weekly Alerts: deal pool unavailable: %s", err)
            payload = None
    if not payload or not payload.get("deals"):
        try:
            campaign_id = server.ebay_config()[2]
            payload = {
                "source": "curated_benchmark",
                "deals": server._deals_1k_fallback_deals(campaign_id),
                "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        except Exception as err:  # noqa: BLE001
            logger.warning("Weekly Alerts: curated fallback unavailable: %s", err)
            payload = {"source": "curated_benchmark", "deals": []}
    _weekly_pool_cache["payload"] = payload
    _weekly_pool_cache["expires_at"] = now + WEEKLY_ALERTS_POOL_TTL
    return payload


def select_finds(pool=None, limit=WEEKLY_ALERTS_MAX_ITEMS):
    """Top undervalued finds (12–15) ranked by discount, with spread math.

    Each returned find carries ``priceUsd``, ``benchmark``, ``spreadUsd`` and
    ``discountPct`` (estimated spread = resale benchmark − ask price), plus an
    eBay Partner link with campaign ``5339279923``.
    """
    import server
    payload = _get_pool(pool)
    deals = payload.get("deals") if isinstance(payload, dict) else payload
    deals = deals if isinstance(deals, list) else []
    source = payload.get("source") if isinstance(payload, dict) else "ebay_live"
    try:
        campaign_id = server.ebay_config()[2] or WEEKLY_ALERTS_DEFAULT_CAMPAIGN_ID
    except Exception:  # noqa: BLE001
        campaign_id = WEEKLY_ALERTS_DEFAULT_CAMPAIGN_ID

    finds = []
    seen_urls = set()
    for deal in deals:
        if not isinstance(deal, dict) or deal.get("locked"):
            continue
        price_usd = _parse_price(deal)
        try:
            benchmark = float(deal.get("benchmark") or 0)
        except (TypeError, ValueError):
            benchmark = 0.0
        if price_usd <= 0 or benchmark <= price_usd or not benchmark:
            continue
        url = _ensure_affiliate_url(deal.get("url") or deal.get("itemWebUrl") or "", campaign_id)
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        spread_usd = round(benchmark - price_usd, 2)
        discount_pct = int(round((1 - price_usd / benchmark) * 100))
        if discount_pct <= 0:
            continue
        category = str(deal.get("category") or "").strip().lower() or "luxury"
        model = str(deal.get("dealModel") or deal.get("model") or "").strip()
        title = str(deal.get("title") or model or "Luxury find").strip()
        try:
            feedback_pct = deal.get("sellerFeedbackPct")
            feedback_pct = float(feedback_pct) if feedback_pct is not None else None
        except (TypeError, ValueError):
            feedback_pct = None
        try:
            feedback_score = int(deal.get("sellerFeedbackScore")) if deal.get("sellerFeedbackScore") is not None else None
        except (TypeError, ValueError):
            feedback_score = None
        finds.append({
            "title": title,
            "model": model or title,
            "category": category,
            "priceUsd": price_usd,
            "priceLabel": _money(price_usd),
            "benchmark": round(benchmark, 2),
            "benchmarkLabel": _money(benchmark),
            "spreadUsd": spread_usd,
            "spreadLabel": _money(spread_usd),
            "discountPct": discount_pct,
            "url": url,
            "image": str(deal.get("image") or "").strip(),
            "condition": str(deal.get("condition") or "").strip(),
            "sellerFeedbackPct": feedback_pct,
            "sellerFeedbackScore": feedback_score,
            "whyGoodDeal": str(deal.get("whyGoodDeal") or "").strip(),
            "source": str(deal.get("source") or source or "ebay_live"),
            "campaignId": campaign_id,
        })

    finds.sort(key=lambda f: (f["discountPct"], f["spreadUsd"]), reverse=True)
    return finds[: max(1, int(limit or WEEKLY_ALERTS_MAX_ITEMS))], source


def _money(amount):
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return "—"
    if abs(value - round(value)) < 0.005:
        return f"${int(round(value)):,}"
    return f"${value:,.2f}"


# ---------------------------------------------------------------------------
# Email rendering
# ---------------------------------------------------------------------------

def _format_date(stamp):
    if isinstance(stamp, str) and stamp:
        return stamp
    dt = stamp if isinstance(stamp, datetime) else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return f"{dt.strftime('%A, %B')} {dt.day}, {dt.year}"


def _category_label(category):
    cat = str(category or "").strip().lower()
    if cat in ("watch", "watches"):
        return "Watch"
    if cat in ("handbag", "handbags", "bag"):
        return "Handbag"
    if cat in ("jewelry", "jewellery", "jewels"):
        return "Jewelry"
    return "Luxury find"


def _item_meta_line(find):
    bits = []
    if find.get("sellerFeedbackPct") is not None:
        try:
            score = find.get("sellerFeedbackScore")
            score_txt = f" ({score:,} ratings)" if isinstance(score, int) else ""
            bits.append(f"Seller {float(find['sellerFeedbackPct']):.1f}% positive{score_txt}")
        except (TypeError, ValueError):
            pass
    elif find.get("source") == "curated_benchmark":
        bits.append("Curated benchmark pick · fixed-price eBay search below the cap")
    if find.get("condition"):
        bits.append(str(find["condition"]))
    if find.get("source") == "ebay_live":
        bits.append("Live eBay listing")
    return " · ".join(bits) or "eBay fixed-price listing"


def _subject_for(finds):
    top = max((f["discountPct"] for f in finds), default=0)
    count = len(finds) or WEEKLY_ALERTS_MIN_ITEMS
    return (
        f"{WEEKLY_ALERTS_SUBJECT_PREFIX} — {count} finds, up to {top}% below "
        "the resale benchmark"
    )


def _email_card_inner(finds, *, date_line, unsubscribe_url="", preview=False):
    esc = _html.escape
    rows = []
    for index, find in enumerate(finds, start=1):
        title = esc(find["title"])
        url = esc(find["url"], quote=True)
        meta_line = esc(_item_meta_line(find))
        rows.append(f"""
        <tr>
          <td style="padding:16px 26px 14px;border-top:1px solid #E5DDD2;">
            <div style="font-size:10px;letter-spacing:0.14em;text-transform:uppercase;color:#A67C52;font-weight:bold;">
              No. {index:02d} &nbsp;·&nbsp; {esc(_category_label(find['category']))}
            </div>
            <div style="font-family:Georgia,'Times New Roman',serif;font-size:18px;line-height:1.3;font-weight:bold;margin:5px 0 3px;color:#161412;">
              <a href="{url}" target="_blank" rel="sponsored noopener" style="color:#161412;text-decoration:none;">{title}</a>
            </div>
            <div style="font-size:12px;line-height:1.4;color:#6F685F;margin:0 0 10px;">{esc(find['model'])}</div>
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;margin:0 0 10px;">
              <tr>
                <td style="padding:0 8px 0 0;vertical-align:top;">
                  <div style="font-size:9px;letter-spacing:0.12em;text-transform:uppercase;color:#6F685F;">Ask price</div>
                  <div style="font-family:Georgia,'Times New Roman',serif;font-size:20px;line-height:1.2;color:#161412;">{esc(find['priceLabel'])}</div>
                </td>
                <td style="padding:0 8px;vertical-align:top;">
                  <div style="font-size:9px;letter-spacing:0.12em;text-transform:uppercase;color:#6F685F;">Resale benchmark</div>
                  <div style="font-family:Georgia,'Times New Roman',serif;font-size:20px;line-height:1.2;color:#161412;">{esc(find['benchmarkLabel'])}</div>
                </td>
                <td style="padding:0 0 0 8px;vertical-align:top;">
                  <div style="font-size:9px;letter-spacing:0.12em;text-transform:uppercase;color:#6F685F;">Est. spread</div>
                  <div style="font-family:Georgia,'Times New Roman',serif;font-size:20px;line-height:1.2;color:#A67C52;font-weight:bold;">{esc(find['spreadLabel'])} <span style="font-size:12px;font-family:Arial,sans-serif;">({find['discountPct']}% below)</span></div>
                </td>
              </tr>
            </table>
            <div style="font-size:11.5px;line-height:1.45;color:#6F685F;margin:0 0 10px;">{meta_line}</div>
            <a href="{url}" target="_blank" rel="sponsored noopener" style="display:inline-block;padding:9px 16px;border-radius:999px;background:#161412;color:#FAF7F2;text-decoration:none;font-family:Arial,Helvetica,sans-serif;font-size:11px;font-weight:bold;letter-spacing:0.08em;text-transform:uppercase;">View listing on eBay &rarr;</a>
          </td>
        </tr>""")

    if preview:
        unsub_block = (
            '<p style="margin:10px 0 0;">Every subscriber receives a signed '
            '<strong>1-click unsubscribe link</strong> in every email and can cancel '
            'the $4.99/mo subscription anytime at '
            '<a href="mailto:hello@ateliervaluate.com" style="color:#A67C52;">hello@ateliervaluate.com</a>.</p>'
        )
    else:
        safe_unsub = esc(unsubscribe_url, quote=True)
        unsub_block = (
            '<p style="margin:10px 0 0;">You are receiving this email because you subscribed to '
            'Weekly Undervalued Finds ($4.99/mo). '
            f'<a href="{safe_unsub}" style="color:#A67C52;font-weight:bold;">Unsubscribe in one click</a> '
            '&nbsp;·&nbsp; or cancel anytime at '
            '<a href="mailto:hello@ateliervaluate.com" style="color:#A67C52;">hello@ateliervaluate.com</a>.</p>'
        )

    body_rows = ''.join(rows) if rows else (
        '<tr><td style="padding:24px 26px;font-size:14px;color:#6F685F;">No live listings met the '
        'benchmark filter this week. The curated benchmark pool returns next Monday.</td></tr>'
    )
    return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:640px;background:#FFFFFF;border:1px solid #E5DDD2;border-radius:14px;overflow:hidden;">
          <tr>
            <td style="padding:28px 26px 18px;background:#FAF7F2;border-bottom:1px solid #E5DDD2;">
              <div style="font-family:Arial,Helvetica,sans-serif;font-size:10px;letter-spacing:0.2em;text-transform:uppercase;color:#A67C52;font-weight:bold;">Atelier Valuate</div>
              <h2 style="font-family:Georgia,'Times New Roman',serif;font-size:30px;line-height:1.12;font-weight:normal;margin:10px 0 6px;color:#161412;">Weekly Undervalued Finds</h2>
              <div style="font-family:Arial,Helvetica,sans-serif;font-size:11.5px;letter-spacing:0.04em;color:#6F685F;">{esc(date_line)} &nbsp;·&nbsp; {len(finds)} undervalued luxury finds</div>
              <p style="font-size:14px;line-height:1.6;color:#3A352E;margin:14px 0 0;">
                Every Monday morning: the top {len(finds)} undervalued watches, handbags and jewelry from Atelier Valuate's live eBay feed,
                filtered for strict model match and sellers at 98%+ positive feedback — each shown with its ask price, resale benchmark
                and estimated spread.
              </p>
            </td>
          </tr>
          {body_rows}
          <tr>
            <td style="padding:22px 26px 26px;background:#FAF7F2;border-top:1px solid #E5DDD2;">
              <div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;line-height:1.58;color:#6F685F;">
                <p style="margin:0 0 8px;"><strong style="color:#161412;">Not an authentication service.</strong> {esc(DISCLAIMER_NOT_AUTH)}</p>
                <p style="margin:0 0 8px;"><strong style="color:#161412;">Price benchmarks, not appraisals.</strong> {esc(DISCLAIMER_BENCHMARK)}</p>
                <p style="margin:0 0 8px;"><strong style="color:#161412;">Affiliate disclosure:</strong> {esc(DISCLAIMER_AFFILIATE)}</p>
                {unsub_block}
              </div>
            </td>
          </tr>
        </table>"""


def render_preview_card(finds, *, date_line=None):
    """The email card alone (no <html> wrapper) for the /weekly-finds preview."""
    return _email_card_inner(
        finds, date_line=date_line or _format_date(None), unsubscribe_url="", preview=True
    )


def render_email_html(finds, *, date_line, unsubscribe_url="", preview=False):
    esc = _html.escape
    card = _email_card_inner(finds, date_line=date_line, unsubscribe_url=unsubscribe_url, preview=preview)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(WEEKLY_ALERTS_EMAIL_TITLE)}</title>
</head>
<body style="margin:0;padding:0;background:#FAF7F2;color:#161412;font-family:Georgia,'Times New Roman',serif;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;">{len(finds)} luxury watches, handbags and jewelry priced below the Atelier Valuate resale benchmark this Monday.</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#FAF7F2;">
    <tr>
      <td align="center" style="padding:24px 12px;">
        {card}
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_email_text(finds, *, date_line, unsubscribe_url="", preview=False):
    lines = [
        WEEKLY_ALERTS_EMAIL_TITLE,
        date_line,
        "",
        f"Every Monday: the top {len(finds)} undervalued watches, handbags and jewelry from",
        "Atelier Valuate's live eBay feed — strict model match, 98%+ seller feedback,",
        "ask price vs. the December 2026 resale benchmark and estimated spread.",
        "",
    ]
    if not finds:
        lines.append("No live listings met the benchmark filter this week.")
        lines.append("")
    for index, find in enumerate(finds, start=1):
        lines.append(
            f"{index}. {find['title']} ({_category_label(find['category'])})"
        )
        lines.append(
            f"   Ask {find['priceLabel']} vs. benchmark {find['benchmarkLabel']} "
            f"— est. spread {find['spreadLabel']} ({find['discountPct']}% below)"
        )
        lines.append(f"   {_item_meta_line(find)}")
        lines.append(f"   View listing on eBay: {find['url']}")
        lines.append("")
    lines.append("—")
    lines.append(f"Not an authentication service. {DISCLAIMER_NOT_AUTH}")
    lines.append(f"Price benchmarks, not appraisals. {DISCLAIMER_BENCHMARK}")
    lines.append(f"Affiliate disclosure: {DISCLAIMER_AFFILIATE}")
    if preview:
        lines.append(
            "Every subscriber receives a signed 1-click unsubscribe link in every email "
            "and can cancel the $4.99/mo subscription anytime at hello@ateliervaluate.com."
        )
    else:
        lines.append(
            "You are receiving this email because you subscribed to Weekly Undervalued Finds ($4.99/mo)."
        )
        lines.append(f"Unsubscribe in one click: {unsubscribe_url}")
        lines.append("Or cancel anytime at hello@ateliervaluate.com.")
    return "\n".join(lines)


def build_digest(pool=None, *, preview=False, subscriber_email="", unsubscribe_url=None,
                 generated_at=None, limit=WEEKLY_ALERTS_MAX_ITEMS):
    """Build the weekly email for one subscriber (or a public preview)."""
    finds, source = select_finds(pool=pool, limit=limit)
    date_line = _format_date(generated_at)
    unsub = unsubscribe_url
    if not preview and not unsub and subscriber_email:
        unsub = build_unsubscribe_url(subscriber_email)
    return {
        "subject": _subject_for(finds),
        "title": WEEKLY_ALERTS_EMAIL_TITLE,
        "html": render_email_html(finds, date_line=date_line, unsubscribe_url=unsub or "", preview=preview),
        "text": render_email_text(finds, date_line=date_line, unsubscribe_url=unsub or "", preview=preview),
        "previewCard": render_preview_card(finds, date_line=date_line),
        "finds": finds,
        "dealCount": len(finds),
        "source": source,
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "unsubscribeUrl": unsub or "",
    }


# ---------------------------------------------------------------------------
# Resend delivery
# ---------------------------------------------------------------------------

def send_email(to_email, digest):
    """Send one rendered digest to one address through Resend's HTTP API."""
    api_key = _env_clean("RESEND_API_KEY")
    if not api_key:
        return False, "RESEND_API_KEY not configured"
    to_email = _normalize_email(to_email)
    if not to_email:
        return False, "invalid recipient email"
    headers = {}
    if digest.get("unsubscribeUrl"):
        headers = {
            "List-Unsubscribe": f"<{digest['unsubscribeUrl']}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        }
    payload = {
        "from": WEEKLY_ALERTS_FROM,
        "to": [to_email],
        "reply_to": WEEKLY_ALERTS_REPLY_TO,
        "subject": digest.get("subject") or WEEKLY_ALERTS_SUBJECT_PREFIX,
        "html": digest.get("html") or "",
        "text": digest.get("text") or "",
    }
    if headers:
        payload["headers"] = headers
    try:
        resp = requests.post(
            WEEKLY_ALERTS_RESEND_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=20,
        )
    except requests.RequestException as err:
        logger.warning("Weekly Alerts: Resend request failed: %s", err)
        return False, "Resend request failed"
    if resp.status_code in (200, 201, 202):
        return True, ""
    logger.warning("Weekly Alerts: Resend returned %s", resp.status_code)
    return False, f"Resend returned {resp.status_code}"


def run_weekly_send(*, dry_run=False, pool=None, generated_at=None):
    """Send this week's digest to every active subscriber (or preview with dry_run)."""
    subscribers = active_subscribers()
    if dry_run:
        digest = build_digest(
            pool=pool,
            preview=not subscribers,
            subscriber_email=(subscribers[0].get("email") if subscribers else ""),
            generated_at=generated_at,
        )
        return {
            "ok": True,
            "dryRun": True,
            "subscribers": len(subscribers),
            "sent": 0,
            "failed": 0,
            "deals": digest["dealCount"],
            "source": digest["source"],
            "subject": digest["subject"],
            "unsubscribeUrl": digest.get("unsubscribeUrl") or "",
        }
    if not subscribers:
        digest = build_digest(pool=pool, preview=True, generated_at=generated_at)
        return {
            "ok": True,
            "dryRun": False,
            "subscribers": 0,
            "sent": 0,
            "failed": 0,
            "deals": digest["dealCount"],
            "source": digest["source"],
            "subject": digest["subject"],
        }
    if not _env_clean("RESEND_API_KEY"):
        return {
            "ok": False,
            "error": "RESEND_API_KEY not configured",
            "dryRun": False,
            "subscribers": len(subscribers),
            "sent": 0,
            "failed": 0,
        }

    # Build the finds once, then personalise the unsubscribe link per recipient.
    finds, source = select_finds(pool=pool)
    date_line = _format_date(generated_at)
    subject = _subject_for(finds)
    sent = 0
    failed = 0
    errors = []
    for sub in subscribers:
        email = _normalize_email(sub.get("email"))
        if not email:
            continue
        unsub = build_unsubscribe_url(email)
        digest = {
            "subject": subject,
            "html": render_email_html(finds, date_line=date_line, unsubscribe_url=unsub, preview=False),
            "text": render_email_text(finds, date_line=date_line, unsubscribe_url=unsub, preview=False),
            "unsubscribeUrl": unsub,
        }
        ok, err = send_email(email, digest)
        if ok:
            sent += 1
        else:
            failed += 1
            if err and len(errors) < 5:
                errors.append({"email": email, "error": err})
    summary = {
        "ok": failed == 0,
        "dryRun": False,
        "subscribers": len(subscribers),
        "sent": sent,
        "failed": failed,
        "deals": len(finds),
        "source": source,
        "subject": subject,
    }
    if errors:
        summary["errors"] = errors
    return summary
