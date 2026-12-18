"""Scanned-model Great Deals: the feed follows the piece the user just scanned.

A finished scan sends /api/great-deals?q=<brand + model>&avg_resale=<benchmark>,
and that request must come back filtered to that model — live eBay cards for the
piece, never a mixed deck of other models — with the response naming the model so
the section can show "Similar listings for …" and a "Show all deals" reset.

Run from the repo root:

    python3 -m unittest discover -s tests -v      # or: pytest
"""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def deal(title, model, discount, price=4000, source="ebay_live", index=0):
    return {
        "title": title,
        "dealModel": model,
        "category": server._deal_category(model),
        "price": f"${price:,}",
        "priceUsd": float(price),
        "benchmark": 6000,
        "discountPct": discount,
        "url": f"https://example.test/{abs(hash(title)) % 999999}-{index}",
        "source": source,
    }


class QueryTextTests(unittest.TestCase):
    """The scanned string reaches eBay as plain, bounded search text."""

    def test_strips_brackets_quotes_and_operators(self):
        text = server._ebay_query_text('Chanel Classic Flap (Medium) "Caviar" + gold')
        self.assertEqual(text, "Chanel Classic Flap Medium Caviar gold")

    def test_keeps_accents_and_hyphens(self):
        text = server._ebay_query_text("Louis Vuitton Speedy Bandoulière 25")
        self.assertIn("Bandoulière", text)

    def test_bounds_the_word_count(self):
        text = server._ebay_query_text(" ".join(f"word{i}" for i in range(30)))
        self.assertEqual(len(text.split()), 12)

    def test_doubled_brand_from_a_saved_valuation_is_collapsed(self):
        self.assertEqual(
            server._ebay_query_text("Chanel Chanel Classic Flap Medium Lambskin"),
            "Chanel Classic Flap Medium Lambskin",
        )
        self.assertEqual(
            server._scoped_model_label("Balmain Balmain Jolie Madame Tote"),
            "Balmain Jolie Madame Tote",
        )
        # A brand that merely starts the same way is left alone.
        self.assertEqual(server._ebay_query_text("Louis Vuitton Neverfull MM"), "Louis Vuitton Neverfull MM")

    def test_empty_query(self):
        self.assertEqual(server._ebay_query_text(""), "")
        self.assertEqual(server._ebay_query_text(None), "")


class ScopedRulesTests(unittest.TestCase):
    """A scan's own title rules keep other makers' listings out."""

    def test_brand_anchor_rejects_another_brand(self):
        rules = server._scoped_rules_for_query("Rolex Submariner 41mm black dial")
        self.assertTrue(server._title_allowed("Rolex Submariner 41mm Black Dial 126610", rules))
        self.assertFalse(server._title_allowed("Omega Speedmaster black dial 3861", rules))
        self.assertFalse(server._title_allowed("Rolex Submariner 41mm empty box only", rules))

    def test_size_in_the_query_is_required(self):
        rules = server._scoped_rules_for_query("Hermes Birkin 25")
        self.assertTrue(server._title_allowed("Hermes Birkin 25 Togo Gold Hardware 2023", rules))
        self.assertTrue(server._title_allowed("Hermès Birkin 25cm Swift Biscuit Gold HW", rules))
        self.assertFalse(server._title_allowed("AUTH Hermes Birkin 30 Black Epsom Gold Hardware", rules))
        self.assertFalse(server._title_allowed("Hermes Birkin 35 Togo", rules))

    def test_year_and_karat_are_not_sizes(self):
        self.assertEqual(server._size_tokens("Chanel Classic Flap 2021"), [])
        self.assertEqual(server._size_tokens("Cartier Love Bracelet 18k Yellow Gold"), [])
        self.assertEqual(server._size_tokens("Cartier Love Bracelet size 17"), ["17"])
        self.assertEqual(server._size_tokens("Rolex Datejust 31mm"), ["31"])
        self.assertEqual(server._size_tokens("Dior Lady Dior Small"), [])

    def test_size_only_widens_the_strict_rules(self):
        loose = server._scoped_rules_for_query("Birkin")
        self.assertEqual(loose["must_all"], [])

    def test_the_second_pass_never_leaves_the_brand(self):
        relaxed = server._relaxed_rules_for_query("Balmain Jolie Madame Tote")
        self.assertTrue(server._title_allowed("New BALMAIN Black Leather Shopper Tote Purse", relaxed))
        self.assertFalse(server._title_allowed("Chanel Leather Tote Bag with Chain", relaxed))
        self.assertFalse(server._title_allowed("Longchamp Le Pliage Tote", relaxed))

    def test_brand_only_query_keeps_the_loose_rules(self):
        self.assertEqual(
            server._scoped_rules_for_query("Goyard"),
            server._generic_rules_for_query("Goyard"),
        )

    def test_no_terms_means_no_rules(self):
        self.assertIsNone(server._scoped_rules_for_query(""))


