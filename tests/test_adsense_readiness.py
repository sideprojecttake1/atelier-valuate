"""AdSense \"Low value content\" re-review readiness (2026-12-22).

AdSense returned ateliervaluate.com as \"Needs attention — Low value content\".
The 2026-12-22 audit found: a tool-first homepage with thin static editorial,
an empty AdSense placeholder box on every guide and on the homepage, a 166-word
/about, no /methodology page, a 404 at /deals-under-1k, 15 of 21 guides under
1,000 visible words, 11 guides with no FAQ block, and an indexable thin
/field-guide/success page.

These tests hold the fix in place:

- the homepage carries static editorial deep dives (valuation methodology,
  fee & net-payout comparison, authentication & condition grading primer,
  editorial FAQ, under-$1,000 buying guide) while keeping the scanner hero;
- no empty AdSense placeholder box is rendered anywhere, and the adsbygoogle.js
  tag, publisher id and /ads.txt stay intact;
- /about carries publisher identity and /methodology is a full editorial
  standards page, both linked in navigation, footers and the sitemap;
- /deals-under-1k, /japan-deals and /weekly-finds carry original buying-guide
  content (fee math, customs math, condition grading, authentication);
- every one of the 21 guides renders 1,500+ words, a condition-grading table,
  a fee-adjusted net-payout table, an inspection checklist, a deep dive and a
  4+ entry visible FAQ matching its FAQPage schema;
- transactional routes (/field-guide/success, /field-guide/download) are
  noindex, follow.

Run from the repo root:

    python3 -m pytest tests/test_adsense_readiness.py -q
"""

import html as html_lib
import json
import re

import server

CLIENT = server.app.test_client()


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, f"{path}: {response.status_code}"
    return response.get_data(as_text=True)


def visible_words(html):
    """Rough visible word count: strips scripts, styles and tags."""
    html = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style\b.*?</style>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    text = html_lib.unescape(html)
    return len(re.findall(r"[A-Za-z0-9$%€¥₩'’\-–—]+", text))


def ld_nodes(html):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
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
# Homepage editorial depth
# ---------------------------------------------------------------------------


def test_homepage_has_static_editorial_deep_dives():
    html = fetch("/")
    for marker in (
        'id="valuation-methodology"',
        "Valuation Methodology: How We Build 2026–2027 Resale Benchmarks",
        'id="platform-fee-comparison"',
        "2026–2027 Platform Fee &amp; Net-Payout Comparison",
        'id="authentication-condition-primer"',
        "Authentication &amp; Condition Grading Primer (Not an Authentication Service)",
        'id="editorial-faq"',
        "Editorial FAQ: How to Read Our Resale Benchmarks",
        'id="under1kBuyingGuide"',
        "How to buy luxury under $1,000 without overpaying",
    ):
        assert marker in html, marker
    # These sections sit after the scanner and the existing editorial block,
    # so the above-the-fold scanner UX is unchanged.
    assert html.index('id="valuation-methodology"') > html.index('class="editorial"')
    assert html.index('class="hero"') < html.index('id="under1kSection"')


def test_homepage_static_word_count_is_substantial():
    html = fetch("/")
    count = visible_words(html)
    assert count >= 2500, f"homepage visible words too thin: {count}"


def test_homepage_fee_table_matches_the_scanner_fee_model():
    html = fetch("/")
    # $1,000 and $4,000 columns match the five planning rates in PLATFORM_FEES.
    for amount in ("$1,000", "$880", "$868", "$800", "$700", "$4,000", "$3,520", "$3,470", "$3,200", "$2,800"):
        assert amount in html, amount
    assert "Chanel Classic Flap Medium" in html
    assert "$7,216" in html and "$7,114" in html and "$6,560" in html and "$5,740" in html
    assert server.PLATFORM_FEES[0][2] == 1.00
    assert round(1000 * server.PLATFORM_FEES[1][2]) == 880
    assert round(1000 * server.PLATFORM_FEES[2][2]) == 868
    assert round(1000 * server.PLATFORM_FEES[3][2]) == 800
    assert round(1000 * server.PLATFORM_FEES[4][2]) == 700


def test_homepage_links_methodology_about_and_deals_guide():
    html = fetch("/")
    for href in ('href="/methodology"', 'href="/about"', 'href="/deals-under-1k"', 'href="/guides"'):
        assert href in html, href


# ---------------------------------------------------------------------------
# AdSense placeholder removed, tag and ads.txt intact
# ---------------------------------------------------------------------------


def test_no_empty_adsense_placeholder_anywhere():
    paths = ["/", "/guides", "/about", "/methodology", "/deals-under-1k", "/field-guide",
             "/japan-deals", "/weekly-finds"] + [f"/guides/{s}" for s in server.GUIDES]
    for path in paths:
        html = fetch(path)
        assert "Google AdSense Responsive Display Slot" not in html, path
        assert 'class="ad-placeholder"' not in html, path
        assert 'class="ad-slot"' not in html, path


