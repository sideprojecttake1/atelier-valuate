"""Tests for the search-optimised guide pages.

The two queries Search Console already shows impressions for — "hermes birkin
vs kelly price" and "van cleef resale value" — are served by the Hermès
Birkin/Kelly guide and the Van Cleef Alhambra guide. These tests hold their
title, H1, description, short answer, FAQ block and FAQPage schema in place,
and check that the rest of the library still renders unchanged. Run from the
repo root:

    python3 -m unittest discover -s tests -v
"""

import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

BIRKIN = "hermes-birkin-vs-kelly-resale"
VCA = "van-cleef-alhambra-resale-value"


def fetch(slug):
    html = server.app.test_client().get(f"/guides/{slug}").get_data(as_text=True)
    return html


def tag(html, pattern):
    match = re.search(pattern, html, re.S)
    return match.group(1) if match else ""


def ld_json(html):
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    return [json.loads(block) for block in blocks]


class TargetedQueryTests(unittest.TestCase):
    """Each page owns one query, in the words people search it."""

    def test_birkin_title_and_h1_target_the_price_query(self):
        html = fetch(BIRKIN)
        title = tag(html, r"<title>(.*?)</title>")
        h1 = tag(html, r"<h1>(.*?)</h1>")
        for text in (title, h1):
            self.assertIn("Birkin vs. Kelly", text)
            self.assertIn("Price", text)
            self.assertIn("2026–2027", text)
        self.assertNotIn("Atelier Valuate", title)  # the phrase fills the result line

    def test_van_cleef_title_and_h1_target_the_resale_query(self):
        html = fetch(VCA)
        title = tag(html, r"<title>(.*?)</title>")
        h1 = tag(html, r"<h1>(.*?)</h1>")
        for text in (title, h1):
            self.assertIn("Van Cleef", text)
            self.assertIn("Resale Value", text)
            self.assertIn("2026–2027", text)

    def test_titles_fit_the_result_line(self):
        for slug in (BIRKIN, VCA):
            title = tag(fetch(slug), r"<title>(.*?)</title>")
            self.assertLessEqual(len(title), 70, f"{slug}: {title}")

    def test_descriptions_carry_a_number_and_fit(self):
        for slug in (BIRKIN, VCA):
            desc = tag(fetch(slug), r'<meta name="description" content="(.*?)">')
            self.assertLessEqual(len(desc), 165, f"{slug}: {len(desc)}")
            self.assertIn("$", desc)
            self.assertIn("2026", desc)

    def test_each_page_has_one_h1(self):
        for slug in (BIRKIN, VCA):
            self.assertEqual(fetch(slug).count("<h1>"), 1, slug)

    def test_quick_answer_is_above_the_fold_on_both_pages(self):
        for slug in (BIRKIN, VCA):
            html = fetch(slug)
            self.assertIn('<aside class="quick-answer"', html, slug)
            # the short answer must sit before the hero image, not after the table
            self.assertLess(html.index("quick-answer"), html.index("figure class=\"hero\""))

    def test_pages_link_the_scanner_and_the_field_guide(self):
        for slug in (BIRKIN, VCA):
            html = fetch(slug)
            prose = tag(html, r'<div class="prose">(.*?)</div>')
            self.assertIn('href="/"', prose, slug)
            self.assertIn('href="/field-guide"', prose, slug)
            self.assertIn('href="/field-guide"', html, slug)


class FaqTests(unittest.TestCase):
    def test_every_faq_entry_is_visible(self):
        for slug in (BIRKIN, VCA):
            html = fetch(slug)
            faq = server.GUIDES[slug]["faq"]
            self.assertGreaterEqual(len(faq), 4)
            self.assertEqual(html.count("<details"), len(faq), slug)
            for question, answer in faq:
                self.assertIn(question, html)
                self.assertIn(answer, html)

    def test_faqpage_schema_matches_the_visible_faq(self):
        for slug in (BIRKIN, VCA):
            blocks = ld_json(fetch(slug))
            graph = blocks[0]["@graph"]
            types = [node["@type"] for node in graph]
            self.assertIn("FAQPage", types)
            faq_node = graph[types.index("FAQPage")]
            questions = [q["name"] for q in faq_node["mainEntity"]]
            self.assertEqual(questions, [q for q, _ in server.GUIDES[slug]["faq"]])
            for item in faq_node["mainEntity"]:
                self.assertEqual(item["acceptedAnswer"]["@type"], "Answer")
                self.assertTrue(item["acceptedAnswer"]["text"].strip())

    def test_article_schema_matches_the_page(self):
        for slug in (BIRKIN, VCA):
            html = fetch(slug)
            graph = ld_json(html)[0]["@graph"]
            article = next(n for n in graph if n["@type"] == "Article")
            self.assertEqual(article["headline"], tag(html, r"<h1>(.*?)</h1>").replace("&amp;", "&"))
            self.assertEqual(article["dateModified"], server.GUIDES[slug]["updated"])
            self.assertTrue(article["mainEntityOfPage"].endswith(f"/guides/{slug}"))


class LibraryTests(unittest.TestCase):
    def test_every_guide_still_renders(self):
        client = server.app.test_client()
        for slug in server.GUIDES:
            response = client.get(f"/guides/{slug}")
            self.assertEqual(response.status_code, 200, slug)
            self.assertIn("<h1>", response.get_data(as_text=True))

    def test_every_guide_has_a_bespoke_title_within_the_result_line(self):
        for slug, guide in server.GUIDES.items():
            html = fetch(slug).replace("&amp;", "&")
            title = tag(html, r"<title>(.*?)</title>")
            self.assertLessEqual(len(title), 65, f"{slug}: {title}")
            self.assertFalse(title.endswith(" — Atelier Valuate"), f"{slug}: still branded")
            self.assertTrue(
                "2026" in title or "2027" in title, f"{slug}: title has no year: {title}"
            )
            self.assertEqual(title, guide.get("seo_title") or guide["title"], slug)

    def test_guides_index_lists_the_new_titles(self):
        html = server.app.test_client().get("/guides").get_data(as_text=True)
        for slug in (BIRKIN, VCA):
            self.assertIn(server.esc(server.GUIDES[slug]["title"]), html)

    def test_sitemap_carries_lastmod_for_the_sharpened_guides(self):
        xml = server.app.test_client().get("/sitemap.xml").get_data(as_text=True)
        for slug in (BIRKIN, VCA):
            self.assertIn(
                f"/guides/{slug}</loc><lastmod>2026-12-17</lastmod>", xml
            )


if __name__ == "__main__":
    unittest.main()
