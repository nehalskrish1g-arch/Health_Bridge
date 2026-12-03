"""
services/brfss_research_explorer_service.py
=============================================================================
Phase 8E — Step 2: Flask-to-TensorFlow BRFSS Research Explorer Service.

Runs in `.venv` inside the Flask application:
  1. Validates the 6 raw BRFSS survey-profile inputs strictly (exact types/ranges).
  2. Transforms them using the frozen `brfss_preprocessor.joblib` without refitting.
  3. Verifies exact (1, 13) shape and finite float values.
  4. Calls the isolated `.venv_tf` inference service over loopback HTTP using
     `X-Internal-Auth`, enforcing 1.0s connect timeout, 2.0s read timeout,
     3.5s overall wall-clock deadline, and at most 1 retry on transient
     connection reset (only if remaining overall deadline permits).
  5. Validates the internal response and returns the sanitized public contract.
=============================================================================
"""

from __future__ import annotations

import http.client
import json
import math
import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import joblib
import numpy as np
import pandas as pd
from flask import current_app

RAW_INPUT_COLUMNS = ("_AGE80", "_SEX", "_BMI5CAT", "_SMOKER3", "DIABETES", "EXERCISE")

EXPECTED_TRANSFORMED_FEATURES = (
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

ALLOWED_SEX_CODES = frozenset({1, 2})
ALLOWED_BMI_CODES = frozenset({1, 2, 3, 4})
ALLOWED_SMOKER_CODES = frozenset({1, 2, 3, 4})
ALLOWED_BINARY_CODES = frozenset({0, 1})

AGE_MIN = 45
AGE_MAX = 75

CONNECT_TIMEOUT_SECONDS = 1.0
READ_TIMEOUT_SECONDS = 2.0
OVERALL_DEADLINE_SECONDS = 3.5
MAX_INTERNAL_RESPONSE_BYTES = 16 * 1024
RESPONSE_CHUNK_BYTES = 4096
DECISION_THRESHOLD = 0.50

PATTERN_UP_TO_DATE = "brfss_explorer.pattern_up_to_date_aligned"
PATTERN_NOT_UP_TO_DATE = "brfss_explorer.pattern_not_up_to_date_aligned"

_PREPROCESSOR_CACHE: Any = None


class BrfssServiceUnavailableError(Exception):
    """Raised when the isolated inference service cannot produce a valid response."""


def resolve_preprocessor_path() -> Path:
    """Return the path to the frozen BRFSS ColumnTransformer artifact."""
    return (
        Path(__file__).resolve().parent.parent
        / "datasets"
        / "BRFSS"
        / "processed"
        / "brfss_preprocessor.joblib"
    )


def load_brfss_preprocessor(path: Path | None = None) -> Any:
    """Load the frozen BRFSS preprocessor once without refitting."""
    global _PREPROCESSOR_CACHE
    if path is None and _PREPROCESSOR_CACHE is not None:
        return _PREPROCESSOR_CACHE

    resolved = path if path is not None else resolve_preprocessor_path()
    if not resolved.exists():
        raise FileNotFoundError(f"Frozen BRFSS preprocessor not found: {resolved}")

    preprocessor = joblib.load(resolved)
    if path is None:
        _PREPROCESSOR_CACHE = preprocessor
    return preprocessor


def _is_strict_int(value: object) -> bool:
    """Return True only for exact int instances (excluding bool)."""
    return type(value) is int


def validate_brfss_explorer_payload(payload: object) -> tuple[dict[str, int] | None, list[dict[str, str]]]:
    """
    Strictly validate the 6 raw BRFSS inputs.
    Error entries contain only `field` and `code`, never submitted values.
    """
    if not isinstance(payload, dict):
        return None, [{"field": "_payload", "code": "invalid_object"}]

    errors: list[dict[str, str]] = []
    allowed_set = set(RAW_INPUT_COLUMNS)

    for extra_field in sorted(set(payload.keys()) - allowed_set):
        errors.append({"field": extra_field, "code": "unexpected_field"})

    domain_specs: dict[str, tuple[str, Any]] = {
        "_AGE80": ("range", lambda v: AGE_MIN <= v <= AGE_MAX),
        "_SEX": ("domain", lambda v: v in ALLOWED_SEX_CODES),
        "_BMI5CAT": ("domain", lambda v: v in ALLOWED_BMI_CODES),
        "_SMOKER3": ("domain", lambda v: v in ALLOWED_SMOKER_CODES),
        "DIABETES": ("domain", lambda v: v in ALLOWED_BINARY_CODES),
        "EXERCISE": ("domain", lambda v: v in ALLOWED_BINARY_CODES),
    }

    normalized: dict[str, int] = {}
    for field_name in RAW_INPUT_COLUMNS:
        if field_name not in payload or payload[field_name] is None:
            errors.append({"field": field_name, "code": "required"})
            continue

        val = payload[field_name]
        if not _is_strict_int(val):
            errors.append({"field": field_name, "code": "invalid_type"})
            continue

        err_kind, predicate = domain_specs[field_name]
        if not predicate(val):
            code = "out_of_range" if err_kind == "range" else "invalid_value"
            errors.append({"field": field_name, "code": code})
            continue

        normalized[field_name] = val

    if errors:
        return None, errors
    return normalized, []


def transform_brfss_features(normalized: dict[str, int], preprocessor: Any = None) -> list[float]:
    """
    Transform validated 6-field raw BRFSS inputs into the exact 13-feature
    finite vector using the frozen ColumnTransformer without refitting.
    """
    proc = preprocessor if preprocessor is not None else load_brfss_preprocessor()
    input_df = pd.DataFrame(
        [
            {
                "_AGE80": float(normalized["_AGE80"]),
                "_SEX": float(normalized["_SEX"]),
                "_BMI5CAT": float(normalized["_BMI5CAT"]),
                "_SMOKER3": float(normalized["_SMOKER3"]),
                "DIABETES": int(normalized["DIABETES"]),
                "EXERCISE": int(normalized["EXERCISE"]),
            }
        ],
        columns=list(RAW_INPUT_COLUMNS),
    )

    transformed = np.asarray(proc.transform(input_df), dtype=np.float32)
    if transformed.shape != (1, len(EXPECTED_TRANSFORMED_FEATURES)):
        raise ValueError(f"Unexpected transformed feature shape: {transformed.shape}")
    if not np.isfinite(transformed).all():
        raise ValueError("Transformed BRFSS features contain non-finite values.")

    return [float(x) for x in transformed.ravel()]


def classify_research_score(score: float) -> str:
    """Map raw sigmoid score at frozen 0.50 threshold to the cohort alignment key."""
    return PATTERN_UP_TO_DATE if score >= DECISION_THRESHOLD else PATTERN_NOT_UP_TO_DATE


def _validate_internal_response(data: object) -> dict[str, Any]:
    """Validate internal inference response structure, score bounds, and threshold."""
    if not isinstance(data, dict):
        raise BrfssServiceUnavailableError("Internal response is not a JSON object.")
    if data.get("status") != "ok":
        raise BrfssServiceUnavailableError("Internal response status is not ok.")

    raw_score = data.get("research_score")
    if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
        raise BrfssServiceUnavailableError("Invalid internal research_score type.")
    score = float(raw_score)
    if not math.isfinite(score) or not (0.0 <= score <= 1.0):
        raise BrfssServiceUnavailableError("Out-of-range internal research_score.")

    threshold = data.get("threshold")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or float(threshold) != DECISION_THRESHOLD:
        raise BrfssServiceUnavailableError("Unexpected internal threshold.")

    expected_pattern = classify_research_score(score)
    if data.get("pattern_key") != expected_pattern:
        raise BrfssServiceUnavailableError("Inconsistent internal pattern_key.")

    return {
        "research_score": round(score, 6),
        "threshold": DECISION_THRESHOLD,
        "pattern_key": expected_pattern,
    }


def _resolve_inference_config() -> tuple[str, int, str, str]:
    """Resolve internal inference endpoint host, port, path, and shared auth token."""
    url = (
        current_app.config.get("BRFSS_INFERENCE_URL")
        or os.environ.get("BRFSS_INFERENCE_URL")
        or "http://127.0.0.1:5051/internal/predict"
    )
    token = (
        current_app.config.get("BRFSS_INFERENCE_TOKEN")
        or os.environ.get("BRFSS_INFERENCE_TOKEN")
        or ""
    )
    if not isinstance(token, str) or not token.strip():
        raise BrfssServiceUnavailableError("Inference auth token is not configured.")

    parsed = urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5051
    path = parsed.path or "/internal/predict"
    return host, port, path, token


def _read_response_within_deadline(
    resp: Any,
    sock: Any,
    deadline_at: float,
    read_timeout: float,
    max_bytes: int = MAX_INTERNAL_RESPONSE_BYTES,
) -> bytes:
    """
    Read HTTP response body in bounded chunks, updating the socket timeout to
    min(read_timeout, remaining) before every read so multi-chunk slow responses
    cannot extend past the overall wall-clock deadline.
    """
    chunks: list[bytes] = []
    total_bytes = 0
    read_fn = getattr(resp, "read1", resp.read)

    while True:
        remaining = deadline_at - time.monotonic()
        if remaining <= 0:
            raise BrfssServiceUnavailableError("Overall request deadline exceeded during read.")

        if sock is not None:
            sock.settimeout(min(read_timeout, remaining))

        chunk = read_fn(RESPONSE_CHUNK_BYTES)
        if not chunk:
            break

        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise BrfssServiceUnavailableError("Internal inference response exceeded size limit.")
        chunks.append(chunk)

    return b"".join(chunks)


def call_inference_service(
    features: list[float],
    connect_timeout: float = CONNECT_TIMEOUT_SECONDS,
    read_timeout: float = READ_TIMEOUT_SECONDS,
    overall_deadline: float = OVERALL_DEADLINE_SECONDS,
) -> dict[str, Any]:
    """
    Send 13 preprocessed features to the isolated .venv_tf inference service.
    Enforces connect timeout, read timeout, overall wall-clock deadline, and
    at most 1 retry strictly on transient connection reset within deadline.
    """
    host, port, path, token = _resolve_inference_config()
    body_bytes = json.dumps({"features": features}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "X-Internal-Auth": token,
    }

    deadline_at = time.monotonic() + overall_deadline
    max_attempts = 2  # initial attempt + at most 1 transient connection-reset retry

    for attempt in range(max_attempts):
        remaining = deadline_at - time.monotonic()
        if remaining <= 0:
            raise BrfssServiceUnavailableError("Overall request deadline exceeded.")

        conn: http.client.HTTPConnection | None = None
        try:
            conn = http.client.HTTPConnection(
                host,
                port,
                timeout=min(connect_timeout, remaining),
            )
            conn.connect()

            remaining = deadline_at - time.monotonic()
            if remaining <= 0:
                raise BrfssServiceUnavailableError("Overall request deadline exceeded.")

            if conn.sock is not None:
                conn.sock.settimeout(min(read_timeout, remaining))

            conn.request("POST", path, body=body_bytes, headers=headers)

            remaining = deadline_at - time.monotonic()
            if remaining <= 0:
                raise BrfssServiceUnavailableError("Overall request deadline exceeded.")

            if conn.sock is not None:
                conn.sock.settimeout(min(read_timeout, remaining))

            resp = conn.getresponse()
            status_code = resp.status
            raw_resp = _read_response_within_deadline(
                resp=resp,
                sock=conn.sock,
                deadline_at=deadline_at,
                read_timeout=read_timeout,
            )
        except (ConnectionResetError, http.client.RemoteDisconnected) as exc:
            # Retry at most once ONLY for transient connection reset AND if deadline permits
            if attempt == 0 and (deadline_at - time.monotonic()) > 0.05:
                continue
            raise BrfssServiceUnavailableError("Transient inference connection reset.") from exc
        except (TimeoutError, OSError, http.client.HTTPException) as exc:
            # Do not retry timeouts, connection refused, or HTTP protocol errors
            raise BrfssServiceUnavailableError("Inference service request failed.") from exc
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        if status_code != 200:
            # Never retry 4xx/5xx internal responses
            raise BrfssServiceUnavailableError(f"Internal inference returned HTTP {status_code}.")

        try:
            parsed_json = json.loads(raw_resp.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BrfssServiceUnavailableError("Malformed JSON from inference service.") from exc

        return _validate_internal_response(parsed_json)

    raise BrfssServiceUnavailableError("Inference service exhausted attempts.")


def run_brfss_research_explorer(normalized: dict[str, int]) -> dict[str, Any]:
    """Transform validated 6-field input, invoke inference service, and format public response."""
    features = transform_brfss_features(normalized)
    internal_result = call_inference_service(features)
    return {
        "status": "ok",
        "score_label_key": "brfss_explorer.score_label",
        "research_score": internal_result["research_score"],
        "threshold": DECISION_THRESHOLD,
        "pattern_key": internal_result["pattern_key"],
        "disclaimer_key": "brfss_explorer.result_disclaimer",
        "clinical_guidance_independent": True,
        "rules_implemented": False,
    }
