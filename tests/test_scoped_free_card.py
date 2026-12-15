"""A scanned feed always shows one free card, even when every card is steep.

A finished scan asks for its own model only. When eBay's live pool for that
model happens to sit entirely above the free ceiling (more than 40% below
benchmark), the free tier must still get one card: the one closest to market
(smallest discount), while the rest stay locked behind Atelier Pro and its
Vault. The unscoped mixed deck keeps the plain 40% ceiling.

Run from the repo root:

    python3 -m unittest discover -s tests -v      # or: pytest
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

SCOPED_QUERY = "Chanel Classic Flap"
SCOPED_LABEL = "Chanel Classic Flap Medium"


def card(discount, index=0, seller_tier=None):
    tier = seller_tier if seller_tier is not None else ("top" if discount >= 41 else "standard")
    return {
        "title": f"Chanel Classic Flap Medium listing {index}",
        "dealModel": SCOPED_LABEL,
        "category": "handbag",
        "price": f"${6800 - discount * 40:,}",
        "priceUsd": float(6800 - discount * 40),
        "benchmark": 6800,
        "discountPct": discount,
        "sellerTier": tier,
        "url": f"https://www.ebay.com/itm/{2000 + index}",
        "source": "ebay_live",
    }


def scoped_payload(cards, label=SCOPED_LABEL, source="ebay_live"):
    return server._deals_response(
        source, cards, "camp", SCOPED_QUERY, 6800, "Scanned-model pool.",
        scope_model=label,
    )


def mixed_payload(cards):
    return server._deals_response("ebay_live", cards, "camp", "", None, "Mixed deck.")


class PromotedFreeCardTests(unittest.TestCase):
    """The scoped 0-free-card case: one shallow card free, the rest locked."""

    def test_all_steep_cards_still_show_one_free_card(self):
        payload = server._free_deal_payload(scoped_payload(
            [card(45, 0), card(52, 1), card(61, 2), card(70, 3)]
        ), server.GREAT_DEALS_PAGE_SIZE)

        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["deals"][0]["discountPct"], 45)
        self.assertTrue(payload["proLocked"])
        self.assertTrue(payload["vaultLocked"])
        self.assertEqual(payload["vaultDeals"], [])
        self.assertTrue(payload["scopeModel"])

    def test_locked_count_excludes_the_promoted_card(self):
        pool = [card(45, 0), card(52, 1), card(61, 2), card(70, 3)]
        payload = server._free_deal_payload(scoped_payload(pool), 6)

        self.assertEqual(payload["lockedCount"], len(pool) - 1)   # 3, no duplicate
        self.assertEqual(payload["totalDeals"] + payload["lockedCount"], len(pool))
        self.assertEqual(payload["totalPages"], 1)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["freeMaxDiscount"], 40)

    def test_the_shallowest_card_wins_even_when_it_is_not_first(self):
        payload = server._free_deal_payload(scoped_payload(
            [card(70, 0), card(45, 1), card(61, 2)]
        ), 6)

        self.assertEqual([d["discountPct"] for d in payload["deals"]], [45])
        self.assertEqual(payload["deals"][0]["url"], "https://www.ebay.com/itm/2001")

    def test_promoted_vault_card_leaves_the_locked_vault_count(self):
        # 41%–75% from a 99%+ seller is Vault inventory; the free card stops
        # being counted as locked once it is shown.
        pool = [card(41, 0, "top"), card(55, 1, "top"), card(63, 2, "top")]
        payload = server._free_deal_payload(scoped_payload(pool), 6)

        self.assertEqual(payload["deals"][0]["discountPct"], 41)
        self.assertEqual(payload["lockedVaultCount"], 2)
        self.assertEqual(payload["lockedCount"], 2)

    def test_standard_seller_steep_cards_have_no_locked_vault(self):
        pool = [card(45, 0, "standard"), card(58, 1, "standard")]
        payload = server._free_deal_payload(scoped_payload(pool), 6)

        self.assertEqual(payload["deals"][0]["discountPct"], 45)
        self.assertEqual(payload["lockedVaultCount"], 0)
        self.assertEqual(payload["lockedCount"], 1)

    def test_single_steep_card_shows_free_with_nothing_left_locked(self):
        payload = server._free_deal_payload(scoped_payload([card(41, 0)]), 6)

        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["lockedCount"], 0)
        self.assertEqual(payload["lockedPages"], 0)
        self.assertEqual(payload["lockedVaultCount"], 0)

    def test_promotion_is_flagged_and_explained_in_the_note(self):
        payload = server._free_deal_payload(scoped_payload(
            [card(45, 0), card(52, 1)]
        ), 6)

        self.assertTrue(payload["freeCardPromoted"])
        self.assertIn("closest to market", payload["note"])
        self.assertIn(SCOPED_LABEL, payload["note"])

    def test_promotion_holds_for_a_price_capped_model_search(self):
        # An unknown model with no live listing: one capped-search card at 8%.
        # It is already free, so nothing is promoted and the note is untouched.
        capped = server._model_benchmark_cap_deal("Balmain Jolie Madame Tote", 2400, "camp")
        payload = server._free_deal_payload(
            scoped_payload([capped], label="Balmain Jolie Madame Tote", source="model_benchmark"), 6
        )

        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["deals"][0]["source"], "model_benchmark")
        self.assertFalse(payload["freeCardPromoted"])
        self.assertEqual(payload["lockedCount"], 0)


class UnchangedFreePathsTests(unittest.TestCase):
    """Existing behavior must not move: filters, and the mixed deck's ceiling."""

    def test_scoped_pool_with_a_free_card_is_filtered_as_before(self):
        pool = [card(12, 0), card(33, 1), card(52, 2)]
        payload = server._free_deal_payload(scoped_payload(pool), 6)

        self.assertEqual([d["discountPct"] for d in payload["deals"]], [12, 33])
        self.assertEqual(payload["lockedCount"], 1)
        self.assertFalse(payload["freeCardPromoted"])

    def test_unscoped_deck_stays_empty_when_every_card_is_steep(self):
        pool = [card(45, 0), card(52, 1), card(61, 2)]
        payload = server._free_deal_payload(mixed_payload(pool), 6)

        self.assertEqual(payload["deals"], [])
        self.assertEqual(payload["lockedCount"], 3)
        self.assertFalse(payload["freeCardPromoted"])

    def test_unscoped_deck_keeps_its_40_percent_ceiling(self):
        pool = [card(5, 0), card(30, 1), card(70, 2)]
        payload = server._free_deal_payload(mixed_payload(pool), 6)

        self.assertEqual([d["discountPct"] for d in payload["deals"]], [5, 30])
        self.assertEqual(payload["lockedCount"], 1)
        self.assertFalse(payload["freeCardPromoted"])

    def test_empty_pool_shows_nothing(self):
        payload = server._free_deal_payload(scoped_payload([]), 6)
        self.assertEqual(payload["deals"], [])
        self.assertEqual(payload["lockedCount"], 0)
        self.assertFalse(payload["freeCardPromoted"])

    def test_promoted_card_is_not_repeated_down_the_page(self):
        pool = [card(45, 0), card(52, 1), card(61, 2)]
        payload = server._free_deal_payload(scoped_payload(pool), 12)

        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["perPage"], 12)

    def test_pro_view_of_the_same_pool_is_untouched(self):
        pool = [card(45, 0), card(52, 1), card(61, 2), card(70, 3)]
        payload = server._pro_deal_payload(scoped_payload(pool), 1, 6)

        self.assertEqual(len(payload["deals"]), 4)
        self.assertFalse(payload["proLocked"])
        self.assertEqual(payload["lockedCount"], 0)
        self.assertFalse(payload["vaultLocked"])
        self.assertEqual(len(payload["vaultDeals"]), 4)
        self.assertEqual(payload["totalPages"], 1)


