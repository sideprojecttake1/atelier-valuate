"""Atelier Pro ($12/mo) tier gating for Great Deals.

Free members get page 1 only, with deals up to 40% below the resale benchmark.
Atelier Pro ($12/mo) opens every page and The Vault (41%–75% below benchmark,
99%+ top-rated sellers). Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

# The harness below replaces the module attribute; keep the real function here.
REAL_PROFILE_CHECK = server._supabase_profile_is_pro


MODELS = [
    ("Rolex Datejust 31mm", "watch"),    ("Chanel Classic Flap Medium", "handbag"),
    ("Cartier Love Bracelet Classic", "jewelry"),
    ("Hermès Kelly 28 Sellier", "handbag"),
    ("Omega Speedmaster Moonwatch Hesalite", "watch"),
    ("Goyard Saint Louis PM", "handbag"),
]


def fake_pool(size=36):
    """A mixed pool spanning 5%–75% below benchmark, top-rated tiers included."""
    deals = []
    for index in range(size):
        pct = 5 + index * 2             # 5, 7 … 75
        model, category = MODELS[index % len(MODELS)]
        deals.append({
            "title": f"{model} listing {index}",
            "dealModel": model,
            "category": category,
            "price": f"${10000 - pct * 100:,}",
            "priceUsd": float(10000 - pct * 100),
            "benchmark": 10000,
            "discountPct": pct,
            "sellerTier": "top" if pct >= 41 else "standard",
            "url": f"https://www.ebay.com/itm/{1000 + index}",
            "source": "ebay_live",
        })
    return deals


class ProTierHarness(unittest.TestCase):
    """Shared fixture: the eBay pool is stubbed, so the tier logic is the test."""

    ENV_KEYS = ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET", "PRO_MEMBER_EMAILS",
                "PRO_CHECKOUT_URL", "SUPABASE_URL", "SUPABASE_ANON_KEY",
                "SUPABASE_SERVICE_ROLE_KEY", "ALLOW_EMAIL_PRO_OVERRIDE")

    def setUp(self):
        self._env = {key: os.environ.get(key) for key in self.ENV_KEYS}
        for key in self.ENV_KEYS:
            os.environ.pop(key, None)
        self._orig_build = server.build_great_deals
        self._orig_user = server._supabase_user
        self._orig_profile = server._supabase_profile_is_pro
        server._supabase_profile_is_pro = lambda user: None  # no network in tests
        pool = fake_pool()

        def fake_build(query, avg_resale):
            return server._deals_response("ebay_live", pool, "camp", query, avg_resale, "stub pool")

        server.build_great_deals = fake_build
        server._great_deals_cache.clear()
        server._pro_user_cache.clear()
        server._pro_verdict_cache.clear()
        self.client = server.app.test_client()

    def tearDown(self):
        server.build_great_deals = self._orig_build
        server._supabase_user = self._orig_user
        server._supabase_profile_is_pro = self._orig_profile
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()
        server._pro_user_cache.clear()
        server._pro_verdict_cache.clear()

    def become_member(self, email="elaine@ateliervaluate.com"):
        os.environ["PRO_MEMBER_EMAILS"] = email

    def signed_in(self, email, app_metadata=None, user_metadata=None):
        """A verified Supabase token whose claims the test controls."""
        server._supabase_user = lambda token: {
            "id": "user-123",
            "email": email,
            "app_metadata": app_metadata or {},
            "user_metadata": user_metadata or {},
        }
        return {"Authorization": "Bearer " + "t" * 40}

    def deals(self, query="", headers=None):
        response = self.client.get("/api/great-deals" + (("?" + query) if query else ""),
                                   headers=headers or {})
        self.assertEqual(response.status_code, 200)
        return response.get_json()


class FreeTierTests(ProTierHarness):
    def test_page_one_only_and_never_above_40_percent(self):
        payload = self.deals()
        self.assertTrue(payload["proLocked"])
        self.assertFalse(payload["pro"])
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["totalPages"], 1)
        self.assertEqual(len(payload["deals"]), server.GREAT_DEALS_PAGE_SIZE)
        self.assertTrue(payload["deals"])
        for deal in payload["deals"]:
            self.assertLessEqual(deal["discountPct"], server.PRO_FREE_MAX_DISCOUNT, msg=deal["title"])
        self.assertEqual(payload["freeMaxDiscount"], 40)

    def test_locked_count_covers_steep_and_later_page_deals(self):
        payload = self.deals()
        self.assertEqual(payload["totalDeals"], len(payload["deals"]))
        self.assertEqual(payload["lockedCount"], 36 - len(payload["deals"]))
        self.assertEqual(payload["lockedPages"], 5)  # pages 2–6 of a six-card layout

    def test_page_two_request_still_serves_page_one(self):
        payload = self.deals("page=4")
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["totalPages"], 1)
        self.assertEqual(len(payload["deals"]), server.GREAT_DEALS_PAGE_SIZE)
        for deal in payload["deals"]:
            self.assertLessEqual(deal["discountPct"], 40)

    def test_per_page_widens_page_one_but_stays_free(self):
        payload = self.deals("per_page=12")
        self.assertEqual(len(payload["deals"]), 12)
        self.assertTrue(all(d["discountPct"] <= 40 for d in payload["deals"]))

    def test_vault_is_locked_and_empty(self):
        payload = self.deals()
        self.assertTrue(payload["vaultLocked"])
        self.assertEqual(payload["vaultDeals"], [])
        # 41%–75% from a top seller in the stub pool: 18 of 36 deals.
        self.assertEqual(payload["lockedVaultCount"], 18)

    def test_cta_falls_back_to_mailto_without_a_stripe_link(self):
        payload = self.deals()
        self.assertFalse(payload["proCheckoutReady"])
        self.assertTrue(payload["proCheckoutUrl"].startswith("mailto:hello@ateliervaluate.com"))
        self.assertIn("Atelier%20Pro", payload["proCheckoutUrl"])
        self.assertEqual(payload["proPrice"], "$12/mo")


class ProTierTests(ProTierHarness):
    def test_all_pages_reachable_up_to_75_percent(self):
        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com")
        seen_pages = set()
        highest = 0
        for page in range(1, 7):
            payload = self.deals(f"page={page}", headers=auth)
            self.assertTrue(payload["pro"])
            self.assertFalse(payload["proLocked"])
            self.assertEqual(payload["page"], page)
            self.assertEqual(payload["totalPages"], 6)
            self.assertEqual(payload["lockedCount"], 0)
            seen_pages.add(payload["page"])
            highest = max([highest] + [d["discountPct"] for d in payload["deals"]])
        self.assertEqual(seen_pages, set(range(1, 7)))
        self.assertEqual(highest, 75)

    def test_vault_deals_unlock(self):
        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com")
        payload = self.deals(headers=auth)
        self.assertFalse(payload["vaultLocked"])
        vault = payload["vaultDeals"]
        self.assertTrue(vault)
        self.assertLessEqual(len(vault), server.PRO_VAULT_MAX_CARDS)
        for deal in vault:
            self.assertGreaterEqual(deal["discountPct"], 41)
            self.assertLessEqual(deal["discountPct"], 75)
            self.assertEqual(deal["sellerTier"], "top")

    def test_member_email_source(self):
        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com")
        payload = self.deals(headers=auth)
        self.assertEqual(payload["proSource"], "pro_member_email")
        self.assertEqual(payload["proEmail"], "elaine@ateliervaluate.com")

    def test_non_member_email_stays_free(self):
        self.become_member()
        auth = self.signed_in("someone.else@example.com")
        payload = self.deals(headers=auth)
        self.assertFalse(payload["pro"])
        self.assertTrue(payload["proLocked"])
        self.assertTrue(all(d["discountPct"] <= 40 for d in payload["deals"]))

    def test_no_email_list_configured_means_free(self):
        auth = self.signed_in("elaine@ateliervaluate.com")
        payload = self.deals(headers=auth)
        self.assertFalse(payload["pro"])

    def test_app_metadata_is_pro_flips_pro(self):
        auth = self.signed_in("elaine@ateliervaluate.com", {"is_pro": True})
        payload = self.deals(headers=auth)
        self.assertTrue(payload["pro"])
        self.assertEqual(payload["proSource"], "supabase_app_metadata")

    def test_app_metadata_plan_name_flips_pro(self):
        auth = self.signed_in("elaine@ateliervaluate.com", {"plan": "atelier_pro"})
        payload = self.deals(headers=auth)
        self.assertTrue(payload["pro"])
        self.assertEqual(payload["proSource"], "supabase_app_metadata")

    def test_user_metadata_never_grants_pro(self):
        # raw_user_meta_data is writable by the signed-in user via
        # supabase.auth.updateUser(), so an is_pro claim there must mean nothing.
        auth = self.signed_in("buyer@example.com", {}, {"is_pro": True, "plan": "atelier_pro"})
        payload = self.deals(headers=auth)
        self.assertFalse(payload["pro"])
        self.assertTrue(payload["proLocked"])
        self.assertNotEqual(payload["proSource"], "supabase_app_metadata")

    def test_signed_in_free_account_stays_free(self):
        auth = self.signed_in("buyer@example.com", {"is_pro": False})
        payload = self.deals(headers=auth)
        self.assertFalse(payload["pro"])
        self.assertTrue(payload["proLocked"])

    def test_signed_in_member_email_flips_pro(self):
        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com", {})
        payload = self.deals(headers=auth)
        self.assertTrue(payload["pro"])
        self.assertEqual(payload["proSource"], "pro_member_email")

    def test_profiles_row_flips_pro(self):
        auth = self.signed_in("buyer@example.com", {})
        server._supabase_profile_is_pro = lambda user: True
        payload = self.deals(headers=auth)
        self.assertTrue(payload["pro"])
        self.assertEqual(payload["proSource"], "supabase_profiles")

    def test_cached_pool_is_gated_per_request(self):
        # A free visitor warms the cache; the member request must still see it all.
        free = self.deals()
        self.assertTrue(free["proLocked"])
        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com")
        member = self.deals(headers=auth)
        self.assertFalse(member["proLocked"])
        self.assertEqual(member["totalPages"], 6)


class RetiredEmailOverrideTests(ProTierHarness):
    """The unauthenticated ?email= / X-Atelier-Email Pro lever is gone."""

    def test_query_param_email_is_not_pro(self):
        self.become_member()
        payload = self.deals("email=elaine@ateliervaluate.com")
        self.assertFalse(payload["pro"])
        self.assertTrue(payload["proLocked"])
        self.assertEqual(payload["proSource"], "free")
        self.assertEqual(payload["proEmail"], "")

    def test_header_email_is_not_pro(self):
        self.become_member()
        payload = self.deals(headers={"X-Atelier-Email": "elaine@ateliervaluate.com"})
        self.assertFalse(payload["pro"])
        self.assertEqual(payload["proSource"], "free")

    def test_unknown_address_gets_no_oracle_answer(self):
        self.become_member()
        unknown = self.deals("email=guessed@example.com")
        known = self.deals("email=elaine@ateliervaluate.com")
        self.assertEqual(unknown, known)

    def test_pro_status_endpoint_ignores_supplied_email(self):
        self.become_member()
        payload = self.client.get("/api/pro-status?email=elaine@ateliervaluate.com").get_json()
        self.assertFalse(payload["pro"])
        self.assertEqual(payload["proSource"], "free")

    def test_override_flag_restores_the_lever_for_local_tests(self):
        self.become_member()
        os.environ["ALLOW_EMAIL_PRO_OVERRIDE"] = "1"
        payload = self.deals("email=elaine@ateliervaluate.com")
        self.assertTrue(payload["pro"])
        self.assertEqual(payload["proSource"], "pro_member_email")


class TierHelperTests(ProTierHarness):
    def test_deal_tier_boundaries(self):
        self.assertEqual(server.deal_tier({"discountPct": 40, "sellerTier": "top"}), "free")
        self.assertEqual(server.deal_tier({"discountPct": 41, "sellerTier": "top"}), "vault")
        self.assertEqual(server.deal_tier({"discountPct": 41, "sellerTier": "standard"}), "pro")
        self.assertEqual(server.deal_tier({"discountPct": 75, "sellerTier": "top"}), "vault")
        self.assertEqual(server.deal_tier({"discountPct": 76, "sellerTier": "top"}), "pro")
        self.assertEqual(server.deal_tier({"discountPct": 60}), "pro")  # no seller tier
        self.assertEqual(server.deal_tier({}), "free")

    def test_checkout_url_must_be_http(self):
        os.environ["PRO_CHECKOUT_URL"] = "buy.stripe.com/not-a-url"
        self.assertFalse(server.pro_checkout_ready())
        self.assertTrue(server.pro_checkout_href().startswith("mailto:"))
        os.environ["PRO_CHECKOUT_URL"] = "  https://buy.stripe.com/test_$12  "
        self.assertTrue(server.pro_checkout_ready())
        self.assertEqual(server.pro_checkout_url(), "https://buy.stripe.com/test_$12")


class SupabaseProfileLookupTests(ProTierHarness):
    """The profiles-table hook a Stripe-driven membership write lands in."""

    class Resp:
        def __init__(self, status, payload):
            self.status_code = status
            self._payload = payload

        def json(self):
            return self._payload

    def setUp(self):
        super().setUp()
        os.environ["SUPABASE_URL"] = "https://example.supabase.co"
        os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "service-role-key"
        self._orig_get = server.requests.get

    def tearDown(self):
        server.requests.get = self._orig_get
        super().tearDown()

    def profile(self, status, payload):
        server.requests.get = lambda url, **kwargs: self.Resp(status, payload)
        return REAL_PROFILE_CHECK({"id": "user-123"})

    def test_is_pro_column(self):
        self.assertTrue(self.profile(200, [{"id": "user-123", "is_pro": True}]))

    def test_plan_column(self):
        self.assertTrue(self.profile(200, [{"id": "user-123", "plan": "atelier_pro"}]))

    def test_free_row(self):
        self.assertFalse(self.profile(200, [{"id": "user-123", "is_pro": False, "plan": "free"}]))

    def test_missing_table_falls_through_to_none(self):
        self.assertIsNone(self.profile(404, {"message": "relation does not exist"}))

    def test_unreachable_does_not_raise(self):
        def boom(url, **kwargs):
            raise server.requests.RequestException("offline")

        server.requests.get = boom
        self.assertIsNone(REAL_PROFILE_CHECK({"id": "user-123"}))


class PublicConfigAndStatusTests(ProTierHarness):
    def test_public_config_exposes_pro_price_and_link(self):
        cfg = self.client.get("/api/public-config").get_json()
        self.assertEqual(cfg["proPrice"], "$12/mo")
        self.assertTrue(cfg["proCheckoutUrl"].startswith("mailto:hello@ateliervaluate.com"))
        self.assertFalse(cfg["proCheckoutReady"])
        self.assertEqual(cfg["proFreeMaxDiscount"], 40)
        self.assertEqual(cfg["proMaxDiscount"], 75)

    def test_public_config_uses_stripe_link_when_set(self):
        os.environ["PRO_CHECKOUT_URL"] = "https://buy.stripe.com/atelierpro12"
        cfg = self.client.get("/api/public-config").get_json()
        self.assertEqual(cfg["proCheckoutUrl"], "https://buy.stripe.com/atelierpro12")
        self.assertTrue(cfg["proCheckoutReady"])
        payload = self.deals()
        self.assertEqual(payload["proCheckoutUrl"], "https://buy.stripe.com/atelierpro12")
        self.assertTrue(payload["proCheckoutReady"])

    def test_pro_status_endpoint_free_and_pro(self):
        free = self.client.get("/api/pro-status").get_json()
        self.assertFalse(free["pro"])
        self.assertEqual(free["proPrice"], "$12/mo")
        self.assertTrue(free["proCheckoutUrl"].startswith("mailto:"))
        self.assertEqual(free["freePageLimit"], 1)
        self.assertEqual(free["vaultMinDiscount"], 41)

        self.become_member()
        auth = self.signed_in("elaine@ateliervaluate.com")
        member = self.client.get("/api/pro-status", headers=auth).get_json()
        self.assertTrue(member["pro"])
        self.assertEqual(member["proSource"], "pro_member_email")


if __name__ == "__main__":
    unittest.main(verbosity=2)
