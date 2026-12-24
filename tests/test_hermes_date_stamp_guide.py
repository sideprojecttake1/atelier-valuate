"""Tests for the Hermès Date Stamp guide (added 2026-12-18) and the mobile
guide-pill tap fix on the homepage.

The guide is a pre-purchase verification and resale-valuation reference, not an
authentication service, so the legal framing is tested alongside the chart.

Run from the repo root:

    python3 -m pytest tests/test_hermes_date_stamp_guide.py -q
"""

import html as html_lib
import json
import os
import re

import server

CLIENT = server.app.test_client()
SLUG = "hermes-date-stamps"
URL = f"/guides/{SLUG}"


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, path
    return response.get_data(as_text=True)


def tag(html, pattern):
    match = re.search(pattern, html, re.S)
    return html_lib.unescape(match.group(1)) if match else ""


def ld_nodes(html):
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    for block in blocks:
        parsed = json.loads(block)
        if "@graph" in parsed:
            return parsed["@graph"]
        if "@type" in parsed:
            return [parsed]
    return []


def node_of(nodes, node_type):
    return next((n for n in nodes if n.get("@type") == node_type), None)


# ---------------------------------------------------------------------------
# Guide page: meta, content, chart, FAQ and structured data
# ---------------------------------------------------------------------------

def test_guide_is_in_the_library_and_renders_on_its_own_url():
    assert SLUG in server.GUIDES
    assert len(server.GUIDES) == 21
    html = fetch(URL)
    assert html.count("<h1>") == 1
    assert "Hermès Date Stamp" in tag(html, r"<h1>(.*?)</h1>")
    assert f'<link rel="canonical" href="{server.SITE_URL}{URL}">' in html


def test_title_and_description_fit_the_result_line():
    html = fetch(URL)
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65, title
    assert len(desc) <= 160, desc
    assert "Hermès" in title and "2026" in title
    assert "2026" in desc and "$" in desc
    assert title == server.GUIDES[SLUG]["seo_title"]


def test_short_answer_sits_above_the_hero_image():
    html = fetch(URL)
    assert '<aside class="quick-answer"' in html
    assert html.index("quick-answer") < html.index('figure class="hero"')
    quick = tag(html, r'<aside class="quick-answer"[^>]*>(.*?)</aside>')
    assert "1945" in quick and "2026" in quick


def test_complete_year_chart_has_all_four_cycles_and_every_letter():
    guide = server.GUIDES[SLUG]
    table = guide["table"]
    assert table["columns"] == [
        "Letter", "Plain 1945–1970", "Circled 1971–1996", "Boxed 1997–2014", "Plain 2015–2026",
    ]
    rows = {row[0]: row[1:] for row in table["rows"]}
    assert list(rows) == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    # Alphabetical cycles: plain A–Z 1945–1970, circled A–Z 1971–1996, boxed A–R 1997–2014.
    assert rows["A"][:3] == ["1945", "1971", "1997"]
    assert rows["R"][:3] == ["1962", "1988", "2014"]
    assert rows["Z"][:3] == ["1970", "1996", "—"]
    # Boxed cycle stops at R: S–Z are unused squares.
    for letter in "STUVWXYZ":
        assert rows[letter][2] == "—", letter
    # Modern unframed sequence 2015–2026.
    modern = {
        "T": "2015", "X": "2016", "A": "2017", "C": "2018", "D": "2019", "Y": "2020",
        "Z": "2021", "U": "2022", "B": "2023", "W": "2024", "K": "2025", "G": "2026*",
    }
    for letter, year in modern.items():
        assert rows[letter][3] == year, (letter, rows[letter][3])
    for letter in "EFHIJLMNOPQSV":
        assert rows[letter][3] == "—", letter
    assert rows["R"][3] == "Late 2014†"

    html = fetch(URL)
    assert "Hermès Blind Date Stamp Year Chart, 1945–2026" in html
    for year in ("1945", "1970", "1971", "1996", "1997", "2014", "2015", "2026"):
        assert year in html
    assert "2026 = G" in html
    assert "<td>G</td>" in html


def test_body_covers_where_to_look_and_special_marks():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    # Where to find the stamp by model.
    for term in ("Birkin", "Kelly", "Constance", "Evelyne", "Picotin", "Lindy",
                 "Bolide", "Garden Party", "Wallets", "sangles", "gusset"):
        assert term in prose, term
    # Special and atelier marks.
    for term in ("Horseshoe", "Special Order", "Shooting star", "Separate S",
                 "Exotic skins", "alligator", "crocodile", "Craftsperson"):
        assert term in prose, term
    # How the stamp year moves 2026–2027 resale value.
    assert "2026–2027" in prose
    for term in ("Condition comes first", "Recent stamp", "1997–2014", "1971–1996"):
        assert term in prose, term


def test_legal_framing_is_not_an_authentication_service():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert "not an authentication" in prose
    assert "Atelier Valuate is not affiliated with Hermès" in prose
    assert "not an authentication service" in html
    assert "Trademark &amp; independence" in html


