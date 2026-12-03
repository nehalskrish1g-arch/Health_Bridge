"""
Phase 8D — Step 2: Screening-Guidance Input Validation and Processing Foundation.

This module provides strict server-side schema validation and a non-clinical,
in-memory processing foundation for the colorectal screening-awareness
questionnaire. Clinical guideline rules and screening intervals are
intentionally deferred to Phase 8G.
"""

ALLOWED_FIELDS = frozenset(
    {"age_range", "prior_screening", "test_type", "last_test_year", "risk_context"}
)
REQUIRED_FIELDS = frozenset({"age_range", "prior_screening"})

ALLOWED_AGE_RANGES = frozenset({"under_45", "45_75", "over_75", "prefer_not"})
ALLOWED_PRIOR_SCREENING = frozenset({"yes", "no", "unsure"})
ALLOWED_TEST_TYPES = frozenset(
    {
        "",
        "stool_fit_gfobt",
        "stool_dna",
        "colonoscopy",
        "sigmoidoscopy",
        "ct_colonography",
        "unsure",
    }
)
ALLOWED_RISK_CONTEXT = frozenset(
    {"prior_crc", "prior_polyps", "ibd", "family_history", "symptoms"}
)

MIN_TEST_YEAR = 1980
MAX_TEST_YEAR = 2026


def validate_screening_payload(payload: object) -> tuple[dict | None, list[dict]]:
    """
    Validate and normalize a screening-guidance request payload.

    Returns (normalized_payload, errors). Error entries contain only field
    identifiers and error codes—never submitted user values.
    """
    if not isinstance(payload, dict):
        return None, [{"field": "_payload", "code": "invalid_object"}]

    errors: list[dict] = []

    unexpected = sorted(set(payload.keys()) - ALLOWED_FIELDS)
    if unexpected:
        for field_name in unexpected:
            errors.append({"field": field_name, "code": "unexpected_field"})

    # Required: age_range
    age_range = payload.get("age_range")
    if age_range is None or age_range == "":
        errors.append({"field": "age_range", "code": "required"})
    elif not isinstance(age_range, str) or age_range not in ALLOWED_AGE_RANGES:
        errors.append({"field": "age_range", "code": "invalid_value"})

    # Required: prior_screening
    prior_screening = payload.get("prior_screening")
    if prior_screening is None or prior_screening == "":
        errors.append({"field": "prior_screening", "code": "required"})
    elif (
        not isinstance(prior_screening, str)
        or prior_screening not in ALLOWED_PRIOR_SCREENING
    ):
        errors.append({"field": "prior_screening", "code": "invalid_value"})

    # Optional: test_type
    test_type = payload.get("test_type", "")
    if test_type is None:
        test_type = ""
    if not isinstance(test_type, str) or test_type not in ALLOWED_TEST_TYPES:
        errors.append({"field": "test_type", "code": "invalid_value"})

    # Optional: last_test_year
    raw_year = payload.get("last_test_year", None)
    normalized_year: int | None = None
    if raw_year is not None and raw_year != "":
        if isinstance(raw_year, bool):
            errors.append({"field": "last_test_year", "code": "invalid_type"})
        elif isinstance(raw_year, int):
            normalized_year = raw_year
        elif isinstance(raw_year, str) and raw_year.strip().isdigit():
            normalized_year = int(raw_year.strip())
        else:
            errors.append({"field": "last_test_year", "code": "invalid_type"})

        if normalized_year is not None and not (
            MIN_TEST_YEAR <= normalized_year <= MAX_TEST_YEAR
        ):
            errors.append({"field": "last_test_year", "code": "out_of_range"})

    # Optional: risk_context
    raw_risk = payload.get("risk_context", [])
    normalized_risk: list[str] = []
    if raw_risk is None:
        raw_risk = []
    if not isinstance(raw_risk, list):
        errors.append({"field": "risk_context", "code": "invalid_type"})
    else:
        seen: set[str] = set()
        for item in raw_risk:
            if not isinstance(item, str) or item not in ALLOWED_RISK_CONTEXT:
                errors.append({"field": "risk_context", "code": "invalid_value"})
                break
            if item not in seen:
                seen.add(item)
                normalized_risk.append(item)

    if errors:
        return None, errors

    normalized = {
        "age_range": age_range,
        "prior_screening": prior_screening,
        "test_type": test_type,
        "last_test_year": normalized_year,
        "risk_context": normalized_risk,
    }
    return normalized, []


def process_screening_guidance(normalized_payload: dict) -> dict:
    """
    In-memory processing foundation for validated screening-guidance inputs.

    Clinical guideline rules and screening intervals are intentionally deferred
    to Phase 8G. This function performs no ML inference, no diagnosis, and no
    persistence.
    """
    has_clinician_context = len(normalized_payload.get("risk_context", [])) > 0

    if has_clinician_context:
        return {
            "status": "ok",
            "pathway": "clinician_directed_context",
            "guidance_key": "guidance.backend_clinician_directed",
            "rules_implemented": False,
        }

    return {
        "status": "ok",
        "pathway": "general_awareness_deferred",
        "guidance_key": "guidance.backend_deferred_notice",
        "rules_implemented": False,
    }
