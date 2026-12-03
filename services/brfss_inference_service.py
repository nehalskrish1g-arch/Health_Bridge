"""
services/brfss_inference_service.py
=============================================================================
Phase 8E — Step 1: Isolated TensorFlow/Keras Inference Service Foundation.

Runs strictly inside `.venv_tf`, binds only to 127.0.0.1:5051, loads
`model/BRFSS_DL/selected_mlp_model.keras` once at startup, authenticates
internal requests via `X-Internal-Auth` against `BRFSS_INFERENCE_TOKEN`,
and returns sanitized JSON responses with zero persistence or debug endpoints.
=============================================================================
"""

from __future__ import annotations

import hmac
import json
import logging
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import tensorflow as tf

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5051
MAX_BODY_BYTES = 16 * 1024
DECISION_THRESHOLD = 0.50

EXPECTED_FEATURES = (
    "AGE_SCALED",
    "SEX_MALE",
    "SEX_FEMALE",
    "BMI_UNDERWEIGHT",
    "BMI_NORMAL",
    "BMI_OVERWEIGHT",
    "BMI_OBESE",
    "SMK_EVERYDAY",
    "SMK_SOMEDAY",
    "SMK_FORMER",
    "SMK_NEVER",
    "DIABETES",
    "EXERCISE",
)
EXPECTED_FEATURE_COUNT = len(EXPECTED_FEATURES)

PATTERN_UP_TO_DATE = "brfss_explorer.pattern_up_to_date_aligned"
PATTERN_NOT_UP_TO_DATE = "brfss_explorer.pattern_not_up_to_date_aligned"

logger = logging.getLogger("brfss_inference_service")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_handler)
logger.setLevel(logging.INFO)


def resolve_default_model_path() -> Path:
    """Return the path to the frozen Phase 7F selected Keras model."""
    return Path(__file__).resolve().parent.parent / "model" / "BRFSS_DL" / "selected_mlp_model.keras"


def get_required_inference_token() -> str:
    """
    Read BRFSS_INFERENCE_TOKEN from environment and fail fast if missing or blank.
    Never generates an independent fallback token.
    """
    token = os.environ.get("BRFSS_INFERENCE_TOKEN", "")
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError(
            "BRFSS_INFERENCE_TOKEN environment variable must be set and non-empty."
        )
    return token


def verify_internal_auth(provided_token: str | None, expected_token: str) -> bool:
    """Constant-time comparison for X-Internal-Auth header."""
    if not provided_token or not isinstance(provided_token, str):
        return False
    if not expected_token or not isinstance(expected_token, str):
        return False
    return hmac.compare_digest(provided_token, expected_token)


def load_frozen_model(model_path: Path | None = None) -> tf.keras.Model:
    """Load the frozen selected Keras model once and verify its (None, 13) input shape."""
    resolved = model_path if model_path is not None else resolve_default_model_path()
    if not resolved.exists():
        raise FileNotFoundError(f"Selected BRFSS DL model not found: {resolved}")

    model = tf.keras.models.load_model(resolved, compile=False)
    if model.input_shape != (None, EXPECTED_FEATURE_COUNT):
        raise ValueError(
            f"Unexpected model input shape {model.input_shape}; expected (None, {EXPECTED_FEATURE_COUNT})."
        )
    return model


def validate_feature_payload(payload: object) -> tuple[np.ndarray | None, str | None]:
    """
    Validate that payload is a JSON object containing ONLY `features` as a single-row
    sequence of exactly 13 finite numeric values. Returns (float32[1, 13], error_msg).
    """
    if not isinstance(payload, dict):
        return None, "Invalid request payload."

    if set(payload.keys()) != {"features"}:
        return None, "Invalid request payload."

    raw_features = payload.get("features")
    if not isinstance(raw_features, list) or len(raw_features) != EXPECTED_FEATURE_COUNT:
        return None, "Invalid feature dimensions."

    parsed: list[float] = []
    for item in raw_features:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None, "Invalid feature values."
        val = float(item)
        if not math.isfinite(val):
            return None, "Non-finite feature value."
        parsed.append(val)

    arr = np.asarray([parsed], dtype=np.float32)
    if arr.shape != (1, EXPECTED_FEATURE_COUNT) or not np.isfinite(arr).all():
        return None, "Invalid feature array."

    return arr, None


def classify_research_score(score: float, threshold: float = DECISION_THRESHOLD) -> str:
    """Map raw sigmoid score to the agreed survey-cohort alignment key."""
    return PATTERN_UP_TO_DATE if score >= threshold else PATTERN_NOT_UP_TO_DATE


