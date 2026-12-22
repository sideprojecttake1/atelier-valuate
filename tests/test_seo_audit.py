"""SEO regression tests for the Search Console-driven pass (2026-12-17).

The Dec 15–16 Search Console data showed 35 impressions and 0 clicks across
the 18 guides, with the Neverfull guide taking 43% of impressions, France as
the #2 country, and Product snippets already firing. These tests hold the
SEO work in place:

- every guide has a bespoke <=65-char title and <=160-char description with a
  2026/2027 year and a dollar or retention number;
- the seven top-impression guides carry a visible short answer, a visible FAQ
  block, and matching FAQPage / BreadcrumbList / Article JSON-LD;
- every guide links to 3–4 curated related guides plus the scanner and the
  Field Guide;
- the homepage declares the six-language hreflang cluster, renders localized
  heads for ?lang=, and links to /guides and the top guides;
- /field-guide carries valid Product + FAQPage + BreadcrumbList JSON-LD;
- /sitemap.xml declares the homepage language cluster (including x-default)
  with lastmod for the refreshed pages.

Run from the repo root:

    python3 -m pytest tests/test_seo_audit.py -q
"""

import html as html_lib
import json
import re
import xml.etree.ElementTree as ET

import server

CLIENT = server.app.test_client()

TOP_GUIDES = (
    "louis-vuitton-neverfull-resale-value",
    "hermes-birkin-vs-kelly-resale",
    "tiffany-hardwear-vs-cartier-juste-un-clou",
    "van-cleef-alhambra-resale-value",
    "bottega-veneta-jodie-resale",
    "cartier-panthere-resale",
    "rolex-datejust-26mm-vs-31mm",
)

SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML_NS = "http://www.w3.org/1999/xhtml"


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, path
    return response.get_data(as_text=True)


def tag(html, pattern):
    match = re.search(pattern, html, re.S)
    return html_lib.unescape(match.group(1)) if match else ""


def ld_json(html):
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    return [json.loads(block) for block in blocks]


def ld_nodes(html):
    for block in ld_json(html):
        if "@graph" in block:
            return block["@graph"]
        if "@type" in block:
            return [block]
    return []


def node_of(nodes, node_type):
    return next((n for n in nodes if n.get("@type") == node_type), None)


# ---------------------------------------------------------------------------
# Guide titles, descriptions and query targeting
# ---------------------------------------------------------------------------

def test_every_guide_title_and_description_fit_the_result_line():
    assert len(server.GUIDES) == 21
    for slug, guide in server.GUIDES.items():
        html = fetch(f"/guides/{slug}")
        title = tag(html, r"<title>(.*?)</title>")
        desc = tag(html, r'<meta name="description" content="(.*?)">')
        assert len(title) <= 65, f"{slug}: {len(title)} — {title}"
        assert len(desc) <= 160, f"{slug}: {len(desc)} — {desc}"
        assert "2026" in title or "2027" in title, f"{slug}: no year in title"
        assert "2026" in desc or "2027" in desc, f"{slug}: no year in desc"
        assert re.search(r"[$%]", desc), f"{slug}: no dollar/retention number in desc"
        assert title == (guide.get("seo_title") or guide["title"]), slug
        assert html.count("<h1>") == 1, slug


def test_top_impression_guides_target_their_query_words_and_click_hook():
    expectations = {
        "louis-vuitton-neverfull-resale-value": (
            ["Neverfull", "Resale Value", "MM vs. GM", "2026–2027"],
            ["Neverfull MM", "GM", "$1,700", "76%", "live comps", "fee calculator"],
        ),
        "hermes-birkin-vs-kelly-resale": (
            ["Birkin vs. Kelly", "Price", "Kelly Resale Value", "2026–2027"],
            ["Kelly 25", "$23,000", "$27,000", "live comps", "fee calculator"],
        ),
        "tiffany-hardwear-vs-cartier-juste-un-clou": (
            ["Tiffany vs. Cartier", "Resale", "HardWear vs. Juste un Clou"],
            ["$3,200", "$4,180", "77%", "2026–2027", "live comps", "fee calculator"],
        ),
        "van-cleef-alhambra-resale-value": (
            ["Van Cleef & Arpels", "Alhambra", "Resale Value", "2026–2027"],
            ["$5,600", "$5,350", "95%", "live comps", "fee calculator"],
        ),
        "bottega-veneta-jodie-resale": (
            ["Bottega Veneta Jodie", "Resale Value", "2026–2027"],
            ["$1,800", "$3,100", "58%", "live comps", "fee calculator"],
        ),
        "cartier-panthere-resale": (
            ["Cartier Panthère", "Resale Value", "2026–2027"],
            ["$4,600", "$5,300", "87%", "live comps", "fee calculator"],
        ),
        "rolex-datejust-26mm-vs-31mm": (
            ["Rolex Datejust", "26mm vs. 31mm", "Resale Value", "2026–2027"],
            ["$12,200", "$9,550", "128%", "live comps", "fee calculator"],
        ),
    }
    for slug, (title_terms, desc_terms) in expectations.items():
        html = fetch(f"/guides/{slug}")
        title = tag(html, r"<title>(.*?)</title>")
        h1 = tag(html, r"<h1>(.*?)</h1>")
        desc = tag(html, r'<meta name="description" content="(.*?)">')
        for term in title_terms:
            assert term in title, f"{slug}: title missing {term!r}: {title}"
        for term in desc_terms:
            assert term.lower() in desc.lower(), f"{slug}: desc missing {term!r}: {desc}"
        assert "2026" in h1 or "2027" in h1, f"{slug}: h1 missing year: {h1}"


