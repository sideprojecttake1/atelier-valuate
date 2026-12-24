"""Regression tests for the 2026-12-18 legal, IP and compliance audit.

Covers the Hermès Date Stamp guide and the rest of the site:
- brand and model names are used nominatively, with a trademarks-belong-to-
  their-owners notice and an explicit non-affiliation statement;
- Atelier Valuate is not an authentication service, does not verify
  authenticity or issue certificates, and disclaims warranty and liability for
  buying or selling decisions;
- FTC affiliate disclosures appear on the homepage, every guide page, the
  guide index, /field-guide and /terms;
- Atelier Pro ($12/mo) and the 2027 Field Guide ($19) carry billing,
  cancellation and refund terms on /terms and /field-guide;
- /privacy discloses GA4, GTM, AdSense, Stripe, Supabase, OpenAI and the
  hello@ateliervaluate.com access/deletion contact;
- the advertised Field Guide page count matches the delivered PDF.

Run from the repo root:

    python3 -m pytest tests/test_legal_ip_audit.py -q
"""

import json
import os
import re

import server

CLIENT = server.app.test_client()
HERMES_URL = "/guides/hermes-date-stamps"


def fetch(path):
    response = CLIENT.get(path)
    assert response.status_code == 200, path
    return response.get_data(as_text=True)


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
# Hermès Date Stamp guide
# ---------------------------------------------------------------------------

def test_hermes_guide_has_trademark_non_affiliation_and_non_authentication_notices():
    html = fetch(HERMES_URL)
    lowered = html.lower()
    assert "trademarks of their respective owners" in html
    assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in html
    assert "Atelier Valuate is not affiliated with Hermès" in html
    assert "not an authentication service" in lowered
    assert "does not verify authenticity" in lowered
    assert "does not issue certificates" in lowered
    assert "no warranty" in lowered
    assert "accepts no liability" in lowered
    assert "never as proof of authenticity" in lowered
    assert "pre-purchase verification" in lowered
    assert "not an official hermès publication" in lowered


def test_hermes_guide_image_is_an_editorial_illustration_with_caption():
    html = fetch(HERMES_URL)
    assert 'alt="Hermès Date Stamp Guide' in html
    assert "editorial studio still life illustration" in html
    assert "not the actual piece and not a brand image" in html
    path = os.path.join(os.path.dirname(server.__file__), "static", "guides", "hermes-date-stamps.webp")
    with open(path, "rb") as fh:
        data = fh.read()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    # Editorial WebP carries no embedded text/metadata attributing a third-party photo.
    assert b"EXIF" not in data and b"XMP " not in data
    assert b"tEXt" not in data and b"iTXt" not in data and b"zTXt" not in data


def test_hermes_guide_jsonld_is_published_by_atelier_valuate_not_hermes():
    html = fetch(HERMES_URL)
    nodes = ld_nodes(html)
    article = node_of(nodes, "Article")
    assert article is not None
    assert article["author"]["name"] == "Atelier Valuate"
    assert article["publisher"]["name"] == "Atelier Valuate"
    assert "Hermès" in article["headline"]
    blob = json.dumps(nodes).lower()
    assert "endorsed by hermes" not in blob
    assert "official hermes" not in blob


def test_hermes_guide_faq_answers_authenticity_and_counterfeit_questions_safely():
    html = fetch(HERMES_URL)
    guide = server.GUIDES["hermes-date-stamps"]
    faq = dict(guide["faq"])
    answer = faq["Does the Hermès date stamp prove a bag is authentic?"]
    assert answer.startswith("No.")
    assert "not an authentication service" in answer
    assert "matching stamp authenticates a bag" in answer
    assert "counterfeit" in answer.lower()
    # The guide frames stamps as a consistency check, never a how-to.
    assert "How to make" not in html and "how to fake" not in html.lower()


# ---------------------------------------------------------------------------
# Shared guide template and index
# ---------------------------------------------------------------------------

def test_every_guide_and_the_guide_index_carry_all_three_disclaimers():
    paths = ["/guides"] + [f"/guides/{slug}" for slug in server.GUIDES]
    for path in paths:
        html = fetch(path)
        lowered = html.lower()
        assert "Trademark &amp; independence" in html, path
        assert "trademarks of their respective owners" in html, path
        assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in html, path
        assert "not an authentication service" in lowered, path
        assert "does not verify authenticity" in lowered, path
        assert "does not issue certificates" in lowered, path
        assert "eBay Partner Network" in html, path
        assert "Sovrn Commerce" in html, path
        assert "at no extra cost to you" in lowered, path
        # Shared footer also says it.
        assert "not an authentication service" in html, path


def test_cartier_panthere_sovrn_link_is_labeled_and_sponsored():
    html = fetch("/guides/cartier-panthere-resale")
    assert 'href="https://sovrn.co/zcidgw0"' in html
    assert 'rel="sponsored noopener"' in html
    assert "The RealReal (affiliate)" in html


# ---------------------------------------------------------------------------
# /terms
# ---------------------------------------------------------------------------

