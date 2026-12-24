"""Tests for the Rolex Datejust 36 resale guide (added 2026-12-22, guide #21).

Covers the December 2026 US retail and resale benchmarks by reference, the
2027 outlook, the dial/bracelet/condition drivers, the 5-question FAQ +
FAQPage/BreadcrumbList/Article schema, the internal funnel links (scanner,
Field Guide, Deals Under $1,000), the AdSense editorial depth bar and the
legal framing.

Run from the repo root:

    python3 -m pytest tests/test_rolex_datejust_36_guide.py -q
"""

import html as html_lib
import json
import os
import re

import server

CLIENT = server.app.test_client()
SLUG = "rolex-datejust-36-resale-value"
URL = f"/guides/{SLUG}"


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, path
    return response.get_data(as_text=True)


def tag(html, pattern):
    match = re.search(pattern, html, re.S)
    return html_lib.unescape(match.group(1)) if match else ""


def visible_words(html):
    html = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    text = html_lib.unescape(html)
    return len(re.findall(r"[A-Za-z0-9$%€¥₩'’\-–—]+", text))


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
    assert "Rolex Datejust 36" in tag(html, r"<h1>(.*?)</h1>")
    assert f'<link rel="canonical" href="{server.SITE_URL}{URL}">' in html


def test_title_and_description_fit_the_result_line():
    html = fetch(URL)
    title = tag(html, r"<title>(.*?)</title>")
    desc = tag(html, r'<meta name="description" content="(.*?)">')
    assert len(title) <= 65, title
    assert len(desc) <= 160, desc
    assert "Datejust 36" in title and "Resale Value" in title
    assert "2026–2027" in title
    assert "2026" in desc and "$" in desc and "%" in desc
    assert title == server.GUIDES[SLUG]["seo_title"]


def test_short_answer_sits_above_the_hero_image():
    html = fetch(URL)
    assert '<aside class="quick-answer"' in html
    assert html.index("quick-answer") < html.index('figure class="hero"')
    quick = tag(html, r'<aside class="quick-answer"[^>]*>(.*?)</aside>')
    for figure in ("$12,000", "121%", "$9,900", "126200", "116233"):
        assert figure in quick, figure


# ---------------------------------------------------------------------------
# Content: benchmarks, references, drivers, 2027 outlook
# ---------------------------------------------------------------------------

def test_benchmark_table_carries_the_2026_us_numbers():
    table = server.GUIDES[SLUG]["table"]
    assert table["columns"] == ["Reference", "Spec", "Est. Retail", "Est. Resale", "Value vs. Retail"]
    rows = {row[0]: row[1:] for row in table["rows"]}
    assert rows["Datejust 36 (ref. 126234)"][1:] == ["$9,900", "$12,000", "121%"]
    assert rows["Datejust 36 · unworn (ref. 126234)"][1:] == ["$9,900", "$15,730", "159%"]
    assert rows["Datejust 36 (ref. 126200)"][1:] == ["$8,150", "$8,800", "108%"]
    assert rows["Datejust 36 (ref. 126233)"][1:] == ["$15,150", "$15,500", "102%"]
    assert rows["Datejust 36 (ref. 116234)"][1:] == ["$7,950*", "$8,700", "109%"]
    assert rows["Datejust 36 (ref. 116233)"][1:] == ["$13,250*", "$9,700", "73%"]
    html = fetch(URL)
    assert "Rolex Datejust 36 Price Comparison (2026–2027)" in html
    for figure in ("$12,000", "$15,730", "$8,800", "$15,500", "$8,700", "$9,700"):
        assert figure in html, figure