def test_top_guides_have_visible_faq_matching_faqpage_schema():
    for slug in TOP_GUIDES:
        html = fetch(f"/guides/{slug}")
        guide = server.GUIDES[slug]
        faq = guide["faq"]
        assert len(faq) >= 4, slug
        assert html.count("<details") == len(faq), slug
        for question, answer in faq:
            assert server.esc(question) in html, f"{slug}: question not visible"
            assert server.esc(answer) in html, f"{slug}: answer not visible"
        nodes = ld_nodes(html)
        faq_node = node_of(nodes, "FAQPage")
        assert faq_node is not None, slug
        assert [q["name"] for q in faq_node["mainEntity"]] == [q for q, _ in faq]
        assert [q["acceptedAnswer"]["text"] for q in faq_node["mainEntity"]] == [a for _, a in faq]
        assert faq_node["@id"].endswith(f"/guides/{slug}#faq")
        assert node_of(nodes, "Article") is not None, slug
        crumbs = node_of(nodes, "BreadcrumbList")
        assert crumbs is not None and len(crumbs["itemListElement"]) == 2, slug
        assert crumbs["itemListElement"][0]["item"].endswith("/guides")
        assert crumbs["itemListElement"][1]["item"].endswith(f"/guides/{slug}")
        assert '<aside class="quick-answer"' in html, slug
        assert html.index("quick-answer") < html.index('figure class="hero"'), slug


def test_required_search_questions_are_answered_on_the_right_pages():
    required = {
        "louis-vuitton-neverfull-resale-value": (
            "What is the Louis Vuitton Neverfull MM resale value in 2026?", "$1,700",
        ),
        "hermes-birkin-vs-kelly-resale": (
            "What is the Hermès Kelly resale value in 2026?", "$23,000",
        ),
        "tiffany-hardwear-vs-cartier-juste-un-clou": (
            "Tiffany vs. Cartier: which holds more value?", "Cartier",
        ),
        "van-cleef-alhambra-resale-value": (
            "What is the Van Cleef & Arpels Alhambra resale value?", "$5,600",
        ),
        "bottega-veneta-jodie-resale": (
            "What is the Bottega Veneta Jodie resale value in 2026?", "$1,800",
        ),
        "cartier-panthere-resale": (
            "What is the Cartier Panthère resale value in 2026?", "$4,600",
        ),
        "rolex-datejust-26mm-vs-31mm": (
            "What is the Rolex Datejust 31mm resale value in 2026–2027?", "$12,200",
        ),
    }
    for slug, (question, answer_fragment) in required.items():
        faq = dict(server.GUIDES[slug]["faq"])
        assert question in faq, f"{slug}: missing exact question"
        assert answer_fragment in faq[question], f"{slug}: answer missing {answer_fragment}"
        html = fetch(f"/guides/{slug}")
        assert server.esc(question) in html


# ---------------------------------------------------------------------------
# Internal linking
# ---------------------------------------------------------------------------

def test_every_guide_links_3_to_4_related_guides_plus_scanner_and_field_guide():
    for slug, guide in server.GUIDES.items():
        html = fetch(f"/guides/{slug}")
        related = guide.get("related") or []
        assert 3 <= len(related) <= 4, f"{slug}: {related}"
        assert len(set(related)) == len(related), f"{slug}: duplicate related"
        rel_hrefs = re.findall(r'<a class="rel" href="/guides/([^"]+)">', html)
        assert rel_hrefs == related, f"{slug}: rendered related differs"
        assert slug not in rel_hrefs, f"{slug}: links to itself"
        for target in rel_hrefs:
            assert target in server.GUIDES, f"{slug}: unknown related {target}"
        assert 'href="/"' in html, f"{slug}: no scanner link"
        assert 'href="/field-guide"' in html, f"{slug}: no field guide link"
        assert f'href="/guides">See all {len(server.GUIDES)} guides' in html, slug


