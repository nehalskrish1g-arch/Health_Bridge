"""
Phase 8D — Step 3: Application-Level Integration Verification Tests
"""

import json
import re
import unittest
from unittest.mock import patch

from app import create_app


class IntegrationVerificationTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = self.app.test_client()

    def test_safe_http_methods_not_blocked_by_csrf(self):
        routes = [
            "/",
            "/nhis-research",
            "/brfss-research",
            "/screening-guidance",
            "/privacy",
            "/disclaimer",
        ]
        for route in routes:
            for method in ("GET", "HEAD", "OPTIONS"):
                resp = self.client.open(route, method=method)
                self.assertEqual(
                    resp.status_code,
                    200,
                    f"{method} {route} returned {resp.status_code}",
                )
                resp.close()

    def test_state_changing_methods_without_csrf_return_403(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            resp = self.client.open("/api/screening-guidance", method=method)
            self.assertEqual(resp.status_code, 403)
            self.assertEqual(resp.get_json()["error_key"], "guidance.err_csrf")

    def test_no_internal_phase_labels_on_public_pages(self):
        phase_pat = re.compile(r"phase\s*\d+", re.IGNORECASE)
        for route in [
            "/",
            "/nhis-research",
            "/brfss-research",
            "/screening-guidance",
            "/privacy",
            "/disclaimer",
        ]:
            html = self.client.get(route).get_data(as_text=True)
            self.assertIsNone(
                phase_pat.search(html),
                f"Found internal phase label on {route}",
            )

    def test_all_api_keys_resolve_in_all_four_served_i18n_files(self):
        expected_keys = {
            "guidance.backend_clinician_directed",
            "guidance.backend_deferred_notice",
            "guidance.err_validation",
            "guidance.err_malformed_json",
            "guidance.err_unsupported_media",
            "guidance.err_csrf",
            "guidance.err_request_failed",
        }
        for lang in ("en", "ta", "te", "hi"):
            resp = self.client.get(f"/static/i18n/{lang}.json")
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.get_data(as_text=True))
            resp.close()
            for full_key in expected_keys:
                ns, key = full_key.split(".", 1)
                self.assertIn(ns, data)
                self.assertIn(key, data[ns])
                self.assertTrue(data[ns][key].strip())

    def test_internal_exception_returns_sanitized_500_without_leaking_data(self):
        page_html = self.client.get("/screening-guidance").get_data(as_text=True)
        token = re.search(
            r'<meta\s+name="csrf-token"\s+content="([^"]+)"', page_html
        ).group(1)

        sentinel = "SENSITIVE_INTERNAL_VALUE_XYZ"
        with patch(
            "app.process_screening_guidance",
            side_effect=RuntimeError(f"boom {sentinel}"),
        ):
            resp = self.client.post(
                "/api/screening-guidance",
                headers={"X-CSRF-Token": token},
                json={"age_range": "45_75", "prior_screening": "yes"},
            )
            self.assertEqual(resp.status_code, 500)
            body = resp.get_data(as_text=True)
            self.assertNotIn(sentinel, body)
            self.assertNotIn("Traceback", body)
            self.assertEqual(resp.get_json()["error_key"], "guidance.err_request_failed")


if __name__ == "__main__":
    unittest.main()