def test_body_covers_references_dials_drivers_and_2027_outlook():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    for term in ("126234", "126200", "126233", "126231", "116234", "116233", "16233",
                 "fluted", "Wimbledon", "Jubilee", "Oyster", "Calibre 3235", "Calibre 3135",
                 "2027", "$3,640", "12.5%", "$12,000", "$8,800", "$15,500"):
        assert term in prose, term
    assert "2026–2027" in prose
    deep = tag(html, r'<section class="prose deep-dive" id="deep-dive">(.*?)</section>')
    assert "The 2027 outlook in three readings" in deep
    assert "What a Datejust 36 actually nets after fees" in deep
    assert "$10,560" in deep and "$10,410" in deep and "$9,600" in deep and "$8,400" in deep


def test_faq_is_visible_and_matches_faqpage_and_breadcrumb_schema():
    guide = server.GUIDES[SLUG]
    faq = guide["faq"]
    assert len(faq) == 5
    html = fetch(URL)
    assert html.count("<details") == len(faq)
    for question, answer in faq:
        assert server.esc(question) in html
        assert server.esc(answer) in html
    questions = dict(faq)
    assert "What is the Rolex Datejust 36 resale value in 2026–2027?" in questions
    assert "$12,000" in questions["What is the Rolex Datejust 36 resale value in 2026–2027?"]
    assert "Does the Rolex Datejust 36 hold its value?" in questions
    assert "Which Datejust 36 dial and bracelet resell best?" in questions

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
    assert article["dateModified"] == "2026-12-22"
    assert article["author"]["name"] == "Atelier Valuate"


def test_guide_meets_adsense_word_count_and_depth_sections():
    html = fetch(URL)
    count = visible_words(html)
    assert count >= 1790, f"only {count} visible words"
    for marker in ('id="condition-grading"', 'id="net-payout"', 'id="inspection-checkpoints"',
                   'id="deep-dive"', "Condition grading: what each grade is worth",
                   "What you actually keep: net payout on", "Inspection &amp; authentication checkpoints"):
        assert marker in html, marker


# ---------------------------------------------------------------------------
# Internal linking, legal framing, image and wiring
# ---------------------------------------------------------------------------

def test_guide_links_related_guides_plus_scanner_field_guide_and_deals():
    guide = server.GUIDES[SLUG]
    related = guide["related"]
    assert 3 <= len(related) <= 4
    assert "rolex-datejust-26mm-vs-31mm" in related
    html = fetch(URL)
    rel_hrefs = re.findall(r'<a class="rel" href="/guides/([^"]+)">', html)
    assert rel_hrefs == related
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert 'href="/guides/rolex-datejust-26mm-vs-31mm"' in prose
    assert 'href="/"' in prose and 'href="/field-guide"' in prose
    assert 'href="/#deals-1k"' in prose
    assert 'class="guide-funnel"' in html
    assert 'href="/#deals-1k"' in html
    assert 'href="/guides">See all 21 guides' in html
    assert 'id="deals-1k"' in fetch("/")


def test_legal_framing_is_not_an_authentication_service():
    html = fetch(URL)
    prose = tag(html, r'<div class="prose">(.*?)</div>')
    assert "not an authentication" in prose
    assert "Atelier Valuate is not affiliated with Rolex" in prose
    assert "not an official Rolex publication" in prose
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


def test_homepage_links_the_new_guide_and_shows_21_guides():
    html = fetch("/")
    assert f'href="{URL}"' in html
    assert 'href="/guides/rolex-datejust-36-resale-value">Rolex Datejust 36 Resale</a>' in html
    assert "All Price Guides (21)" in html
    assert "All Price Guides (20)" not in html
    assert "Tous les guides de prix (21)" in html
    assert "كل أدلة الأسعار (21)" in html


def test_guides_index_lists_the_new_guide_and_counts_21():
    html = fetch("/guides")
    assert f'href="{URL}"' in html
    assert server.esc(server.GUIDES[SLUG]["title"]) in html
    assert "21 editorial benchmarks" in html
    assert "21 guides" in html


def test_sitemap_includes_new_guide_with_today_lastmod():
    xml = fetch("/sitemap.xml")
    assert f"{server.SITE_URL}{URL}</loc><lastmod>2026-12-22</lastmod>" in xml