def test_terms_covers_estimates_non_authentication_and_liability():
    html = fetch("/terms")
    lowered = html.lower()
    assert "informational and educational purposes only" in lowered
    assert "not an authentication service" in lowered
    assert "does not verify authenticity" in lowered
    assert "does not issue certificates" in lowered
    assert "no warranty; limitation of liability" in lowered
    assert "not liable" in lowered
    assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in lowered
    assert "identification and editorial reference only" in lowered


def test_terms_names_affiliate_networks_and_billing_terms_for_paid_tiers():
    html = fetch("/terms")
    assert "eBay Partner" in html
    assert "Sovrn Commerce" in html
    assert "FTC Affiliate Disclosure" in html
    assert "Billing, cancellation &amp; refunds" in html
    assert "Atelier Pro" in html and "$12" in html
    assert "Field Guide" in html and "$19" in html
    assert "renews automatically" in html
    assert "cancel either subscription at any time" in html
    assert "refund" in html.lower()
    assert "Stripe" in html
    assert "hello@ateliervaluate.com" in html


def test_terms_keeps_third_party_authentication_and_legitgrails_references():
    html = fetch("/terms")
    assert "informational and educational only" in html
    assert "performed solely by third-party providers" in html
    assert "LegitGrails" in html and "Real Authentication" in html


# ---------------------------------------------------------------------------
# /privacy
# ---------------------------------------------------------------------------

def test_privacy_discloses_analytics_adsense_payments_signin_and_contact():
    html = fetch("/privacy")
    assert "G-KGMF5346YJ" in html
    assert "GTM-565BJ8TZ" in html
    assert "Google Analytics" in html
    assert "AdSense" in html
    assert "adssettings.google.com" in html
    assert "optout.aboutads.info" in html
    assert "Stripe" in html
    assert "stripe.com/privacy" in html
    assert "Supabase" in html
    assert "OpenAI" in html
    assert "eBay Partner Network" in html
    assert "Sovrn Commerce" in html
    assert "hello@ateliervaluate.com" in html
    assert "deletion" in html.lower()
    assert "do not sell" in html.lower()


# ---------------------------------------------------------------------------
# /about
# ---------------------------------------------------------------------------

def test_about_carries_trademark_non_affiliation_and_non_authentication_notice():
    html = fetch("/about")
    lowered = html.lower()
    assert "trademarks of their respective owners" in html
    assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in html
    assert "not an authentication service" in lowered
    assert "does not verify authenticity" in lowered
    assert "does not issue certificates" in lowered
    assert "accepts no liability" in lowered
    assert "hello@ateliervaluate.com" in html


# ---------------------------------------------------------------------------
# /field-guide and the homepage
# ---------------------------------------------------------------------------

def test_field_guide_has_billing_refund_authentication_and_affiliate_terms():
    html = fetch("/field-guide")
    lowered = html.lower()
    assert "Billing, cancellation &amp; refunds" in html
    assert "$19" in html and "$4.75" in html
    assert "one-time" in lowered
    assert "not a subscription" in lowered
    assert "Atelier Pro" in html and "$12/month" in html
    assert "cancel anytime" in lowered
    assert "refund" in lowered
    assert "eBay Partner Network" in html
    assert "Sovrn Commerce" in html
    assert "not an authentication service" in lowered
    assert "does not verify authenticity" in lowered
    assert "not affiliated with, endorsed by, sponsored by, or officially connected to" in lowered
    nodes = ld_nodes(html)
    faq = node_of(nodes, "FAQPage")
    questions = [q["name"] for q in faq["mainEntity"]]
    assert "What are the billing, cancellation and refund terms?" in questions
    assert "Is the Field Guide affiliated with the brands it covers?" in questions


def test_field_guide_page_count_matches_the_delivered_pdf():
    html = fetch("/field-guide")
    assert "20 pages" in html
    assert "20-page PDF" in html
    assert "22 pages" not in html and "22-page" not in html
    pdf = os.path.join(os.path.dirname(server.__file__), "private", "atelier-valuate-2027-field-guide.pdf")
    with open(pdf, "rb") as fh:
        raw = fh.read()
    assert len(re.findall(rb"/Type\s*/Page[^s]", raw)) == 20
    # The homepage band makes the same claim.
    home = fetch("/")
    assert "20 pages" in home
    assert "22 pages" not in home


def test_homepage_footer_discloses_affiliate_links_and_non_authentication():
    html = fetch("/")
    lowered = html.lower()
    assert "eBay Partner and Sovrn Commerce affiliate" in html
    assert "not an authentication service" in lowered
    assert "all trademarks belong to their respective owners" in html
    assert "Pre-Purchase Verification Checklist (Not an Authentication Service)" in html
    assert "Atelier Valuate does not verify authenticity or issue certificates" in html
    assert "accepts no liability or warranty for buying or selling decisions" in html
    # The live comps bar now carries a visible affiliate disclosure next to the links.
    assert 'data-i18n="compsDisc"' in html
    assert "Affiliate links: Atelier Valuate may earn a commission" in html
    assert "Inspection &amp; Third-Party Authentication" in html
