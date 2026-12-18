"""All seven Atelier Valuate languages are first-class and complete.

Overseer Pass 6 (2026-12-18): the page ships seven client-side dictionaries in
one inline `I18N` object. Until Pass 6, es/zh/ja/ko carried only ~90 of the
219 keys and silently fell back to English for the static sample pieces, the
payout-gap line, the conversion bridge, Weekly Finds, Japan Deals and newer
guide labels. These tests hold every language at 100% key parity with English
so no screen silently falls back to English copy.

Run from the repo root:

    python3 -m pytest tests/test_seven_language_parity.py -q
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LANGS = ("en", "es", "zh", "fr", "ja", "ko", "ar")
COMPLETED = ("es", "zh", "ja", "ko")

# Values that are legitimately identical to English: the plan name is a brand
# label in every language; French "Page" and condition grade "Excellent" keep
# their French spelling identical to English.
SAME_AS_ENGLISH_OK = {
    "es": {"gdProBadge"},
    "zh": {"gdProBadge"},
    "fr": {"gdProBadge", "u1kPageWord", "condExcellent"},
    "ja": {"gdProBadge"},
    "ko": {"gdProBadge"},
    "ar": {"gdProBadge"},
}

PLACEHOLDER = re.compile(r"\{(\w+)\}")
ENTRY = re.compile(r'([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"')
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
HANGUL = re.compile(r"[\uac00-\ud7af\u1100-\u11ff]")

# The categories Pass 5 found falling back to English for es/zh/ja/ko.
PREVIOUSLY_FALLBACK_KEYS = (
    # static sample pieces
    "sampleBtn", "sampleBtnBirkin", "sampleBtnCartier", "sampleConfidence",
    "sampleNotes", "samplePoint1", "samplePoint2", "samplePoint3", "samplePoint4",
    "sampleAlt26", "sampleAlt36", "sampleTryLabel", "sampleBirkinNotes",
    "sampleBirkinPoint1", "sampleBirkinPoint2", "sampleBirkinPoint3",
    "sampleBirkinPoint4", "sampleBirkinAlt25", "sampleBirkinAlt35",
    "sampleCartierNotes", "sampleCartierPoint1", "sampleCartierPoint2",
    "sampleCartierPoint3", "sampleCartierPoint4", "sampleCartierAltTwoTone",
    "sampleCartierAltMedium",
    # payout gap + scanner chrome
    "payoutTitle", "payoutBestTag", "payoutGap", "payDirect", "shareCard",
    "copyListing", "copyOffer", "adjTitle", "lblCondition", "condExcellent",
    "condVeryGood", "condGood", "lblInclusions", "setFull", "setPiece",
    "adjHint", "dealTitle", "dealPlaceholder", "resetBtn",
    "verdictGreat", "verdictFair", "verdictHigh", "archRetail",
    "archVaultLabel", "archVaultBlurb", "archBlueLabel", "archBlueBlurb",
    "archLiquidLabel", "archLiquidBlurb", "archPrelovedLabel", "archPrelovedBlurb",
    # conversion bridge
    "bridgeEyebrow", "bridgeTitle", "bridgeDealsTitle", "bridgeDealsPrice",
    "bridgeDealsCopy", "bridgeDealsCta", "bridgeGuideTitle", "bridgeGuidePrice",
    "bridgeGuideCopy", "bridgeGuideCta", "bridgeFine",
    # Weekly Finds + Japan Deals bands
    "wfEyebrow", "wfTitle", "wfCopy", "wfAnchor", "wfPrice", "wfMeta", "wfCta",
    "wfFine", "bridgeWeeklyTitle", "bridgeWeeklyPrice", "bridgeWeeklyCopy",
    "bridgeWeeklyCta", "bridgeJapanTitle", "bridgeJapanPrice", "bridgeJapanCopy",
    "bridgeJapanCta", "jpBandEyebrow", "jpBandTitle", "jpBandCopy", "jpBandAnchor",
    "jpBandPrice", "jpBandMeta", "jpBandCta", "jpBandFine",
    # field guide + guides / legal / auth chrome
    "fgEyebrow", "fgTitle", "fgSub", "fgAnchor", "fgPoint1", "fgPoint2",
    "fgPoint3", "fgPoint4", "fgPoint5", "fgMeta", "fgFigcaption", "fgFine",
    "fgCtaNotify", "fgNoteNotify", "fgCtaBuy", "fgNoteBuy", "guidesPill",
    "guidesLinksTitle", "footCompsRealReal", "footLegal", "footWeekly",
    "footJapan", "primaryMatch", "previewAlt", "historyLocal", "historyCloud",
    "signInGoogle", "signOut", "heroProof1", "heroProof2", "heroProof3",
    "compsDisc", "ver4", "u1kAnchor", "u1kLockedAnchor", "scanningNow",
    "sampleLoaded",
)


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


def test_all_seven_languages_ship_a_dictionary():
    dicts = parse_i18n()
    assert list(dicts) == list(LANGS)
    assert len(dicts["en"]) >= 219


def test_every_language_has_exact_key_parity_with_english():
    dicts = parse_i18n()
    en_keys = sorted(dicts["en"])
    for lang in LANGS:
        assert sorted(dicts[lang]) == en_keys, (
            f"{lang} missing: {sorted(set(en_keys) - set(dicts[lang]))}; "
            f"{lang} extra: {sorted(set(dicts[lang]) - set(en_keys))}"
        )


def test_no_value_is_empty_in_any_language():
    dicts = parse_i18n()
    for lang in LANGS:
        for key, value in dicts[lang].items():
            assert value.strip(), f"{lang}.{key} is empty"


def test_placeholders_match_english_in_every_language():
    dicts = parse_i18n()
    en = dicts["en"]
    for lang in LANGS:
        if lang == "en":
            continue
        for key, value in dicts[lang].items():
            assert sorted(PLACEHOLDER.findall(value)) == sorted(PLACEHOLDER.findall(en[key])), (
                f"{lang}.{key} placeholders differ from en"
            )


def test_no_language_silently_falls_back_to_english():
    dicts = parse_i18n()
    en = dicts["en"]
    for lang in LANGS:
        if lang == "en":
            continue
        leaked = sorted(
            key for key, value in dicts[lang].items()
            if value == en[key] and key not in SAME_AS_ENGLISH_OK[lang]
        )
        assert leaked == [], f"{lang} untranslated (falls back to English): {leaked}"


def test_previously_partial_languages_translate_every_resale_surface():
    dicts = parse_i18n()
    en = dicts["en"]
    for lang in COMPLETED:
        for key in PREVIOUSLY_FALLBACK_KEYS:
            assert key in dicts[lang], f"{lang}.{key} missing"
            assert dicts[lang][key] != en[key], f"{lang}.{key} still English"


def test_cjk_and_korean_values_use_their_own_script():
    dicts = parse_i18n()
    for lang in ("zh", "ja"):
        for key, value in dicts[lang].items():
            if key in SAME_AS_ENGLISH_OK[lang]:
                continue
            assert CJK.search(value), f"{lang}.{key} has no CJK text: {value!r}"
    for key, value in dicts["ko"].items():
        if key in SAME_AS_ENGLISH_OK["ko"]:
            continue
        assert HANGUL.search(value), f"ko.{key} has no Hangul text: {value!r}"


def test_payout_gap_and_static_sample_keep_brand_terms_intact():
    dicts = parse_i18n()
    for lang in LANGS:
        assert "The RealReal" in dicts[lang]["payoutGap"]
        assert "30" in dicts[lang]["payoutGap"] and "%" in dicts[lang]["payoutGap"]
        assert "{amount}" in dicts[lang]["payoutGap"]
        assert "Rolex Datejust 31" in dicts[lang]["sampleBtn"]
        assert "Hermès Birkin 30 Togo" in dicts[lang]["sampleBtnBirkin"]
        assert "Cartier Panthère Small" in dicts[lang]["sampleBtnCartier"]
        assert "ROLEX ROLEX ROLEX" in dicts[lang]["samplePoint1"]


def test_every_i18n_hook_has_copy_in_all_seven_languages():
    html = read_index()
    dicts = parse_i18n(html)
    hook_keys = set(re.findall(r'data-i18n="([^"]+)"', html))
    hook_keys |= set(re.findall(r'data-i18n-placeholder="([^"]+)"', html))
    hook_keys |= set(re.findall(r'data-i18n-alt="([^"]+)"', html))
    assert hook_keys
    for lang in LANGS:
        missing = sorted(k for k in hook_keys if k not in dicts[lang])
        assert missing == [], f"{lang} missing hook copy: {missing}"


def test_language_switcher_offers_all_seven_and_serves_them():
    html = read_index()
    uses = re.findall(r'<button[^>]*data-lang="(\w+)"', html)
    assert uses == list(LANGS)
    client = server.app.test_client()
    for lang, needle in (
        ("es", "Probar Rolex Datejust 31"),
        ("zh", "试用 Rolex Datejust 31"),
        ("ja", "Rolex Datejust 31 を試す"),
        ("ko", "Rolex Datejust 31 체험하기"),
    ):
        response = client.get(f"/?lang={lang}")
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert needle in body, lang
        assert f'<html lang="{server.HOME_HTML_LANG[lang]}">' in body