class ScopedCuratedTests(unittest.TestCase):
    """Curated cards follow the scanned model, never the whole mixed deck."""

    def test_curated_model_returns_only_that_model(self):
        cards = server._scoped_curated_deals("Chanel Classic Flap Medium", "camp", 8200)
        self.assertEqual(len(cards), 1, msg=[c["title"] for c in cards])
        self.assertTrue(cards[0]["title"].startswith("Chanel Classic Flap Medium"))
        self.assertEqual(cards[0]["source"], "curated_benchmark")

    def test_near_neighbour_size_does_not_borrow_the_curated_card(self):
        # A Jumbo is a different Flap; the curated Medium card must not pose as it.
        cards = server._scoped_curated_deals("Chanel Classic Jumbo Flap", "camp", 8200)
        self.assertEqual([c["source"] for c in cards], ["model_benchmark"])
        self.assertIn("Chanel Classic Jumbo Flap", cards[0]["title"])

    def test_unknown_model_gets_its_own_price_capped_search(self):
        cards = server._scoped_curated_deals("Balmain Jolie Madame Tote", "camp", 2000)
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual(card["source"], "model_benchmark")
        self.assertEqual(card["priceLabel"], "Under $1,840")   # 92% of the benchmark
        self.assertEqual(card["discountPct"], 8)
        self.assertIn("_nkw=Balmain+Jolie+Madame+Tote", card["url"])
        self.assertIn("_udhi=1840", card["url"])
        self.assertIn("campid=camp", card["url"])
        self.assertEqual(card["category"], "handbag")

    def test_unknown_model_without_a_benchmark_shows_nothing(self):
        self.assertEqual(server._scoped_curated_deals("Balmain Jolie Madame Tote", "camp", None), [])


