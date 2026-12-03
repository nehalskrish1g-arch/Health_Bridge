"""
Tests for Phase 10G — CareAI Pharmacy Discovery: Clickable Nearby Pharmacy Results Below Map.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from app import create_app
from services.careai_pharmacy_service import (
    clear_pharmacy_caches,
    discover_pharmacies,
    fetch_nearby_osm_pharmacies,
    geocode_area_nominatim,
)
from services.careai_service import validate_pharmacy_discovery_payload

ROOT = Path(__file__).resolve().parent.parent


class TestPhase10GPharmacyResultsList(unittest.TestCase):
    def setUp(self) -> None:
        clear_pharmacy_caches()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        clear_pharmacy_caches()

    def _get_csrf(self) -> str:
        res = self.client.get("/care-ai")
        html = res.get_data(as_text=True)
        m = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
        self.assertIsNotNone(m)
        return m.group(1)

    def test_valid_and_invalid_pincode_validation(self) -> None:
        ok_val, err = validate_pharmacy_discovery_payload({"mode": "manual", "query": "600001", "language": "en"})
        self.assertIsNone(err)
        self.assertEqual(ok_val["query"], "600001")

        ok_spaced, err_sp = validate_pharmacy_discovery_payload({"mode": "manual", "query": "600 001", "language": "ta"})
        self.assertIsNone(err_sp)
        self.assertEqual(ok_spaced["query"], "600001")

        for bad_pin in ("12", "12345", "000000", "9999999"):
            val, err_code = validate_pharmacy_discovery_payload({"mode": "manual", "query": bad_pin, "language": "en"})
            self.assertIsNone(val)
            self.assertEqual(err_code, "careai.err_pharmacy_invalid_pin")

        bad_txt, err_txt = validate_pharmacy_discovery_payload({"mode": "manual", "query": "!!@@", "language": "en"})
        self.assertIsNone(bad_txt)
        self.assertEqual(err_txt, "careai.err_pharmacy_query")

    def test_multiple_results_individual_view_and_directions_links_and_missing_fields(self) -> None:
        overpass_payload = {
            "elements": [
                {
                    "type": "node",
                    "id": 1001,
                    "lat": 13.0910,
                    "lon": 80.2810,
                    "tags": {
                        "amenity": "pharmacy",
                        "name": "Apollo Med",
                        "addr:street": "NSC Bose Road",
                        "addr:city": "Chennai",
                        "addr:postcode": "600001",
                        "phone": "+91 44 1234 5678",
                    },
                },
                {
                    "type": "way",
                    "id": 2002,
                    "center": {"lat": 13.0860, "lon": 80.2780},
                    "tags": {
                        "amenity": "pharmacy",
                        "name": "Jan Aushadhi Kendra",
                    },
                },
                {
                    # Coordinate-only fallback without OSM id
                    "lat": 13.0950,
                    "lon": 80.2850,
                    "tags": {
                        "amenity": "pharmacy",
                        "name": "City Chemist",
                    },
                },
                {
                    # Missing coordinates but valid OSM node id
                    "type": "node",
                    "id": 3003,
                    "tags": {
                        "amenity": "pharmacy",
                        "name": "Station Pharmacy",
                    },
                },
            ]
        }

        with patch("services.careai_pharmacy_service.geocode_area_nominatim", return_value=(13.0827, 80.2707)), patch(
            "services.careai_pharmacy_service._http_post_form_json", return_value=overpass_payload
        ):
            res = discover_pharmacies({"mode": "manual", "query": "600001", "language": "en"})

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["provider_status"], "openstreetmap_overpass_live")
        self.assertEqual(res["center"], {"lat": 13.0827, "lon": 80.2707})
        self.assertEqual(res["osm_attribution"], "© OpenStreetMap contributors")
        pharmacies = res["pharmacies"]
        self.assertEqual(len(pharmacies), 4)

        # Sorted by distance ascending, missing coords last
        self.assertEqual(pharmacies[0]["name"], "Jan Aushadhi Kendra")
        self.assertIsNone(pharmacies[0]["address"])
        self.assertIsNone(pharmacies[0]["phone"])
        self.assertEqual(pharmacies[0]["view_url"], "https://www.openstreetmap.org/way/2002")
        self.assertIn("route=13.0827%2C80.2707%3B13.086%2C80.278", pharmacies[0]["directions_url"])

        self.assertEqual(pharmacies[1]["name"], "Apollo Med")
        self.assertEqual(pharmacies[1]["view_url"], "https://www.openstreetmap.org/node/1001")
        self.assertEqual(pharmacies[1]["address"], "NSC Bose Road, Chennai, 600001")
        self.assertEqual(pharmacies[1]["phone"], "+91 44 1234 5678")

        self.assertEqual(pharmacies[2]["name"], "City Chemist")
        self.assertEqual(pharmacies[2]["view_url"], "https://www.openstreetmap.org/?mlat=13.095&mlon=80.285#map=17/13.095/80.285")

        self.assertEqual(pharmacies[3]["name"], "Station Pharmacy")
        self.assertIsNone(pharmacies[3]["lat"])
        self.assertIsNone(pharmacies[3]["lon"])
        self.assertIsNone(pharmacies[3]["distance_km"])
        self.assertIsNone(pharmacies[3]["directions_url"])
        self.assertEqual(pharmacies[3]["view_url"], "https://www.openstreetmap.org/node/3003")

    def test_empty_overpass_timeout_nominatim_failure_and_no_fabricated_records(self) -> None:
        # 1. Empty Overpass
        with patch("services.careai_pharmacy_service.geocode_area_nominatim", return_value=(13.0827, 80.2707)), patch(
            "services.careai_pharmacy_service._http_post_form_json", return_value={"elements": []}
        ):
            res_empty = discover_pharmacies({"mode": "manual", "query": "600001", "language": "en"})
            self.assertEqual(res_empty["pharmacies"], [])
            self.assertIn("mlat=13.0827&mlon=80.2707", res_empty["external_map_url"])
            self.assertEqual(res_empty["center"], {"lat": 13.0827, "lon": 80.2707})

        clear_pharmacy_caches()

        # 2. Overpass timeout
        with patch("services.careai_pharmacy_service.geocode_area_nominatim", return_value=(13.0827, 80.2707)), patch(
            "services.careai_pharmacy_service._http_post_form_json", side_effect=TimeoutError("Overpass timed out")
        ):
            res_to = discover_pharmacies({"mode": "manual", "query": "600001", "language": "ta"})
            self.assertEqual(res_to["provider_status"], "external_map_provider_fallback")
            self.assertEqual(res_to["pharmacies"], [])

        clear_pharmacy_caches()

        # 3. Nominatim failure
        with patch("services.careai_pharmacy_service.geocode_area_nominatim", side_effect=OSError("Nominatim down")):
            res_nom = discover_pharmacies({"mode": "manual", "query": "600001", "language": "hi"})
            self.assertEqual(res_nom["provider_status"], "external_map_provider_fallback")
            self.assertIsNone(res_nom["center"])
            self.assertEqual(res_nom["pharmacies"], [])

    def test_pincode_change_refreshes_results_without_stale_data(self) -> None:
        csrf = self._get_csrf()

        def fake_geocode(q: str):
            return (13.0827, 80.2707) if q == "600001" else (12.9716, 77.5946)

        def fake_overpass(_url: str, data: dict[str, str]):
            if "13.0827" in data["data"]:
                return {"elements": [{"type": "node", "id": 11, "lat": 13.083, "lon": 80.271, "tags": {"name": "Chennai Pharmacy"}}]}
            return {"elements": [{"type": "node", "id": 22, "lat": 12.972, "lon": 77.595, "tags": {"name": "Bengaluru Pharmacy"}}]}

        with patch("services.careai_pharmacy_service.geocode_area_nominatim", side_effect=fake_geocode), patch(
            "services.careai_pharmacy_service._http_post_form_json", side_effect=fake_overpass
        ):
            r1 = self.client.post(
                "/api/careai/pharmacy-discovery",
                headers={"X-CSRF-Token": csrf},
                json={"mode": "manual", "query": "600001", "language": "en"},
            ).get_json()
            r2 = self.client.post(
                "/api/careai/pharmacy-discovery",
                headers={"X-CSRF-Token": csrf},
                json={"mode": "manual", "query": "560001", "language": "en"},
            ).get_json()

        self.assertEqual(r1["pharmacies"][0]["name"], "Chennai Pharmacy")
        self.assertEqual(r2["pharmacies"][0]["name"], "Bengaluru Pharmacy")
        self.assertEqual(r2["query_label"], "560001")

    def test_four_language_pharmacy_keys_and_parity(self) -> None:
        required_keys = (
            "pharmacy_nearby_heading",
            "pharmacy_view_btn",
            "pharmacy_directions_btn",
            "pharmacy_open_osm",
            "pharmacy_no_live_results",
            "err_pharmacy_invalid_pin",
        )
        key_sets = []
        for lang in ("en", "ta", "te", "hi"):
            data = json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            key_sets.append(frozenset(data["careai"].keys()))
            for k in required_keys:
                self.assertIn(k, data["careai"])
                self.assertTrue(data["careai"][k].strip())
        self.assertEqual(len(set(key_sets)), 1)

    def test_indian_pincode_geocoding_country_filter_and_foreign_rejection(self) -> None:
        seen_urls: list[str] = []

        def fake_get_json(url: str, timeout: float = 4.5):
            seen_urls.append(url)
            if "600001" in url:
                return [{"lat": "13.08364", "lon": "80.27176", "address": {"country_code": "in", "postcode": "600001"}}]
            if "603103" in url:
                return [{"lat": "12.7897", "lon": "80.2211", "address": {"country_code": "in", "postcode": "603103"}}]
            if "90210" in url or "Foreign" in url:
                return [{"lat": "34.0901", "lon": "-118.4065", "address": {"country_code": "us", "country": "United States"}}]
            return [{"lat": "13.0418", "lon": "80.2341", "address": {"country_code": "in", "suburb": "T Nagar"}}]

        with patch("services.careai_pharmacy_service._http_get_json", side_effect=fake_get_json):
            c_600001 = geocode_area_nominatim("600001")
            c_603103 = geocode_area_nominatim("603103")
            c_foreign = geocode_area_nominatim("Foreign City")
            c_area = geocode_area_nominatim("T Nagar, Chennai")
            # Cached second call for 600001 should not trigger another HTTP request
            c_600001_cached = geocode_area_nominatim("600001")

        self.assertEqual(c_600001, (13.08364, 80.27176))
        self.assertEqual(c_600001_cached, (13.08364, 80.27176))
        self.assertEqual(c_603103, (12.7897, 80.2211))
        self.assertIsNone(c_foreign)
        self.assertEqual(c_area, (13.0418, 80.2341))
        self.assertTrue(any("countrycodes=in" in u and "postalcode=600001" in u for u in seen_urls))
        self.assertTrue(any("countrycodes=in" in u and "postalcode=603103" in u for u in seen_urls))
        # Only 4 live Nominatim HTTP calls (600001 cached on repeat)
        self.assertEqual(sum(1 for u in seen_urls if "600001" in u), 1)

    def test_600001_to_603103_empty_fallback_uses_indian_coordinates_not_global_search(self) -> None:
        with patch(
            "services.careai_pharmacy_service.geocode_area_nominatim",
            side_effect=[(13.08364, 80.27176), (12.7897, 80.2211)],
        ), patch("services.careai_pharmacy_service._http_post_form_json", return_value={"elements": []}):
            r1 = discover_pharmacies({"mode": "manual", "query": "600001", "language": "en"})
            r2 = discover_pharmacies({"mode": "manual", "query": "603103", "language": "en"})

        self.assertNotIn("search?query=pharmacy+600001", r1["external_map_url"])
        self.assertEqual(r1["external_map_url"], "https://www.openstreetmap.org/?mlat=13.08364&mlon=80.27176#map=15/13.08364/80.27176")
        self.assertEqual(r2["external_map_url"], "https://www.openstreetmap.org/?mlat=12.7897&mlon=80.2211#map=15/12.7897/80.2211")

    def test_doctor_question_card_has_no_translate_icon_but_checklist_preserved(self) -> None:
        html = self.client.get("/care-ai").get_data(as_text=True)
        self.assertIn("What should I discuss with my doctor?", html)
        self.assertIn('data-doctor-checklist="true"', html)
        self.assertNotIn('id="careai-doctor-translate-trigger"', html)
        for lang in ("en", "ta", "te", "hi"):
            data = json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertIn("resp_topic_doctor", data["careai"])
            self.assertIn("translate_btn", data["careai"])
            self.assertIn("copy_btn", data["careai"])
            self.assertIn("read_aloud_btn", data["careai"])


if __name__ == "__main__":
    unittest.main()
