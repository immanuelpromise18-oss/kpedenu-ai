"""Offline-safe unit tests for CAPTCHA-free research and real-world contact lookup tools."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine.safety import RiskLevel, SentinelPolicy
from engine.tools import ToolRegistry
from engine.tools.research_tools import (
    build_overpass_query,
    extract_contacts_from_text,
    parse_overpass_elements,
    register_research_tools,
)


class TestResearchTools(unittest.TestCase):
    def test_build_overpass_query_area_and_bbox(self) -> None:
        ql_area = build_overpass_query(
            area_id=3600192781,
            bbox=None,
            tag_filters=['["amenity"~"school|college|kindergarten|university"]'],
            without_website=True,
            require_contact=True,
            limit=20,
        )
        self.assertIn("area(3600192781)->.searchArea;", ql_area)
        self.assertIn('[!"website"][!"contact:website"][!"url"]', ql_area)
        self.assertIn('["phone"]', ql_area)
        self.assertIn('["contact:phone"]', ql_area)
        self.assertIn('["email"]', ql_area)
        self.assertIn("out center tags 40;", ql_area)

        ql_bbox = build_overpass_query(
            area_id=None,
            bbox=("5.51", "5.66", "-0.28", "-0.05"),
            tag_filters=['["office"]'],
            without_website=False,
            require_contact=False,
            limit=10,
        )
        self.assertIn("(5.51,-0.28,5.66,-0.05)", ql_bbox)
        self.assertNotIn('[!"website"]', ql_bbox)
        self.assertIn("out center tags 30;", ql_bbox)

    def test_parse_overpass_elements_filters_and_dedups(self) -> None:
        sample = [
            {"type": "node", "id": 1, "tags": {"amenity": "school", "phone": "0240000000"}},  # unnamed -> skip
            {
                "type": "node",
                "id": 2,
                "lat": 5.56,
                "lon": -0.20,
                "tags": {
                    "name": "Nova Hill School",
                    "amenity": "school",
                    "phone": "+233 54 391 0329",
                    "email": "novahillschool@gmail.com",
                    "addr:city": "Accra",
                },
            },
            {
                "type": "node",
                "id": 3,
                "lat": 5.56,
                "lon": -0.20,
                "tags": {
                    "name": "Nova Hill School",
                    "amenity": "school",
                    "phone": "+233 54 391 0329",
                    "email": "novahillschool@gmail.com",
                },
            },  # duplicate -> skip
            {
                "type": "way",
                "id": 4,
                "center": {"lat": 5.57, "lon": -0.21},
                "tags": {
                    "name": "Adabraka Clinic",
                    "amenity": "clinic",
                    "contact:phone": "0302 222 6430",
                    "addr:street": "Castle Road",
                    "addr:city": "Accra",
                },
            },
        ]
        parsed = parse_overpass_elements(sample, limit=10)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["name"], "Nova Hill School")
        self.assertEqual(parsed[0]["phone"], "+233 54 391 0329")
        self.assertEqual(parsed[0]["email"], "novahillschool@gmail.com")
        self.assertEqual(parsed[0]["source_url"], "https://www.openstreetmap.org/node/2")
        self.assertEqual(parsed[1]["name"], "Adabraka Clinic")
        self.assertEqual(parsed[1]["phone"], "0302 222 6430")
        self.assertEqual(parsed[1]["address"], "Castle Road, Accra")
        self.assertEqual(parsed[1]["source_url"], "https://www.openstreetmap.org/way/4")

    def test_extract_contacts_from_text(self) -> None:
        text = (
            "Reach us at admissions@novahill.edu.gh or +233 54 391 0329 / 030 222 2402. "
            "Logo icon@2x.png. Years 2020-2025. Repeated 0000000000."
        )
        found = extract_contacts_from_text(text)
        self.assertEqual(found["emails"], ["admissions@novahill.edu.gh"])
        self.assertIn("+233 54 391 0329", found["phones"])
        self.assertIn("030 222 2402", found["phones"])
        self.assertNotIn("0000000000", found["phones"])

    def test_sentinel_and_registration(self) -> None:
        registry = ToolRegistry()
        register_research_tools(registry)
        for name in ("places.find_contacts", "web.fetch", "web.search_wiki"):
            self.assertIsNotNone(registry.get(name))

        with tempfile.TemporaryDirectory() as tmp:
            sentinel = SentinelPolicy(Path(tmp))
            for name in ("places.find_contacts", "web.fetch", "web.search_wiki"):
                verdict = sentinel.evaluate(name, {"location": "Ghana", "url": "https://example.com", "query": "Ghana"})
                self.assertEqual(verdict.risk, RiskLevel.LOW)
                self.assertFalse(verdict.requires_approval)


if __name__ == "__main__":
    unittest.main()
