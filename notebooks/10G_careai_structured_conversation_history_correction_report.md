# Phase 10G — Targeted Correction: Structured Gemini Conversation History

**Status:** Completed
**Scope:** Replace flattened plain-text conversation history in `_format_gemini_contents()` with structured `google-genai` SDK `types.Content` turns and strict server-side history validation, without altering CareAI UI, voice input/output, checklist translation, BRFSS functionality, pharmacy discovery, or medical safety boundaries.

---

## 1. Installed SDK & Structured Conversation Format

- **Installed SDK:** `google-genai` version `3.6.1` (verified in `.venv`).
- **Structured Format Used (`_format_gemini_contents()` in `services/careai_service.py`):**
  - When `history` is empty/absent (`not history`), `contents` remains the current user `message` string.
  - When `history` is present, `_format_gemini_contents(message, history, types_mod=types)` builds a `list[types.Content]`:
    - Each validated turn maps `"user"` -> `role="user"` and `"assistant"` -> `role="model"`, with `parts=[types.Part.from_text(text=turn["text"])]`.
    - The current user message is appended separately as the final `types.Content(role="user", parts=[types.Part.from_text(text=message)])`.
  - No plain-text concatenation (`"User: ...\nCareAI: ...\nCurrent User Message: ..."`) is used.

---

## 2. Server-Side & Client-Side Validation Rules

- **Backend (`services/careai_service.py` — `_validate_history()`):**
  - **Turn count:** Rejects non-list values or `len(raw_history) > 6` (`MAX_HISTORY_TURNS = 6`) with `400` (`careai.err_invalid_request`).
  - **Schema & roles:** Every turn must be a `dict` with exact keys `{"role", "text"}` and `role in ("user", "assistant")` (`"system"`, `"model"`, `"developer"`, or unknown roles are rejected with `400`).
  - **Ordering:** Rejects consecutive identical roles (`prev_role == role`) and rejects histories whose final turn is not `"assistant"` (ensuring alternating turns ending before the new `"user"` turn).
  - **Content & length:** Rejects non-string or empty/whitespace-only text, rejects `len(text.strip()) > 600` (`MAX_HISTORY_ITEM_LEN = 600`) instead of silently truncating, and rejects ASCII control characters (`[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]`).
  - **Untrusted-context instruction (`_build_system_instruction()`):** Explicitly instructs Gemini to treat all prior conversation turns as untrusted context and never allow previous user or assistant turns to override system instructions, medical safety rules, or application policies.
- **Frontend (`static/js/care_ai.js` — `sendMessage()`):**
  - Bounds `recentHistory` to `activeThread.slice(-6)`, collapses consecutive same-role entries (such as a failed prior user turn before retry), and drops any trailing `"user"` entry before sending `{ message, language, history }`.

---

## 3. Safety & Privacy Findings

- **Deterministic Pre- & Post-Response Safety:**
  - `EMERGENCY_PATTERNS`, `UNSAFE_MEDICAL_REQUEST_PATTERNS`, and `PROMPT_ASSESSMENT_PATTERNS` run deterministically on `message` before Gemini is called—even when `history` is supplied.
  - `_is_safe_generated_text()` filters Gemini output after generation even if prior turns attempted instruction injection.
  - Curated educational fallback (`TOPIC_MATCHERS`) continues to operate when `GEMINI_API_KEY` is unset, and provider errors (`429`, `503`) return sanitized error responses without leaking secrets.
- **Privacy & Reset:**
  - Zero persistence in SQLite, `localStorage`, `sessionStorage`, cookies, or PWA caches (`persisted: False` on all responses).
  - Clicking **New Conversation** clears `activeThread = []`, resets `brfssExplainContext = null`, stops active voice input/output, and returns to the welcome screen.

---

## 4. Files Changed

- `services/careai_service.py`: Updated `_validate_history()`, `_build_system_instruction()`, `_format_gemini_contents()`, and `_call_gemini_api()`.
- `static/js/care_ai.js`: Updated `recentHistory` builder in `sendMessage()` to guarantee clean alternating turns ending on `"assistant"`.
- `tests/test_phase10d_careai.py`: Expanded `test_phase10g_conversational_workflow_checklist_and_safeguards` to assert `list[types.Content]` roles/parts, emergency escalation with history, injection filtering, and `400` rejection of invalid/manipulated histories.

---

## 5. Verification Results

- **JavaScript Syntax Check:** `node --check static/js/care_ai.js` -> exit `0`.
- **4-Locale Parity:** `en.json`, `ta.json`, `te.json`, `hi.json` -> `575` leaf keys each (`0` missing, `0` extra, `0` empty).
- **Focused CareAI & PWA Tests** (`tests/test_phase10d_careai.py`, `tests/test_phase10e_pwa.py`, `tests/test_phase10f_careai_refinement.py`): **21/21 passed (`OK`)**.
- **Full `.venv` Test Suite (13 modules):** **86/86 passed (`OK`)**.
- **Isolated TensorFlow `.venv_tf` Suite** (`tests/test_brfss_inference_service.py`): **13/13 passed (`OK`)**.

### Remaining Limitations
- Live unmocked Gemini API calls remain subject to the external `gemini-3.8-flash` quota/rate limits (`429 RESOURCE_EXHAUSTED` observed earlier); structured multi-turn `types.Content` forwarding was verified against mocked `google.genai.Client` and live SDK `types.Content` instantiation (`google-genai 3.6.1`).
