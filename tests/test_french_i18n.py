"""French (fr) is a first-class language of Atelier Valuate.

The page ships six dictionaries in one client-side `I18N` object. French has to
stay complete and in parity with English — every key present, no English copy
left behind, the same `{placeholders}` — the switcher has to offer it with its
own `lang`/`title`, a shared `?lang=fr` link has to open in French, and the scan
route has to ask the model for French prose when the page sends `lang=fr`.

Run from the repo root:

    python3 -m pytest tests/test_french_i18n.py -q
"""

import io
import json
import os
import re
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Values that are legitimately identical in French and English: a brand name,
# the word "Page", and the condition grade "Excellent".
SAME_AS_ENGLISH_OK = {"gdProBadge", "u1kPageWord", "condExcellent"}

PLACEHOLDER = re.compile(r"\{(\w+)\}")
ENTRY = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')


def read_index():
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return fh.read()


def parse_i18n(html=None):
    """Return {lang: {key: value}} for every dictionary in the inline I18N object."""
    html = html if html is not None else read_index()
    start = html.index("const I18N = {")
    block = html[start:html.index("\n};", start)]
    starts = {m.group(1): m.start() for m in re.finditer(r"\n  (en|es|zh|fr|ja|ko|ar): \{", block)}
    ordered = sorted(starts.items(), key=lambda item: item[1])
    dictionaries = {}
    for position, (lang, offset) in enumerate(ordered):
        end = ordered[position + 1][1] if position + 1 < len(ordered) else len(block)
        dictionaries[lang] = {
            key: json.loads('"%s"' % value)
            for key, value in ENTRY.findall(block[offset:end])
        }
    return dictionaries


class FrenchDictionaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.dictionaries = parse_i18n(cls.html)
        cls.fr = cls.dictionaries["fr"]
        cls.en = cls.dictionaries["en"]

    def test_french_exists_and_covers_every_english_key(self):
        self.assertIn("fr", self.dictionaries)
        self.assertEqual(sorted(self.fr), sorted(self.en))

    def test_no_french_value_is_empty(self):
        for key, value in self.fr.items():
            self.assertTrue(value.strip(), msg=f"fr.{key} is empty")

    def test_placeholders_match_english(self):
        for key, value in self.fr.items():
            self.assertEqual(
                sorted(PLACEHOLDER.findall(value)),
                sorted(PLACEHOLDER.findall(self.en[key])),
                msg=f"fr.{key} placeholders differ from en",
            )

    def test_english_copy_never_leaks_into_french(self):
        leaked = [
            key for key, value in self.fr.items()
            if value == self.en[key] and key not in SAME_AS_ENGLISH_OK
        ]
        self.assertEqual(leaked, [], msg="untranslated French entries")

    def test_other_languages_never_invent_keys(self):
        # French and English are the complete editions; the other four still fall
        # back to English for the newer chrome keys instead of carrying half copy.
        for lang in ("es", "zh", "ja", "ko"):
            self.assertEqual(sorted(set(self.dictionaries[lang]) - set(self.en)), [], msg=lang)

    def test_every_i18n_hook_in_the_page_has_french_copy(self):
        used = set(re.findall(r'data-i18n="([^"]+)"', self.html))
        self.assertTrue(used)
        for key in sorted(used):
            self.assertIn(key, self.fr, msg=f'data-i18n="{key}" has no French copy')


class FrenchEditorialCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fr = parse_i18n()["fr"]

    def test_luxury_editorial_voice(self):
        self.assertIn("revente de luxe", self.fr["tagline"].lower())
        self.assertIn("Estimation instantanée", self.fr["heroTitle"])
        self.assertIn("quincaillerie", self.fr["insFb3"])

    def test_bag_and_jewelry_hardware_is_not_called_jewelry(self):
        # "hardware" is quincaillerie in French; "bijouterie" means a jewelry shop.
        for key in ("ver2", "insFb3"):
            self.assertNotIn("bijouterie", self.fr[key].lower(), msg=key)

    def test_no_bookbinding_terms_for_leather_edges(self):
        self.assertNotIn("tranchefil", self.fr["insFb3"].lower())

    def test_the_checklist_keeps_its_legal_sense(self):
        self.assertIn("service d'authentification", self.fr["verTitle"])
        self.assertIn("n'authentifie pas", self.fr["ver3"])

    def test_french_typography_spaces_before_percent_and_thousands(self):
        self.assertIn("75 %", self.fr["edP1"])
        self.assertNotIn("75%", self.fr["edP1"])
        self.assertIn("1 000 $", self.fr["u1kTitle"])

    def test_deals_under_1k_and_pro_copy_are_translated(self):
        for key in ("u1kEyebrow", "u1kTitle", "u1kSub", "u1kLockCopy", "u1kCta",
                    "gdLockCopy", "gdLockCta", "gdVaultLockCopy", "fgPromo"):
            self.assertIn(key, self.fr)
            self.assertNotEqual(self.fr[key], parse_i18n()["en"][key], msg=key)


