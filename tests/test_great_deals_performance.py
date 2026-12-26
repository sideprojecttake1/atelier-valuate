"""Great Deals loading speed: parallel pool build, stale-while-revalidate and
the /tmp pool snapshot fallback.

Covers the 2026-12-25 performance work in server.py:
  * _mixed_live_response searches every curated model in parallel under one
    wall-clock budget, keeps model/category mixing and GREAT_DEALS_POOL_MAX,
  * /api/great-deals serves a stale pool immediately (stale-while-revalidate)
    and rebuilds it in one background thread per cache key,
  * the default live pool is snapshotted to /tmp and served on a cold miss,
  * startup warm-up is skipped during tests.

Run from the repo root:

    python3 -m pytest tests/test_great_deals_performance.py -q
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


MODELS = [entry["model"] for entry in server.CURATED_DEALS]


def make_deal(tag, model, index, discount=30):
    return {
        "title": f"{model} {tag} listing {index}",
        "dealModel": model,
        "category": server._deal_category(model),
        "price": f"${10000 - index * 100:,}",
        "priceUsd": float(10000 - index * 100),
        "benchmark": 10000,
        "discountPct": discount,
        "sellerTier": "standard",
        "url": f"https://www.ebay.com/itm/{tag}{index}",
        "source": "ebay_live",
    }


def live_payload(tag, count=6, models=None):
    models = models or MODELS
    deals = [make_deal(tag, models[i % len(models)], i, discount=30 - (i % 5)) for i in range(count)]
    return server._deals_response("ebay_live", deals, "camp", "", None, f"{tag} pool")


def wait_until(predicate, timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


class GreatDealsPerfHarness(unittest.TestCase):
    ENV_KEYS = ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "GREAT_DEALS_POOL_SNAPSHOT",
                "TESTING", "PYTEST_CURRENT_TEST")

    def setUp(self):
        self._env = {key: os.environ.get(key) for key in self.ENV_KEYS}
        for key in self.ENV_KEYS:
            os.environ.pop(key, None)
        self.tmpdir = tempfile.mkdtemp(prefix="av-gd-perf-")
        os.environ["GREAT_DEALS_POOL_SNAPSHOT"] = os.path.join(self.tmpdir, "pool.json")
        self._orig_build = server.build_great_deals
        self._orig_search = server._ebay_search
        self._orig_token = server._ebay_access_token
        server._great_deals_cache.clear()
        server._great_deals_refreshing.clear()
        server._ebay_liveness_cache.clear()
        server._rate_windows.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})
        self.client = server.app.test_client()

    def tearDown(self):
        server.build_great_deals = self._orig_build
        server._ebay_search = self._orig_search
        server._ebay_access_token = self._orig_token
        # Let any background thread still waiting on a test gate finish.
        for event in getattr(self, "_release_events", []):
            event.set()
        server._great_deals_cache.clear()
        server._great_deals_refreshing.clear()
        server._ebay_liveness_cache.clear()
        server._rate_windows.clear()
        server._ebay_call_counter.update({"day": "", "count": 0})
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def gate(self):
        event = threading.Event()
        self._release_events = getattr(self, "_release_events", []) + [event]
        return event

    def cache_entry(self, key):
        with server._great_deals_cache_lock:
            return server._great_deals_cache.get(key)


class StaleWhileRevalidateTests(GreatDealsPerfHarness):
    def test_stale_payload_returns_immediately_and_refreshes_once_in_background(self):
        stale = live_payload("stale")
        fresh = live_payload("fresh")
        now = time.time()
        server._great_deals_cache["|0"] = (now - 5, now + server.GREAT_DEALS_STALE_TTL, stale)

        started = threading.Event()
        release = self.gate()
        calls = []

        def fake_build(query, avg_resale):
            calls.append((query, avg_resale))
            started.set()
            release.wait(5)
            return fresh

        server.build_great_deals = fake_build

        t0 = time.time()
        response = self.client.get("/api/great-deals?page=1")
        elapsed = time.time() - t0
        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 0.5, msg="a stale pool must be answered without waiting for eBay")
        body = response.get_json()
        self.assertTrue(body["deals"])
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/stale"))

        # The refresh runs in the background; while it is in flight another
        # visitor gets the same stale pool and no second build is started.
        self.assertTrue(started.wait(2), msg="background refresh thread did not start")
        second = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(second["deals"][0]["url"].startswith("https://www.ebay.com/itm/stale"))
        self.assertEqual(len(calls), 1, msg="concurrent stale reads must share one refresh")

        release.set()
        refreshed = wait_until(lambda: self.cache_entry("|0")[2] is fresh
                               and self.cache_entry("|0")[0] > time.time())
        self.assertTrue(refreshed, msg="background refresh did not update the cache")
        self.assertTrue(wait_until(lambda: "|0" not in server._great_deals_refreshing))

        third = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(third["deals"][0]["url"].startswith("https://www.ebay.com/itm/fresh"))
        self.assertEqual(len(calls), 1)

    def test_stale_entry_past_the_grace_window_rebuilds_synchronously(self):
        old = live_payload("old")
        new = live_payload("new")
        now = time.time()
        server._great_deals_cache["|0"] = (now - 20, now - 1, old)
        calls = []

        def fake_build(query, avg_resale):
            calls.append(query)
            return new

        server.build_great_deals = fake_build
        response = self.client.get("/api/great-deals?page=1")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["deals"][0]["url"].startswith("https://www.ebay.com/itm/new"))
        self.assertEqual(len(calls), 1)

    def test_fresh_cache_is_served_without_building(self):
        fresh = live_payload("fresh")
        now = time.time()
        server._great_deals_cache["|0"] = (now + server.GREAT_DEALS_TTL,
                                           now + server.GREAT_DEALS_STALE_TTL, fresh)
        server.build_great_deals = lambda query, avg_resale: self.fail("fresh cache must not rebuild")
        response = self.client.get("/api/great-deals?page=1")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["deals"][0]["url"].startswith("https://www.ebay.com/itm/fresh"))

    def test_failed_refresh_keeps_the_stale_live_pool_instead_of_curated_fallback(self):
        stale = live_payload("stale")
        fallback = server._deals_response(
            "curated_benchmark", [make_deal("cur", MODELS[0], 0)], "camp", "", None, "curated"
        )
        now = time.time()
        server._great_deals_cache["|0"] = (now - 5, now + server.GREAT_DEALS_STALE_TTL, stale)
        started = threading.Event()
        release = self.gate()
        calls = []

        def fake_build(query, avg_resale):
            calls.append(query)
            started.set()
            release.wait(5)
            return fallback

        server.build_great_deals = fake_build
        body = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/stale"))
        self.assertTrue(started.wait(2))
        release.set()
        self.assertTrue(wait_until(lambda: "|0" not in server._great_deals_refreshing))

        entry = self.cache_entry("|0")
        self.assertIs(entry[2], stale, msg="a curated fallback must not clobber live cards")
        self.assertGreater(entry[0], time.time(), msg="a retry must be backed off")
        again = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(again["deals"][0]["url"].startswith("https://www.ebay.com/itm/stale"))
        self.assertEqual(len(calls), 1, msg="the retry must wait for the back-off window")

    def test_scoped_stale_model_feed_also_revalidates_in_background(self):
        key = "rolex datejust 31|12200"
        stale = server._deals_response("ebay_live", [make_deal("stale", "Rolex Datejust 31mm", 0)],
                                       "camp", "Rolex Datejust 31", 12200, "old", scope_model="Rolex Datejust 31mm")
        fresh = server._deals_response("ebay_live", [make_deal("fresh", "Rolex Datejust 31mm", 1)],
                                       "camp", "Rolex Datejust 31", 12200, "new", scope_model="Rolex Datejust 31mm")
        now = time.time()
        server._great_deals_cache[key] = (now - 5, now + server.GREAT_DEALS_STALE_TTL, stale)
        started = threading.Event()
        release = self.gate()

        def fake_build(query, avg_resale):
            started.set()
            release.wait(5)
            return fresh

        server.build_great_deals = fake_build
        t0 = time.time()
        body = self.client.get("/api/great-deals?q=Rolex+Datejust+31&avg_resale=12200").get_json()
        self.assertLess(time.time() - t0, 0.5)
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/stale"))
        self.assertTrue(started.wait(2))
        release.set()
        self.assertTrue(wait_until(lambda: self.cache_entry(key)[2] is fresh))


class ParallelMixedResponseTests(GreatDealsPerfHarness):
    def _deals_for(self, group, count=8):
        return [make_deal(f"{group}-", group, n, discount=50 - n) for n in range(count)]

    def test_searches_run_in_parallel_and_respect_pool_cap_and_mixing(self):
        active = {"now": 0, "max": 0}
        lock = threading.Lock()

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            with lock:
                active["now"] += 1
                active["max"] = max(active["max"], active["now"])
            try:
                time.sleep(0.25)
            finally:
                with lock:
                    active["now"] -= 1
            return self._deals_for(group)

        server._ebay_search = fake_search

        t0 = time.time()
        payload = server._mixed_live_response("token", "camp", None)
        elapsed = time.time() - t0

        # Sequential would be 10 * 0.25s = 2.5s; the parallel pool finishes in ~0.3s.
        self.assertLess(elapsed, 1.5, msg=f"pool build took {elapsed:.2f}s")
        self.assertGreaterEqual(active["max"], 2, msg="searches did not overlap")
        self.assertLessEqual(active["max"], server.GREAT_DEALS_MIXED_SEARCH_WORKERS)

        self.assertEqual(payload["source"], "ebay_live")
        self.assertEqual(len(payload["deals"]), server.GREAT_DEALS_POOL_MAX)
        urls = [deal["url"] for deal in payload["deals"]]
        self.assertEqual(len(urls), len(set(urls)), msg="pool must not repeat a listing")
        models_seen = {deal["dealModel"] for deal in payload["deals"]}
        self.assertGreaterEqual(len(models_seen), 5)
        first_page = [deal["dealModel"] for deal in payload["deals"][:server.GREAT_DEALS_PAGE_SIZE]]
        self.assertEqual(len(set(first_page)), server.GREAT_DEALS_PAGE_SIZE, msg=first_page)
        categories = {server._deal_category(model) for model in first_page}
        self.assertGreaterEqual(len(categories), 2, msg=first_page)

    def test_quorum_stops_waiting_for_stragglers_after_the_soft_deadline(self):
        release = self.gate()
        orig_soft = server.GREAT_DEALS_MIXED_SEARCH_SOFT_DEADLINE
        orig_hard = server.GREAT_DEALS_MIXED_SEARCH_DEADLINE
        server.GREAT_DEALS_MIXED_SEARCH_SOFT_DEADLINE = 0.2
        server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = 2.0
        fast_models = MODELS[:server.GREAT_DEALS_MIXED_SEARCH_QUORUM_MODELS]

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            if group in fast_models:
                return self._deals_for(group, 6)
            release.wait(5)
            return self._deals_for(group, 6)

        server._ebay_search = fake_search
        try:
            t0 = time.time()
            payload = server._mixed_live_response("token", "camp", None)
            elapsed = time.time() - t0
        finally:
            server.GREAT_DEALS_MIXED_SEARCH_SOFT_DEADLINE = orig_soft
            server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = orig_hard
            release.set()

        self.assertLess(elapsed, 1.0, msg=f"stragglers held the pool for {elapsed:.2f}s")
        self.assertIsNotNone(payload)
        self.assertEqual({deal["dealModel"] for deal in payload["deals"]}, set(fast_models))

    def test_overall_deadline_drops_a_slow_model_instead_of_blocking_the_pool(self):
        slow_model = MODELS[0]
        release = self.gate()
        orig_deadline = server.GREAT_DEALS_MIXED_SEARCH_DEADLINE
        server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = 0.4

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            if group == slow_model:
                release.wait(5)
                return self._deals_for(group, 2)
            return self._deals_for(group, 3)

        server._ebay_search = fake_search
        try:
            t0 = time.time()
            payload = server._mixed_live_response("token", "camp", None)
            elapsed = time.time() - t0
        finally:
            server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = orig_deadline
            release.set()

        self.assertLess(elapsed, 1.2, msg=f"slow model held the pool for {elapsed:.2f}s")
        self.assertIsNotNone(payload)
        models_seen = {deal["dealModel"] for deal in payload["deals"]}
        self.assertNotIn(slow_model, models_seen)
        self.assertGreaterEqual(len(models_seen), 5)

    def test_all_searches_timing_out_raises_instead_of_returning_empty(self):
        release = self.gate()
        orig_deadline = server.GREAT_DEALS_MIXED_SEARCH_DEADLINE
        server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = 0.15

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            release.wait(5)
            return []

        server._ebay_search = fake_search
        try:
            with self.assertRaises(RuntimeError):
                server._mixed_live_response("token", "camp", None)
        finally:
            server.GREAT_DEALS_MIXED_SEARCH_DEADLINE = orig_deadline
            release.set()

    def test_all_searches_failing_falls_back_to_curated_cards(self):
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"

        def boom(*args, **kwargs):
            raise RuntimeError("eBay search failed (500)")

        server._ebay_search = boom
        with self.assertLogs(server.app.logger, level="WARNING"):
            payload = server.build_great_deals("", None)
        self.assertEqual(payload["source"], "curated_benchmark")
        self.assertTrue(payload["deals"])
        self.assertIn("unreachable", payload["note"])

    def test_a_single_failed_model_keeps_the_other_models(self):
        failed = MODELS[1]

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            if group == failed:
                raise RuntimeError("eBay search failed (500)")
            return self._deals_for(group, 2)

        server._ebay_search = fake_search
        with self.assertLogs(server.app.logger, level="WARNING"):
            payload = server._mixed_live_response("token", "camp", None)
        self.assertIsNotNone(payload)
        models_seen = {deal["dealModel"] for deal in payload["deals"]}
        self.assertNotIn(failed, models_seen)
        self.assertEqual(len(models_seen), len(MODELS) - 1)


class PoolSnapshotTests(GreatDealsPerfHarness):
    def test_live_pool_round_trips_through_the_snapshot(self):
        payload = live_payload("snap", count=8)
        self.assertTrue(server._save_great_deals_pool_snapshot(payload))
        loaded = server._load_great_deals_pool_snapshot()
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["source"], "ebay_live")
        self.assertEqual([d["url"] for d in loaded["deals"]], [d["url"] for d in payload["deals"]])

    def test_only_live_pools_are_snapshotted(self):
        curated = server._deals_response("curated_benchmark", [make_deal("cur", MODELS[0], 0)],
                                         "camp", "", None, "curated")
        self.assertFalse(server._save_great_deals_pool_snapshot(curated))
        self.assertFalse(os.path.exists(os.environ["GREAT_DEALS_POOL_SNAPSHOT"]))
        self.assertFalse(server._save_great_deals_pool_snapshot({"source": "ebay_live", "deals": []}))

    def test_snapshot_serves_a_cold_cache_immediately_and_refreshes_in_background(self):
        snapshot = live_payload("snap", count=8)
        self.assertTrue(server._save_great_deals_pool_snapshot(snapshot))
        server._great_deals_cache.clear()

        fresh = live_payload("fresh", count=8)
        started = threading.Event()
        release = self.gate()
        calls = []

        def fake_build(query, avg_resale):
            calls.append(query)
            started.set()
            release.wait(5)
            return fresh

        server.build_great_deals = fake_build

        t0 = time.time()
        response = self.client.get("/api/great-deals?page=1")
        elapsed = time.time() - t0
        self.assertEqual(response.status_code, 200)
        self.assertLess(elapsed, 0.5, msg="snapshot fallback must answer without building")
        body = response.get_json()
        self.assertTrue(body["deals"])
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/snap"))

        self.assertTrue(started.wait(2), msg="snapshot fallback must trigger a background refresh")
        again = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(again["deals"][0]["url"].startswith("https://www.ebay.com/itm/snap"))
        self.assertEqual(len(calls), 1)

        release.set()
        self.assertTrue(wait_until(lambda: self.cache_entry("|0")[2] is fresh
                                   and self.cache_entry("|0")[0] > time.time()))
        third = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(third["deals"][0]["url"].startswith("https://www.ebay.com/itm/fresh"))

    def test_expired_snapshot_is_ignored_and_rebuilt(self):
        snapshot = live_payload("old", count=4)
        self.assertTrue(server._save_great_deals_pool_snapshot(snapshot))
        path = os.environ["GREAT_DEALS_POOL_SNAPSHOT"]
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        raw["savedAt"] = time.time() - server.GREAT_DEALS_POOL_SNAPSHOT_MAX_AGE - 60
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(raw, fh)
        old_mtime = time.time() - server.GREAT_DEALS_POOL_SNAPSHOT_MAX_AGE - 60
        os.utime(path, (old_mtime, old_mtime))
        self.assertIsNone(server._load_great_deals_pool_snapshot())

        fresh = live_payload("fresh", count=4)
        calls = []

        def fake_build(query, avg_resale):
            calls.append(query)
            return fresh

        server.build_great_deals = fake_build
        body = self.client.get("/api/great-deals?page=1").get_json()
        self.assertEqual(len(calls), 1)
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/fresh"))

    def test_snapshot_is_never_used_for_a_scoped_model_query(self):
        snapshot = live_payload("snap", count=4)
        self.assertTrue(server._save_great_deals_pool_snapshot(snapshot))
        fresh = server._deals_response("ebay_live", [make_deal("scoped", "Rolex Datejust 31mm", 0)],
                                       "camp", "Rolex Datejust 31", 12200, "scoped",
                                       scope_model="Rolex Datejust 31mm")
        calls = []

        def fake_build(query, avg_resale):
            calls.append((query, avg_resale))
            return fresh

        server.build_great_deals = fake_build
        body = self.client.get("/api/great-deals?q=Rolex+Datejust+31&avg_resale=12200").get_json()
        self.assertEqual(len(calls), 1)
        self.assertEqual(body["deals"][0]["url"], "https://www.ebay.com/itm/scoped0")

    def test_refresh_of_default_pool_writes_the_snapshot(self):
        fresh = live_payload("fresh", count=4)
        server.build_great_deals = lambda query, avg_resale: fresh
        body = self.client.get("/api/great-deals?page=1").get_json()
        self.assertTrue(body["deals"][0]["url"].startswith("https://www.ebay.com/itm/fresh"))
        loaded = server._load_great_deals_pool_snapshot()
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["deals"][0]["url"], "https://www.ebay.com/itm/fresh0")

    def test_startup_warmup_is_skipped_under_tests(self):
        self.assertTrue(server._great_deals_running_under_tests())
        self.assertFalse(server._warm_great_deals_on_startup())
        self.assertEqual(server._great_deals_refreshing, set())

    def test_startup_warmup_seeds_from_snapshot_and_refreshes(self):
        snapshot = live_payload("snap", count=4)
        self.assertTrue(server._save_great_deals_pool_snapshot(snapshot))
        server._great_deals_cache.clear()
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        fresh = live_payload("fresh", count=4)
        started = threading.Event()
        release = self.gate()

        def fake_build(query, avg_resale):
            started.set()
            release.wait(5)
            return fresh

        orig_running_under_tests = server._great_deals_running_under_tests
        server._great_deals_running_under_tests = lambda: False
        server.build_great_deals = fake_build
        try:
            self.assertTrue(server._warm_great_deals_on_startup())
            entry = self.cache_entry("|0")
            self.assertIsNotNone(entry)
            self.assertEqual(entry[2]["deals"][0]["url"], "https://www.ebay.com/itm/snap0")
            self.assertTrue(started.wait(2), msg="startup warm-up must refresh in the background")
            release.set()
            self.assertTrue(wait_until(lambda: self.cache_entry("|0")[2] is fresh))
            self.assertTrue(wait_until(lambda: "|0" not in server._great_deals_refreshing))
        finally:
            release.set()
            server._great_deals_running_under_tests = orig_running_under_tests


if __name__ == "__main__":
    unittest.main(verbosity=2)
