"""
Phase 10C — Health Awareness Module UI/UX Verification Tests
"""

import json
import re
import unittest
from pathlib import Path

from app import create_app


class Phase10CHealthAwarenessTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def test_health_awareness_route_guest_access_and_safety_content(self) -> None:
        resp = self.client.get("/health-awareness")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        # Active nav state and internal links
        self.assertIn('href="/health-awareness"', html)
        self.assertIn('href="/nhis-research"', html)
        self.assertIn('href="/brfss-research"', html)
        self.assertIn('href="/screening-guidance"', html)
        self.assertIn('href="/privacy"', html)
        self.assertIn('href="/disclaimer"', html)

        # Required topics, colorectal focus, safety boundaries, and no phase labels
        self.assertIsNone(re.compile(r"phase\s*\d+", re.IGNORECASE).search(html))
        for expected in (
            "Health &amp; Cancer Awareness Center",
            "General Cancer Awareness",
            "Colorectal Cancer Awareness",
            "Diabetes &amp; General Health",
            "Lifestyle &amp; Prevention Awareness",
            "Family History &amp; Health Awareness",
            "Screening Awareness",
            "Featured Focus: Colorectal Health Awareness",
            "Educational Information Only",
            "does not diagnose cancer",
            "prescribe medicines or dosages",
            "Scientific &amp; Clinical Boundaries",
            "When to Seek Medical Care",
        ):
            self.assertIn(expected, html)

    def test_health_awareness_i18n_keys_resolve_and_full_parity(self) -> None:
        html = self.client.get("/health-awareness").get_data(as_text=True)
        referenced_keys = set(
            re.findall(r'data-i18n(?:-(?:html|aria-label|title))?="([^"]+)"', html)
        )
        self.assertGreater(len(referenced_keys), 30)

        def flatten(d: dict, prefix: str = "") -> dict[str, str]:
            out: dict[str, str] = {}
            for k, v in d.items():
                nk = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    out.update(flatten(v, nk))
                else:
                    out[nk] = str(v)
            return out

        dicts = {
            lang: flatten(json.loads(Path(f"static/i18n/{lang}.json").read_text(encoding="utf-8")))
            for lang in ("en", "ta", "te", "hi")
        }

        en_keys = set(dicts["en"].keys())
        self.assertGreaterEqual(len(en_keys), 383)
        for lang, flat in dicts.items():
            self.assertEqual(set(flat.keys()), en_keys, f"Key parity mismatch in {lang}.json")
            for key in referenced_keys:
                self.assertIn(key, flat, f"Missing key {key} in {lang}.json")
                self.assertTrue(flat[key].strip(), f"Empty key {key} in {lang}.json")


if __name__ == "__main__":
    unittest.main()