def test_top_guides_link_scanner_and_field_guide_from_the_prose():
    for slug in TOP_GUIDES:
        html = fetch(f"/guides/{slug}")
        prose = tag(html, r'<div class="prose">(.*?)</div>')
        assert 'href="/"' in prose, f"{slug}: prose missing scanner link"
        assert 'href="/field-guide"' in prose, f"{slug}: prose missing field guide link"


# ---------------------------------------------------------------------------
# /guides index and /field-guide
# ---------------------------------------------------------------------------

def test_guides_index_has_sharpened_meta_and_breadcrumb():
    html = fetch("/guides")
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65 and "Luxury Resale" in title and "2026–2027" in title
    assert len(desc) <= 160 and "2026–2027" in desc and "live comps" in desc
    nodes = ld_nodes(html)
    crumbs = node_of(nodes, "BreadcrumbList")
    assert crumbs is not None and len(crumbs["itemListElement"]) == 2
    assert crumbs["itemListElement"][0]["item"] == f"{server.SITE_URL}/"
    assert crumbs["itemListElement"][1]["item"] == f"{server.SITE_URL}/guides"
    assert node_of(nodes, "CollectionPage") is not None
    for slug in TOP_GUIDES:
        assert f'href="/guides/{slug}"' in html, slug


def test_field_guide_has_valid_product_faq_and_breadcrumb_schema():
    html = fetch("/field-guide")
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65 and "Field Guide" in title and "$19" in title
    assert len(desc) <= 160 and "2026–2027" in desc and "$19" in desc, desc

    nodes = ld_nodes(html)
    product = node_of(nodes, "Product")
    assert product is not None
    assert product["name"] == server.GUIDE_TITLE
    assert product["image"] == f"{server.SITE_URL}{server.GUIDE_COVER}"
    assert product["description"]
    assert product["brand"]["name"] == "Atelier Valuate"
    assert product["url"] == f"{server.SITE_URL}/field-guide"
    offers = product["offers"]
    assert offers["@type"] == "Offer"
    assert offers["price"] == "19.00"
    assert offers["priceCurrency"] == "USD"
    assert offers["availability"] == "https://schema.org/InStock"
    assert offers["url"] == f"{server.SITE_URL}/field-guide"
    # Never invent ratings or reviews.
    assert "aggregateRating" not in json.dumps(nodes)
    assert '"review"' not in json.dumps(nodes)

    faq_node = node_of(nodes, "FAQPage")
    assert faq_node is not None
    questions = [q["name"] for q in faq_node["mainEntity"]]
    assert questions == [q for q, _ in server.FIELD_GUIDE_FAQS]
    assert len(questions) >= 3
    assert "What are the billing, cancellation and refund terms?" in questions
    assert "Is the Field Guide affiliated with the brands it covers?" in questions
    for question in questions:
        assert server.esc(question) in html

    crumbs = node_of(nodes, "BreadcrumbList")
    assert crumbs is not None and len(crumbs["itemListElement"]) == 2
    assert crumbs["itemListElement"][0]["item"] == f"{server.SITE_URL}/"
    assert crumbs["itemListElement"][1]["item"] == f"{server.SITE_URL}/field-guide"


# ---------------------------------------------------------------------------
# Homepage: title/description, hreflang cluster, localized ?lang= heads
# ---------------------------------------------------------------------------

def test_homepage_has_sharpened_meta_canonical_and_hreflang_cluster():
    html = fetch("/")
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65 and "Luxury Resale" in title and "Fee Calculator" in title
    assert len(desc) <= 160 and "2026–2027" in desc and "live eBay comps" in desc
    assert '<link rel="canonical" href="https://ateliervaluate.com/">' in html
    assert '<meta property="og:locale" content="en_US">' in html
    assert tag(html, r'<meta property="og:title" content="(.*?)">') == title
    assert tag(html, r'<meta property="og:description" content="(.*?)">') == desc

    alternates = dict(re.findall(
        r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', html
    ))
    assert alternates == {
        "en": "https://ateliervaluate.com/",
        "es": "https://ateliervaluate.com/?lang=es",
        "zh-Hans": "https://ateliervaluate.com/?lang=zh",
        "fr": "https://ateliervaluate.com/?lang=fr",
        "ja": "https://ateliervaluate.com/?lang=ja",
        "ko": "https://ateliervaluate.com/?lang=ko",
        "ar": "https://ateliervaluate.com/?lang=ar",
        "x-default": "https://ateliervaluate.com/",
    }

    nodes = ld_nodes(html)
    app_node = node_of(nodes, "WebApplication")
    assert app_node is not None and app_node["offers"]["price"] == "0"
    assert "aggregateRating" not in json.dumps(nodes)

    # Crawl equity flows from / to the guide hub and every top-impression guide.
    assert 'href="/guides"' in html
    for slug in TOP_GUIDES:
        assert f'href="/guides/{slug}"' in html, slug