def test_adsense_script_publisher_id_and_ads_txt_stay_intact():
    assert 'adsbygoogle.js?client=ca-pub-4668136611895706' in fetch("/")
    assert 'adsbygoogle.js?client=ca-pub-4668136611895706' in fetch("/guides")
    assert 'adsbygoogle.js?client=ca-pub-4668136611895706' in fetch(f"/guides/{list(server.GUIDES)[0]}")
    ads = fetch("/ads.txt")
    assert ads.strip() == "google.com, pub-4668136611895706, DIRECT, f08c47fec0942fa0"


# ---------------------------------------------------------------------------
# Guide depth, condition/fee/auth sections, FAQ parity
# ---------------------------------------------------------------------------


def test_every_guide_renders_depth_sections_and_word_count():
    assert len(server.GUIDES) == 21
    for slug, guide in server.GUIDES.items():
        html = fetch(f"/guides/{slug}")
        count = visible_words(html)
        assert count >= 1500, f"{slug}: only {count} visible words"
        assert 'id="condition-grading"' in html, slug
        assert 'id="net-payout"' in html, slug
        assert 'id="inspection-checkpoints"' in html, slug
        assert 'id="deep-dive"' in html, slug
        assert "Condition grading: what each grade is worth" in html, slug
        assert "What you actually keep: net payout on" in html, slug
        assert "Inspection &amp; authentication checkpoints" in html, slug
        # Every guide now carries a real FAQ, and the visible FAQ count matches schema.
        faq = guide.get("faq") or []
        assert len(faq) >= 4, f"{slug}: only {len(faq)} FAQ entries"
        assert html.count("<details") == len(faq), slug
        nodes = ld_nodes(html)
        faq_node = node_of(nodes, "FAQPage")
        assert faq_node is not None, slug
        assert [q["name"] for q in faq_node["mainEntity"]] == [q for q, _ in faq], slug


def test_guide_tables_use_the_scanner_fee_model_and_condition_factors():
    for slug, guide in server.GUIDES.items():
        bm = guide.get("benchmark") or {}
        resale = bm.get("resale")
        assert resale, slug
        html = fetch(f"/guides/{slug}")
        # Fee table: direct (resale), Vestiaire, eBay, Poshmark, The RealReal.
        for keep in (1.00, 0.88, 0.8675, 0.80, 0.70):
            assert server._usd_round(resale * keep) in html, (slug, keep)
        # Condition table: unworn 110%, excellent 105%, good 88%, fair 72%.
        for factor in (1.10, 1.05, 0.88, 0.72):
            assert server._usd_round(resale * factor) in html, (slug, factor)
        assert server._usd_round(resale * 1.08) in html, slug


def test_thin_guides_gained_faqs_and_deep_dives():
    # Guides that had no FAQ before the 2026-12-22 pass.
    for slug in (
        "chanel-classic-flap-sizes", "cartier-love-bracelet-resale", "omega-speedmaster-resale-guide",
        "chanel-boy-bag-vs-classic-flap", "omega-speedmaster-resale", "prada-re-edition-nylon-resale",
        "patek-philippe-aquanaut-nautilus-resale", "dior-lady-dior-sizes-resale", "goyard-saint-louis-resale",
        "looking-ahead-haute-couture-runway-trends", "looking-ahead-new-york-paris-street-style",
    ):
        guide = server.GUIDES[slug]
        assert len(guide.get("faq") or []) >= 4, slug
        assert len(guide.get("deep_dive") or []) > 1000, slug
        assert len(guide.get("auth_checks") or []) >= 4, slug


# ---------------------------------------------------------------------------
# /about and /methodology
# ---------------------------------------------------------------------------


def test_about_carries_publisher_identity_and_links():
    html = fetch("/about")
    for text in ("Atelier Elaine", "Elaine Park", "Chicago, Illinois", "/methodology",
                 "Valuation Methodology", "/deals-under-1k", "/guides"):
        assert text in html, text
    assert visible_words(html) >= 500
    nodes = ld_nodes(html)
    assert node_of(nodes, "AboutPage") is not None
    assert node_of(nodes, "BreadcrumbList") is not None


def test_methodology_page_has_substantial_editorial_and_schema():
    html = fetch("/methodology")
    count = visible_words(html)
    assert count >= 1200, f"methodology too thin: {count}"
    for text in (
        "Valuation Methodology &amp; Editorial Standards",
        "Atelier Elaine", "Elaine Park", "Chicago, Illinois",
        "December 2026", "completed-sale", "asking prices",
        "planning rate", "17%–30%", "Corrections, updates",
        "not an authentication service",
        "does not issue certificates",
        "not affiliated with, endorsed by, sponsored by, or officially connected to",
    ):
        assert text in html, text
    nodes = ld_nodes(html)
    assert node_of(nodes, "WebPage") is not None
    assert node_of(nodes, "BreadcrumbList") is not None
    faq_node = node_of(nodes, "FAQPage")
    assert faq_node is not None and len(faq_node["mainEntity"]) >= 5
    assert html.count("<details") == len(server.METHODOLOGY_FAQS)


