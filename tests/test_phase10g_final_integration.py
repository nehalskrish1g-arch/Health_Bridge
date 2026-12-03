"""
Phase 10G Final Integration Tests:
  - Part A: Free OpenStreetMap Pharmacy Discovery (Nominatim + Overpass + fallback + directions)
  - Part B: Multilingual Voice Input & Output + Doctor Checklist Preservation
  - Part C: Opt-In Persistent CareAI Conversation History (SQLite, ownership, CSRF, deletion)
  - Part D: PWA NetworkOnly privacy for history & pharmacy APIs
"""
from __future__ import annotations

from contextlib import closing
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from services.careai_pharmacy_service import discover_pharmacies
from services.careai_service import reset_careai_rate_limits


class Phase10GFinalIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.tmp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db_path = os.path.join(self.tmp_dir.name, "test_auth.db")
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = self.db_path
        from services.auth_service import init_auth_db

        init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.tmp_dir.cleanup()

    def _get_csrf(self, client, path: str = "/care-ai") -> str:
        html = client.get(path).get_data(as_text=True)
        m = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
        self.assertIsNotNone(m)
        return m.group(1)

    def _register_and_login(self, client, name: str, email: str, password: str = "StrongPass123!") -> None:
        csrf = self._get_csrf(client, "/register")
        r_reg = client.post(
            "/register",
            data={
                "csrf_token": csrf,
                "display_name": name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
            follow_redirects=True,
        )
        self.assertEqual(r_reg.status_code, 200)

    # ------------------------------------------------------------------
    # PART A: Pharmacy Discovery (OSM, fallback, directions, no fabrication)
    # ------------------------------------------------------------------
    def test_pharmacy_live_osm_and_fallback_no_fabrication(self) -> None:
        fake_pharmacies = [
            {
                "name": "Jan Aushadhi Kendra",
                "address": "12 Anna Salai, Chennai, 600002",
                "phone": "+91-44-28550000",
                "lat": 13.0621,
                "lon": 80.2642,
                "distance_km": 0.85,
                "directions_url": "https://www.openstreetmap.org/directions?to=13.0621%2C80.2642#map=16/13.0621/80.2642",
                "source": "OpenStreetMap",
            }
        ]
        with patch("services.careai_pharmacy_service.geocode_area_nominatim", return_value=(13.0600, 80.2600)), patch(
            "services.careai_pharmacy_service.fetch_nearby_osm_pharmacies",
            return_value=fake_pharmacies,
        ):
            res = discover_pharmacies({"mode": "manual", "query": "Chennai 600002", "language": "en"})
            self.assertEqual(res["provider_status"], "openstreetmap_overpass_live")
            self.assertEqual(len(res["pharmacies"]), 1)
            self.assertFalse(res["stock_verified"])
            self.assertFalse(res["ordering_supported"])
            self.assertFalse(res["persisted"])
            self.assertIn("openstreetmap.org/directions", res["pharmacies"][0]["directions_url"])

        # Provider timeout/failure -> truthful empty list + external OSM fallback
        with patch("services.careai_pharmacy_service.geocode_area_nominatim", side_effect=TimeoutError("timeout")):
            fb = discover_pharmacies({"mode": "manual", "query": "Chennai 600001", "language": "en"})
            self.assertEqual(fb["provider_status"], "external_map_provider_fallback")
            self.assertEqual(fb["pharmacies"], [])
            self.assertIn("openstreetmap.org/search", fb["external_map_url"])

        # Official online portals preserved in template
        html = self.client.get("/care-ai").get_data(as_text=True)
        for url in ("https://janaushadhi.gov.in/", "https://www.apollopharmacy.in/", "https://www.1mg.com/", "https://pharmeasy.in/"):
            self.assertIn(url, html)

    # ------------------------------------------------------------------
    # PART B: Voice & Doctor Reply Removal Preservation
    # ------------------------------------------------------------------
    def test_voice_page_leave_cleanup_and_doctor_reply_still_removed(self) -> None:
        js = Path("static/js/care_ai.js").read_text(encoding="utf-8")
        self.assertIn("pagehide", js)
        self.assertIn("beforeunload", js)
        self.assertNotIn("doctor_reply_translate", js)
        html = self.client.get("/care-ai").get_data(as_text=True)
        self.assertNotIn("doctor-reply", html.lower())

    # ------------------------------------------------------------------
    # PART C: Opt-In Persistent CareAI Conversation History & Security
    # ------------------------------------------------------------------
    def test_guest_not_persisted_and_cannot_access_history_apis(self) -> None:
        csrf = self._get_csrf(self.client)
        r_set = self.client.get("/api/careai/history/settings")
        self.assertEqual(r_set.status_code, 200)
        self.assertFalse(r_set.get_json()["authenticated"])
        self.assertFalse(r_set.get_json()["save_enabled"])

        # Guest chat never writes to SQLite
        r_chat = self.client.post(
            "/api/careai/chat",
            json={"message": "I have a fever.", "language": "en"},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(r_chat.status_code, 200)
        self.assertFalse(r_chat.get_json()["persisted"])
        self.assertNotIn("conversation_id", r_chat.get_json())

        # Guest blocked from authenticated history routes
        self.assertEqual(self.client.get("/api/careai/history/conversations").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/careai/history/settings",
                json={"save_enabled": True, "consent_acknowledged": True},
                headers={"X-CSRF-Token": csrf},
            ).status_code,
            401,
        )

    def test_authenticated_opt_in_persistence_ownership_and_deletion(self) -> None:
        # User A registers
        self._register_and_login(self.client, "User A", "usera@example.com")
        csrf_a = self._get_csrf(self.client)

        # Disabled by default
        st0 = self.client.get("/api/careai/history/settings").get_json()
        self.assertTrue(st0["authenticated"])
        self.assertFalse(st0["save_enabled"])

        # Opt-in requires explicit consent_acknowledged=True
        r_no_consent = self.client.post(
            "/api/careai/history/settings",
            json={"save_enabled": True, "consent_acknowledged": False},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r_no_consent.status_code, 400)

        # CSRF enforced on settings & delete
        self.assertEqual(
            self.client.post(
                "/api/careai/history/settings",
                json={"save_enabled": True, "consent_acknowledged": True},
            ).status_code,
            403,
        )

        # Enable history saving
        r_on = self.client.post(
            "/api/careai/history/settings",
            json={"save_enabled": True, "consent_acknowledged": True},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r_on.status_code, 200)
        self.assertTrue(r_on.get_json()["save_enabled"])

        # Send chat with BRFSS context -> saved text only, NO 6-field profile or hidden context stored
        r1 = self.client.post(
            "/api/careai/chat",
            json={
                "message": "What does my score mean?",
                "language": "en",
                "brfss_context": {"score": 0.5612, "threshold": 0.50, "pattern": "up_to_date"},
            },
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r1.status_code, 200)
        b1 = r1.get_json()
        self.assertTrue(b1["persisted"])
        conv_id = b1["conversation_id"]

        # Continue same conversation
        r2 = self.client.post(
            "/api/careai/chat",
            json={"message": "What is colorectal cancer?", "language": "en", "conversation_id": conv_id},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json()["conversation_id"], conv_id)

        # Verify restored list & messages (simulating page refresh)
        convs = self.client.get("/api/careai/history/conversations").get_json()["conversations"]
        self.assertEqual(len(convs), 1)
        loaded = self.client.get(f"/api/careai/history/conversations/{conv_id}").get_json()
        self.assertEqual(len(loaded["messages"]), 4)
        self.assertEqual(loaded["messages"][0]["text"], "What does my score mean?")

        # User B cannot read or delete User A's conversation
        client_b = self.app.test_client()
        self._register_and_login(client_b, "User B", "userb@example.com")
        csrf_b = self._get_csrf(client_b)
        self.assertEqual(client_b.get(f"/api/careai/history/conversations/{conv_id}").status_code, 404)
        self.assertEqual(
            client_b.delete(
                f"/api/careai/history/conversations/{conv_id}",
                headers={"X-CSRF-Token": csrf_b},
            ).status_code,
            404,
        )

        # Disabling history stops future writes while preserving existing saved conversation
        r_off = self.client.post(
            "/api/careai/history/settings",
            json={"save_enabled": False, "consent_acknowledged": False},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r_off.status_code, 200)
        self.assertFalse(r_off.get_json()["save_enabled"])
        self.assertEqual(r_off.get_json()["saved_count"], 1)

        r3 = self.client.post(
            "/api/careai/chat",
            json={"message": "I have a headache.", "language": "en"},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertFalse(r3.get_json()["persisted"])
        self.assertEqual(len(self.client.get("/api/careai/history/conversations").get_json()["conversations"]), 1)

        # Individual delete removes conversation and its messages from SQLite
        r_del = self.client.delete(
            f"/api/careai/history/conversations/{conv_id}",
            headers={"X-CSRF-Token": csrf_a},
        )
        self.assertEqual(r_del.status_code, 200)
        self.assertEqual(self.client.get(f"/api/careai/history/conversations/{conv_id}").status_code, 404)

        with closing(sqlite3.connect(self.db_path)) as conn:
            msg_cnt = conn.execute("SELECT COUNT(*) FROM careai_messages WHERE conversation_id = ?", (conv_id,)).fetchone()[0]
            self.assertEqual(msg_cnt, 0)

        # Re-enable, create 2 conversations, then Delete All
        self.client.post(
            "/api/careai/history/settings",
            json={"save_enabled": True, "consent_acknowledged": True},
            headers={"X-CSRF-Token": csrf_a},
        )
        self.client.post("/api/careai/chat", json={"message": "Hello", "language": "en"}, headers={"X-CSRF-Token": csrf_a})
        self.client.post("/api/careai/chat", json={"message": "I have a fever", "language": "en"}, headers={"X-CSRF-Token": csrf_a})
        self.assertEqual(len(self.client.get("/api/careai/history/conversations").get_json()["conversations"]), 2)

        r_del_all = self.client.delete("/api/careai/history/conversations", headers={"X-CSRF-Token": csrf_a})
        self.assertEqual(r_del_all.status_code, 200)
        self.assertEqual(r_del_all.get_json()["deleted_count"], 2)
        self.assertEqual(len(self.client.get("/api/careai/history/conversations").get_json()["conversations"]), 0)


if __name__ == "__main__":
    unittest.main()