class BuildScopedDealsTests(unittest.TestCase):
    """build_great_deals("<brand> <model>") is a model feed; "" is the mixed deck."""

    ENV_KEYS = ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET")

    def setUp(self):
        self._env = {key: os.environ.get(key) for key in self.ENV_KEYS}
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        self._orig_search = server._ebay_search
        self._orig_token = server._ebay_access_token
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()
        self.searches = []

        self.per_model = {
            "Chanel Classic Flap Medium": [
                deal("CHANEL Classic Double Flap 25 Black Caviar Gold Hardware", "Chanel Classic Flap Medium", 30),
                deal("Chanel Medium Classic Flap Black Caviar Gold HW", "Chanel Classic Flap Medium", 25, 4100, index=1),
            ],
            "Rolex Datejust 31mm": [
                deal("Rolex Datejust 31mm Black Dial Two Tone Jubilee", "Rolex Datejust 31mm", 18),
            ],
        }

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            self.searches.append((query, benchmark, group, rules))
            return [dict(d) for d in self.per_model.get(group, [])]

        server._ebay_search = fake_search

    def tearDown(self):
        server._ebay_search = self._orig_search
        server._ebay_access_token = self._orig_token
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()

    def test_scan_returns_that_model_only(self):
        payload = server.build_great_deals("Chanel Classic Flap", 6800)
        self.assertTrue(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "Chanel Classic Flap Medium")
        self.assertEqual(payload["avgResale"], 6800)
        self.assertEqual(payload["source"], "ebay_live")
        titles = [d["title"] for d in payload["deals"]]
        self.assertEqual(len(titles), 2)
        self.assertTrue(all("Flap" in t for t in titles), msg=titles)
        # One Browse search: the query names a curated model, so its own rules
        # are the filter and no generic pass runs.
        self.assertEqual(len(self.searches), 1)
        self.assertEqual(self.searches[0][1], 6800)  # the scan's benchmark, not the curated one
        self.assertEqual(self.searches[0][2], "Chanel Classic Flap Medium")

    def test_single_live_card_is_topped_up_with_the_models_own_card(self):
        payload = server.build_great_deals("Rolex Datejust 31", 12200)
        sources = [d["source"] for d in payload["deals"]]
        self.assertIn("ebay_live", sources)
        self.assertIn("curated_benchmark", sources)   # the Rolex 31mm curated card
        self.assertTrue(all("Datejust 31" in d.get("model", "") or "Datejust 31" in d["title"]
                            for d in payload["deals"]), msg=[d["title"] for d in payload["deals"]])
        self.assertIn("price-capped eBay search", payload["note"])

    def test_no_live_match_falls_back_to_the_models_capped_search(self):
        payload = server.build_great_deals("Balmain Jolie Madame Tote", 2400)
        self.assertEqual(payload["source"], "model_benchmark")
        self.assertEqual(payload["scopeModel"], "Balmain Jolie Madame Tote")
        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["deals"][0]["priceLabel"], "Under $2,208")
        self.assertIn("Balmain Jolie Madame Tote", payload["note"])

    def test_ebay_failure_never_crashes_a_scanned_feed(self):
        def boom(*args, **kwargs):
            raise RuntimeError("eBay search failed (500)")

        server._ebay_search = boom
        payload = server.build_great_deals("Goyard Saint Louis PM", 2295)
        self.assertTrue(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "Goyard Saint Louis PM")
        self.assertEqual([d["source"] for d in payload["deals"]], ["curated_benchmark"])
        self.assertIn("unreachable", payload["note"])

    def test_second_pass_adds_the_brand_back_only(self):
        # Strict finds one Jolie Madame; the relaxed pass may add another Balmain
        # tote, never another maker's bag.
        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            titles = [
                ("Balmain Jolie Madame quilted top handle bag", True),
                ("New BALMAIN Black Leather Shopper Tote Purse", True),
                ("Chanel Leather Tote Bag with Chain", False),
            ]
            out = []
            for text, _ in titles:
                if server._title_allowed(text, rules):
                    out.append(deal(text, "Balmain Jolie Madame Tote", 25))
            return out

        server._ebay_search = fake_search
        payload = server.build_great_deals("Balmain Jolie Madame Tote", 2000)
        titles = [d["title"] for d in payload["deals"]]
        self.assertTrue(any("Jolie Madame" in t for t in titles), msg=titles)
        self.assertTrue(any("BALMAIN Black Leather Shopper" in t for t in titles), msg=titles)
        self.assertFalse(any("Chanel" in t for t in titles), msg=titles)

    def test_unscoped_feed_is_still_the_mixed_deck(self):
        payload = server.build_great_deals("", None)
        self.assertFalse(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "")
        models = {server._deal_group_label(d) for d in payload["deals"]}
        self.assertEqual(models, {"Chanel Classic Flap Medium", "Rolex Datejust 31mm"})

    def test_scoped_payload_keeps_the_benchmark_it_was_given(self):
        payload = server.build_great_deals("Rolex Datejust 31mm", 13500)
        self.assertEqual(payload["avgResale"], 13500)
        self.assertEqual(self.searches[0][1], 13500)


