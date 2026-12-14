"""Unit tests for the informational \"What to Inspect\" checkpoints and the
third-party authentication copy in /terms. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


class InspectCategoryTests(unittest.TestCase):
    def test_watch(self):
        self.assertEqual(server.inspect_category("Rolex", "Datejust 31mm"), "watch")
        self.assertEqual(server.inspect_category("Cartier", "Panthère Small"), "watch")

    def test_jewelry(self):
        self.assertEqual(server.inspect_category("Cartier", "Love Bracelet Classic"), "jewelry")
        self.assertEqual(server.inspect_category("Van Cleef & Arpels", "Vintage Alhambra"), "jewelry")

    def test_bag_default(self):
        self.assertEqual(server.inspect_category("Chanel", "Classic Flap Medium"), "bag")
        self.assertEqual(server.inspect_category("Hermès", "Birkin 25"), "bag")

    def test_fallbacks_are_non_empty_and_neutral(self):
        for brand, model in (
            ("Rolex", "Submariner Date"),
            ("Chanel", "Classic Flap Medium"),
            ("Cartier", "Juste un Clou"),
        ):
            points = server.fallback_inspect_points(brand, model)
            self.assertGreaterEqual(len(points), 3)
            self.assertLessEqual(len(points), server.INSPECT_POINTS_MAX)
            for point in points:
                self.assertIsInstance(point, str)
                self.assertGreater(len(point), 20)
                lowered = point.lower()
                for banned in ("is authentic", "is genuine", "is counterfeit", "is fake", "is a replica"):
                    self.assertNotIn(banned, lowered)


class CleanInspectPointsTests(unittest.TestCase):
    def test_keeps_good_list(self):
        raw = [
            "Check the rehaut engraving for even spacing.",
            "Inspect the Jubilee bracelet for lateral stretch at the clasp.",
            "Compare the date magnification under the cyclops.",
        ]
        self.assertEqual(server.clean_inspect_points(raw), raw)

    def test_caps_at_four(self):
        raw = [f"Checkpoint number {i} with enough detail." for i in range(7)]
        self.assertEqual(len(server.clean_inspect_points(raw)), 4)

    def test_drops_empty_and_duplicates(self):
        raw = ["", "  ", "Check the heat stamp lettering under bright light.", "Check the heat stamp lettering under bright light."]
        self.assertEqual(
            server.clean_inspect_points(raw),
            ["Check the heat stamp lettering under bright light."],
        )

    def test_handles_string_and_dict_entries(self):
        self.assertEqual(
            server.clean_inspect_points("1. Check the hallmark.\n2. Inspect the clasp action."),
            ["Check the hallmark.", "Inspect the clasp action."],
        )
        self.assertEqual(
            server.clean_inspect_points([{"point": "Inspect the clasp action under bright light."}]),
            ["Inspect the clasp action under bright light."],
        )

    def test_truncates_long_points(self):
        points = server.clean_inspect_points(["x" * 400])
        self.assertEqual(len(points), 1)
        self.assertLessEqual(len(points[0]), server.INSPECT_POINT_MAX_CHARS)

    def test_ignores_unusable_payloads(self):
        self.assertEqual(server.clean_inspect_points(None), [])
        self.assertEqual(server.clean_inspect_points(42), [])
        self.assertEqual(server.clean_inspect_points({}), [])


class WithInspectPointsTests(unittest.TestCase):
    def test_adds_fallback_when_missing(self):
        data = server.with_inspect_points({"brand": "Rolex", "model": "Datejust 31mm"})
        self.assertIn("inspectPoints", data)
        self.assertGreaterEqual(len(data["inspectPoints"]), 3)

    def test_keeps_model_points(self):
        supplied = ["Inspect the fluted bezel ridges.", "Check the serial between the lugs."]
        data = server.with_inspect_points({"brand": "Rolex", "model": "Datejust", "inspectPoints": supplied})
        self.assertEqual(data["inspectPoints"], supplied)

    def test_promotes_snake_case_key(self):
        data = server.with_inspect_points(
            {"brand": "Chanel", "model": "Classic Flap", "inspect_points": ["Check the heat stamp lettering."]}
        )
        self.assertEqual(data["inspectPoints"], ["Check the heat stamp lettering."])
        self.assertNotIn("inspect_points", data)

    def test_fallback_when_empty_list(self):
        data = server.with_inspect_points({"brand": "Hermès", "model": "Birkin 25", "inspectPoints": []})
        self.assertEqual(len(data["inspectPoints"]), 4)


class PromptAndDemoTests(unittest.TestCase):
    def test_prompt_requests_neutral_checkpoints(self):
        prompt = server.PROMPT
        self.assertIn("inspectPoints", prompt)
        self.assertIn("never give an authenticity verdict", prompt.lower())
        self.assertIn("3 to 4 bullets", prompt)

    def test_demo_payload_has_inspect_points(self):
        previous = os.environ.pop("OPENAI_API_KEY", None)
        try:
            client = server.app.test_client()
            resp = client.post(
                "/api/scan",
                data={"image": (io.BytesIO(b"not-a-real-image"), "piece.jpg")},
                content_type="multipart/form-data",
            )
            self.assertEqual(resp.status_code, 200)
            payload = resp.get_json()
            self.assertTrue(payload["demo"])
            self.assertEqual(len(payload["inspectPoints"]), 4)
        finally:
            if previous is not None:
                os.environ["OPENAI_API_KEY"] = previous


class TermsTests(unittest.TestCase):
    def test_terms_state_informational_and_third_party(self):
        client = server.app.test_client()
        resp = client.get("/terms")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn("informational and educational only", body)
        self.assertIn("performed solely by third-party providers", body)
        self.assertIn("LegitGrails", body)
        self.assertIn("Real Authentication", body)


if __name__ == "__main__":
    unittest.main()
