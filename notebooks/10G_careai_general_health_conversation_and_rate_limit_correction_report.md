# Phase 10G — CareAI General Health Conversation & Rate-Limit Correction Report

**Status:** Completed
**Scope:** Root-cause investigation of the 2-request HTTP `429` failure (`"Explain common health problems."` → `"What healthy habits can improve my overall health?"`), expansion of 12 general health-awareness categories across all 4 languages, Service Worker cache-busting, and full regression verification.

---

## 1. Confirmed Root Cause (Step 1)

1. **Application Rate Limiter vs. Upstream Gemini Quota:**
   - Reproducing `"Explain common health problems."` followed by `"What healthy habits can improve my overall health?"` against `create_app()` + `app.test_client()` showed:
     - **Request 1 (`"Explain common health problems."`):** Gemini returned `503 provider_error`; `TOPIC_MATCHERS` matched `careai.resp_topic_conditions`, returning **HTTP `200`** (`source_mode: "curated_educational_library"`, `rate_limited: False`, `bucket_len: 1`).
     - **Request 2 (`"What healthy habits can improve my overall health?"`):** Gemini returned `429 RESOURCE_EXHAUSTED`, logged as `CareAI Gemini provider error category=quota_exceeded status=429 model=gemini-3.8-flash`. `is_careai_rate_limited("127.0.0.1")` was `False` (`bucket_len: 2` vs `20` requests/`60s`). Because `"What healthy habits can improve my overall health?"` did not yet have a curated fallback in `TOPIC_MATCHERS`, `process_careai_message()` re-raised `CareAIProviderError` (**HTTP `429`**, `error_category: "quota_exceeded"`).
2. **Stale Service Worker Cache (`static/sw.js`):**
   - `static/sw.js` used `CACHE_VERSION = "hb-pwa-v2"` with `static_cache_first` for `/static/js/care_ai.js?v=20261202`. Browsers that had already cached `care_ai.js?v=20261202` earlier continued running the pre-fix `resolveCareAIErrorMessage()` that displayed `"Too many CareAI requests. Please wait a moment and try again."` for `quota_exceeded`.
   - `is_careai_rate_limited()` itself is working correctly (timestamps pruned after `60s`, counted once per `POST`, and isolated from auth and pharmacy endpoints).

---

## 2. Exact Code Changes (Step 2, 3 & 4)

1. **12 General Health-Awareness Categories (`services/careai_service.py`):**
   - Expanded `TOPIC_MATCHERS` (with specific general-health matchers ordered before broader `risk_factor`/`conditions` patterns) to cover all 12 required categories:
     1. Common health problems & chronic conditions (`careai.resp_topic_conditions`)
     2. Healthy daily habits (`careai.resp_topic_healthy_habits`) — covers `"What healthy habits can improve my overall health?"`
     3. Balanced nutrition & healthy eating (`careai.resp_topic_nutrition`)
     4. Hydration (`careai.resp_topic_hydration`)
     5. Sleep & rest (`careai.resp_topic_sleep`)
     6. Physical activity & exercise (`careai.resp_topic_exercise`)
     7. Stress management & general wellbeing (`careai.resp_topic_stress`)
     8. Personal hygiene & infection prevention (`careai.resp_topic_hygiene`)
     9. Preventive healthcare & routine checkups (`careai.resp_topic_preventive_care`)
     10. General awareness of diabetes & high blood pressure (`careai.resp_topic_diabetes_bp`)
     11. Digestive health (`careai.resp_topic_digestive`)
     12. General cancer awareness & prevention-related lifestyle education (`careai.resp_topic_cancer_awareness`, alongside `careai.resp_topic_colorectal` & `careai.resp_topic_risk_factors`)
   - All 12 responses use beginner-friendly educational wording, practical habit suggestions, clinician consultation guidance, and avoid diagnoses, prescriptions, or unsupported cure claims.
   - Curated responses are explicitly returned with `source_mode: "curated_educational_library"` (never mislabeled as `"gemini_api"`).

2. **4-Language Parity (`static/i18n/{en,ta,te,hi}.json`):**
   - Added all 10 new `careai.resp_topic_*` keys across English (`en`), Tamil (`ta`), Telugu (`te`), and Hindi (`hi`), bringing total parity to **586 leaf keys** per locale (`0` missing, `0` extra, `0` empty). *(Note: Tamil, Telugu, and Hindi translations have not undergone professional human clinician review.)*

3. **Service Worker & Asset Cache Busting (`static/sw.js`, `templates/care_ai.html`, `tests/test_phase10e_pwa.py`):**
   - Bumped `CACHE_VERSION` from `"hb-pwa-v2"` to `"hb-pwa-v3"` and updated `/static/js/care_ai.js?v=20261202g` so existing browsers evict any stale cached `care_ai.js`.

---

## 3. Verification Results (Step 6)

- **JavaScript Syntax Check:** `node --check static/js/care_ai.js` -> exit `0`.
- **Locale Parity Audit:** `586` leaf keys across `en.json`, `ta.json`, `te.json`, `hi.json` (`0` missing, `0` extra, `0` empty).
- **Focused CareAI & PWA Suite** (`tests/test_phase10d_careai.py`, `tests/test_phase10e_pwa.py`, `tests/test_phase10f_careai_refinement.py`): **21/21 passed (`OK`)**, including:
  - Sequential starter prompts & all 12 general educational categories returning `200` (`curated_educational_library`) even when Gemini returns `429` / `503`.
  - Multi-turn follow-up fallback, emergency escalation, BRFSS score explanation, checklist translation/copy/read-aloud, voice input/output, Doctor Reply Translation removal, `err_quota_exceeded` vs `err_rate_limited` distinction, and local `20/60s` rate-limit enforcement.
- **Full `.venv` Test Suite (13 modules):** **86/86 passed (`OK`)**.
- **Isolated TensorFlow `.venv_tf` Suite (`tests/test_brfss_inference_service.py`):** **13/13 passed (`OK`)**.

### Remaining Limitations
- Open-ended questions that fall outside both `TOPIC_MATCHERS` and `brfss_context` still require an active Gemini API quota and return `429` (`careai.err_quota_exceeded`) when upstream Gemini quota is exhausted.