class ScopedEndpointTests(unittest.TestCase):
    """The API path a finished scan calls: q + avg_resale, with the free tier intact."""

    ENV_KEYS = ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "PRO_MEMBER_EMAILS", "PRO_CHECKOUT_URL",
                "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY")

    def setUp(self):
        self._env = {key: os.environ.get(key) for key in self.ENV_KEYS}
        for key in self.ENV_KEYS:
            os.environ.pop(key, None)
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        self._orig_search = server._ebay_search
        self._orig_token = server._ebay_access_token
        self._orig_profile = server._supabase_profile_is_pro
        server._supabase_profile_is_pro = lambda user: None
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()
        self.client = server.app.test_client()

        cards = [
            deal("CHANEL Classic Double Flap 25 Black Caviar Gold HW", "Chanel Classic Flap Medium", 12),
            deal("Chanel Medium Classic Flap Black Caviar Gold HW", "Chanel Classic Flap Medium", 33, 5000, index=1),
            deal("Chanel Classic Flap Medium Black Caviar - deal 3", "Chanel Classic Flap Medium", 52, 3900, index=2),
        ]

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            return [dict(c) for c in cards]

        server._ebay_search = fake_search

    def tearDown(self):
        server._ebay_search = self._orig_search
        server._ebay_access_token = self._orig_token
        server._supabase_profile_is_pro = self._orig_profile
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()
        server._ebay_liveness_cache.clear()

    def test_scan_request_is_scoped_and_free_tiered(self):
        response = self.client.get("/api/great-deals?q=Chanel+Classic+Flap&avg_resale=6800&page=1")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "Chanel Classic Flap Medium")
        self.assertFalse(payload["pro"])
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["totalPages"], 1)          # free tier: page 1 only
        self.assertTrue(payload["proLocked"])
        self.assertTrue(payload["deals"])
        for item in payload["deals"]:
            self.assertLessEqual(item["discountPct"], 40)   # 40% ceiling still holds
            self.assertEqual(server._deal_group_label(item), "Chanel Classic Flap Medium")

    def test_reset_request_returns_the_mixed_deck(self):
        response = self.client.get("/api/great-deals")
        payload = response.get_json()
        self.assertFalse(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "")

    def test_query_is_bounded_before_it_reaches_ebay(self):
        long_query = "Chanel " + " ".join(f"word{i}" for i in range(40))
        response = self.client.get("/api/great-deals?q=" + long_query.replace(" ", "+"))
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(response.get_json()["query"]), 120)


class ScopedPaginationTests(unittest.TestCase):
    """Paging walks the model's own pool, and the free tier keeps page 1."""

    def pool(self, count=8):
        deals = [
            deal(f"Rolex Datejust 31mm listing {n}", "Rolex Datejust 31mm", 30 - n, 8000 + n, index=n)
            for n in range(count)
        ]
        return server._deals_response(
            "ebay_live", deals, "camp", "Rolex Datejust 31mm", 12200, "note",
            scope_model="Rolex Datejust 31mm",
        )

    def test_pro_pages_through_that_models_deals(self):
        payload = self.pool()
        page_two = server._pro_deal_payload(payload, 2, 3)
        self.assertEqual(page_two["totalPages"], 3)
        self.assertEqual(page_two["page"], 2)
        self.assertEqual(page_two["scopeModel"], "Rolex Datejust 31mm")
        self.assertFalse(page_two["proLocked"])
        self.assertEqual(
            [d["title"] for d in page_two["deals"]],
            [f"Rolex Datejust 31mm listing {n}" for n in (3, 4, 5)],
        )

    def test_free_tier_stays_on_page_one_of_the_model_pool(self):
        payload = server._free_deal_payload(self.pool(), 3)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["totalPages"], 1)
        self.assertTrue(payload["proLocked"])
        self.assertEqual(payload["scopeModel"], "Rolex Datejust 31mm")
        self.assertEqual(payload["deals"][0]["title"], "Rolex Datejust 31mm listing 0")


