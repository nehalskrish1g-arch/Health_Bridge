from __future__ import annotations

import os
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from services import auth_service


def _extract_csrf_token(html: str) -> str:
    match = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
    if match:
        return match.group(1)
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    return match.group(1) if match else ""


class Phase10DStep3Tests(unittest.TestCase):
    def setUp(self) -> None:
        auth_service.reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_step3.db"
        os.environ["AUTH_DB_PATH"] = str(self.db_path)
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = str(self.db_path)
        auth_service.init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        auth_service.reset_all_rate_limits()
        self.tmpdir.cleanup()

    def _get_csrf(self, route: str = "/login") -> str:
        resp = self.client.get(route)
        self.assertEqual(resp.status_code, 200)
        token = _extract_csrf_token(resp.get_data(as_text=True))
        self.assertTrue(token)
        return token

    # 10.1 Homepage Simplification
    def test_homepage_simplified_with_research_explorer_and_pages_preserved(self) -> None:
        home_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Research Explorer", home_html)
        self.assertIn('href="/brfss-research"', home_html)
        self.assertIn('href="/nhis-research"', home_html)
        for removed in ("211,169", "73.95%", "31,676", "73.97%", "Dataset Overview"):
            self.assertNotIn(removed, home_html)

        self.assertEqual(self.client.get("/brfss-research").status_code, 200)
        self.assertEqual(self.client.get("/nhis-research").status_code, 200)

    # Removed Forgot Password / Reset Password routes return 404 and table removed
    def test_forgot_and_reset_password_routes_removed_404(self) -> None:
        self.assertEqual(self.client.get("/forgot-password").status_code, 404)
        self.assertEqual(self.client.get("/reset-password/sample-token").status_code, 404)
        login_html = self.client.get("/login").get_data(as_text=True)
        self.assertNotIn("/forgot-password", login_html)
        self.assertNotIn("Forgot Password", login_html)

        with closing(sqlite3.connect(self.db_path)) as conn:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        self.assertNotIn("password_reset_tokens", tables)

    # 10.4 Admin Login & Role-Based Access Control
    def test_admin_rbac_isolation_and_cli_provisioning(self) -> None:
        # Unauthenticated /admin -> 401
        self.assertEqual(self.client.get("/admin").status_code, 401)

        # Register normal user -> always role='user', blocked from /admin and /admin/login
        user, err = auth_service.register_user(
            self.db_path, "Regular", "regular@example.com", "UserPass123!", "UserPass123!"
        )
        self.assertIsNotNone(user)
        self.assertIsNone(err)
        self.assertEqual(user["role"], "user")

        csrf = self._get_csrf("/admin/login")
        denied_login = self.client.post(
            "/admin/login",
            data={"csrf_token": csrf, "email": "regular@example.com", "password": "UserPass123!"},
        )
        self.assertEqual(denied_login.status_code, 401)

        # Log in via standard /login -> /admin returns 403
        csrf_user = self._get_csrf("/login")
        self.client.post(
            "/login",
            data={"csrf_token": csrf_user, "email": "regular@example.com", "password": "UserPass123!"},
        )
        self.assertEqual(self.client.get("/admin").status_code, 403)

        # Create admin via controlled provisioning helper -> /admin/login and /admin succeed
        admin_user, admin_err = auth_service.create_admin_user(
            self.db_path, "Admin", "admin@example.com", "AdminPass123!"
        )
        self.assertIsNotNone(admin_user)
        self.assertIsNone(admin_err)
        self.assertEqual(admin_user["role"], "admin")

        admin_client = self.app.test_client()
        admin_csrf = _extract_csrf_token(admin_client.get("/admin/login").get_data(as_text=True))
        admin_login = admin_client.post(
            "/admin/login",
            data={"csrf_token": admin_csrf, "email": "admin@example.com", "password": "AdminPass123!"},
            follow_redirects=False,
        )
        self.assertEqual(admin_login.status_code, 302)
        self.assertIn("/admin", admin_login.headers.get("Location", ""))
        admin_panel = admin_client.get("/admin")
        self.assertEqual(admin_panel.status_code, 200)
        self.assertIn("Administrator Session Active", admin_panel.get_data(as_text=True))

    # 10.5 Appearance Customisation & Persistence
    def test_appearance_page_validation_and_persistence(self) -> None:
        resp = self.client.get("/appearance")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("Website Appearance", html)
        self.assertIn("hb-appearance-header", html)
        self.assertIn("btn btn-secondary hb-reset-pill-btn", html)
        self.assertIn("hb-appearance-preview", html)

        # Guest POST /api/appearance returns 200 with persisted_server=False
        csrf = _extract_csrf_token(resp.get_data(as_text=True))
        guest_post = self.client.post(
            "/api/appearance",
            json={"theme": "dark"},
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(guest_post.status_code, 200)
        self.assertFalse(guest_post.get_json()["persisted_server"])

        # Sign in as user
        auth_service.register_user(
            self.db_path, "Theme User", "theme@example.com", "ThemePass123!", "ThemePass123!"
        )
        login_csrf = self._get_csrf("/login")
        self.client.post(
            "/login",
            data={"csrf_token": login_csrf, "email": "theme@example.com", "password": "ThemePass123!"},
        )
        app_csrf = self._get_csrf("/appearance")

        # Invalid option is sanitized back to default allowlist
        bad = self.client.post(
            "/api/appearance",
            json={"theme": "neon-rainbow"},
            headers={"X-CSRF-Token": app_csrf},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertEqual(bad.get_json()["preferences"]["theme"], "light")

        # Valid update saved to DB and reflected in base template pre-paint JSON
        good = self.client.post(
            "/api/appearance",
            json={
                "theme": "dark",
                "text_size": "large",
                "font_style": "readable",
                "line_spacing": "relaxed",
                "text_spacing": "increased",
            },
            headers={"X-CSRF-Token": app_csrf},
        )
        self.assertEqual(good.status_code, 200)
        data = good.get_json()
        self.assertTrue(data["persisted_server"])
        self.assertEqual(data["preferences"]["theme"], "dark")
        self.assertEqual(data["preferences"]["text_size"], "large")

        page_html = self.client.get("/appearance").get_data(as_text=True)
        self.assertIn('"theme": "dark"', page_html)
        self.assertIn('"text_spacing": "increased"', page_html)


if __name__ == "__main__":
    unittest.main()