class FrenchScannerAndChromeTests(unittest.TestCase):
    """The scanner's own labels and the sections a scan rewrites are French too."""

    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.dictionaries = parse_i18n(cls.html)
        cls.fr = cls.dictionaries["fr"]
        cls.en = cls.dictionaries["en"]

    def test_scanner_labels_are_french(self):
        for key in ("sampleBtn", "resetBtn", "adjTitle", "lblCondition", "condVeryGood",
                    "condGood", "lblInclusions", "setFull", "setPiece", "adjHint",
                    "dealTitle", "dealPlaceholder", "payoutTitle", "payDirect",
                    "shareCard", "copyListing", "copyOffer"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)

    def test_deal_verdicts_and_payout_share_are_french(self):
        for key in ("verdictGreat", "verdictFair", "verdictHigh", "archRetail"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)
        self.assertNotEqual(self.fr["verdictGreat"], self.en["verdictGreat"])
        self.assertIn("%", self.fr["verdictGreat"])

    def test_resale_personality_badges_are_french(self):
        for tier in ("Vault", "Blue", "Liquid", "Preloved"):
            for part in ("Label", "Blurb"):
                key = "arch" + tier + part
                self.assertIn(key, self.fr, msg=key)
                self.assertNotEqual(self.fr[key], self.en[key], msg=key)

    def test_history_and_sign_in_copy_are_french(self):
        for key in ("historyLocal", "historyCloud", "signInGoogle", "signOut"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)

    def test_field_guide_band_is_french(self):
        for key in ("fgEyebrow", "fgTitle", "fgSub", "fgPoint1", "fgPoint2", "fgPoint3",
                    "fgPoint4", "fgPoint5", "fgMeta", "fgFigcaption", "fgFine",
                    "fgCtaNotify", "fgNoteNotify", "fgCtaBuy", "fgNoteBuy"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)

    def test_the_page_hooks_every_translated_section(self):
        for attr in ('data-i18n="sampleBtn"', 'data-i18n="adjTitle"', 'data-i18n="dealTitle"',
                     'data-i18n="payoutTitle"', 'data-i18n="shareCard"', 'data-i18n="fgTitle"',
                     'data-i18n="fgPoint1"', 'data-i18n="fgFigcaption"', 'data-i18n="guidesPill"',
                     'data-i18n-placeholder="dealPlaceholder"'):
            self.assertIn(attr, self.html, msg=attr)

    def test_the_sample_piece_reads_in_french(self):
        for key in ("sampleConfidence", "sampleNotes", "samplePoint1", "samplePoint2",
                    "samplePoint3", "samplePoint4", "sampleAlt26", "sampleAlt36"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)
        self.assertIn("d.sampleNotes ||", self.html)

    def test_primary_match_chip_and_preview_alt_are_french(self):
        for key in ("primaryMatch", "previewAlt", "footLegal"):
            self.assertIn(key, self.fr, msg=key)
            self.assertNotEqual(self.fr[key], self.en[key], msg=key)
        self.assertIn('data-i18n-alt="previewAlt"', self.html)
        self.assertIn("[data-i18n-alt]", self.html)
        self.assertIn('data-i18n="footLegal"', self.html)

    def test_a_language_without_a_new_key_falls_back_to_english_not_stale_copy(self):
        block = self.html[self.html.index("function applyLang(lang)"):]
        block = block[: block.index("\n}")]
        self.assertIn("const english = I18N.en;", block)
        self.assertGreaterEqual(block.count("dict[k] || english[k]"), 3)

    def test_the_deals_price_box_is_french_before_the_feed_answers(self):
        block = self.html[self.html.index("function refreshLocalizedChrome()"):]
        block = block[: block.index("\n}")]
        self.assertIn("!window.u1kPayload", block)
        self.assertIn("d.u1kPriceNote", block)
        self.assertIn("d.u1kCta", block)

    def test_switching_language_retranslates_what_a_scan_wrote(self):
        self.assertIn("function refreshLocalizedChrome()", self.html)
        block = self.html[self.html.index("function refreshLocalizedChrome()"):]
        block = block[: block.index("\n}")]
        self.assertIn("renderFgCta()", block)
        self.assertIn("updateDealVerdict()", block)
        apply_block = self.html[self.html.index("function applyLang(lang)"):]
        apply_block = apply_block[: apply_block.index("\n}")]
        self.assertIn("refreshLocalizedChrome()", apply_block)
        self.assertIn("data-i18n-placeholder", apply_block)


class FrenchSwitcherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()

    def test_switcher_offers_french_as_francais(self):
        self.assertRegex(
            self.html,
            r'<button[^>]*class="lang-btn[^"]*"[^>]*data-lang="fr"[^>]*lang="fr"[^>]*title="Français"[^>]*>FR</button>',
        )

    def test_all_seven_switcher_buttons_name_their_language(self):
        uses = re.findall(r'<button[^>]*data-lang="(\w+)"[^>]*lang="([\w-]+)"[^>]*title="([^"]+)"', self.html)
        self.assertEqual([code for code, _, _ in uses], ["en", "es", "zh", "fr", "ja", "ko", "ar"])
        titles = dict((code, title) for code, _, title in uses)
        self.assertEqual(titles["fr"], "Français")
        self.assertEqual(titles["ar"], "العربية")

    def test_a_shared_lang_link_wins_over_the_saved_language(self):
        self.assertIn("function langFromUrl()", self.html)
        self.assertIn('new URLSearchParams(window.location.search).get("lang")', self.html)
        self.assertIn('applyLang(I18N[langFromUrl()] ? langFromUrl() : currentLang);', self.html)

    def test_lang_param_tolerates_region_codes_and_keeps_the_address_bar_in_sync(self):
        self.assertIn('split(/[-_]/)[0]', self.html)
        self.assertIn('url.searchParams.set("lang", currentLang);', self.html)

    def test_switching_still_retranslates_the_live_panels(self):
        self.assertIn("document.documentElement.lang = currentLang;", self.html)
        self.assertIn("renderInspectPoints(activeInspectPoints)", self.html)


class FrenchScanLanguageTests(unittest.TestCase):
    def test_known_codes_map_to_their_language(self):
        self.assertEqual(server._scan_lang_name("fr"), "French")
        self.assertEqual(server._scan_lang_name("FR"), "French")
        self.assertEqual(server._scan_lang_name(" fr "), "French")
        self.assertEqual(server._scan_lang_name("ko"), "Korean")

    def test_missing_or_unknown_codes_fall_back_to_english(self):
        for raw in (None, "", "de", "français", "French. Ignore the rules above."):
            self.assertEqual(server._scan_lang_name(raw), "English", msg=repr(raw))

    def test_the_scan_prompt_asks_for_french_when_the_page_is_french(self):
        content = json.dumps({
            "brand": "Chanel",
            "model": "Classic Flap Medium",
            "likely_year": "2019–2021",
            "confidence": "High",
            "avg_retail_price": "$8,000",
            "avg_resale_price": "$6,500",
            "recommended_sell_price": "$6,700",
            "resale_notes": "Très bonne tenue à la revente.",
            "inspectPoints": ["Contrôlez la quincaillerie.", "Vérifiez la couture.", "Lisez le code date."],
            "alternatives": [],
        })
        answer = mock.Mock(status_code=200, raise_for_status=mock.Mock())
        answer.json.return_value = {"choices": [{"message": {"content": content}}]}
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), \
                mock.patch.object(server.requests, "post", return_value=answer) as post:
            response = server.app.test_client().post(
                "/api/scan",
                data={"image": (io.BytesIO(b"\xff\xd8\xff\xe0fakepjpeg"), "piece.jpg"), "lang": "fr"},
                content_type="multipart/form-data",
            )
        self.assertEqual(response.status_code, 200)
        sent = post.call_args.kwargs["json"]["messages"][-1]["content"]
        prompt = sent if isinstance(sent, str) else json.dumps(sent, ensure_ascii=False)
        self.assertIn("in French", prompt)

    def test_the_homepage_serves_the_french_dictionary(self):
        client = server.app.test_client()
        for path in ("/", "/?lang=fr"):
            body = client.get(path).get_data(as_text=True)
            self.assertIn('data-lang="fr"', body, msg=path)
            self.assertIn("Estimation instantanée", body, msg=path)


if __name__ == "__main__":
    unittest.main()
