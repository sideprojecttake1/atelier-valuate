"""Unit tests for the Great Deals liveness filter.

eBay's Browse search index keeps serving listings that have already ended — item
227580637470 was the top card on ateliervaluate.com while its eBay page was the
"Something went wrong on our end" error page — so the pool refresh asks getItem
about the cards it is about to publish and drops the ones that are gone.

Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import time
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


DEAD_ID = "227580637470"


def iso(offset_seconds):
    stamp = datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def deal(item_id=DEAD_ID, url=None, n=0):
    return {
        "title": f"Van Cleef & Arpels Vintage Alhambra 5 Motif listing {n}",
        "price": "$4,649",
        "priceUsd": 4649.0,
        "benchmark": 5600,
        "discountPct": 17,
        "url": url or f"https://www.ebay.com/itm/{item_id}?_skw=Van+Cleef",
        "ebayItemId": f"v1|{item_id}|0",
        "source": "ebay_live",
    }


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text

    def json(self):
        return self._payload


class ItemIdTests(unittest.TestCase):
    def test_restful_id_is_taken_as_is(self):
        self.assertEqual(server._ebay_rest_item_id(deal()), f"v1|{DEAD_ID}|0")

    def test_id_is_recovered_from_the_affiliate_url(self):
        url = f"https://www.ebay.com/itm/{DEAD_ID}?_skw=Van+Cleef&hash=item34f"
        self.assertEqual(server._ebay_rest_item_id({"url": url}), f"v1|{DEAD_ID}|0")

    def test_id_is_recovered_from_a_titled_url(self):
        url = f"https://www.ebay.com/itm/VAN-CLEEF-Vintage-Alhambra-Bracelet/{DEAD_ID}?hash=x"
        self.assertEqual(server._ebay_rest_item_id({"url": url}), f"v1|{DEAD_ID}|0")

    def test_bare_legacy_id_is_wrapped(self):
        self.assertEqual(server._ebay_rest_item_id({"ebayItemId": DEAD_ID}), f"v1|{DEAD_ID}|0")

    def test_no_id_at_all(self):
        self.assertEqual(server._ebay_rest_item_id({"url": "https://www.ebay.com/sch/i.html?_nkw=chanel"}), "")
        self.assertEqual(server._ebay_rest_item_id({}), "")


class VerdictTests(unittest.TestCase):
    def test_live_listing_is_alive(self):
        verdict = server._liveness_verdict(FakeResponse(200, {"itemEndDate": iso(86400), "estimatedAvailabilities": [
            {"estimatedAvailabilityStatus": "IN_STOCK"}
        ], "seller": {"feedbackPercentage": "99.8", "feedbackScore": 82024}}))
        self.assertEqual(verdict[0], "alive")
        self.assertEqual(verdict[1], server.EBAY_LIVENESS_ALIVE_TTL)

    def test_listing_without_seller_block_is_alive(self):
        verdict = server._liveness_verdict(FakeResponse(200, {"itemEndDate": iso(86400)}))
        self.assertEqual(verdict[0], "alive")

    def test_ended_listing_is_dead(self):
        payload = {"itemEndDate": iso(-3600), "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "IN_STOCK"}]}
        verdict = server._liveness_verdict(FakeResponse(200, payload))
        self.assertEqual(verdict[0], "dead")
        self.assertEqual(verdict[2], "ended or out of stock")

    def test_sold_out_listing_is_dead(self):
        payload = {"itemEndDate": iso(86400), "estimatedAvailabilities": [
            {"estimatedAvailabilityStatus": "OUT_OF_STOCK", "estimatedRemainingQuantity": 0}
        ]}
        verdict = server._liveness_verdict(FakeResponse(200, payload))
        self.assertEqual(verdict[0], "dead")
        self.assertEqual(verdict[1], server.EBAY_LIVENESS_STOCK_TTL)

    def test_stale_seller_feedback_is_dead(self):
        # Search said 100.0% for item 227580637470; getItem said 88.9%.
        payload = {
            "itemEndDate": None,
            "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "IN_STOCK"}],
            "seller": {"feedbackPercentage": "88.9", "feedbackScore": 140},
        }
        verdict = server._liveness_verdict(FakeResponse(200, payload))
        self.assertEqual(verdict[0], "dead")
        self.assertEqual(verdict[1], server.EBAY_LIVENESS_SELLER_TTL)
        self.assertIn("88.9", verdict[2])

    def test_seller_at_the_floor_stays(self):
        payload = {
            "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "IN_STOCK"}],
            "seller": {"feedbackPercentage": "98.0", "feedbackScore": 10},
        }
        self.assertEqual(server._liveness_verdict(FakeResponse(200, payload))[0], "alive")

    def test_thin_seller_history_is_dead(self):
        payload = {
            "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "IN_STOCK"}],
            "seller": {"feedbackPercentage": "100.0", "feedbackScore": 4},
        }
        self.assertEqual(server._liveness_verdict(FakeResponse(200, payload))[0], "dead")

    def test_not_found_status_is_dead(self):
        self.assertEqual(server._liveness_verdict(FakeResponse(404))[0], "dead")
        self.assertEqual(server._liveness_verdict(FakeResponse(410))[0], "dead")

    def test_not_found_body_is_dead(self):
        body = '{"errors":[{"errorId":11001,"message":"The item was not found."}]}'
        self.assertEqual(server._liveness_verdict(FakeResponse(400, text=body))[0], "dead")

    def test_throttling_and_server_errors_stay_unknown(self):
        self.assertEqual(server._liveness_verdict(FakeResponse(429, text="rate limited"))[0], "unknown")
        self.assertEqual(server._liveness_verdict(FakeResponse(503, text="unavailable for maintenance"))[0], "unknown")

    def test_unreadable_body_stays_unknown(self):
        broken = FakeResponse(200)
        broken.json = lambda: (_ for _ in ()).throw(ValueError("no json"))
        self.assertEqual(server._liveness_verdict(broken)[0], "unknown")


class LivenessCallTests(unittest.TestCase):
    def setUp(self):
        self._orig_get = server.requests.get
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})
        self.calls = []

    def tearDown(self):
        server.requests.get = self._orig_get
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})

    def stub(self, response_for):
        def fake_get(url, **kwargs):
            self.calls.append(url)
            return response_for(url)
        server.requests.get = fake_get

    def test_restful_id_is_url_encoded(self):
        seen = {}

        def fake_get(url, **kwargs):
            seen["url"] = url
            seen["params"] = kwargs.get("params")
            return FakeResponse(404)

        server.requests.get = fake_get
        server._ebay_item_liveness("token", deal())
        self.assertIn("%7C", seen["url"])
        self.assertIn("buy/browse/v1/item/v1%7C", seen["url"])
        self.assertFalse(seen["params"], msg="the full payload carries the seller feedback the floor needs")

    def test_dead_verdict_is_cached(self):
        self.stub(lambda url: FakeResponse(404))
        self.assertEqual(server._ebay_item_liveness("token", deal()), "dead")
        self.assertEqual(server._ebay_item_liveness("token", deal()), "dead")
        self.assertEqual(len(self.calls), 1, msg="a cached verdict must not call eBay again")

    def test_cache_is_shared_between_a_restful_id_deal_and_a_url_only_deal(self):
        self.stub(lambda url: FakeResponse(404))
        server._ebay_item_liveness("token", deal())
        bare = {"url": f"https://www.ebay.com/itm/{DEAD_ID}"}
        self.assertEqual(server._ebay_item_liveness("token", bare), "dead")
        self.assertEqual(len(self.calls), 1)

    def test_transport_failure_is_unknown_and_not_cached(self):
        def boom(url, **kwargs):
            self.calls.append(url)
            raise server.requests.RequestException("timed out")

        server.requests.get = boom
        self.assertEqual(server._ebay_item_liveness("token", deal()), "unknown")
        self.assertEqual(server._ebay_item_liveness("token", deal()), "unknown")
        self.assertEqual(len(self.calls), 2, msg="an unknown verdict must be retried later")


class FilterTests(unittest.TestCase):
    def setUp(self):
        self._orig_get = server.requests.get
        self._orig_liveness = server._ebay_item_liveness
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})
        self.calls = []

    def tearDown(self):
        server.requests.get = self._orig_get
        server._ebay_item_liveness = self._orig_liveness
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})

    def route(self, dead_ids):
        def fake_get(url, **kwargs):
            self.calls.append(url)
            for dead in dead_ids:
                if dead in url:
                    return FakeResponse(404)
            return FakeResponse(200, {"itemEndDate": iso(86400), "estimatedAvailabilities": [
                {"estimatedAvailabilityStatus": "IN_STOCK"}
            ], "seller": {"feedbackPercentage": "99.5", "feedbackScore": 1200}})
        server.requests.get = fake_get

    def test_dead_listings_are_dropped_and_order_kept(self):
        pool = [deal("111111111111", n=1), deal(DEAD_ID, n=2), deal("333333333333", n=3)]
        self.route({DEAD_ID})
        kept = server._filter_dead_listings("token", pool)
        self.assertEqual([d["url"].split("?")[0] for d in kept], [
            "https://www.ebay.com/itm/111111111111",
            "https://www.ebay.com/itm/333333333333",
        ])

    def test_only_the_dead_one_is_dropped_when_ebay_says_nothing(self):
        pool = [deal("111111111111", n=1), deal("222222222222", n=2)]

        def fake_get(url, **kwargs):
            return FakeResponse(500)

        server.requests.get = fake_get
        self.assertEqual(len(server._filter_dead_listings("token", pool)), 2)

    def test_check_count_is_capped_and_the_rest_are_kept(self):
        pool = [deal(str(100000000000 + i), n=i) for i in range(server.GREAT_DEALS_HEALTH_MAX + 10)]
        self.route(set())
        kept = server._filter_dead_listings("token", pool)
        self.assertEqual(len(self.calls), server.GREAT_DEALS_HEALTH_MAX)
        self.assertEqual(len(kept), len(pool), msg="unchecked cards stay in the pool")

    def test_cached_dead_verdict_drops_the_card_without_a_call(self):
        server._ebay_liveness_cache[DEAD_ID] = ("dead", time.time() + 600, "getItem 404")
        self.route(set())
        kept = server._filter_dead_listings("token", [deal(DEAD_ID)])
        self.assertEqual(kept, [])
        self.assertEqual(self.calls, [])

    def test_expired_verdict_is_checked_again(self):
        server._ebay_liveness_cache[DEAD_ID] = ("dead", time.time() - 1, "getItem 404")
        self.route({DEAD_ID})
        kept = server._filter_dead_listings("token", [deal(DEAD_ID)])
        self.assertEqual(kept, [])
        self.assertEqual(len(self.calls), 1)

    def test_a_past_deadline_keeps_the_cards(self):
        server._ebay_item_liveness = lambda token, d: time.sleep(0.4) or "dead"
        kept = server._filter_dead_listings("token", [deal(), deal(), deal()], deadline=time.time())
        self.assertEqual(len(kept), 3, msg="a slow eBay must not empty the pool")

    def test_exhausted_daily_budget_skips_the_checks(self):
        server._ebay_call_counter.update({
            "day": time.strftime("%Y-%m-%d", time.gmtime()),
            "count": server.EBAY_DAILY_CALL_CEILING,
        })
        self.route({DEAD_ID})
        kept = server._filter_dead_listings("token", [deal(DEAD_ID), deal("222222222222", n=2)])
        self.assertEqual(len(kept), 2)
        self.assertEqual(self.calls, [])

    def test_empty_pool(self):
        self.assertEqual(server._filter_dead_listings("token", []), [])


class IntakeTests(unittest.TestCase):
    def base_item(self, **overrides):
        item = {
            "title": "Van Cleef & Arpels Vintage Alhambra 5 Motif Bracelet Mother of Pearl 18k",
            "price": {"value": "4649", "currency": "USD"},
            "image": {"imageUrl": "https://i.ebayimg.com/x.jpg"},
            "itemWebUrl": f"https://www.ebay.com/itm/{DEAD_ID}",
            "itemId": f"v1|{DEAD_ID}|0",
            "condition": "Pre-owned",
            "seller": {"username": "seller", "feedbackPercentage": "99.5", "feedbackScore": 1200},
        }
        item.update(overrides)
        return item

    def test_ended_summary_never_becomes_a_card(self):
        vca = server._curated_entry_for("Van Cleef Vintage Alhambra")
        self.assertIsNone(server._ebay_item_to_deal(self.base_item(itemEndDate=iso(-60)), 5600, vca))

    def test_live_summary_keeps_its_restful_id(self):
        vca = server._curated_entry_for("Van Cleef Vintage Alhambra")
        converted = server._ebay_item_to_deal(self.base_item(itemEndDate=iso(86400)), 5600, vca)
        self.assertIsNotNone(converted)
        self.assertEqual(converted["ebayItemId"], f"v1|{DEAD_ID}|0")

    def test_missing_item_id_falls_back_to_the_url(self):
        vca = server._curated_entry_for("Van Cleef Vintage Alhambra")
        converted = server._ebay_item_to_deal(self.base_item(), 5600, vca)
        self.assertEqual(converted["ebayItemId"], f"v1|{DEAD_ID}|0")


class BuildGreatDealsTests(unittest.TestCase):
    """The published pool must not carry a listing eBay says is gone."""

    def setUp(self):
        self._orig_search = server._ebay_search
        self._orig_token = server._ebay_access_token
        self._orig_get = server.requests.get
        self._orig_env = {k: os.environ.get(k) for k in ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET")}
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})

        self.dead_id = DEAD_ID
        self.pool = [deal(DEAD_ID, n=1)] + [deal(str(200000000000 + i), n=i) for i in range(2, 8)]

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            if not query:
                return []
            return [dict(d, dealModel=group or "Van Cleef Vintage Alhambra") for d in self.pool]

        server._ebay_search = fake_search

        def fake_get(url, **kwargs):
            if "item_summary" in url:
                return FakeResponse(200, {"itemSummaries": []})
            self.liveness_calls.append(url)
            if self.dead_id in url:
                return FakeResponse(200, {
                    "estimatedAvailabilities": [{"estimatedAvailabilityStatus": "IN_STOCK"}],
                    "seller": {"feedbackPercentage": "88.9", "feedbackScore": 140},
                })
            return FakeResponse(200, {"itemEndDate": iso(86400), "estimatedAvailabilities": [
                {"estimatedAvailabilityStatus": "IN_STOCK"}
            ], "seller": {"feedbackPercentage": "99.5", "feedbackScore": 1200}})

        self.liveness_calls = []
        server.requests.get = fake_get

    def tearDown(self):
        server._ebay_search = self._orig_search
        server._ebay_access_token = self._orig_token
        server.requests.get = self._orig_get
        for key, value in self._orig_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})

    def test_dead_listing_is_not_published(self):
        payload = server.build_great_deals("Van Cleef Vintage Alhambra", None)
        self.assertEqual(payload["source"], "ebay_live")
        urls = [d["url"] for d in payload["deals"]]
        self.assertNotIn(f"https://www.ebay.com/itm/{DEAD_ID}?_skw=Van+Cleef", urls)
        self.assertFalse([u for u in urls if DEAD_ID in u], msg="the dead listing must be gone")
        self.assertEqual(len(payload["deals"]), len(self.pool) - 1, msg="live cards still fill the pool")

    def test_second_build_reuses_the_cached_verdicts(self):
        server.build_great_deals("Van Cleef Vintage Alhambra", None)
        cold_calls = len(self.liveness_calls)
        self.assertGreater(cold_calls, 0)
        server._great_deals_cache.clear()  # force a fresh pool build
        server.build_great_deals("Van Cleef Vintage Alhambra", None)
        self.assertEqual(len(self.liveness_calls), cold_calls, msg="warm rebuild must not re-check eBay")

    def test_curated_fallback_is_untouched(self):
        os.environ.pop("EBAY_CLIENT_ID", None)
        payload = server.build_great_deals("", None)
        self.assertEqual(payload["source"], "curated_benchmark")
        self.assertTrue(payload["deals"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
