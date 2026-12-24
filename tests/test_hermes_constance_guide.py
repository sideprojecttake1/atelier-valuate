"""Tests for the Hermès Constance resale guide (added 2026-12-18, guide #20).

Covers the December 2026 US benchmarks by size and format, the 2027 outlook,
the quota-bag explanation, the FAQ + FAQPage/BreadcrumbList/Article schema,
the internal funnel links (scanner, Field Guide, Deals Under $1,000) and the
legal framing.

Run from the repo root:

    python3 -m pytest tests/test_hermes_constance_guide.py -q
"""

import html as html_lib
import json
import os
import re

import server

CLIENT = server.app.test_client()
SLUG = "hermes-constance-resale-value"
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
# Page basics: meta, h1, quick answer
# ---------------------------------------------------------------------------

def test_guide_is_in_the_library_and_renders_on_its_own_url():
    assert SLUG in server.GUIDES
    assert len(server.GUIDES) == 21
    html = fetch(URL)
    assert html.count("<h1>") == 1
    assert "Hermès Constance" in tag(html, r"<h1>(.*?)</h1>")
    assert f'<link rel="canonical" href="{server.SITE_URL}{URL}">' in html


def test_title_and_description_fit_the_result_line():
    html = fetch(URL)
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65, title
    assert len(desc) <= 160, desc
    assert "Hermès Constance" in title and "Resale Value" in title
    assert "2026–2027" in title
    assert "2026" in desc and "$" in desc and "%" in desc
    assert title == server.GUIDES[SLUG]["seo_title"]


def test_short_answer_sits_above_the_hero_image():
    html = fetch(URL)
    assert '<aside class="quick-answer"' in html
    assert html.index("quick-answer") < html.index('figure class="hero"')
    quick = tag(html, r'<aside class="quick-answer"[^>]*>(.*?)</aside>')
    for figure in ("$11,395", "108%", "$10,600", "To Go", "Slim"):
        assert figure in quick, figure


# ---------------------------------------------------------------------------
# Content: benchmarks, sizes, 2027 outlook, quota answer
# ---------------------------------------------------------------------------

def test_benchmark_table_carries_the_2026_us_numbers():
    table = server.GUIDES[SLUG]["table"]
    assert table["columns"] == ["Model", "Size / format", "Est. Retail", "Est. Resale", "Value vs. Retail"]
    rows = {row[0]: row[1:] for row in table["rows"]}
    assert rows["Constance 18 (Mini)"][1:] == ["$10,600", "$11,400", "108%"]
    assert rows["Constance 18 · unworn"][1:] == ["$10,600", "$16,072", "152%"]
    assert rows["Constance 24"][1:] == ["$11,800", "$10,600", "90%"]
    assert rows["Constance 24 · pristine"][1:] == ["$11,800", "$16,500", "140%"]
    assert rows["Constance To Go"][1:] == ["$7,200", "$8,005", "111%"]
    assert rows["Constance Slim"][1:] == ["$3,650", "$2,650", "73%"]
    html = fetch(URL)
    assert "Hermès Constance Price Comparison (2026–2027)" in html
    for figure in ("$11,395", "$11,400", "$16,072", "$10,600", "$8,005", "$2,650"):
        assert figure in html, figure


def test_body_covers_sizes_quota_drivers_and_2027_outlook():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    for term in ("Constance 14", "Constance 18", "Constance 24", "Constance Élan",
                 "Constance To Go", "Constance Slim", "quota bag", "2027 outlook",
                 "Birkin 25", "Kelly 25", "209%", "274%", "Box calf", "$14,900"):
        assert term in prose, term
    assert "2026–2027" in prose
    assert "January 2027" in prose or "1.3×" in prose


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
    assert "What is the Hermès Constance 18 resale value in 2026?" in questions
    assert "$11,395" in questions["What is the Hermès Constance 18 resale value in 2026?"]
    assert "Is the Hermès Constance a quota bag?" in questions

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
    assert article["author"]["name"] == "Atelier Valuate"


# ---------------------------------------------------------------------------
# Internal linking, legal framing, image and wiring
# ---------------------------------------------------------------------------

def test_guide_links_related_guides_plus_scanner_field_guide_and_deals():
    guide = server.GUIDES[SLUG]
    related = guide["related"]
    assert 3 <= len(related) <= 4
    assert "hermes-birkin-vs-kelly-resale" in related
    assert "hermes-date-stamps" in related
    html = fetch(URL)
    rel_hrefs = re.findall(r'<a class="rel" href="/guides/([^"]+)">', html)
    assert rel_hrefs == related
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert 'href="/guides/hermes-birkin-vs-kelly-resale"' in prose
    assert 'href="/guides/hermes-date-stamps"' in prose
    assert 'href="/"' in prose and 'href="/field-guide"' in prose
    assert 'href="/#deals-1k"' in prose
    assert 'class="guide-funnel"' in html
    assert 'href="/#deals-1k"' in html
    assert 'href="/guides">See all 21 guides' in html
    # The anchor the funnel points at exists on the homepage.
    assert 'id="deals-1k"' in fetch("/")


def test_legal_framing_is_not_an_authentication_service():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert "not an authentication" in prose
    assert "Atelier Valuate is not affiliated with Hermès" in prose
    assert "not an official Hermès publication" in prose
    assert "not endorsed by, sponsored by, or officially connected" in prose
    assert "trademarks of their respective owners" in html
    assert "Trademark &amp; independence" in html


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


def test_homepage_links_the_new_guide_and_shows_20_guides():
    html = fetch("/")
    assert f'href="{URL}"' in html
    assert 'href="/guides/hermes-constance-resale-value">Hermès Constance Resale</a>' in html
    assert "All Price Guides (21)" in html
    assert "All Price Guides (20)" not in html
    assert "Tous les guides de prix (21)" in html
    assert "كل أدلة الأسعار (21)" in html


def test_guides_index_lists_the_new_guide_and_counts_20():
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
