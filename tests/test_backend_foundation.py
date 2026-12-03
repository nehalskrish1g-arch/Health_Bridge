"""
Phase 8D — Step 1: Backend Foundation Unit & Integration Tests
"""

import os
import time
import unittest
from unittest.mock import patch

from flask import session

from app import create_app
from services.csrf_service import generate_csrf_token, validate_csrf_token


class BackendFoundationTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def test_public_routes_return_200(self):
        routes = [
            "/",
            "/nhis-research",
            "/brfss-research",
            "/screening-guidance",
            "/privacy",
            "/disclaimer",
        ]
        for route in routes:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"Route {route} failed")
            html = resp.get_data(as_text=True)
            self.assertIn("<!DOCTYPE html>", html)
            self.assertIn("/static/css/style.css", html)
            self.assertIn("/static/js/main.js", html)

    def test_unknown_route_returns_404(self):
        resp = self.client.get("/does-not-exist")
        self.assertEqual(resp.status_code, 404)
        html = resp.get_data(as_text=True)
        self.assertIn("Page Not Found", html)
        self.assertNotIn("Traceback", html)

    def test_static_assets_and_i18n_json_load_200(self):
        assets = [
            "/static/css/style.css",
            "/static/js/main.js",
            "/static/i18n/en.json",
            "/static/i18n/ta.json",
            "/static/i18n/te.json",
            "/static/i18n/hi.json",
        ]
        for asset in assets:
            resp = self.client.get(asset)
            self.assertEqual(resp.status_code, 200, f"Static asset {asset} failed")
            resp.close()

    def test_production_config_requires_flask_secret_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                create_app("production")

        with patch.dict(os.environ, {"FLASK_SECRET_KEY": "   "}, clear=True):
            with self.assertRaises(RuntimeError):
                create_app("production")

        with patch.dict(
            os.environ,
            {"FLASK_SECRET_KEY": "a-strong-random-production-secret-key"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                create_app("production")

        with patch.dict(
            os.environ,
            {
                "FLASK_SECRET_KEY": "a-strong-random-production-secret-key",
                "BRFSS_INFERENCE_TOKEN": "   ",
            },
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                create_app("production")

        with patch.dict(
            os.environ,
            {
                "FLASK_SECRET_KEY": "a-strong-random-production-secret-key",
                "BRFSS_INFERENCE_TOKEN": "a-strong-random-inference-token",
            },
            clear=True,
        ):
            prod_app = create_app("production")
            self.assertTrue(prod_app.config["SESSION_COOKIE_SECURE"])
            self.assertTrue(prod_app.config["SESSION_COOKIE_HTTPONLY"])
            self.assertEqual(prod_app.config["SESSION_COOKIE_SAMESITE"], "Lax")
            self.assertEqual(
                prod_app.config["BRFSS_INFERENCE_TOKEN"],
                "a-strong-random-inference-token",
            )

    def test_csrf_token_valid_invalid_expired_and_mismatched_session(self):
        with self.app.test_request_context("/"):
            token = generate_csrf_token()
            self.assertTrue(validate_csrf_token(token))
            self.assertFalse(validate_csrf_token(None))
            self.assertFalse(validate_csrf_token(""))
            self.assertFalse(validate_csrf_token(token + "tampered"))

            # Expired token check (itsdangerous timestamps have 1-second resolution)
            time.sleep(1.1)
            self.assertFalse(validate_csrf_token(token, max_age=0))

        # Mismatched session nonce check
        with self.app.test_request_context("/"):
            token_session_a = generate_csrf_token()

        with self.app.test_request_context("/"):
            # New session gets a different nonce
            _ = generate_csrf_token()
            self.assertNotEqual(session.get("_csrf_nonce"), "")
            self.assertFalse(validate_csrf_token(token_session_a))

    def test_post_without_csrf_returns_403(self):
        resp = self.client.post("/screening-guidance", data={"prior_screening": "yes"})
        self.assertEqual(resp.status_code, 403)
        html = resp.get_data(as_text=True)
        self.assertIn("Access Forbidden", html)

    def test_post_with_valid_csrf_rejected_by_get_only_routes(self):
        with self.client.session_transaction() as sess:
            sess["_csrf_nonce"] = "test-session-nonce-value"
        with self.app.test_request_context("/"):
            # Sign a token matching that nonce
            from itsdangerous import URLSafeTimedSerializer
            from services.csrf_service import CSRF_SALT

            token = URLSafeTimedSerializer(
                self.app.config["SECRET_KEY"], salt=CSRF_SALT
            ).dumps({"nonce": "test-session-nonce-value"})

        resp = self.client.post(
            "/screening-guidance",
            data={"csrf_token": token},
        )
        self.assertEqual(resp.status_code, 405)

    def test_research_pages_preserve_metrics_and_no_ml_inference_forms(self):
        nhis_html = self.client.get("/nhis-research").get_data(as_text=True)
        for val in ["31,260", "4,689", "13.63%", "66.30%", "78.87%", "64.32%", "25.86%", "38.95%", "0.7657", "0.2900"]:
            self.assertIn(val, nhis_html)
        self.assertNotIn("<form", nhis_html.lower())

        brfss_html = self.client.get("/brfss-research").get_data(as_text=True)
        for val in ["45–75", "211,169", "31,676", "73.97%", "64.15%", "64.74%", "62.46%", "83.06%", "38.40%", "72.77%", "0.6877", "0.8403"]:
            self.assertIn(val, brfss_html)
        self.assertNotIn("<form", brfss_html.lower())

        sg_html = self.client.get("/screening-guidance").get_data(as_text=True)
        self.assertNotIn("<form", sg_html.lower())


if __name__ == "__main__":
    unittest.main()
