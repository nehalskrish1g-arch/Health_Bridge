r"""
tests/test_brfss_inference_service.py
=============================================================================
Phase 8E — Step 1 Automated Tests for Isolated TensorFlow/Keras Inference
Service (`services/brfss_inference_service.py`).
Run using `.venv_tf`:
  .\.venv_tf\Scripts\python.exe -m unittest tests/test_brfss_inference_service.py -v
=============================================================================
"""

from __future__ import annotations

import json
import math
import os
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import MagicMock, patch

import numpy as np

from services import brfss_inference_service as svc

TEST_TOKEN = "unit-test-shared-secret-token-xyz"
VALID_FEATURES = [0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0]


class BrfssInferenceServiceTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.loaded_model = svc.load_frozen_model()

    def _start_test_server(self, model_obj=None):
        target_model = model_obj if model_obj is not None else self.loaded_model
        with patch.dict(os.environ, {"BRFSS_INFERENCE_TOKEN": TEST_TOKEN}, clear=False):
            with patch("services.brfss_inference_service.load_frozen_model", return_value=target_model) as mock_loader:
                server = svc.create_inference_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread, port, mock_loader

    def _post_json(self, port: int, raw_body: bytes, headers: dict[str, str] | None = None, path: str = "/internal/predict"):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}",
            data=raw_body,
            headers=headers or {},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    # 1. Successful model loading
    def test_successful_model_loading(self) -> None:
        self.assertEqual(self.loaded_model.input_shape, (None, 13))
        trainable_params = int(sum(np.prod(v.shape) for v in self.loaded_model.trainable_weights))
        self.assertEqual(trainable_params, 3521)

    # 2. Valid authenticated inference request
    def test_valid_authenticated_inference_request(self) -> None:
        server, thread, port, _ = self._start_test_server()
        try:
            status, body = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            self.assertEqual(status, 200)
            self.assertEqual(body["status"], "ok")
            self.assertEqual(body["threshold"], 0.50)
            self.assertIsInstance(body["research_score"], float)
            self.assertGreaterEqual(body["research_score"], 0.0)
            self.assertLessEqual(body["research_score"], 1.0)
            self.assertIn(body["pattern_key"], {svc.PATTERN_UP_TO_DATE, svc.PATTERN_NOT_UP_TO_DATE})
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 3. Missing authentication header
    def test_missing_authentication_header_returns_401(self) -> None:
        server, thread, port, _ = self._start_test_server()
        try:
            status, body = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            self.assertEqual(status, 401)
            self.assertEqual(body, {"status": "error", "error": "Unauthorized."})
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 4. Incorrect authentication token
    def test_incorrect_authentication_token_returns_401(self) -> None:
        server, thread, port, _ = self._start_test_server()
        try:
            status, body = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": "wrong-token"},
            )
            self.assertEqual(status, 401)
            self.assertEqual(body, {"status": "error", "error": "Unauthorized."})
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 5. Missing input
    def test_missing_input_returns_400(self) -> None:
        server, thread, port, _ = self._start_test_server()
        try:
            status, body = self._post_json(
                port,
                json.dumps({}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            self.assertEqual(status, 400)
            self.assertEqual(body["status"], "error")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 6. Extra features & unexpected keys
    def test_extra_features_and_extra_keys_return_400(self) -> None:
        server, thread, port, _ = self._start_test_server()
        try:
            s1, _ = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES + [0.0]}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            s2, _ = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES, "_AGE80": 55}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            self.assertEqual(s1, 400)
            self.assertEqual(s2, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 7. Wrong input dimensions
    def test_wrong_input_dimensions_return_400(self) -> None:
        for bad_payload in [
            {"features": VALID_FEATURES[:12]},
            {"features": [VALID_FEATURES]},
            {"features": 1.0},
            [VALID_FEATURES],
        ]:
            arr, err = svc.validate_feature_payload(bad_payload)
            self.assertIsNone(arr)
            self.assertIsNotNone(err)

    # 8. Non-numeric values
    def test_non_numeric_values_return_400(self) -> None:
        for bad_val in ["0.0", True, False, None, {}]:
            bad = list(VALID_FEATURES)
            bad[0] = bad_val
            arr, err = svc.validate_feature_payload({"features": bad})
            self.assertIsNone(arr)
            self.assertIsNotNone(err)

    # 9. NaN and infinity
    def test_nan_and_infinity_rejected(self) -> None:
        for non_finite in [math.nan, math.inf, -math.inf, 1e309]:
            bad = list(VALID_FEATURES)
            bad[0] = non_finite
            arr, err = svc.validate_feature_payload({"features": bad})
            self.assertIsNone(arr)
            self.assertIsNotNone(err)

        server, thread, port, _ = self._start_test_server()
        try:
            raw_nan = ('{"features": [NaN, ' + ", ".join("0.0" for _ in range(12)) + "]}").encode("utf-8")
            status, _ = self._post_json(
                port,
                raw_nan,
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            self.assertEqual(status, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 10. Correct threshold-to-pattern-key mapping
    def test_threshold_to_pattern_key_mapping(self) -> None:
        self.assertEqual(svc.classify_research_score(0.50), svc.PATTERN_UP_TO_DATE)
        self.assertEqual(svc.classify_research_score(0.82), svc.PATTERN_UP_TO_DATE)
        self.assertEqual(svc.classify_research_score(0.499999), svc.PATTERN_NOT_UP_TO_DATE)
        self.assertEqual(svc.classify_research_score(0.10), svc.PATTERN_NOT_UP_TO_DATE)

    # 11. Sanitized error responses
    def test_sanitized_error_response_on_internal_exception(self) -> None:
        broken_model = MagicMock(side_effect=RuntimeError("SECRET_INTERNAL_TRACE_XYZ"))
        server, thread, port, _ = self._start_test_server(model_obj=broken_model)
        try:
            status, body = self._post_json(
                port,
                json.dumps({"features": VALID_FEATURES}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
            )
            self.assertEqual(status, 500)
            self.assertEqual(body, {"status": "error", "error": "Inference request failed."})
            self.assertNotIn("SECRET_INTERNAL_TRACE_XYZ", json.dumps(body))
            self.assertNotIn("Traceback", json.dumps(body))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 12. Model is loaded once rather than once per request
    def test_model_loaded_once_across_multiple_requests(self) -> None:
        server, thread, port, mock_loader = self._start_test_server()
        try:
            for _ in range(3):
                status, _ = self._post_json(
                    port,
                    json.dumps({"features": VALID_FEATURES}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "X-Internal-Auth": TEST_TOKEN},
                )
                self.assertEqual(status, 200)
            self.assertEqual(mock_loader.call_count, 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    # 13. Startup fail-fast & loopback bind enforcement
    def test_fail_fast_missing_token_and_non_loopback_host(self) -> None:
        with patch.dict(os.environ, {"BRFSS_INFERENCE_TOKEN": "   "}, clear=False):
            with self.assertRaises(RuntimeError):
                svc.get_required_inference_token()
        with self.assertRaises(ValueError):
            svc.create_inference_server(host="0.0.0.0", port=5051)


if __name__ == "__main__":
    unittest.main()