def test_new_editorial_pages_are_in_the_sitemap_and_navigation():
    xml = fetch("/sitemap.xml")
    for path in ("/about", "/methodology", "/deals-under-1k"):
        assert f"{server.SITE_URL}{path}</loc><lastmod>2026-12-22</lastmod>" in xml, path
    # Navigation + footer links on server-rendered pages and the homepage footer.
    for path in ("/guides", "/about", "/methodology", "/deals-under-1k", "/japan-deals", "/weekly-finds",
                 f"/guides/{list(server.GUIDES)[0]}"):
        html = fetch(path)
        assert 'href="/methodology"' in html, path
        assert 'href="/deals-under-1k"' in html, path
    home = fetch("/")
    assert 'href="/methodology">Methodology</a>' in home
    assert 'href="/deals-under-1k">Deals Under $1,000</a>' in home


# ---------------------------------------------------------------------------
# /deals-under-1k buying guide
# ---------------------------------------------------------------------------


def test_deals_under_1k_page_is_a_substantial_editorial_buying_guide():
    html = fetch("/deals-under-1k")
    count = visible_words(html)
    assert count >= 1200, f"deals-under-1k too thin: {count}"
    for text in (
        "Deals Under $1,000: Luxury Buying Guide",
        "Prada Re-Edition 2000",
        "How the 15 live listings are screened",
        "The fee math: a discount under 20% is not a deal",
        "Condition grading at the sub-$1,000 tier",
        "Seller vetting checklist",
        "Authentication checkpoints before you pay",
        "Buying from Japan: add duty and carrier fees first",
        "$835.27",
        "$824", "$665",
        'href="/#deals-1k"',
        "not an authentication service",
    ):
        assert text in html, text
    nodes = ld_nodes(html)
    faq_node = node_of(nodes, "FAQPage")
    assert faq_node is not None and len(faq_node["mainEntity"]) == len(server.DEALS_UNDER_1K_FAQS)
    assert node_of(nodes, "BreadcrumbList") is not None
    assert html.count("<details") == len(server.DEALS_UNDER_1K_FAQS)


# ---------------------------------------------------------------------------
# /japan-deals, /weekly-finds and /field-guide editorial content
# ---------------------------------------------------------------------------


def test_japan_deals_carries_buying_guide_editorial_in_english_and_french():
    en = fetch("/japan-deals")
    assert "Buying from Japan: landed cost, condition and authentication" in en
    assert "Worked customs and landed-cost math" in en
    assert "$1,165.27" in en and "$1,190.27" in en
    assert "Condition grading and what it changes" in en
    assert "Authentication and seller vetting" in en
    assert visible_words(en) >= 1500

    fr = fetch("/japan-deals?lang=fr")
    assert "Acheter au Japon : coût rendu, état et authentification" in fr
    assert "1 165,27 $" in fr
    assert "Notation de l'état et impact sur le prix" in fr
    assert "US Landed-Cost Estimator" not in fr


def test_weekly_finds_carries_spread_and_condition_editorial():
    html = fetch("/weekly-finds")
    for text in (
        "How to read an undervalued-finds spread",
        "Worked example: a $1,200 ask against a $1,700 benchmark",
        "The filters every listing passes",
        "Condition and authentication before you bid",
        "$275 gross",
        "five-grade scale",
    ):
        assert text in html, text
    assert visible_words(html) >= 2000


def test_field_guide_carries_methodology_section_and_link():
    html = fetch("/field-guide")
    assert "How the Field Guide's benchmarks are compiled" in html
    assert 'href="/methodology"' in html
    assert visible_words(html) >= 1100


def test_guides_index_has_how_to_read_section():
    html = fetch("/guides")
    assert "How to read these guides" in html
    assert 'href="/methodology"' in html
    assert visible_words(html) >= 1100


# ---------------------------------------------------------------------------
# Transactional pages are noindex
# ---------------------------------------------------------------------------


def test_field_guide_success_is_noindex_follow():
    html = fetch("/field-guide/success")
    assert '<meta name="robots" content="noindex, follow">' in html
    assert "index, follow, max-image-preview" not in html


def test_field_guide_download_sends_x_robots_noindex():
    response = CLIENT.get("/field-guide/download")
    assert response.status_code == 403
    assert response.headers.get("X-Robots-Tag") == "noindex, follow"
