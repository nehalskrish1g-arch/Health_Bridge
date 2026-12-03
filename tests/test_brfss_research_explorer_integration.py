r"""
tests/test_brfss_research_explorer_integration.py
=============================================================================
Phase 8E — Step 2 Automated Tests for Flask-to-TensorFlow BRFSS Research
Explorer Integration (run in `.venv`).
=============================================================================
"""

from __future__ import annotations

import http.client
import json
import os
import re
import time
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from app import create_app
from services import brfss_research_explorer_service as svc

VALID_PAYLOAD = {
    "_AGE80": 58,
    "_SEX": 2,
    "_BMI5CAT": 2,
    "_SMOKER3": 4,
    "DIABETES": 0,
    "EXERCISE": 1,
}


class BrfssResearchExplorerIntegrationTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app("testing")
        self.app.config["BRFSS_INFERENCE_TOKEN"] = "test-shared-token-123"
        self.app.config["BRFSS_INFERENCE_URL"] = "http://127.0.0.1:5051/internal/predict"
        self.client = self.app.test_client()

    def _get_csrf_token(self) -> str:
        resp = self.client.get("/screening-guidance")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
        self.assertIsNotNone(match)
        return match.group(1)

    def _post_explorer(self, payload, csrf_token: str | None = None, content_type: str = "application/json"):
        headers = {}
        if csrf_token is not None:
            headers["X-CSRF-Token"] = csrf_token
        body = payload if isinstance(payload, (str, bytes)) else json.dumps(payload)
        return self.client.post(
            "/api/brfss-research-explorer",
            data=body,
            content_type=content_type,
            headers=headers,
        )

    # -------------------------------------------------------------------------
    # Flask Validation Tests (1–12)
    # -------------------------------------------------------------------------
    def test_valid_six_field_input_and_public_contract(self) -> None:
        csrf = self._get_csrf_token()
        with patch("services.brfss_research_explorer_service.call_inference_service") as mock_call:
            mock_call.return_value = {
                "research_score": 0.6425,
                "threshold": 0.50,
                "pattern_key": svc.PATTERN_UP_TO_DATE,
            }
            resp = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertEqual(
                data,
                {
                    "status": "ok",
                    "score_label_key": "brfss_explorer.score_label",
                    "research_score": 0.6425,
                    "threshold": 0.50,
                    "pattern_key": svc.PATTERN_UP_TO_DATE,
                    "disclaimer_key": "brfss_explorer.result_disclaimer",
                    "clinical_guidance_independent": True,
                    "rules_implemented": False,
                },
            )
            sent_features = mock_call.call_args[0][0]
            self.assertEqual(len(sent_features), 13)

    def test_missing_and_extra_fields_rejected_without_echoing_values(self) -> None:
        csrf = self._get_csrf_token()
        missing = dict(VALID_PAYLOAD)
        del missing["EXERCISE"]
        r1 = self._post_explorer(missing, csrf_token=csrf)
        self.assertEqual(r1.status_code, 400)
        self.assertEqual(r1.get_json()["error_key"], "brfss_explorer.err_validation")

        extra = dict(VALID_PAYLOAD)
        extra["SECRET_EXTRA_KEY"] = 99999
        r2 = self._post_explorer(extra, csrf_token=csrf)
        self.assertEqual(r2.status_code, 400)
        self.assertNotIn("99999", r2.get_data(as_text=True))

    def test_invalid_age_boundaries_and_category_codes_rejected(self) -> None:
        csrf = self._get_csrf_token()
        invalid_cases = [
            {"_AGE80": 44},
            {"_AGE80": 76},
            {"_SEX": 3},
            {"_BMI5CAT": 5},
            {"_SMOKER3": 9},
            {"DIABETES": 2},
            {"EXERCISE": -1},
        ]
        for patch_fields in invalid_cases:
            bad = dict(VALID_PAYLOAD)
            bad.update(patch_fields)
            resp = self._post_explorer(bad, csrf_token=csrf)
            self.assertEqual(resp.status_code, 400, f"Expected 400 for {patch_fields}")

    def test_booleans_floats_strings_nulls_nan_inf_and_malformed_json_rejected(self) -> None:
        csrf = self._get_csrf_token()
        bad_types = [
            {"DIABETES": True},
            {"EXERCISE": False},
            {"_AGE80": 58.0},
            {"_SEX": 2.0},
            {"_BMI5CAT": "2"},
            {"_SMOKER3": None},
        ]
        for patch_fields in bad_types:
            bad = dict(VALID_PAYLOAD)
            bad.update(patch_fields)
            resp = self._post_explorer(bad, csrf_token=csrf)
            self.assertEqual(resp.status_code, 400, f"Expected 400 for {patch_fields}")

        # NaN and Infinity in raw JSON
        for token in ["NaN", "Infinity", "-Infinity"]:
            raw = '{"_AGE80": ' + token + ', "_SEX": 2, "_BMI5CAT": 2, "_SMOKER3": 4, "DIABETES": 0, "EXERCISE": 1}'
            resp = self._post_explorer(raw, csrf_token=csrf)
            self.assertEqual(resp.status_code, 400)

        # Malformed JSON
        r_bad_json = self._post_explorer("{bad-json", csrf_token=csrf)
        self.assertEqual(r_bad_json.status_code, 400)

    def test_csrf_failure_and_oversized_request(self) -> None:
        r_no_csrf = self._post_explorer(VALID_PAYLOAD, csrf_token=None)
        self.assertEqual(r_no_csrf.status_code, 403)
        self.assertEqual(r_no_csrf.get_json()["error_key"], "brfss_explorer.err_csrf")

        csrf = self._get_csrf_token()
        big_payload = '{"_AGE80": 58, "pad": "' + ("x" * (17 * 1024)) + '"}'
        r_big = self._post_explorer(big_payload, csrf_token=csrf)
        self.assertEqual(r_big.status_code, 413)

    # -------------------------------------------------------------------------
    # Preprocessor Integration Tests (13–17)
    # -------------------------------------------------------------------------
    def test_preprocessor_loads_transforms_13_finite_features_without_refit(self) -> None:
        proc = svc.load_brfss_preprocessor()
        before_mean = float(proc.named_transformers_["num"].mean_[0])
        before_scale = float(proc.named_transformers_["num"].scale_[0])

        features = svc.transform_brfss_features(VALID_PAYLOAD, preprocessor=proc)
        self.assertEqual(len(features), 13)
        self.assertTrue(all(isinstance(x, float) and np.isfinite(x) for x in features))

        # Verify exact feature order (AGE_SCALED, SEX_FEMALE=1, BMI_NORMAL=1, SMK_NEVER=1, DIABETES=0, EXERCISE=1)
        expected_age_scaled = float(np.float32((58.0 - before_mean) / before_scale))
        self.assertAlmostEqual(features[0], expected_age_scaled, places=5)
        self.assertEqual(features[1:3], [0.0, 1.0])          # SEX_MALE, SEX_FEMALE
        self.assertEqual(features[3:7], [0.0, 1.0, 0.0, 0.0]) # BMI_UNDERWEIGHT..OBESE
        self.assertEqual(features[7:11], [0.0, 0.0, 0.0, 1.0])# SMK_EVERYDAY..NEVER
        self.assertEqual(features[11:13], [0.0, 1.0])         # DIABETES, EXERCISE

        # Verify no refitting occurred
        self.assertEqual(float(proc.named_transformers_["num"].mean_[0]), before_mean)
        self.assertEqual(float(proc.named_transformers_["num"].scale_[0]), before_scale)

    # -------------------------------------------------------------------------
    # Internal Service Integration, Timeout, Deadline & Retry Tests (18–28)
    # -------------------------------------------------------------------------
    def _mock_conn_factory(self, side_effects):
        """Build an HTTPConnection mock returning sequential behaviors."""
        effects = iter(side_effects)

        def factory(*_args, **_kwargs):
            action = next(effects)
            conn = MagicMock()
            conn.sock = MagicMock()
            if isinstance(action, BaseException):
                conn.connect.side_effect = action
                return conn
            if callable(action):
                return action(conn)
            status, payload_dict = action
            resp = MagicMock()
            resp.status = status
            raw_bytes = (
                payload_dict.encode("utf-8")
                if isinstance(payload_dict, str)
                else json.dumps(payload_dict).encode("utf-8")
            )
            resp.read.side_effect = [raw_bytes, b""]
            resp.read1.side_effect = [raw_bytes, b""]
            conn.getresponse.return_value = resp
            return conn

        return factory

    def test_valid_authenticated_internal_request_and_threshold_mapping(self) -> None:
        csrf = self._get_csrf_token()
        base_factory = self._mock_conn_factory(
            [
                (200, {"status": "ok", "research_score": 0.50, "threshold": 0.50, "pattern_key": svc.PATTERN_UP_TO_DATE}),
                (200, {"status": "ok", "research_score": 0.49, "threshold": 0.50, "pattern_key": svc.PATTERN_NOT_UP_TO_DATE}),
            ]
        )
        created_conns = []

        def tracking_factory(*args, **kwargs):
            c = base_factory(*args, **kwargs)
            created_conns.append(c)
            return c

        with patch("http.client.HTTPConnection", side_effect=tracking_factory) as mock_http:
            with self.assertLogs("app", level="INFO") as log_ctx:
                r1 = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
                r2 = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(r1.status_code, 200)
            self.assertEqual(r2.status_code, 200)
            self.assertEqual(r1.get_json()["pattern_key"], svc.PATTERN_UP_TO_DATE)
            self.assertEqual(r2.get_json()["pattern_key"], svc.PATTERN_NOT_UP_TO_DATE)
            self.assertEqual(mock_http.call_count, 2)

            # Verify X-Internal-Auth header carried the exact shared token and did not leak
            sent_headers = created_conns[0].request.call_args.kwargs["headers"]
            self.assertEqual(sent_headers["X-Internal-Auth"], "test-shared-token-123")
            self.assertNotIn("test-shared-token-123", r1.get_data(as_text=True))
            self.assertNotIn("test-shared-token-123", "\n".join(log_ctx.output))

    def test_missing_or_invalid_token_and_connection_timeout_return_sanitized_503(self) -> None:
        csrf = self._get_csrf_token()

        # Missing token
        self.app.config["BRFSS_INFERENCE_TOKEN"] = ""
        with patch.dict(os.environ, {"BRFSS_INFERENCE_TOKEN": ""}, clear=False):
            r_no_tok = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(r_no_tok.status_code, 503)
            self.assertEqual(r_no_tok.get_json(), {"status": "error", "error_key": "brfss_explorer.err_service_unavailable"})

        self.app.config["BRFSS_INFERENCE_TOKEN"] = "test-shared-token-123"

        # 401 from internal service -> no retry, sanitized 503
        with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([(401, {"status": "error"})])) as m401:
            r401 = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(r401.status_code, 503)
            self.assertEqual(m401.call_count, 1)

        # ConnectionRefusedError -> no retry, sanitized 503
        with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([ConnectionRefusedError("refused")])) as mref:
            rref = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(rref.status_code, 503)
            self.assertEqual(mref.call_count, 1)

        # TimeoutError -> no retry, sanitized 503
        with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([TimeoutError("timed out")])) as mto:
            rto = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
            self.assertEqual(rto.status_code, 503)
            self.assertEqual(mto.call_count, 1)
            self.assertNotIn("127.0.0.1:5051", rto.get_data(as_text=True))
            self.assertNotIn("test-shared-token-123", rto.get_data(as_text=True))

    def test_retry_only_on_transient_connection_reset_within_deadline(self) -> None:
        with self.app.app_context():
            # Succeeds on 2nd attempt after ConnectionResetError
            factory = self._mock_conn_factory(
                [
                    ConnectionResetError("transient reset"),
                    (200, {"status": "ok", "research_score": 0.61, "threshold": 0.50, "pattern_key": svc.PATTERN_UP_TO_DATE}),
                ]
            )
            with patch("http.client.HTTPConnection", side_effect=factory) as m_retry:
                res = svc.call_inference_service([0.0] * 13)
                self.assertEqual(res["research_score"], 0.61)
                self.assertEqual(m_retry.call_count, 2)

            # Does NOT retry if overall deadline has already expired
            def slow_reset(conn):
                time.sleep(0.08)
                conn.getresponse.side_effect = ConnectionResetError("slow reset")
                return conn

            with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([slow_reset])) as m_expired:
                with self.assertRaises(svc.BrfssServiceUnavailableError):
                    svc.call_inference_service([0.0] * 13, overall_deadline=0.05)
                self.assertEqual(m_expired.call_count, 1)

    def test_malformed_and_invalid_internal_score_rejected_with_503(self) -> None:
        csrf = self._get_csrf_token()
        bad_responses = [
            (200, "not-json"),
            (200, {"status": "ok", "research_score": 1.5, "threshold": 0.50, "pattern_key": svc.PATTERN_UP_TO_DATE}),
            (200, {"status": "ok", "research_score": 0.70, "threshold": 0.50, "pattern_key": svc.PATTERN_NOT_UP_TO_DATE}),
            (400, {"status": "error"}),
        ]
        for bad_resp in bad_responses:
            with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([bad_resp])) as m_bad:
                resp = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
                self.assertEqual(resp.status_code, 503)
                self.assertEqual(resp.get_json()["error_key"], "brfss_explorer.err_service_unavailable")
                self.assertEqual(m_bad.call_count, 1)

    def test_slow_multi_chunk_response_aborts_at_overall_deadline(self) -> None:
        with self.app.app_context():
            sock_timeouts: list[float] = []

            def slow_chunk_conn(conn):
                conn.sock.settimeout.side_effect = lambda t: sock_timeouts.append(t)
                resp = MagicMock()
                resp.status = 200

                def slow_read(_n):
                    time.sleep(0.06)
                    return b'{"status":'

                resp.read.side_effect = slow_read
                resp.read1.side_effect = slow_read
                conn.getresponse.return_value = resp
                return conn

            start = time.monotonic()
            with patch("http.client.HTTPConnection", side_effect=self._mock_conn_factory([slow_chunk_conn])) as m_slow:
                with self.assertRaises(svc.BrfssServiceUnavailableError):
                    svc.call_inference_service(
                        [0.0] * 13,
                        connect_timeout=0.10,
                        read_timeout=0.10,
                        overall_deadline=0.14,
                    )
            elapsed = time.monotonic() - start
            self.assertEqual(m_slow.call_count, 1)
            self.assertLess(elapsed, 0.30)
            self.assertGreaterEqual(len(sock_timeouts), 3)
            self.assertTrue(all(t <= 0.14 for t in sock_timeouts))

    def test_launcher_disables_reloader_shares_token_and_cleans_up_processes(self) -> None:
        import io
        import launch_dev

        tf_proc = MagicMock()
        tf_proc.poll.return_value = None
        flask_proc = MagicMock()
        flask_proc.poll.return_value = None
        spawned_calls = []

        def fake_popen(cmd, cwd=None, env=None):
            spawned_calls.append((cmd, env))
            return tf_proc if len(spawned_calls) == 1 else flask_proc

        stdout_buf = io.StringIO()
        with patch("pathlib.Path.exists", return_value=True), \
             patch("subprocess.Popen", side_effect=fake_popen), \
             patch("time.sleep", side_effect=[None, KeyboardInterrupt()]), \
             patch("sys.stdout", stdout_buf):
            rc = launch_dev.main()

        self.assertEqual(rc, 0)
        self.assertEqual(len(spawned_calls), 2)
        tf_cmd, tf_env = spawned_calls[0]
        flask_cmd, flask_env = spawned_calls[1]
        self.assertIn("services.brfss_inference_service", tf_cmd)
        self.assertIn("--no-reload", flask_cmd)
        self.assertTrue(tf_env["BRFSS_INFERENCE_TOKEN"].strip())
        self.assertEqual(tf_env["BRFSS_INFERENCE_TOKEN"], flask_env["BRFSS_INFERENCE_TOKEN"])
        self.assertNotIn(tf_env["BRFSS_INFERENCE_TOKEN"], stdout_buf.getvalue())
        flask_proc.terminate.assert_called_once()
        tf_proc.terminate.assert_called_once()

        # Startup failure of Flask terminates inference service
        tf_proc2 = MagicMock()
        tf_proc2.poll.return_value = None
        flask_proc2 = MagicMock()
        flask_proc2.poll.return_value = 1
        flask_proc2.returncode = 1
        calls2 = []

        def fake_popen2(cmd, cwd=None, env=None):
            calls2.append(cmd)
            return tf_proc2 if len(calls2) == 1 else flask_proc2

        with patch("pathlib.Path.exists", return_value=True), \
             patch("subprocess.Popen", side_effect=fake_popen2), \
             patch("time.sleep", return_value=None):
            rc2 = launch_dev.main()

        self.assertEqual(rc2, 1)
        tf_proc2.terminate.assert_called_once()

    def test_real_http_slow_multi_chunk_response_enforces_deadline_and_returns_503(self) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading

        request_counter = {"count": 0}

        class SlowMultiChunkHandler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_POST(self):
                request_counter["count"] += 1
                length = int(self.headers.get("Content-Length", "0"))
                if length > 0:
                    self.rfile.read(length)
                body_chunks = [b'{"status": "ok", '] + [b'"pad": "x", ' for _ in range(7)] + [b'"end": 1}']
                total_len = sum(len(c) for c in body_chunks)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(total_len))
                self.end_headers()
                try:
                    for chunk in body_chunks:
                        self.wfile.write(chunk)
                        self.wfile.flush()
                        time.sleep(0.06)
                except OSError:
                    pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), SlowMultiChunkHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        csrf = self._get_csrf_token()
        self.app.config["BRFSS_INFERENCE_URL"] = f"http://127.0.0.1:{port}/internal/predict"
        try:
            with patch.object(svc, "CONNECT_TIMEOUT_SECONDS", 0.15), \
                 patch.object(svc, "READ_TIMEOUT_SECONDS", 0.15), \
                 patch.object(svc, "OVERALL_DEADLINE_SECONDS", 0.20):
                # Ensure call_inference_service uses patched defaults via wrapper
                orig_call = svc.call_inference_service

                def bounded_call(features):
                    return orig_call(
                        features,
                        connect_timeout=0.15,
                        read_timeout=0.15,
                        overall_deadline=0.20,
                    )

                with patch("services.brfss_research_explorer_service.call_inference_service", side_effect=bounded_call):
                    start = time.monotonic()
                    resp = self._post_explorer(VALID_PAYLOAD, csrf_token=csrf)
                    elapsed = time.monotonic() - start

            self.assertEqual(resp.status_code, 503)
            self.assertEqual(
                resp.get_json(),
                {"status": "error", "error_key": "brfss_explorer.err_service_unavailable"},
            )
            self.assertLess(elapsed, 0.40)
            self.assertEqual(request_counter["count"], 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