def test_faq_is_visible_and_matches_faqpage_and_breadcrumb_schema():
    guide = server.GUIDES[SLUG]
    faq = guide["faq"]
    assert 4 <= len(faq) <= 6
    html = fetch(URL)
    assert html.count("<details") == len(faq)
    for question, answer in faq:
        assert server.esc(question) in html
        assert server.esc(answer) in html
    questions = dict(faq)
    assert "What is the Hermès date stamp for 2026?" in questions
    assert "G" in questions["What is the Hermès date stamp for 2026?"]
    assert "What is the Hermès date stamp for 2025?" in questions
    assert "K" in questions["What is the Hermès date stamp for 2025?"]

    nodes = ld_nodes(html)
    faq_node = node_of(nodes, "FAQPage")
    assert faq_node is not None
    assert [q["name"] for q in faq_node["mainEntity"]] == [q for q, _ in faq]
    assert [q["acceptedAnswer"]["text"] for q in faq_node["mainEntity"]] == [a for _, a in faq]
    assert faq_node["@id"].endswith(f"{URL}#faq")

    crumbs = node_of(nodes, "BreadcrumbList")
    assert crumbs is not None and len(crumbs["itemListElement"]) == 2
    assert crumbs["itemListElement"][0]["item"].endswith("/guides")
    assert crumbs["itemListElement"][1]["item"].endswith(URL)
    article = node_of(nodes, "Article")
    assert article is not None
    assert article["dateModified"] == "2026-12-18"


def test_guide_links_related_guides_including_the_birkin_kelly_guide():
    guide = server.GUIDES[SLUG]
    related = guide["related"]
    assert 3 <= len(related) <= 4
    assert "hermes-birkin-vs-kelly-resale" in related
    html = fetch(URL)
    rel_hrefs = re.findall(r'<a class="rel" href="/guides/([^"]+)">', html)
    assert rel_hrefs == related
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert 'href="/guides/hermes-birkin-vs-kelly-resale"' in prose
    assert 'href="/"' in prose and 'href="/field-guide"' in prose
    assert 'href="/guides">See all 21 guides' in html


def test_guide_image_exists_at_the_expected_size():
    path = os.path.join(os.path.dirname(server.__file__), "static", "guides", f"{SLUG}.webp")
    assert os.path.exists(path)
    with open(path, "rb") as fh:
        header = fh.read(32)
    assert header[:4] == b"RIFF" and header[8:12] == b"WEBP" and header[12:16] == b"VP8 "
    width = int.from_bytes(header[26:28], "little") & 0x3FFF
    height = int.from_bytes(header[28:30], "little") & 0x3FFF
    assert (width, height) == (800, 1000)
    assert f"/static/guides/{SLUG}.webp" in fetch(URL)
    og = os.path.join(os.path.dirname(server.__file__), "static", "guides", "og", f"{SLUG}.jpg")
    assert os.path.exists(og)
    with open(og, "rb") as fh:
        assert fh.read(3) == b"\xff\xd8\xff"
    assert f"/static/guides/og/{SLUG}.jpg" in fetch(URL)


# ---------------------------------------------------------------------------
# Wiring: homepage pills, /guides index and sitemap
# ---------------------------------------------------------------------------

def test_homepage_links_the_new_guide_and_shows_19_guides():
    html = fetch("/")
    assert f'href="{URL}"' in html
    assert 'href="/guides/hermes-date-stamps">Hermès Date Stamp Guide</a>' in html
    assert 'All Price Guides (21)' in html
    assert 'All Price Guides (18)' not in html
    assert 'Tous les guides de prix (21)' in html


def test_guides_index_lists_the_new_guide_and_counts_19():
    html = fetch("/guides")
    assert f'href="{URL}"' in html
    assert server.esc(server.GUIDES[SLUG]["title"]) in html
    assert "21 editorial benchmarks" in html
    assert "21 guides" in html


def test_sitemap_includes_new_guide_with_today_lastmod():
    xml = fetch("/sitemap.xml")
    assert f"{server.SITE_URL}{URL}</loc><lastmod>2026-12-18</lastmod>" in xml
    assert f"{server.SITE_URL}/guides</loc><lastmod>2026-12-18</lastmod>" in xml
    assert f"{server.SITE_URL}/</loc><lastmod>2026-12-18</lastmod>" in xml


# ---------------------------------------------------------------------------
# Mobile guide-pill tap fix (2026-12-18)
# ---------------------------------------------------------------------------

def test_guide_pills_are_thumb_sized_full_width_rows_on_phones():
    html = fetch("/")
    css = tag(html, r"<style>(.*?)</style>")
    pill_rule = re.search(r"\.guide-pill\s*\{[^}]*\}", css)
    assert pill_rule is not None
    assert "min-height: 44px" in pill_rule.group(0)
    assert "touch-action: manipulation" in pill_rule.group(0)
    mobile = re.search(r"@media \(max-width: 640px\)\s*\{(.*?)\n  \}", css, re.S)
    assert mobile is not None
    assert "flex-direction: column" in mobile.group(1)
    assert ".guide-pill { width: 100%" in mobile.group(1)
    # The bottom of the page leaves room for a phone toolbar or sticky banner.
    assert "padding-bottom: calc(112px + env(safe-area-inset-bottom, 0px))" in css


def test_guide_pill_clicks_navigate_unconditionally():
    html = fetch("/")
    tail = html[-4000:]
    assert "closest(\".guides-links a.guide-pill[href]\")" in tail
    assert "window.location.assign(href)" in tail


def test_html_is_not_served_stale_from_phone_cache():
    response = CLIENT.get("/")
    cache = response.headers.get("Cache-Control", "")
    assert "no-cache" in cache and "must-revalidate" in cache
    guide_cache = CLIENT.get(URL).headers.get("Cache-Control", "")
    assert "no-cache" in guide_cache