class ScannedDealsUiTests(unittest.TestCase):
    """index.html wiring: the chip, the reset pill, paging and the tracker."""

    @classmethod
    def setUpClass(cls):
        cls.html = read_index()

    def test_scan_result_refetches_great_deals_for_the_model(self):
        block = self.html[self.html.index("function renderScanResult"):]
        block = block[: block.index("document.getElementById(\"sampleBtn\")")]
        self.assertIn("loadGreatDeals({", block)
        self.assertIn("avgResale: parseMoney(data.avg_resale_price)", block)
        self.assertIn("q: `${data.brand", block)

    def test_demo_scan_goes_through_the_same_path(self):
        sample = self.html[self.html.index("document.getElementById(\"sampleBtn\")"):]
        sample = sample[: sample.index("document.getElementById(\"resetBtn\")")]
        self.assertIn("renderScanResult({", sample)
        self.assertIn("brand: \"Rolex\"", sample)

    def test_context_chip_and_reset_pill_exist(self):
        self.assertIn('id="gdScope"', self.html)
        self.assertIn('id="gdScopeChip"', self.html)
        self.assertIn('id="gdScopeReset"', self.html)
        self.assertIn('data-i18n="gdShowAll"', self.html)
        self.assertIn("function renderGdScope(payload)", self.html)
        self.assertIn("renderGdScope(payload);", self.html)

    def test_reset_clears_the_model_query(self):
        start = self.html.index("gdScopeResetBtn.addEventListener")
        block = self.html[start:start + 220]
        self.assertIn("loadGreatDeals({})", block)
        self.assertIn('addEventListener("click"', block)

    def test_paging_keeps_the_model_query(self):
        block = self.html[self.html.index("function goGreatDealsPage"):]
        block = block[: block.index("function renderGdPagination")]
        self.assertIn("q: gdState.q", block)
        self.assertIn("avgResale: gdState.avgResale", block)
        self.assertIn("page: target", block)

    def test_scan_starts_on_page_one(self):
        block = self.html[self.html.index("function loadGreatDeals"):]
        block = block[: block.index("function goGreatDealsPage")]
        self.assertIn("gdState.page = (opts && opts.page) ? Math.max(1, Math.floor(opts.page)) : 1;", block)

    def test_deal_click_tracking_is_unchanged(self):
        self.assertIn('trackEvent("click_ebay_deal"', self.html)
        self.assertIn("model: deal.dealModel || deal.model || gdState.q || \"unknown\"", self.html)

    def test_model_benchmark_source_has_its_own_label(self):
        self.assertIn('payload.source === "model_benchmark"', self.html)
        self.assertIn("gdModelSource", self.html)

    def test_context_copy_exists_in_all_seven_languages(self):
        for key in ("gdSimilarFor", "gdSimilarBench", "gdShowAll", "gdModelSource"):
            hits = re.findall(r"\b%s:" % key, self.html)
            self.assertEqual(len(hits), 7, msg=f"{key} must exist in all seven languages")

    def test_history_pill_does_not_double_the_brand(self):
        self.assertIn("function dedupeBrandLabel(brand, model)", self.html)
        block = self.html[self.html.index("function renderHistory"):]
        block = block[: block.index("dedupeBrandLabel(item.brand, item.model)") + 60]
        self.assertIn("dedupeBrandLabel(item.brand, item.model)", block)

    def test_pro_gating_and_promo_badge_survive(self):
        for token in ('gdLockCard(payload, "page")', 'gdLockCard(payload, "vault")',
                      "PROMO.code", "gd-lock-cta", 'id="gdProBadge"'):
            self.assertIn(token, self.html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