def predict_research_score(model: Any, features_arr: np.ndarray) -> dict[str, Any]:
    """Run single-row inference using the already-loaded model and return sanitized output."""
    raw_output = model(features_arr, training=False)
    score = float(np.asarray(raw_output).ravel()[0])
    if not math.isfinite(score):
        raise ValueError("Model produced a non-finite output.")

    return {
        "status": "ok",
        "research_score": round(score, 6),
        "threshold": DECISION_THRESHOLD,
        "pattern_key": classify_research_score(score, DECISION_THRESHOLD),
    }


class BrfssInferenceRuntime:
    """Holds the startup-loaded model and required internal auth token."""

    def __init__(self, model: Any, auth_token: str) -> None:
        self.model = model
        self.auth_token = auth_token


def make_handler(runtime: BrfssInferenceRuntime) -> type[BaseHTTPRequestHandler]:
    """Create a request handler bound to the startup InferenceRuntime."""

    class InferenceRequestHandler(BaseHTTPRequestHandler):
        server_version = "BRFSSInference/1.0"
        sys_version = ""

        def log_message(self, format: str, *args: Any) -> None:
            # Suppress default BaseHTTPRequestHandler stderr logging that may include raw query/details
            return

        def _send_json(self, status_code: int, body: dict[str, Any]) -> None:
            encoded = json.dumps(body).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(encoded)
            logger.info("method=%s path=%s status=%s", self.command, self.path.split("?")[0], status_code)

        def _reject_method(self) -> None:
            if self.path.split("?")[0] == "/internal/predict":
                self._send_json(405, {"status": "error", "error": "Method not allowed."})
            else:
                self._send_json(404, {"status": "error", "error": "Not found."})

        def do_GET(self) -> None:
            self._reject_method()

        def do_PUT(self) -> None:
            self._reject_method()

        def do_PATCH(self) -> None:
            self._reject_method()

        def do_DELETE(self) -> None:
            self._reject_method()

        def _drain_small_body(self) -> None:
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                return
            try:
                length = int(raw_len)
            except ValueError:
                return
            if 0 < length <= MAX_BODY_BYTES:
                self.rfile.read(length)

        def do_POST(self) -> None:
            clean_path = self.path.split("?")[0]
            if clean_path != "/internal/predict":
                self._drain_small_body()
                self._send_json(404, {"status": "error", "error": "Not found."})
                return

            try:
                provided_token = self.headers.get("X-Internal-Auth")
                if not verify_internal_auth(provided_token, runtime.auth_token):
                    self._drain_small_body()
                    self._send_json(401, {"status": "error", "error": "Unauthorized."})
                    return

                content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if content_type != "application/json":
                    self._drain_small_body()
                    self._send_json(415, {"status": "error", "error": "Unsupported media type."})
                    return

                raw_length = self.headers.get("Content-Length")
                if raw_length is None:
                    self._send_json(400, {"status": "error", "error": "Invalid request payload."})
                    return
                try:
                    content_length = int(raw_length)
                except ValueError:
                    self._send_json(400, {"status": "error", "error": "Invalid request payload."})
                    return

                if content_length <= 0 or content_length > MAX_BODY_BYTES:
                    status = 413 if content_length > MAX_BODY_BYTES else 400
                    msg = "Payload too large." if status == 413 else "Invalid request payload."
                    self._send_json(status, {"status": "error", "error": msg})
                    return

                raw_body = self.rfile.read(content_length)
                try:
                    payload = json.loads(raw_body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self._send_json(400, {"status": "error", "error": "Malformed JSON payload."})
                    return

                features_arr, err_msg = validate_feature_payload(payload)
                if err_msg is not None or features_arr is None:
                    self._send_json(400, {"status": "error", "error": "Invalid input payload."})
                    return

                result = predict_research_score(runtime.model, features_arr)
                self._send_json(200, result)
            except Exception:
                # Never expose stack traces, paths, secrets, or internal model details
                self._send_json(500, {"status": "error", "error": "Inference request failed."})

    return InferenceRequestHandler


def create_inference_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    model_path: Path | None = None,
) -> ThreadingHTTPServer:
    """Initialize runtime (fail-fast token + single model load) and bind strictly to 127.0.0.1."""
    if host != DEFAULT_HOST:
        raise ValueError(f"Inference service must bind strictly to {DEFAULT_HOST}; got {host}.")

    token = get_required_inference_token()
    model = load_frozen_model(model_path)
    runtime = BrfssInferenceRuntime(model=model, auth_token=token)
    handler_cls = make_handler(runtime)
    return ThreadingHTTPServer((host, port), handler_cls)


def main() -> None:
    server = create_inference_server(host=DEFAULT_HOST, port=DEFAULT_PORT)
    logger.info("BRFSS inference service listening on http://%s:%s", DEFAULT_HOST, DEFAULT_PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