def test_homepage_renders_localized_head_for_each_supported_language():
    expected_locale = {
        "es": "es_ES", "zh": "zh_CN", "fr": "fr_FR", "ja": "ja_JP", "ko": "ko_KR",
        "ar": "ar_AR",
    }
    expected_html_lang = {
        "es": "es", "zh": "zh-Hans", "fr": "fr", "ja": "ja", "ko": "ko", "ar": "ar",
    }
    for lang, locale in expected_locale.items():
        html = fetch(f"/?lang={lang}")
        title, desc = server.HOME_SEO[lang]
        assert tag(html, r"<title>(.*?)</title>") == title
        assert tag(html, r'<meta name="description" content="(.*?)">') == desc
        assert tag(html, r'<meta property="og:title" content="(.*?)">') == title
        assert tag(html, r'<meta property="og:description" content="(.*?)">') == desc
        assert f'<meta property="og:locale" content="{locale}">' in html
        if lang == "ar":
            assert f'<html lang="{expected_html_lang[lang]}" dir="rtl">' in html
        else:
            assert f'<html lang="{expected_html_lang[lang]}">' in html
        assert f'<link rel="canonical" href="https://ateliervaluate.com/?lang={lang}">' in html
        # The hreflang cluster stays the same on every language variant.
        assert html.count('rel="alternate" hreflang=') == 8
        # Client-side dictionary is still shipped for the switcher.
        assert 'data-lang="fr"' in html
        assert 'data-lang="ar"' in html


def test_homepage_lang_param_tolerates_regions_and_falls_back_to_english():
    fr_ca = fetch("/?lang=fr-CA")
    assert tag(fr_ca, r"<title>(.*?)</title>") == server.HOME_SEO["fr"][0]
    assert '<link rel="canonical" href="https://ateliervaluate.com/?lang=fr">' in fr_ca

    for path in ("/?lang=de", "/?lang=en", "/?lang=xx"):
        html = fetch(path)
        assert tag(html, r"<title>(.*?)</title>") == server.HOME_SEO["en"][0], path
        assert '<link rel="canonical" href="https://ateliervaluate.com/">' in html, path
        assert '<meta property="og:locale" content="en_US">' in html, path


# ---------------------------------------------------------------------------
# Sitemap and robots
# ---------------------------------------------------------------------------

def test_sitemap_declares_language_cluster_and_lastmod():
    response = CLIENT.get("/sitemap.xml")
    assert response.status_code == 200
    raw = response.get_data(as_text=True)
    root = ET.fromstring(raw)
    assert root.tag == f"{{{SITEMAP_NS}}}urlset"
    urls = root.findall(f"{{{SITEMAP_NS}}}url")
    locs = {u.find(f"{{{SITEMAP_NS}}}loc").text: u for u in urls}

    expected_home = {
        "en": "https://ateliervaluate.com/",
        "es": "https://ateliervaluate.com/?lang=es",
        "zh-Hans": "https://ateliervaluate.com/?lang=zh",
        "fr": "https://ateliervaluate.com/?lang=fr",
        "ja": "https://ateliervaluate.com/?lang=ja",
        "ko": "https://ateliervaluate.com/?lang=ko",
        "ar": "https://ateliervaluate.com/?lang=ar",
        "x-default": "https://ateliervaluate.com/",
    }
    home_paths = {
        "en": "/", "es": "/?lang=es", "zh": "/?lang=zh",
        "fr": "/?lang=fr", "ja": "/?lang=ja", "ko": "/?lang=ko",
        "ar": "/?lang=ar",
    }
    for code in ("en", "es", "zh", "fr", "ja", "ko", "ar"):
        loc = "https://ateliervaluate.com" + home_paths[code]
        assert loc in locs, loc
        entry = locs[loc]
        lastmod = entry.find(f"{{{SITEMAP_NS}}}lastmod")
        assert lastmod is not None and lastmod.text == "2026-12-18"
        links = {
            link.attrib["hreflang"]: link.attrib["href"]
            for link in entry.findall(f"{{{XHTML_NS}}}link")
        }
        assert links == expected_home, code

    for slug, guide in server.GUIDES.items():
        loc = f"https://ateliervaluate.com/guides/{slug}"
        assert loc in locs, slug
        expected = guide.get("updated") or "2026-12-12"
        assert locs[loc].find(f"{{{SITEMAP_NS}}}lastmod").text == expected
    assert "https://ateliervaluate.com/guides" in locs
    assert locs["https://ateliervaluate.com/guides"].find(
        f"{{{SITEMAP_NS}}}lastmod"
    ).text == "2026-12-18"
    assert "https://ateliervaluate.com/field-guide" in locs


def test_robots_points_at_the_sitemap():
    robots = fetch("/robots.txt")
    assert "Allow: /" in robots
    assert "Sitemap: https://ateliervaluate.com/sitemap.xml" in robots
