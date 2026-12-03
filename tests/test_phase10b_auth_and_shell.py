"""
Phase 10B — Design System, Navigation, Homepage Redesign & Guest-First Authentication Tests
"""

from contextlib import closing
import json
import os
import re
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from app import create_app
from services.auth_service import (
    LOGIN_MAX_FAILURES,
    MAX_RATE_LIMIT_BUCKETS,
    REGISTER_MAX_ATTEMPTS,
    _ATTEMPT_BUCKETS,
    is_rate_limited,
    record_auth_attempt,
    reset_all_rate_limits,
)


class Phase10BAuthAndShellTestCase(unittest.TestCase):
    def setUp(self) -> None:
        reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_auth.db")
        os.environ["AUTH_DB_PATH"] = self.db_path
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = self.db_path
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        self.tmpdir.cleanup()

    def _get_csrf(self, path: str = "/login") -> str:
        html = self.client.get(path).get_data(as_text=True)
        match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
        self.assertIsNotNone(match, f"Missing CSRF meta tag on {path}")
        return match.group(1)

    def test_guest_access_to_all_public_pages_and_homepage_metrics(self) -> None:
        for route in (
            "/",
            "/nhis-research",
            "/brfss-research",
            "/screening-guidance",
            "/privacy",
            "/disclaimer",
            "/login",
            "/register",
        ):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"GET {route} failed")

        home_html = self.client.get("/").get_data(as_text=True)
        for token in (
            "HealthBridge",
            "Research Explorer",
            "/brfss-research",
            "/nhis-research",
            "Guest Mode",
        ):
            self.assertIn(token, home_html)

    def test_csrf_enforced_on_auth_state_changing_routes(self) -> None:
        for route in ("/login", "/register", "/logout"):
            resp = self.client.post(route, data={})
            self.assertEqual(resp.status_code, 403, f"POST {route} without CSRF must return 403")

    def test_registration_scrypt_hash_duplicate_and_validation(self) -> None:
        csrf = self._get_csrf("/register")

        # Validation failure: password mismatch
        r_mismatch = self.client.post(
            "/register",
            data={
                "csrf_token": csrf,
                "display_name": "Neha",
                "email": "neha@example.com",
                "password": "StrongPassword123",
                "confirm_password": "DifferentPassword123",
                "preferred_language": "en",
            },
        )
        self.assertEqual(r_mismatch.status_code, 400)

        # Successful registration
        r_ok = self.client.post(
            "/register",
            data={
                "csrf_token": csrf,
                "display_name": "Neha",
                "email": "Neha@Example.com",
                "password": "StrongPassword123",
                "confirm_password": "StrongPassword123",
                "preferred_language": "ta",
            },
            follow_redirects=True,
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertIn("Neha", r_ok.get_data(as_text=True))

        # Verify SQLite row stores scrypt hash, never plaintext
        with closing(sqlite3.connect(self.db_path)) as conn:
            row = conn.execute(
                "SELECT email, password_hash, preferred_language FROM users"
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "neha@example.com")
        self.assertTrue(row[1].startswith("scrypt:"))
        self.assertNotIn("StrongPassword123", row[1])
        self.assertEqual(row[2], "ta")

        # Duplicate registration rejected
        csrf2 = self._get_csrf("/register")
        r_dup = self.client.post(
            "/register",
            data={
                "csrf_token": csrf2,
                "display_name": "Neha Two",
                "email": "neha@example.com",
                "password": "AnotherPassword123",
                "confirm_password": "AnotherPassword123",
                "preferred_language": "en",
            },
        )
        self.assertEqual(r_dup.status_code, 409)

    def test_login_logout_and_generic_error_messages(self) -> None:
        csrf_reg = self._get_csrf("/register")
        self.client.post(
            "/register",
            data={
                "csrf_token": csrf_reg,
                "display_name": "Alex",
                "email": "alex@example.com",
                "password": "ValidPassword123",
                "confirm_password": "ValidPassword123",
                "preferred_language": "en",
            },
        )

        # Logout with CSRF clears session
        csrf_out = self._get_csrf("/")
        r_out = self.client.post("/logout", data={"csrf_token": csrf_out}, follow_redirects=True)
        self.assertEqual(r_out.status_code, 200)
        self.assertIn("Guest Mode", r_out.get_data(as_text=True))

        # Wrong password and unknown email produce identical generic error
        csrf_in = self._get_csrf("/login")
        r_bad_pw = self.client.post(
            "/login",
            data={"csrf_token": csrf_in, "email": "alex@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(r_bad_pw.status_code, 401)
        r_bad_email = self.client.post(
            "/login",
            data={"csrf_token": csrf_in, "email": "nobody@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(r_bad_email.status_code, 401)
        self.assertIn("Invalid email or password.", r_bad_pw.get_data(as_text=True))
        self.assertIn("Invalid email or password.", r_bad_email.get_data(as_text=True))

        # Valid login
        r_good = self.client.post(
            "/login",
            data={"csrf_token": csrf_in, "email": "alex@example.com", "password": "ValidPassword123"},
            follow_redirects=True,
        )
        self.assertEqual(r_good.status_code, 200)
        self.assertIn("Alex", r_good.get_data(as_text=True))

    def test_four_language_parity_after_phase10b(self) -> None:
        def flatten(d: dict, prefix: str = "") -> set[str]:
            out = set()
            for k, v in d.items():
                nk = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    out |= flatten(v, nk)
                else:
                    out.add(nk)
            return out

        en_keys = flatten(json.loads(Path("static/i18n/en.json").read_text(encoding="utf-8")))
        self.assertGreaterEqual(len(en_keys), 323)
        for lang in ("ta", "te", "hi"):
            keys = flatten(json.loads(Path(f"static/i18n/{lang}.json").read_text(encoding="utf-8")))
            self.assertEqual(keys, en_keys, f"Parity mismatch in {lang}.json")

    def test_permanent_session_and_session_fixation_protection(self) -> None:
        # Seed pre-auth guest session with stale key and capture initial CSRF token/nonce
        with self.client.session_transaction() as sess:
            sess["stale_pre_auth_key"] = "should_be_cleared"
        old_csrf = self._get_csrf("/register")
        with self.client.session_transaction() as sess:
            old_nonce = sess.get("_csrf_nonce")
            self.assertIsNotNone(old_nonce)

        # Register -> session.permanent=True, Expires header present, stale key cleared, nonce rotated
        r_reg = self.client.post(
            "/register",
            data={
                "csrf_token": old_csrf,
                "display_name": "Sam",
                "email": "sam@example.com",
                "password": "ValidPassword123",
                "confirm_password": "ValidPassword123",
                "preferred_language": "en",
            },
        )
        self.assertEqual(r_reg.status_code, 302)
        set_cookie_hdr = " ".join(r_reg.headers.getlist("Set-Cookie"))
        self.assertIn("Expires=", set_cookie_hdr)
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.permanent)
            self.assertNotIn("stale_pre_auth_key", sess)
            reg_nonce = sess.get("_csrf_nonce")
            self.assertNotEqual(reg_nonce, old_nonce)

        # Logout invalidates user_id and rotates nonce; old CSRF token rejected
        reg_csrf = self._get_csrf("/")
        self.client.post("/logout", data={"csrf_token": reg_csrf})
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)
            self.assertNotEqual(sess.get("_csrf_nonce"), reg_nonce)
            sess["stale_pre_auth_key"] = "should_be_cleared_on_login"

        # Old CSRF token is rejected (403)
        r_stale_csrf = self.client.post(
            "/login",
            data={"csrf_token": old_csrf, "email": "sam@example.com", "password": "ValidPassword123"},
        )
        self.assertEqual(r_stale_csrf.status_code, 403)

        # Valid login renews session, sets permanent=True, clears stale key, rotates nonce
        login_csrf = self._get_csrf("/login")
        r_login = self.client.post(
            "/login",
            data={"csrf_token": login_csrf, "email": "sam@example.com", "password": "ValidPassword123"},
        )
        self.assertEqual(r_login.status_code, 302)
        self.assertIn("Expires=", " ".join(r_login.headers.getlist("Set-Cookie")))
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.permanent)
            self.assertNotIn("stale_pre_auth_key", sess)
            self.assertIn("user_id", sess)

    def test_login_rate_limiting_returns_429(self) -> None:
        csrf = self._get_csrf("/login")
        for _ in range(LOGIN_MAX_FAILURES):
            r = self.client.post(
                "/login",
                data={"csrf_token": csrf, "email": "nobody@example.com", "password": "WrongPassword123"},
            )
            self.assertEqual(r.status_code, 401)
        r_blocked = self.client.post(
            "/login",
            data={"csrf_token": csrf, "email": "nobody@example.com", "password": "WrongPassword123"},
        )
        self.assertEqual(r_blocked.status_code, 429)
        self.assertIn("Too many authentication attempts", r_blocked.get_data(as_text=True))

    def test_successful_login_resets_counter_and_registration_rate_limit(self) -> None:
        csrf_reg = self._get_csrf("/register")
        self.client.post(
            "/register",
            data={
                "csrf_token": csrf_reg,
                "display_name": "ResetUser",
                "email": "reset@example.com",
                "password": "ValidPassword123",
                "confirm_password": "ValidPassword123",
                "preferred_language": "en",
            },
        )
        csrf_out = self._get_csrf("/")
        self.client.post("/logout", data={"csrf_token": csrf_out})

        csrf_in = self._get_csrf("/login")
        for _ in range(LOGIN_MAX_FAILURES - 1):
            r = self.client.post(
                "/login",
                data={"csrf_token": csrf_in, "email": "reset@example.com", "password": "WrongPassword123"},
            )
            self.assertEqual(r.status_code, 401)

        # Successful login resets failure counter
        r_ok = self.client.post(
            "/login",
            data={"csrf_token": csrf_in, "email": "reset@example.com", "password": "ValidPassword123"},
        )
        self.assertEqual(r_ok.status_code, 302)
        csrf_out2 = self._get_csrf("/")
        self.client.post("/logout", data={"csrf_token": csrf_out2})

        csrf_in2 = self._get_csrf("/login")
        for _ in range(LOGIN_MAX_FAILURES - 1):
            r = self.client.post(
                "/login",
                data={"csrf_token": csrf_in2, "email": "reset@example.com", "password": "WrongPassword123"},
            )
            self.assertEqual(r.status_code, 401)

        # Registration rate limit (remaining attempts up to REGISTER_MAX_ATTEMPTS, then 429)
        csrf_r2 = self._get_csrf("/register")
        for _ in range(REGISTER_MAX_ATTEMPTS - 1):
            self.client.post(
                "/register",
                data={
                    "csrf_token": csrf_r2,
                    "display_name": "X",
                    "email": "bad",
                    "password": "short",
                    "confirm_password": "short",
                },
            )
        r_reg_429 = self.client.post(
            "/register",
            data={
                "csrf_token": csrf_r2,
                "display_name": "X",
                "email": "bad",
                "password": "short",
                "confirm_password": "short",
            },
        )
        self.assertEqual(r_reg_429.status_code, 429)
        self.assertIn("Too many authentication attempts", r_reg_429.get_data(as_text=True))

    def test_rate_limiter_concurrency_and_bounded_cleanup(self) -> None:
        errors: list[Exception] = []

        def worker(idx: int) -> None:
            try:
                for j in range(25):
                    key = f"10.0.0.{(idx * 25 + j) % 30}"
                    record_auth_attempt(key, "login", window_seconds=1)
                    is_rate_limited(key, "login", LOGIN_MAX_FAILURES, window_seconds=1)
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])

        # Bounded bucket capacity check & capacity-reached eviction behaviour
        reset_all_rate_limits()
        for _ in range(LOGIN_MAX_FAILURES):
            record_auth_attempt("active_attacker", "login", window_seconds=300)
        self.assertTrue(is_rate_limited("active_attacker", "login", LOGIN_MAX_FAILURES, window_seconds=300))

        for i in range(MAX_RATE_LIMIT_BUCKETS + 10):
            record_auth_attempt(f"192.168.{i // 256}.{i % 256}", "login", window_seconds=300)
        self.assertEqual(len(_ATTEMPT_BUCKETS), MAX_RATE_LIMIT_BUCKETS)
        # Verify expired buckets are cleaned up when window elapses
        record_auth_attempt("expired_check", "login", window_seconds=0)
        self.assertFalse(is_rate_limited("expired_check", "login", 1, window_seconds=0))
        self.assertNotIn(("expired_check", "login"), _ATTEMPT_BUCKETS)


if __name__ == "__main__":
    unittest.main()
