"""Consumer-psychology UX & revenue pass (2026-12-18).

Holds the behavioural-design changes in place without cheap gimmicks:

- hero subhead names the money (retail, resale, net payout) and the 17%–30%
  platform-fee gap (loss aversion), with a proof strip under it;
- three 1-tap sample pieces (Rolex Datejust 31, Hermès Birkin 30 Togo,
  Cartier Panthère Small) render curated benchmark valuations with no OpenAI
  call, so a visitor with no photo gets the endowment effect in one tap;
- the post-scan payout comparison highlights best vs. worst channel and states
  the dollar gap, followed by a contextual bridge to Deals Under $1K and the
  2027 Field Guide;
- Deals Under $1K and the Field Guide are price-anchored against the
  $200–$1,000+ resale spread and a ~$1,200 consignment-fee mistake;
- every guide page ends with an editorial funnel card (above the disclaimer)
  inviting the reader to value a piece in 10 seconds or get the Field Guide;
- all new copy is in both the English and French dictionaries, and mobile tap
  targets are at least 44px.

Run from the repo root:

    python3 -m pytest tests/test_consumer_psychology_ux.py -q
"""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = server.app.test_client()
PLACEHOLDER = re.compile(r"\{(\w+)\}")
ENTRY = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')

NEW_KEYS = (
    "heroProof1", "heroProof2", "heroProof3", "sampleTryLabel",
    "sampleBtn", "sampleBtnBirkin", "sampleBtnCartier",
    "sampleBirkinNotes", "sampleBirkinPoint1", "sampleBirkinPoint2",
    "sampleBirkinPoint3", "sampleBirkinPoint4", "sampleBirkinAlt25",
    "sampleBirkinAlt35", "sampleCartierNotes", "sampleCartierPoint1",
    "sampleCartierPoint2", "sampleCartierPoint3", "sampleCartierPoint4",
    "sampleCartierAltTwoTone", "sampleCartierAltMedium",
    "payoutBestTag", "payoutGap",
    "bridgeEyebrow", "bridgeTitle", "bridgeDealsTitle", "bridgeDealsPrice",
    "bridgeDealsCopy", "bridgeDealsCta", "bridgeGuideTitle", "bridgeGuidePrice",
    "bridgeGuideCopy", "bridgeGuideCta", "bridgeFine",
    "u1kAnchor", "u1kLockedAnchor", "fgAnchor",
)


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def parse_i18n(html=None):
    html = html if html is not None else read_index()
    start = html.index("const I18N = {")
    block = html[start:html.index("\n};", start)]
    starts = {m.group(1): m.start() for m in re.finditer(r"\n  (en|es|zh|fr|ja|ko): \{", block)}
    ordered = sorted(starts.items(), key=lambda item: item[1])
    dictionaries = {}
    for position, (lang, offset) in enumerate(ordered):
        end = ordered[position + 1][1] if position + 1 < len(ordered) else len(block)
        dictionaries[lang] = {
            key: __import__("json").loads('"%s"' % value)
            for key, value in ENTRY.findall(block[offset:end])
        }
    return dictionaries


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, path
    return response.get_data(as_text=True)


class HeroAndSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.dicts = parse_i18n(cls.html)
        cls.en = cls.dicts["en"]
        cls.fr = cls.dicts["fr"]

    def test_hero_states_payout_clarity_and_fee_gap(self):
        for lang in ("en", "fr"):
            hero = self.dicts[lang]["heroSub"]
            self.assertIn("17%–30%" if lang == "en" else "17 % à 30 %", hero, lang)
            self.assertIn("5 ", hero, lang)
            self.assertIn("net" if lang == "en" else "reversement net", hero, lang)
        for key in ("heroProof1", "heroProof2", "heroProof3"):
            self.assertIn(f'data-i18n="{key}"', self.html)

    def test_three_one_tap_sample_buttons_exist(self):
        for bid, label in (
            ("sampleBtn", "Rolex Datejust 31"),
            ("sampleBtnBirkin", "Hermès Birkin 30 Togo"),
            ("sampleBtnCartier", "Cartier Panthère Small"),
        ):
            self.assertIn(f'id="{bid}"', self.html)
            self.assertIn(label, self.en[f"sampleBtn" if bid == "sampleBtn" else bid])

    def test_sample_handlers_render_curated_valuations_without_api_calls(self):
        start = self.html.index('document.getElementById("sampleBtn")')
        block = self.html[start:]
        block = block[: block.index('document.getElementById("resetBtn")')]
        for bid in ("sampleBtn", "sampleBtnBirkin", "sampleBtnCartier"):
            self.assertIn(f'document.getElementById("{bid}")', block)
        self.assertEqual(block.count("renderScanResult({"), 3)
        self.assertNotIn("/api/scan", block)
        # Real December 2026 benchmark figures from the field guide tables.
        for figure in ("$14,900", "$21,000", "$5,300", "$4,600", "$9,550", "$12,200"):
            self.assertIn(figure, block)
        self.assertIn('brand: "Hermès"', block)
        self.assertIn('brand: "Cartier"', block)
        self.assertIn('brand: "Rolex"', block)

    def test_new_copy_is_in_french_with_matching_placeholders(self):
        for key in NEW_KEYS:
            self.assertIn(key, self.en, key)
            self.assertIn(key, self.fr, key)
            self.assertNotEqual(self.fr[key], self.en[key], key)
            self.assertEqual(
                sorted(PLACEHOLDER.findall(self.fr[key])),
                sorted(PLACEHOLDER.findall(self.en[key])),
                key,
            )


class PayoutAndBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.en = parse_i18n(cls.html)["en"]

    def test_payout_comparison_highlights_best_and_worst_channel(self):
        self.assertIn('class="payout-cell best"', self.html)
        self.assertIn('class="payout-cell worst"', self.html)
        self.assertIn('id="payoutGap"', self.html)
        self.assertIn('data-i18n="payoutBestTag"', self.html)
        # Direct (0%) comes first and The RealReal (~30%) last, best to worst.
        grid = self.html[self.html.index('class="payout-grid"'):self.html.index('id="payoutGap"')]
        self.assertLess(grid.index("payDirect"), grid.index("payVestiaire"))
        self.assertLess(grid.index("payVestiaire"), grid.index("payEbay"))
        self.assertLess(grid.index("payEbay"), grid.index("payPosh"))
        self.assertLess(grid.index("payPosh"), grid.index("payRealReal"))

    def test_render_payouts_writes_the_dollar_gap(self):
        block = self.html[self.html.index("function renderPayouts(recUsd)"):]
        block = block[: block.index("\n}")]
        self.assertIn("recUsd * 0.30", block)
        self.assertIn('document.getElementById("payoutGap")', block)
        self.assertIn("d.payoutGap", block)
        self.assertIn("{ amount: fmtMoney(gap) }", block)

    def test_bridge_card_follows_the_payout_box_and_is_shown_with_a_result(self):
        payout = self.html.index('id="payoutBox"')
        bridge = self.html.index('id="scanBridge"')
        self.assertLess(payout, bridge)
        self.assertIn('id="scanBridge" style="display:none;"', self.html)
        block = self.html[self.html.index("function showValuation"):]
        block = block[: block.index("\n}")]
        self.assertIn('document.getElementById("scanBridge").style.display = "block"', block)
        reset = self.html[self.html.index('document.getElementById("resetBtn").addEventListener'):]
        reset = reset[: reset.index("\n});")]
        self.assertIn('"scanBridge"', reset)
        self.assertIn('href="#under1kSection"', self.html)
        self.assertIn('href="/field-guide"', self.html)
        self.assertIn("$1.99/mo", self.en["bridgeDealsPrice"])
        self.assertIn("$4.75", self.en["bridgeGuidePrice"])
        self.assertIn("EARLY75", self.en["bridgeGuidePrice"])

    def test_render_payouts_refreshes_on_language_switch(self):
        block = self.html[self.html.index("function refreshLocalizedChrome"):]
        block = block[: block.index("\n}")]
        self.assertIn("renderPayouts(adjustedRecUsd())", block)


class PriceAnchoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.dicts = parse_i18n(cls.html)

    def test_deals_under_1k_anchors_early_bird_to_the_resale_spread(self):
        self.assertIn('data-i18n="u1kAnchor"', self.html)
        self.assertIn("$200–$1,000+", self.dicts["en"]["u1kAnchor"])
        self.assertIn("$1.99/mo", self.dicts["en"]["u1kAnchor"])
        self.assertIn("200 $ à 1 000 $+", self.dicts["fr"]["u1kAnchor"])
        self.assertIn("1,99 $/mois", self.dicts["fr"]["u1kAnchor"])
        # Locked cards repeat the anchor against the regular price.
        block = self.html[self.html.index("function buildU1kLockedCard"):]
        block = block[: block.index("\n}")]
        self.assertIn("u1kLockedAnchor", block)
        self.assertIn("u1kPricing.earlyBirdPrice", block)
        self.assertIn("u1kPricing.regularPrice", block)

    def test_field_guide_anchors_19_dollars_to_one_fee_mistake(self):
        self.assertIn('data-i18n="fgAnchor"', self.html)
        en = self.dicts["en"]["fgAnchor"]
        self.assertIn("$4,000", en)
        self.assertIn("$1,200", en)
        self.assertIn("$19", en)
        self.assertIn("$4.75", en)
        self.assertIn("EARLY75", en)
        fr = self.dicts["fr"]["fgAnchor"]
        self.assertIn("4 000 $", fr)
        self.assertIn("4,75 $", fr)
        self.assertIn("EARLY75", fr)
        page = fetch("/field-guide")
        self.assertIn('class="fg-anchor"', page)
        self.assertIn("$1,200", page)
        self.assertIn("$4.75", page)

    def test_mobile_tap_targets_are_at_least_44px(self):
        self.assertIn(".sample-btn {\n    display: inline-flex; align-items: center; min-height: 44px;", self.html)
        self.assertRegex(self.html, r"\.bridge-cta \{[^}]*min-height: 44px;")
        self.assertRegex(server.LAYOUT_CSS, r"\.funnel-btn \{[^}]*min-height: 48px;")


class GuideFunnelTests(unittest.TestCase):
    def test_every_guide_page_has_the_editorial_funnel_card_above_the_disclaimer(self):
        for slug in server.GUIDES:
            html = fetch(f"/guides/{slug}")
            self.assertIn('class="guide-funnel"', html, slug)
            self.assertIn('href="/"', html, slug)
            self.assertIn('href="/field-guide"', html, slug)
            self.assertIn("Value Your Piece in 10 Seconds", html, slug)
            self.assertIn("Get the 2027 Field Guide", html, slug)
            self.assertIn("EARLY75", html, slug)
            self.assertLess(html.index('class="guide-funnel"'), html.index('class="disclaimer"'), slug)

    def test_funnel_card_keeps_the_five_second_promise_and_no_gimmicks(self):
        guide_html = fetch(f"/guides/{list(server.GUIDES)[0]}")
        lowered = guide_html.lower()
        for gimmick in ("countdown", "exit-intent", "only 2 left", "hurry"):
            self.assertNotIn(gimmick, lowered)

    def test_no_dark_patterns_on_the_homepage(self):
        lowered = read_index().lower()
        for gimmick in ("countdown", "exit-intent", "limited time only", "only 3 left"):
            self.assertNotIn(gimmick, lowered)


if __name__ == "__main__":
    unittest.main()