class ScopedFreeCardEndpointTests(unittest.TestCase):
    """The API path a finished scan calls, with the pool stubbed all-steep."""

    ENV_KEYS = ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "PRO_MEMBER_EMAILS",
                "PRO_CHECKOUT_URL", "SUPABASE_URL", "SUPABASE_ANON_KEY",
                "SUPABASE_SERVICE_ROLE_KEY")

    def setUp(self):
        self._env = {key: os.environ.get(key) for key in self.ENV_KEYS}
        for key in self.ENV_KEYS:
            os.environ.pop(key, None)
        self._orig_build = server.build_great_deals
        self._orig_profile = server._supabase_profile_is_pro
        server._supabase_profile_is_pro = lambda user: None
        self.pool = [card(45, 0), card(52, 1), card(61, 2)]
        scoped_pool = self.pool

        def fake_build(query, avg_resale):
            if (query or "").strip():
                return scoped_payload([dict(d) for d in scoped_pool])
            return mixed_payload([dict(d) for d in scoped_pool])

        server.build_great_deals = fake_build
        server._great_deals_cache.clear()
        server._pro_verdict_cache.clear()
        self.client = server.app.test_client()

    def tearDown(self):
        server.build_great_deals = self._orig_build
        server._supabase_profile_is_pro = self._orig_profile
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()
        server._pro_verdict_cache.clear()

    def get(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def test_scanned_request_returns_one_free_card_and_an_accurate_lock(self):
        payload = self.get("/api/great-deals?q=Chanel+Classic+Flap&avg_resale=6800")

        self.assertTrue(payload["scoped"])
        self.assertEqual(payload["scopeModel"], SCOPED_LABEL)
        self.assertFalse(payload["pro"])
        self.assertTrue(payload["proLocked"])
        self.assertEqual(len(payload["deals"]), 1)
        self.assertEqual(payload["deals"][0]["discountPct"], 45)
        self.assertEqual(payload["lockedCount"], 2)
        self.assertEqual(payload["lockedVaultCount"], 2)
        self.assertEqual(payload["vaultDeals"], [])
        self.assertTrue(payload["freeCardPromoted"])

    def test_reset_request_keeps_the_mixed_deck_paywall(self):
        payload = self.get("/api/great-deals")

        self.assertFalse(payload["scoped"])
        self.assertEqual(payload["deals"], [])
        self.assertEqual(payload["lockedCount"], 3)
        self.assertFalse(payload["freeCardPromoted"])

    def test_member_sees_the_whole_scanned_pool(self):
        os.environ["PRO_MEMBER_EMAILS"] = "elaine@ateliervaluate.com"
        # Only a verified Supabase token can carry a membership now, so the test
        # signs in with a stubbed /auth/v1/user answer instead of ?email=.
        original_user = server._supabase_user
        server._supabase_user = lambda token: {
            "id": "user-123",
            "email": "elaine@ateliervaluate.com",
            "app_metadata": {},
        }
        self.addCleanup(setattr, server, "_supabase_user", original_user)
        response = self.client.get(
            "/api/great-deals?q=Chanel+Classic+Flap&avg_resale=6800",
            headers={"Authorization": "Bearer " + "t" * 40},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()

        self.assertTrue(payload["pro"])
        self.assertFalse(payload["proLocked"])
        self.assertEqual(len(payload["deals"]), 3)
        self.assertEqual(payload["lockedCount"], 0)


class ScopedBuildIntegrationTests(unittest.TestCase):
    """build_great_deals followed by the free gate, on a live-shaped steep pool."""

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

        cards = [card(45, 0), card(52, 1), card(61, 2)]

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            return [dict(c) for c in cards]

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

    def test_steeper_live_pool_is_never_an_empty_free_feed(self):
        full = server.build_great_deals(SCOPED_QUERY, 6800)
        self.assertTrue(full["scoped"])
        self.assertEqual(len(full["deals"]), 3)

        free = server._free_deal_payload(full, server.GREAT_DEALS_PAGE_SIZE)
        self.assertEqual(len(free["deals"]), 1)
        self.assertEqual(free["deals"][0]["discountPct"], 45)
        self.assertEqual(free["lockedCount"], 2)
        self.assertEqual(server._deal_group_label(free["deals"][0]), SCOPED_LABEL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
