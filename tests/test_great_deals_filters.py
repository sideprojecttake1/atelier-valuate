"""Unit tests for the Great Deals strict model match, seller-feedback filter and
60% / 75% discount tiers. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


ROLEX = server._curated_entry_for("Rolex Datejust 31")
CHANEL = server._curated_entry_for("Chanel Classic Flap Medium")
CARTIER = server._curated_entry_for("Cartier Love Bracelet")
KELLY = server._curated_entry_for("Hermes Kelly 28 Sellier")
OMEGA = server._curated_entry_for("Omega Speedmaster Professional Moonwatch")
GOYARD = server._curated_entry_for("Goyard Saint Louis PM")
VCA = server._curated_entry_for("Van Cleef Vintage Alhambra")
LV = server._curated_entry_for("Louis Vuitton Neverfull MM")
PRADA = server._curated_entry_for("Prada Re-Edition 2005")
DIOR = server._curated_entry_for("Dior Lady Dior Small")


def ebay_item(title, price, pct=100.0, score=500, benchmark=None, extra=None):
    item = {
        "title": title,
        "price": {"value": str(price), "currency": "USD"},
        "image": {"imageUrl": "https://i.ebayimg.com/x.jpg"},
        "itemWebUrl": "https://www.ebay.com/itm/" + str(abs(hash(title)) % 10**9),
        "condition": "Pre-owned",
        "seller": {"username": "seller", "feedbackPercentage": str(pct), "feedbackScore": score},
    }
    if extra:
        item.update(extra)
    return item


class ModelMatchTests(unittest.TestCase):
    def check(self, entry, title, expected):
        self.assertEqual(
            server._title_allowed(title, entry),
            expected,
            msg=f"{'should accept' if expected else 'should reject'}: {title}",
        )

    def test_rolex_datejust_31(self):
        # A descriptive "dial" / "bezel" is part of a real watch, not a parts listing.
        self.check(ROLEX, "Womens Rolex Datejust 31 mm Black Dial Two Tone Jubilee Diamond Watch", True)
        self.check(ROLEX, "Rolex Datejust 31mm 278274 Fluted Bezel Jubilee Silver Dial Watch", True)
        self.check(ROLEX, "Rolex Datejust 278274 Steel Jubilee 2021", True)  # ref implies 31mm
        self.check(ROLEX, "Rolex Datejust 36mm Yellow Gold Fluted Silver Diamond Dial Jubilee Watch", False)
        self.check(ROLEX, "Rolex Datejust 28mm Steel Silver Dial Watch", False)
        self.check(ROLEX, "Rolex Datejust 41mm Blue Dial Jubilee", False)
        self.check(ROLEX, "Rolex Datejust 31mm Blue Dial ONLY", False)
        self.check(ROLEX, "Rolex Datejust 31mm Jubilee Bracelet Link 18k", False)
        self.check(ROLEX, "Rolex Datejust 31mm watch box only", False)

    def test_chanel_classic_flap_medium(self):
        self.check(CHANEL, "CHANEL Classic Double Flap 25 Black Caviar Gold Hardware Chain Shoulder Bag Auth", True)
        self.check(CHANEL, "Preloved Chanel Medium Classic Flap, Black Caviar Leather, Gold Hardware", True)
        self.check(CHANEL, "Auth Chanel Classic Flap Medium Black Caviar Leather Gold Hardware Shoulder Bag", True)
        self.check(CHANEL, "CHANEL authentic Black caviar Leather Double Flap 2012 silver hardware", True)
        self.check(CHANEL, "CHANEL Coco Handle Flap Bag Red Quilted Caviar Leather Gold Hardware Small", False)
        self.check(CHANEL, "Chanel Coco Handle Medium 29cm Black Caviar Gold Hardware", False)
        self.check(CHANEL, "CHANEL Classic Jumbo Double Flap Bag Caviar Black Gold HW CC Turn-Lock", False)
        self.check(CHANEL, "Chanel Classic Flap Medium Wallet On Chain Black Caviar", False)
        self.check(CHANEL, "Chanel Boy Bag Medium Black Caviar", False)
        self.check(CHANEL, "Chanel Classic Flap Medium Empty Box Only", False)

    def test_cartier_love_bracelet_classic(self):
        self.check(CARTIER, "Cartier Love Bracelet Classic 18k Yellow Gold Size 17 with Screwdriver", True)
        self.check(CARTIER, "Cartier Love Ring 18k Yellow Gold Size 52", False)
        self.check(CARTIER, "Cartier Love Bracelet Small Model 18k Rose Gold", False)
        self.check(CARTIER, "Cartier Love Cord Bracelet", False)
        self.check(CARTIER, "Cartier Love Bracelet SM 16", False)

    def test_hermes_kelly_28_sellier(self):
        # "Shoulder Strap" describes the bag; "strap only" is a parts listing.
        self.check(KELLY, "Hermes Kelly Sellier 28 Bag Black Box Calf Leather Gold Hardware Shoulder Strap", True)
        self.check(KELLY, "Hermes Kelly28 Sellier Black Epsom Leather Gold Hardware B Stamp", True)
        self.check(KELLY, "HERMES Kelly Sellier Size 28 Epsom Gold", True)
        self.check(KELLY, "Hermes Kelly Depeches 25 Black Epsom Leather Palladium Hardware NWT", False)
        self.check(KELLY, "Hermes Kelly 32 Sellier Black Epsom Gold Hardware", False)
        self.check(KELLY, "Hermes Kelly 25 Sellier Gold Epsom", False)
        self.check(KELLY, "Hermes Kelly Wallet Epsom Gold", False)
        self.check(KELLY, "Hermes Kelly 28 Sellier Black Epsom strap only", False)

    def test_omega_speedmaster_moonwatch(self):
        self.check(OMEGA, "Omega Speedmaster Professional Moonwatch 3861 Hesalite Full Set 2023", True)
        self.check(OMEGA, "OMEGA Speedmaster Professional 1861 Hesalite Black Dial", True)
        self.check(OMEGA, "Omega Speedmaster Chronograph 38mm - Black on Bracelet", False)
        self.check(OMEGA, "OMEGA Speedmaster 3539.50", False)
        self.check(OMEGA, "Omega Speedmaster 38 Co-Axial Chronograph 324.30.38.50.06.001 2022 Full Set", False)
        self.check(OMEGA, "2022 Omega Speedmaster 38 Co-Axial Chronograph Gray Dial 324.32.38.50.06.001", False)
        self.check(OMEGA, "OMEGA Speedmaster Chrono  3539.50  mens watch", False)
        self.check(OMEGA, "Swatch Moonswatch Mission to Mars Speedmaster", False)
        self.check(OMEGA, "Omega Speedmaster Racing Co-Axial Chronograph", False)
        self.check(OMEGA, "Omega Speedmaster Reduced Automatic 3510.50", False)

    def test_goyard_saint_louis_pm(self):
        self.check(GOYARD, "Goyard Saint Louis PM Black and Tan Tote with Pouch", True)
        self.check(GOYARD, "Goyard St Louis PM Navy Blue Tote", True)
        self.check(GOYARD, "Goyard Saint Louis GM Black Tote", False)
        self.check(GOYARD, "Goyard Anjou PM Reversible Tote", False)
        self.check(GOYARD, "Goyard Saint Louis PM felt insert organizer", False)

    def test_other_curated_models(self):
        self.check(VCA, "Van Cleef & Arpels Vintage Alhambra 5 Motif Bracelet Mother of Pearl 18k", True)
        self.check(VCA, "VCA Vintage Alhambra 5-Motif Bracelet MOP", True)
        self.check(VCA, "Van Cleef Vintage Alhambra 10 Motif Necklace MOP", False)
        self.check(VCA, "Van Cleef Sweet Alhambra Bracelet Carnelian", False)

        self.check(LV, "Louis Vuitton Neverfull MM Monogram Tote with Pouch", True)
        self.check(LV, "LV Neverfull MM Damier Ebene Tote", True)
        self.check(LV, "Louis Vuitton Neverfull PM Monogram Tote", False)
        self.check(LV, "Louis Vuitton Neverfull GM Monogram", False)
        self.check(LV, "LV Neverfull MM Bag Insert Organizer", False)

        self.check(PRADA, "Prada Re-Edition 2005 Re-Nylon Bag with Chain and Pouch", True)
        self.check(PRADA, "Prada Re-Edition 2000 Re-Nylon Mini Bag", False)
        self.check(PRADA, "Prada Re-Edition 2005 Mini Bag Black", False)

        self.check(DIOR, "Dior Lady Dior Small My ABCDior Cannage Lambskin Bag with Strap", True)
        self.check(DIOR, "Dior Lady Dior My ABCDior Bag Black Cannage Lambskin", True)
        self.check(DIOR, "Dior Lady Dior Mini Bag Black Cannage", False)
        self.check(DIOR, "Dior Lady Dior Medium Bag Black Cannage", False)

    def test_global_rejects(self):
        for title in (
            "Chanel Classic Flap Medium Empty Box Only",
            "Chanel Classic Flap Medium dust bag only",
            "Rolex Datejust 31mm box only",
            "Cartier Love Bracelet receipt only",
            "Cartier Love Bracelet authentication card",
            "Chanel Classic Flap Medium replica",
            "Rolex Datejust 31mm for parts",
            "Rolex Datejust 31mm spare parts lot",
            "Rolex Datejust 31mm no watch",
            "Louis Vuitton Brown Monogram Coated Canvas Neverfull Pouch Mm (Authentic",
            "Louis Vuitton Neverfull MM Pochette only",
        ):
            self.assertFalse(server._title_allowed(title, None), msg=title)

    def test_accessory_noun_with_the_bag_it_came_with_is_fine(self):
        for title in (
            "Auth LOUIS VUITTON Neverfull MM Tote Bag w/ Pouch M41178 Monogram Pivoine",
            "GOYARD Saint Louis PM Tote Bag Canvas Leather Red with Dust Bag Pouch",
            "Louis Vuitton Neverfull MM Monogram Pouch Bag",
        ):
            self.assertTrue(server._title_allowed(title, None), msg=title)

    def test_unmatched_query_rules_are_loose_but_scoped(self):
        rules = server._generic_rules_for_query("Rolex Submariner 41mm black dial")
        self.assertTrue(server._title_allowed("Rolex Submariner 41mm Black Dial 126610", rules))
        self.assertFalse(server._title_allowed("Omega Speedmaster Professional 3861", rules))
        self.assertFalse(server._title_allowed("Rolex Submariner 41mm empty box only", rules))
        self.assertIsNone(server._generic_rules_for_query(""))


class SellerFeedbackAndTierTests(unittest.TestCase):
    def deal(self, price, pct, score, title="Chanel Medium Classic Flap Black Caviar Gold Hardware", benchmark=8200):
        item = ebay_item(title, price, pct=pct, score=score)
        if pct is None:
            item.pop("seller")
        return server._ebay_item_to_deal(item, benchmark, CHANEL)

    def test_feedback_floor(self):
        self.assertIsNone(self.deal(4100, 97.9, 900))      # below 98%
        self.assertIsNone(self.deal(4100, 98.0, 9))        # fewer than 10 ratings
        self.assertIsNone(self.deal(4100, None, None))     # missing feedback
        self.assertIsNotNone(self.deal(4100, 98.0, 10))    # exactly at both floors

    def test_standard_tier_caps_at_60(self):
        self.assertIsNotNone(self.deal(3280, 98.5, 40))    # 60% below 8,200
        self.assertIsNone(self.deal(2870, 98.5, 40))       # 65% below, standard seller
        self.assertIsNone(self.deal(2460, 99.0, 49))       # 70% below, 99% but only 49 ratings
        self.assertIsNone(self.deal(2460, 98.9, 5000))     # 70% below, big but 98.9%

    def test_top_seller_tier_allows_75(self):
        top = self.deal(2460, 99.6, 651)                   # 70% below
        self.assertIsNotNone(top)
        self.assertEqual(top["sellerTier"], "top")
        self.assertEqual(top["maxDiscountPct"], 75)
        self.assertIn("top-rated seller tier", top["whyGoodDeal"])
        self.assertIn("99.6% positive feedback", top["whyGoodDeal"])
        self.assertIsNotNone(self.deal(2050, 99.0, 50))    # exactly 75% below, exactly 99%/50
        self.assertIsNone(self.deal(1640, 99.9, 5000))     # 80% below: still too steep

    def test_wrong_model_never_becomes_a_deal(self):
        item = ebay_item("CHANEL Coco Handle Flap Bag Red Caviar Gold Hardware Small", 4100, pct=99.9, score=900)
        self.assertIsNone(server._ebay_item_to_deal(item, 8200, CHANEL))


class PriceFilterTests(unittest.TestCase):
    def test_lower_bound_opens_to_25_percent(self):
        self.assertIn("price:[2050..7544]", server._ebay_price_filter(8200))   # 25%..92%
        self.assertIn("price:[500..1564]", server._ebay_price_filter(1700))   # floor still 500
        self.assertIn("price:[4875..17940]", server._ebay_price_filter(19500))


class BuildGreatDealsWiringTests(unittest.TestCase):
    """End-to-end build with eBay stubbed out: wrong models and weak sellers drop."""

    class FakeResponse:
        def __init__(self, payload):
            self.status_code = 200
            self._payload = payload

        def json(self):
            return self._payload

    def setUp(self):
        self._orig_get = server.requests.get
        self._orig_token = server._ebay_access_token
        self._orig_env = {k: os.environ.get(k) for k in ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET")}
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        server._ebay_token_cache["token"] = ""
        server._ebay_token_cache["expires_at"] = 0.0
        server._great_deals_cache.clear()
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"

        self.items = [
            ebay_item("Hermes Kelly Sellier 28 Gold Epsom Leather Gold Hardware", 16000, 100.0, 651),
            ebay_item("Hermes Kelly Depeches 25 Black Epsom Palladium Hardware NWT", 8000, 100.0, 651),
            ebay_item("Hermes Kelly 28 Sellier Black Epsom Gold Hardware", 17000, 97.5, 800),
            ebay_item("CHANEL Coco Handle Flap Red Caviar Gold Hardware Small", 4100, 100.0, 26),
            ebay_item("CHANEL Classic Double Flap 25 Black Caviar Gold Hardware", 6000, 100.0, 26),
            ebay_item("Rolex Datejust 36mm Yellow Gold Fluted Silver Diamond Dial Jubilee", 6750, 100.0, 900),
            ebay_item("Rolex Datejust 31mm Black Dial Two Tone Jubilee", 10350, 100.0, 300),
            ebay_item("Omega Speedmaster Professional Moonwatch 3861 Hesalite Full Set", 2100, 99.8, 400),
            ebay_item("Omega Speedmaster Chronograph 38mm Black on Bracelet", 4300, 100.0, 300),
        ]
        items = self.items

        def fake_get(url, **kwargs):
            return BuildGreatDealsWiringTests.FakeResponse({"itemSummaries": items})

        server.requests.get = fake_get

    def tearDown(self):
        server.requests.get = self._orig_get
        server._ebay_access_token = self._orig_token
        for key, value in self._orig_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()

    def test_pool_is_clean(self):
        payload = server.build_great_deals("", None)
        self.assertEqual(payload["source"], "ebay_live")
        titles = [d["title"] for d in payload["deals"]]
        # Nine stub listings, but every curated query returns the same set, so the
        # pool is the de-duplicated set of acceptable cards.
        self.assertIn("Hermes Kelly Sellier 28 Gold Epsom Leather Gold Hardware", titles)
        self.assertIn("CHANEL Classic Double Flap 25 Black Caviar Gold Hardware", titles)
        self.assertIn("Rolex Datejust 31mm Black Dial Two Tone Jubilee", titles)
        self.assertIn("Omega Speedmaster Professional Moonwatch 3861 Hesalite Full Set", titles)
        for bad in (
            "Hermes Kelly Depeches 25 Black Epsom Palladium Hardware NWT",
            "Hermes Kelly 28 Sellier Black Epsom Gold Hardware",   # 97.5% seller
            "CHANEL Coco Handle Flap Red Caviar Gold Hardware Small",
            "Rolex Datejust 36mm Yellow Gold Fluted Silver Diamond Dial Jubilee",
            "Omega Speedmaster Chronograph 38mm Black on Bracelet",
        ):
            self.assertNotIn(bad, titles)
        # 2100 on the 6,300 Moonwatch benchmark is 67% below from a 99.8%/400
        # seller, so the high-rated tier must keep it.
        moons = [d for d in payload["deals"] if d["title"].startswith("Omega Speedmaster Professional")]
        self.assertTrue(moons)
        self.assertGreater(moons[0]["discountPct"], 60)
        self.assertEqual(moons[0]["sellerTier"], "top")

    def test_model_query_uses_that_models_rules(self):
        # The scanned query's own eBay search is filtered by that model's rules.
        deals = server._ebay_search("token", "camp", "Hermes Kelly 28 Sellier", 19500, rules=KELLY)
        titles = [d["title"] for d in deals]
        self.assertEqual(titles, ["Hermes Kelly Sellier 28 Gold Epsom Leather Gold Hardware"])
        # A model query returns that model only: the generic passes never reopen
        # the door to a near-neighbour like the Kelly Depeches.
        payload = server.build_great_deals("Hermes Kelly 28 Sellier", None)
        self.assertEqual(payload["scopeModel"], "Hermès Kelly 28 Sellier")
        self.assertNotIn("Hermes Kelly Depeches 25 Black Epsom Palladium Hardware NWT", [d["title"] for d in payload["deals"]])


class DealMixingTests(unittest.TestCase):
    """Page 1 must mix models and categories, never six of one model."""

    def deal(self, model, discount, price=1000, n=0):
        return {
            "title": f"{model} listing {n}",
            "dealModel": model,
            "price": f"${price:,}",
            "priceUsd": price,
            "benchmark": 2000,
            "discountPct": discount,
            "url": f"https://www.ebay.com/itm/{abs(hash(model)) % 9999}-{n}",
            "source": "ebay_live",
        }

    def models(self, deals):
        return [server._deal_group_label(d) for d in deals]

    def test_six_of_one_model_never_fills_page_one(self):
        deals = [self.deal("Goyard Saint Louis PM", 60 - i, 700 + i, i) for i in range(8)]
        deals.append(self.deal("Rolex Datejust 31mm", 55, 5000))
        deals.append(self.deal("Cartier Love Bracelet Classic", 50, 3000))
        page_one = server._mix_deals_by_model(deals)[:server.GREAT_DEALS_PAGE_SIZE]
        models = self.models(page_one)
        self.assertEqual(len(set(models)), 3, msg=models)
        self.assertEqual(models[:3], ["Goyard Saint Louis PM", "Rolex Datejust 31mm", "Cartier Love Bracelet Classic"])
        # The Goyard listings continue round-robin on the following pages.
        self.assertEqual(models.count("Goyard Saint Louis PM"), 4)
        self.assertEqual(page_one[0]["discountPct"], 60)  # its best discount still leads

    def test_page_one_spans_both_categories_and_models(self):
        bag_models = [
            "Chanel Classic Flap Medium",
            "Hermès Kelly 28 Sellier",
            "Goyard Saint Louis PM",
            "Louis Vuitton Neverfull MM",
            "Prada Re-Edition 2005",
            "Dior Lady Dior Small",
        ]
        deals = []
        for i, model in enumerate(bag_models):
            deals += [self.deal(model, 40 - i, 1000 + i * 10, n) for n in range(2)]
        deals.append(self.deal("Omega Speedmaster Moonwatch Hesalite", 20, 5000))
        deals.append(self.deal("Rolex Datejust 31mm", 19, 9000))
        deals.append(self.deal("Cartier Love Bracelet Classic", 18, 5000))
        page_one = server._mix_deals_by_model(deals)[:server.GREAT_DEALS_PAGE_SIZE]
        models = self.models(page_one)
        self.assertEqual(len(set(models)), 6, msg=models)
        categories = {server._deal_category(m) for m in models}
        self.assertEqual(categories, {"watch", "handbag", "jewelry"}, msg=models)

    def test_scanned_query_keeps_the_first_seat(self):
        deals = [self.deal("Chanel Classic Flap Medium", 45, 4000, n) for n in range(3)]
        deals += [self.deal("Rolex Datejust 31mm", 30, 9000), self.deal("Cartier Love Bracelet Classic", 25, 4700)]
        mixed = server._mix_deals_by_model(deals, primary_group="Rolex Datejust 31mm")
        self.assertEqual(self.models(mixed)[0], "Rolex Datejust 31mm")
        self.assertEqual(len(set(self.models(mixed)[:3])), 3)

    def test_discount_order_inside_a_model_group(self):
        deals = [self.deal("Rolex Datejust 31mm", pct, 9000 - pct, pct) for pct in (12, 58, 31)]
        deals.append(self.deal("Chanel Classic Flap Medium", 20, 6000))
        mixed = server._mix_deals_by_model(deals)
        rolex = [d["discountPct"] for d in mixed if server._deal_group_label(d) == "Rolex Datejust 31mm"]
        self.assertEqual(rolex, [58, 31, 12])

    def test_empty_pool(self):
        self.assertEqual(server._mix_deals_by_model([]), [])


class BuildGreatDealsMixingTests(unittest.TestCase):
    """build_great_deals pools many models, and pagination keeps them mixed."""

    def setUp(self):
        self._orig_search = server._ebay_search
        self._orig_token = server._ebay_access_token
        self._orig_env = {k: os.environ.get(k) for k in ("EBAY_CLIENT_ID", "EBAY_CLIENT_SECRET")}
        os.environ["EBAY_CLIENT_ID"] = "test"
        os.environ["EBAY_CLIENT_SECRET"] = "test"
        server._ebay_access_token = lambda client_id, client_secret: "fake-token"
        server._great_deals_cache.clear()

        per_model = {
            "Rolex Datejust 31mm": 5,
            "Chanel Classic Flap Medium": 5,
            "Cartier Love Bracelet Classic": 4,
            "Hermès Kelly 28 Sellier": 3,
            "Omega Speedmaster Moonwatch Hesalite": 3,
        }

        def fake_search(token, campaign_id, query, benchmark, limit=12, rules=None, group=None):
            decks = per_model.get(group, 0)
            return [
                {
                    "title": f"{group} live listing {n}",
                    "dealModel": group,
                    "price": f"${benchmark - (n + 1) * 100:,}",
                    "priceUsd": float(benchmark - (n + 1) * 100),
                    "benchmark": benchmark,
                    "discountPct": 60 - n * 3,
                    "url": f"https://www.ebay.com/itm/{abs(hash(group)) % 9999}{n}",
                    "source": "ebay_live",
                }
                for n in range(decks)
            ]

        server._ebay_search = fake_search

    def tearDown(self):
        server._ebay_search = self._orig_search
        server._ebay_access_token = self._orig_token
        for key, value in self._orig_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        server._great_deals_cache.clear()

    def test_page_one_and_page_two_stay_mixed(self):
        payload = server.build_great_deals("", None)
        self.assertEqual(payload["source"], "ebay_live")
        self.assertEqual(len(payload["deals"]), 20)

        page_one = server._paginate_deals(payload, 1, server.GREAT_DEALS_PAGE_SIZE)
        models = [server._deal_group_label(d) for d in page_one["deals"]]
        self.assertEqual(len(models), 6)
        self.assertEqual(len(set(models)), 5, msg=models)  # 5 models exist, none repeats
        self.assertLessEqual(models.count("Rolex Datejust 31mm"), 1)
        categories = {server._deal_category(m) for m in models}
        self.assertEqual(categories, {"watch", "handbag", "jewelry"}, msg=models)

        page_two = server._paginate_deals(payload, 2, server.GREAT_DEALS_PAGE_SIZE)
        models_two = [server._deal_group_label(d) for d in page_two["deals"]]
        self.assertEqual(len(set(models_two)), 5, msg=models_two)  # rotation continues

    def test_scanned_query_returns_that_model_only(self):
        # A scan filters Great Deals to the scanned model; the mixed deck is what
        # "Show all deals" asks for, with no query.
        payload = server.build_great_deals("Rolex Datejust 31", None)
        models = [server._deal_group_label(d) for d in payload["deals"]]
        self.assertEqual(set(models), {"Rolex Datejust 31mm"})
        self.assertTrue(payload["scoped"])
        self.assertEqual(payload["scopeModel"], "Rolex Datejust 31mm")
        self.assertGreater(len(models), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
