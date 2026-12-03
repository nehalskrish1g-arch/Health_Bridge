"""
Phase 8D — Step 2: Screening-Guidance Processing Foundation Tests
"""

import json
import re
import time
import unittest
from pathlib import Path

from app import create_app


class ScreeningGuidanceBackendTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def _get_csrf_token_from_page(self) -> str:
        resp = self.client.get("/screening-guidance")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        match = re.search(
            r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html
        )
        self.assertIsNotNone(match, "Missing csrf-token meta tag")
        return match.group(1)

    def test_valid_general_awareness_payload(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={
                "age_range": "45_75",
                "prior_screening": "yes",
                "test_type": "stool_fit_gfobt",
                "last_test_year": "2024",
                "risk_context": [],
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["pathway"], "general_awareness_deferred")
        self.assertEqual(data["guidance_key"], "guidance.backend_deferred_notice")
        self.assertFalse(data["rules_implemented"])

    def test_valid_clinician_directed_payload(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={
                "age_range": "45_75",
                "prior_screening": "no",
                "test_type": "",
                "last_test_year": "",
                "risk_context": ["family_history", "symptoms"],
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["pathway"], "clinician_directed_context")
        self.assertEqual(data["guidance_key"], "guidance.backend_clinician_directed")
        self.assertFalse(data["rules_implemented"])

    def test_missing_required_fields_returns_400(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={"test_type": "colonoscopy"},
        )
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertEqual(data["error_key"], "guidance.err_validation")
        fields = {e["field"] for e in data["errors"]}
        self.assertIn("age_range", fields)
        self.assertIn("prior_screening", fields)

    def test_invalid_values_and_types_return_400_without_echoing_values(self):
        token = self._get_csrf_token_from_page()
        sentinel = "SENTINEL_SECRET_VALUE_999"
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={
                "age_range": sentinel,
                "prior_screening": "maybe",
                "last_test_year": True,
                "risk_context": "not-a-list",
            },
        )
        self.assertEqual(resp.status_code, 400)
        raw_body = resp.get_data(as_text=True)
        self.assertNotIn(sentinel, raw_body)
        data = resp.get_json()
        self.assertEqual(data["error_key"], "guidance.err_validation")

    def test_out_of_range_year_and_invalid_risk_item_return_400(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={
                "age_range": "45_75",
                "prior_screening": "yes",
                "last_test_year": 1900,
                "risk_context": ["unknown_condition"],
            },
        )
        self.assertEqual(resp.status_code, 400)
        fields = {e["field"] for e in resp.get_json()["errors"]}
        self.assertEqual(fields, {"last_test_year", "risk_context"})

    def test_unexpected_fields_rejected_400(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={
                "age_range": "45_75",
                "prior_screening": "no",
                "unexpected_bmi": 32,
            },
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json()["errors"][0]["code"], "unexpected_field")

    def test_malformed_json_and_non_dict_json_return_400(self):
        token = self._get_csrf_token_from_page()
        resp_bad = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token, "Content-Type": "application/json"},
            data="{malformed json",
        )
        self.assertEqual(resp_bad.status_code, 400)
        self.assertEqual(resp_bad.get_json()["error_key"], "guidance.err_malformed_json")

        resp_list = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json=["not", "an", "object"],
        )
        self.assertEqual(resp_list.status_code, 400)

    def test_unsupported_content_type_returns_415(self):
        token = self._get_csrf_token_from_page()
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token, "Content-Type": "text/plain"},
            data="age_range=45_75",
        )
        self.assertEqual(resp.status_code, 415)
        self.assertEqual(resp.get_json()["error_key"], "guidance.err_unsupported_media")

    def test_oversized_payload_returns_413(self):
        token = self._get_csrf_token_from_page()
        oversized = json.dumps({"age_range": "45_75", "prior_screening": "yes", "pad": "x" * 20000})
        resp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token, "Content-Type": "application/json"},
            data=oversized,
        )
        self.assertEqual(resp.status_code, 413)
        self.assertEqual(resp.get_json()["error_key"], "guidance.err_request_failed")

    def test_csrf_missing_invalid_and_expired_return_403(self):
        resp_missing = self.client.post(
            "/api/screening-guidance",
            json={"age_range": "45_75", "prior_screening": "yes"},
        )
        self.assertEqual(resp_missing.status_code, 403)
        self.assertEqual(resp_missing.get_json()["error_key"], "guidance.err_csrf")

        token = self._get_csrf_token_from_page()
        resp_bad = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token + "x"},
            json={"age_range": "45_75", "prior_screening": "yes"},
        )
        self.assertEqual(resp_bad.status_code, 403)

        # Expired token check
        self.app.config["CSRF_TOKEN_MAX_AGE"] = 0
        time.sleep(1.1)
        resp_exp = self.client.post(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={"age_range": "45_75", "prior_screening": "yes"},
        )
        self.assertEqual(resp_exp.status_code, 403)

    def test_unsupported_http_methods_rejected(self):
        resp_get = self.client.get("/api/screening-guidance")
        self.assertEqual(resp_get.status_code, 405)

        token = self._get_csrf_token_from_page()
        resp_put = self.client.put(
            "/api/screening-guidance",
            headers={"X-CSRF-Token": token},
            json={"age_range": "45_75", "prior_screening": "yes"},
        )
        self.assertEqual(resp_put.status_code, 405)

    def test_no_health_answers_in_logs_or_session(self):
        token = self._get_csrf_token_from_page()
        with self.assertLogs(self.app.logger, level="INFO") as log_ctx:
            resp = self.client.post(
                "/api/screening-guidance",
                headers={"X-CSRF-Token": token},
                json={
                    "age_range": "45_75",
                    "prior_screening": "yes",
                    "test_type": "colonoscopy",
                    "last_test_year": 2022,
                    "risk_context": ["prior_polyps"],
                },
            )
            self.assertEqual(resp.status_code, 200)

        joined_logs = "\n".join(log_ctx.output)
        for sensitive in ["45_75", "colonoscopy", "2022", "prior_polyps", token]:
            self.assertNotIn(sensitive, joined_logs)

        with self.client.session_transaction() as sess:
            self.assertEqual(list(sess.keys()), ["_csrf_nonce"])

    def test_multilingual_json_parity_preserved(self):
        langs = ["en", "ta", "te", "hi"]
        keys_by_lang = {}
        for l in langs:
            data = json.loads(Path(f"static/i18n/{l}.json").read_text(encoding="utf-8"))
            keys_by_lang[l] = {
                f"{ns}.{k}" for ns, sub in data.items() for k in sub.keys()
            }
        for l in langs[1:]:
            self.assertEqual(keys_by_lang[l], keys_by_lang["en"])


if __name__ == "__main__":
    unittest.main()
