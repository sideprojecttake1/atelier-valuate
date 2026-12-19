"""Arabic (ar) is a first-class right-to-left language of Atelier Valuate.

The page ships seven client-side dictionaries in one inline `I18N` object.
Arabic has to stay complete and in parity with English — every key present, no
English copy left behind, the same `{placeholders}` — the switcher has to offer
it as العربية with `lang="ar"`, a shared `?lang=ar` link has to open rendered
server-side as `<html lang="ar" dir="rtl">` with an Arabic title, description,
og:locale and canonical, the hreflang cluster and sitemap have to declare `ar`
reciprocally, and switching back to any other language has to restore `ltr`.

Run from the repo root:

    python3 -m pytest tests/test_arabic_rtl.py -q
"""

import io
import json
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A brand name that is intentionally identical in Arabic and English.
SAME_AS_ENGLISH_OK = {"gdProBadge"}

# Pure brand/plan/price labels have no words to translate (price strings carry
# bidi-isolation marks, so they still differ from English byte-for-byte).
NO_ARABIC_SCRIPT_OK = {
    "gdProBadge", "gdLockEyebrow", "u1kLockEyebrow", "wfPrice", "bridgeWeeklyPrice",
}

ARABIC = re.compile(r"[\u0600-\u06FF]")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
ENTRY = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')

SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML_NS = "http://www.w3.org/1999/xhtml"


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


def tag(html, pattern):
    import html as html_lib
    match = re.search(pattern, html, re.S)
    return html_lib.unescape(match.group(1)) if match else ""


class ArabicDictionaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()
        cls.dictionaries = parse_i18n(cls.html)
        cls.ar = cls.dictionaries["ar"]
        cls.en = cls.dictionaries["en"]

    def test_arabic_exists_and_covers_every_english_key(self):
        self.assertIn("ar", self.dictionaries)
        self.assertEqual(sorted(self.ar), sorted(self.en))
        # 219 keys before the scanner-credits / 1-Year Early-Bird paywall (28 new keys)
        self.assertEqual(len(self.ar), 247)

    def test_no_arabic_value_is_empty(self):
        for key, value in self.ar.items():
            self.assertTrue(value.strip(), msg=f"ar.{key} is empty")

    def test_placeholders_match_english(self):
        for key, value in self.ar.items():
            self.assertEqual(
                sorted(PLACEHOLDER.findall(value)),
                sorted(PLACEHOLDER.findall(self.en[key])),
                msg=f"ar.{key} placeholders differ from en",
            )

    def test_english_copy_never_leaks_into_arabic(self):
        leaked = [
            key for key, value in self.ar.items()
            if value == self.en[key] and key not in SAME_AS_ENGLISH_OK
        ]
        self.assertEqual(leaked, [], msg="untranslated Arabic entries")

    def test_every_arabic_value_carries_arabic_script(self):
        # Every translated line reads in Arabic script (digits, brands and
        # punctuation are allowed inside it).
        non_arabic = [
            key for key, value in self.ar.items()
            if key not in NO_ARABIC_SCRIPT_OK and not ARABIC.search(value)
        ]
        self.assertEqual(non_arabic, [], msg="entries with no Arabic script")

    def test_every_i18n_hook_in_the_page_has_arabic_copy(self):
        used = set(re.findall(r'data-i18n="([^"]+)"', self.html))
        self.assertTrue(used)
        for key in sorted(used):
            self.assertIn(key, self.ar, msg=f'data-i18n="{key}" has no Arabic copy')
        for key in sorted(set(re.findall(r'data-i18n-placeholder="([^"]+)"', self.html))):
            self.assertIn(key, self.ar, msg=f'data-i18n-placeholder="{key}" has no Arabic copy')
        for key in sorted(set(re.findall(r'data-i18n-alt="([^"]+)"', self.html))):
            self.assertIn(key, self.ar, msg=f'data-i18n-alt="{key}" has no Arabic copy')

    def test_other_languages_never_invent_keys(self):
        for lang in ("es", "zh", "ja", "ko"):
            self.assertEqual(sorted(set(self.dictionaries[lang]) - set(self.en)), [], msg=lang)


class ArabicEditorialAndLegalCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ar = parse_i18n()["ar"]
        cls.en = parse_i18n()["en"]

    def test_luxury_editorial_voice(self):
        self.assertIn("إعادة بيع الفخامة", self.ar["tagline"])
        self.assertIn("تقييم فوري", self.ar["heroTitle"])
        self.assertIn("الكماليات المعدنية", self.ar["insFb3"])
        self.assertIn("سعر البوتيك", self.ar["lblRetail"])

    def test_bag_and_jewelry_hardware_uses_the_right_term(self):
        # Hardware on a bag is الكماليات المعدنية, not jewelry (مجوهرات).
        for key in ("ver2", "insFb3"):
            self.assertNotIn("مجوهرات", self.ar[key], msg=key)

    def test_the_checklist_keeps_its_legal_sense(self):
        self.assertIn("خدمة مصادقة", self.ar["verTitle"])
        self.assertIn("لا تصادق", self.ar["ver3"])
        self.assertIn("خدمة مصادقة", self.ar["insDisc"])
        self.assertIn("غير تابعة", self.ar["insDisc"])

    def test_legal_and_affiliate_disclosures_are_arabic(self):
        for key in ("footLegal", "compsDisc", "gdFoot", "u1kFoot", "bridgeFine", "fgFine"):
            self.assertIn(key, self.ar, msg=key)
            self.assertNotEqual(self.ar[key], self.en[key], msg=key)
        self.assertIn("عمولة", self.ar["footLegal"])
        self.assertIn("العلامات التجارية", self.ar["footLegal"])
        self.assertIn("eBay", self.ar["footLegal"])
        self.assertIn("Sovrn Commerce", self.ar["footLegal"])
        self.assertIn("علامة مذكورة", self.ar["fgFine"])

    def test_static_sample_pieces_are_arabic(self):
        for key in ("sampleConfidence", "sampleNotes", "samplePoint1", "samplePoint2",
                    "samplePoint3", "samplePoint4", "sampleAlt26", "sampleAlt36",
                    "sampleTryLabel", "sampleBtn", "sampleBtnBirkin", "sampleBtnCartier",
                    "sampleBirkinNotes", "sampleBirkinPoint1", "sampleBirkinPoint2",
                    "sampleBirkinPoint3", "sampleBirkinPoint4", "sampleBirkinAlt25",
                    "sampleBirkinAlt35", "sampleCartierNotes", "sampleCartierPoint1",
                    "sampleCartierPoint2", "sampleCartierPoint3", "sampleCartierPoint4",
                    "sampleCartierAltTwoTone", "sampleCartierAltMedium"):
            self.assertIn(key, self.ar, msg=key)
            self.assertNotEqual(self.ar[key], self.en[key], msg=key)
            self.assertTrue(ARABIC.search(self.ar[key]), msg=key)
        # Brand names and size codes stay clean and Latin.
        self.assertIn("Rolex Datejust 31", self.ar["sampleBtn"])
        self.assertIn("Hermès Birkin 30 Togo", self.ar["sampleBtnBirkin"])
        self.assertIn("Cartier Panthère Small", self.ar["sampleBtnCartier"])
        self.assertIn("ROLEX ROLEX ROLEX", self.ar["samplePoint1"])
        self.assertIn("Jubilé", self.ar["samplePoint4"])

    def test_payout_gap_and_payout_copy_are_arabic(self):
        self.assertIn("{amount}", self.ar["payoutGap"])
        self.assertIn("The RealReal", self.ar["payoutGap"])
        self.assertIn("30%", self.ar["payoutGap"])
        for key in ("payoutTitle", "payoutBestTag", "payDirect", "shareCard",
                    "copyListing", "copyOffer", "adjTitle", "adjHint", "dealTitle",
                    "dealPlaceholder", "verdictGreat", "verdictFair", "verdictHigh",
                    "archRetail", "archVaultLabel", "archVaultBlurb", "archBlueLabel",
                    "archBlueBlurb", "archLiquidLabel", "archLiquidBlurb",
                    "archPrelovedLabel", "archPrelovedBlurb"):
            self.assertIn(key, self.ar, msg=key)
            self.assertNotEqual(self.ar[key], self.en[key], msg=key)

    def test_deals_field_guide_and_weekly_bands_are_arabic(self):
        for prefix in ("gd", "u1k", "fg", "wf", "jpBand", "bridge"):
            keys = [k for k in self.en if k.startswith(prefix)]
            self.assertTrue(keys, prefix)
            for key in keys:
                if key in SAME_AS_ENGLISH_OK:
                    continue
                self.assertNotEqual(self.ar[key], self.en[key], msg=key)
        self.assertIn("{code}", self.ar["fgPromo"])
        self.assertIn("75%", self.ar["fgPromo"])
        self.assertIn("{code}", self.ar["gdPromo"])
        self.assertIn("Early Bird", self.ar["u1kSaleLabel"])


class ArabicSwitcherAndDirectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_index()

    def test_switcher_offers_arabic_as_al_arabiyya(self):
        self.assertRegex(
            self.html,
            r'<button[^>]*class="lang-btn[^"]*"[^>]*data-lang="ar"[^>]*lang="ar"[^>]*title="العربية"[^>]*>العربية</button>',
        )

    def test_page_ships_english_default_and_no_hardcoded_rtl(self):
        self.assertIn('<html lang="en">', self.html)
        self.assertNotIn('<html lang="en" dir="rtl">', self.html)

    def test_client_sets_document_dir_and_lang_and_restores_ltr(self):
        block = self.html[self.html.index("function applyLang(lang)"):]
        block = block[: block.index("\n}")]
        self.assertIn("document.documentElement.lang = currentLang;", block)
        self.assertIn('document.documentElement.dir = currentLang === "ar" ? "rtl" : "ltr";', block)

    def test_rtl_styles_are_present_for_directional_layout(self):
        css = self.html[self.html.index("<style>") : self.html.index("</style>")]
        self.assertIn('html[dir="rtl"] body', css)
        self.assertIn("letter-spacing: 0 !important;", css)
        self.assertIn('html[dir="rtl"] .inspect-list li { padding-left: 0; padding-right: 17px; }', css)
        self.assertIn('html[dir="rtl"] .inspect-list li::before { left: auto; right: 0; }', css)
        self.assertIn('html[dir="rtl"] .gd-scope { border-left: 1px solid var(--border); border-right: 3px solid var(--gold); }', css)
        self.assertIn('html[dir="rtl"] .gd-scope-reset { margin-left: 0; margin-right: auto; }', css)
        self.assertIn('html[dir="rtl"] .gd-badge { left: auto; right: 9px; }', css)
        self.assertIn("direction: ltr; unicode-bidi: isolate;", css)
        self.assertIn('html[dir="rtl"] .u1k-anchor,', css)
        self.assertIn('html[dir="rtl"] .sample-btn,', css)
        self.assertIn('html[dir="rtl"] .guide-pill::after { content: "\\2190";', css)
        self.assertIn('html[dir="rtl"] .lang-switch,', css)

    def test_arabic_fonts_are_loaded(self):
        self.assertIn("family=Amiri", self.html)
        self.assertIn("family=IBM+Plex+Sans+Arabic", self.html)


class ArabicServerHeadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = server.app.test_client()

    def fetch(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def test_home_language_tables_include_arabic(self):
        self.assertIn("ar", server.HOME_LANGS)
        self.assertEqual(server.HOME_HTML_LANG["ar"], "ar")
        self.assertEqual(server.HOME_HREFLANG["ar"], "ar")
        self.assertEqual(server.HOME_OG_LOCALE["ar"], "ar_AR")
        title, description = server.HOME_SEO["ar"]
        self.assertLessEqual(len(title), 65)
        self.assertLessEqual(len(description), 160)
        self.assertIn("2026–2027", description)
        self.assertRegex(description, r"[$%]")

    def test_lang_ar_renders_server_side_rtl_head(self):
        html = self.fetch("/?lang=ar")
        title, description = server.HOME_SEO["ar"]
        self.assertIn('<html lang="ar" dir="rtl">', html)
        self.assertIn(f"<title>{server.esc(title)}</title>", html)
        self.assertIn(f'<meta name="description" content="{server.esc(description)}">', html)
        self.assertIn(f'<meta property="og:title" content="{server.esc(title)}">', html)
        self.assertIn(f'<meta property="og:description" content="{server.esc(description)}">', html)
        self.assertIn('<meta property="og:locale" content="ar_AR">', html)
        self.assertIn('<link rel="canonical" href="https://ateliervaluate.com/?lang=ar">', html)
        self.assertIn('<link rel="alternate" hreflang="ar" href="https://ateliervaluate.com/?lang=ar">', html)
        self.assertEqual(html.count('rel="alternate" hreflang='), 8)
        self.assertIn('data-lang="ar"', html)
        self.assertIn("تقييم فوري لقطع الفخامة.", html)

    def test_region_codes_normalize_to_arabic(self):
        for code in ("ar-SA", "ar_EG", "AR"):
            html = self.fetch(f"/?lang={code}")
            self.assertIn('<html lang="ar" dir="rtl">', html, code)
            self.assertIn('<link rel="canonical" href="https://ateliervaluate.com/?lang=ar">', html, code)

    def test_switching_away_from_arabic_restores_ltr_lang(self):
        for code, expected in (("fr", "fr"), ("en", "en"), ("ko", "ko"), ("ja", "ja")):
            html = self.fetch(f"/?lang={code}")
            opening = re.search(r"<html[^>]*>", html).group(0)
            self.assertEqual(opening, f'<html lang="{expected}">', code)
            self.assertNotIn('dir="rtl"', opening, code)

    def test_hreflang_cluster_is_reciprocal_on_every_language_variant(self):
        for path in ("/", "/?lang=ar", "/?lang=fr", "/?lang=ko"):
            html = self.fetch(path)
            alternates = dict(re.findall(
                r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', html
            ))
            self.assertEqual(
                alternates,
                {
                    "en": "https://ateliervaluate.com/",
                    "es": "https://ateliervaluate.com/?lang=es",
                    "zh-Hans": "https://ateliervaluate.com/?lang=zh",
                    "fr": "https://ateliervaluate.com/?lang=fr",
                    "ja": "https://ateliervaluate.com/?lang=ja",
                    "ko": "https://ateliervaluate.com/?lang=ko",
                    "ar": "https://ateliervaluate.com/?lang=ar",
                    "x-default": "https://ateliervaluate.com/",
                },
                path,
            )

    def test_sitemap_declares_the_arabic_home_variant_reciprocally(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        root = ET.fromstring(response.get_data(as_text=True))
        urls = {u.find(f"{{{SITEMAP_NS}}}loc").text: u for u in root.findall(f"{{{SITEMAP_NS}}}url")}
        ar_loc = "https://ateliervaluate.com/?lang=ar"
        self.assertIn(ar_loc, urls)
        links = {
            link.attrib["hreflang"]: link.attrib["href"]
            for link in urls[ar_loc].findall(f"{{{XHTML_NS}}}link")
        }
        self.assertEqual(links["ar"], ar_loc)
        self.assertEqual(links["x-default"], "https://ateliervaluate.com/")
        self.assertEqual(len(links), 8)
        for loc in ("https://ateliervaluate.com/", "https://ateliervaluate.com/?lang=fr",
                    "https://ateliervaluate.com/?lang=ko"):
            entry_links = {
                link.attrib["hreflang"]
                for link in urls[loc].findall(f"{{{XHTML_NS}}}link")
            }
            self.assertIn("ar", entry_links, loc)


class ArabicScanLanguageTests(unittest.TestCase):
    def test_arabic_code_maps_to_its_language(self):
        self.assertEqual(server._scan_lang_name("ar"), "Arabic")
        self.assertEqual(server._scan_lang_name("AR"), "Arabic")
        self.assertEqual(server._scan_lang_name(" ar "), "Arabic")

    def test_the_scan_prompt_asks_for_arabic_when_the_page_is_arabic(self):
        content = json.dumps({
            "brand": "Chanel",
            "model": "Classic Flap Medium",
            "likely_year": "2019–2021",
            "confidence": "عالية",
            "avg_retail_price": "$8,000",
            "avg_resale_price": "$6,500",
            "recommended_sell_price": "$6,700",
            "resale_notes": "قيمة بيع قوية.",
            "inspectPoints": ["افحص الكماليات المعدنية.", "تحقّق من الخياطة.", "اقرأ كود التاريخ."],
            "alternatives": [],
        }, ensure_ascii=False)
        answer = mock.Mock(status_code=200, raise_for_status=mock.Mock())
        answer.json.return_value = {"choices": [{"message": {"content": content}}]}
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), \
                mock.patch.object(server.requests, "post", return_value=answer) as post:
            response = server.app.test_client().post(
                "/api/scan",
                data={"image": (io.BytesIO(b"\xff\xd8\xff\xe0fakepjpeg"), "piece.jpg"), "lang": "ar"},
                content_type="multipart/form-data",
            )
        self.assertEqual(response.status_code, 200)
        sent = post.call_args.kwargs["json"]["messages"][-1]["content"]
        prompt = sent if isinstance(sent, str) else json.dumps(sent, ensure_ascii=False)
        self.assertIn("in Arabic", prompt)


if __name__ == "__main__":
    unittest.main()
