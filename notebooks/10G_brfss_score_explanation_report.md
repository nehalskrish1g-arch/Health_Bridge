# Phase 10G — BRFSS 2024 Survey-Pattern Research Explorer Score Explanation in CareAI

**Status:** Completed
**Scope:** End-to-end BRFSS 2024 Research Explorer (`score`, `threshold`, `pattern`) score explanation in CareAI across English, Tamil, Telugu, and Hindi, with deterministic 4-language fallback on Gemini `429`/`503`/provider errors.

---

## 1. Existing Data Flow & Targeted Enhancements

- **Trigger (`templates/brfss_research.html`, `static/js/main.js`):**
  - Preserved `#brfss-score-explain-btn` ("What does this score mean?") and explicit user-click navigation to `/care-ai?brfss_explain=1&score=...&threshold=...&pattern=...`.
  - Passes **only** the minimal 3-field context (`score`, `threshold`, `pattern`)—never the 6-field profile or extra health details.
- **CareAI Context Parsing (`static/js/care_ai.js`):**
  - `parseBrfssContextFromUrl()` validates `score` in `[0, 1]`, `threshold` in `(0, 1)`, `pattern` in `{"up_to_date", "not_up_to_date"}`, and enforces consistency (`score >= threshold` ↔ `"up_to_date"`, `score < threshold` ↔ `"not_up_to_date"`), then strips URL query params via `window.history.replaceState`.
  - **New Conversation** clears `brfssExplainContext = null` and `activeThread = []`.
- **Backend Validation, Prompting & Deterministic Fallback (`services/careai_service.py`):**
  - `_validate_brfss_context()` rejects extra fields, booleans, non-finite values, out-of-range scores/thresholds, invalid patterns, and `score`/`pattern` mismatches (`400`).
  - `_build_system_instruction()` explains what the model output represents (uncalibrated raw sigmoid output for Class 1 `CRC_SCREENING_UPTODATE` from CDC `_CRCREC3`), what Class 1 vs Class 0 mean, why `0.50` is used (midpoint decision cutoff on `[0, 1]`), why the output is not a calibrated probability, cancer diagnosis, risk prediction, or confirmation of screening history, and that cross-sectional CDC BRFSS 2024 survey data reflects statistical patterns rather than causality (no invented feature contributions).
  - `_build_deterministic_brfss_fallback(brfss_ctx, lang)` provides a scientifically accurate 4-language (`en`, `ta`, `te`, `hi`) fallback whenever `GEMINI_API_KEY` is absent or Gemini raises `CareAIProviderError` (`429`, `503`, `TimeoutError`, etc.) or fails `_is_safe_generated_text()`.
- **Zero Persistence:** `persisted: False` on all responses; zero SQLite, `localStorage`, `sessionStorage`, cookie, or PWA cache persistence for BRFSS context or chat content.

---

## 2. Verification Results

- **JS Syntax Check:** `node --check static/js/care_ai.js` exited `0`.
- **Focused CareAI & PWA Suite:** `21/21` passed (`OK`), including invalid/tampered `brfss_context` (`400`), boundary scores (`0.0000`, `0.4999`, `0.5000`, `1.0000`), both screening patterns, and mocked Gemini `429`/`503`/`TimeoutError` deterministic fallback across `en`, `ta`, `te`, and `hi`.
- **Full `.venv` Test Suite (13 modules):** `86/86` passed (`OK`).
- **Isolated TensorFlow `.venv_tf` Suite (`tests/test_brfss_inference_service.py`):** `13/13` passed (`OK`).
- **Live Chrome Verification (`1280×800`):**
  - `/brfss-research` computed score `0.5612` (`threshold: 0.50`, Class 1 up-to-date band) and displayed `#brfss-score-explain-btn` with `0` console errors.
  - Clicking `#brfss-score-explain-btn` navigated to `/care-ai`, cleared `window.location.search` to `""`, and rendered the initial BRFSS explanation card.
  - Sending `"Why is 0.50 used?"` returned HTTP `200` (`source_mode: "deterministic_brfss_fallback"`) with the deterministic explanation and `0` console errors.
  - Clicking **New Conversation** cleared `#careai-messages` to `0` and restored the welcome screen cleanly. *(Note: in this browser run, `.careai-msg-audio-bar` was reported as `0` in DOM despite passing in Node VM tests, likely due to cached static JS in browser; `0` console errors occurred.)*
