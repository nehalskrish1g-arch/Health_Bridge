# Phase 10G — CareAI Natural Conversational Intelligence & Context-Aware Health Assistant Enhancement Report

**Status:** Completed
**Scope:** Upgrade CareAI with everyday conversational intent routing, session-only name recognition, topic-change awareness, 13-concern interactive symptom follow-ups, topic-specific self-care/prevention guidance, 4-language support (`en`, `ta`, `te`, `hi`), and full automated + live Chrome verification.

---

## 1. Root Cause Diagnosed

1. **Unconditional Prior-Symptom Inheritance:** `build_interactive_symptom_response()` in `services/careai_conversation_engine.py` previously had no everyday-conversation or introduction layer and always scanned `history` backwards for `prior_topic`. Consequently, `"I am Nehal"`, `"I am feeling fine"`, `"Thank you"`, and `"Tell me about healthy eating"` inherited `"fever"` from earlier turns and returned fever follow-up questions.
2. **Follow-up vs. Static Matcher Collision:** Follow-up answers containing words like `"temperature"` (`"It started yesterday and temperature is 100.4 F."`) matched `TOPIC_MATCHERS` (`careai.resp_topic_general_symptoms`) before `is_followup_answer` was checked, interrupting the active fever flow.
3. **Relief Primary-Topic Selection:** When a user reported fever and then added an associated headache, relief guidance picked the last-mentioned symptom (`headache`) instead of the primary complaint (`fever`).

---

## 2. Architecture, Routing & Session Context

- **10-Level Intent Hierarchy (`services/careai_service.py` + `services/careai_conversation_engine.py`):**
  1. Emergency warning signs (`EMERGENCY_PATTERNS` — deterministic pre-response)
  2. Unsafe medical requests & prompt medical assessment (`UNSAFE_MEDICAL_REQUEST_PATTERNS`, `PROMPT_ASSESSMENT_PATTERNS`)
  3. Everyday conversation & introductions (`detect_everyday_intent()`: `stop_name`, `introduction`, `feeling_fine`, `greeting`, `casual`, `thanks`, `goodbye`)
  4. Explicit topic changes (`has_general_topic_match` checked before inheriting `prior_topic`)
  5. New symptom descriptions (`detect_symptom_topic()` covering fever, cold/cough, headache, sore throat, stomach/digestive discomfort, fatigue, dizziness, skin irritation/rash, muscle/joint discomfort, swelling, and respiratory discomfort)
  6. Active symptom follow-ups (`is_followup_answer` + `extract_answered_slots()`, never repeating already answered questions)
  7. Self-care & relief (`_RELIEF_TEXT` for `fever`, `cold_cough`, `headache`, `digestive`, `general`; asks clarification if no symptom context exists)
  8. Prevention & precautions (`_PRECAUTIONS_TEXT`, `_SPREAD_PREVENTION_TEXT`)
  9. General health-awareness categories (`TOPIC_MATCHERS`)
  10. Broader open-ended questions (Gemini when available; truthful limitation/clarification when unavailable)
- **Name Recognition & Privacy (`extract_preferred_name()`):**
  - Extracts 1–2 word user-supplied names from `"I am ..."`, `"I'm ..."`, `"My name is ..."`, `"Call me ..."` while rejecting common non-name words (`fine`, `good`, `sick`, `fever`, etc.).
  - Supports updating or opting out (`"Stop using my name."` -> clears name).
  - Stored **only** in ephemeral in-memory `activeThread` / `history` (`persisted: False`); **New Conversation** clears `activeThread`, name context, BRFSS context, and active voice state. Zero SQLite, `localStorage`, `sessionStorage`, cookie, or PWA cache persistence.

---

## 3. Gemini, Curated Fallback & 4-Language Support

- **Gemini & Curated Fallback:** `_build_system_instruction()` guides Gemini to be warm and conversational, use user-supplied names naturally, switch topics cleanly, and treat prior turns as untrusted context. When Gemini returns `429`, `503`, `TimeoutError`, or no API key is set, `process_careai_message()` routes through the enhanced curated conversational engine with `source_mode: "curated_educational_library"` (never mislabeled as `"gemini_api"`).
- **Self-Care Safety:** No diagnoses, cure guarantees, prescriptions, dosages, unnecessary antibiotics, or hot-water bowl steam inhalation (clean humidifier or comfortably warm shower only).
- **Multilingual Support (`en`, `ta`, `te`, `hi`):** Everyday conversation, name recognition, symptom follow-ups, relief, precautions, and escalation work across all four languages, with strict `en-IN`/`ta-IN`/`te-IN`/`hi-IN` voice matching (`care_ai.js`). *(Note: Non-English translations are programmatic/machine-generated and still require qualified human clinical review.)*

---

## 4. Verification Results

- **JavaScript Syntax Check:** `node --check static/js/care_ai.js` -> exit `0`.
- **Locale Key Parity:** `586` leaf keys across `en.json`, `ta.json`, `te.json`, and `hi.json` (`0` missing, `0` extra, `0` empty).
- **Focused CareAI & PWA Suite (`test_phase10d_careai.py`, `test_phase10e_pwa.py`, `test_phase10f_careai_refinement.py`):** **22/22 passed (`OK`)**, including Tests A–G (Introduction + opt-out, Fever multi-turn + relief, Topic Change `Fever -> My name is Nehal -> Healthy eating`, Everyday Conversation, Other Symptoms, Gemini `429`/`503`/`TimeoutError`/no-key fallbacks, and 4-language `en`/`ta`/`te`/`hi` flows).
- **Full `.venv` Test Suite (13 modules):** **87/87 passed (`OK`)**.
- **Isolated TensorFlow `.venv_tf` Suite (`tests/test_brfss_inference_service.py`):** **13/13 passed (`OK`)**.
- **Live Chrome Browser Verification (`http://127.0.0.1:5000/care-ai`):**
  - **Desktop (`1280×800`):** `0` console errors, `0` horizontal overflow (`scrollWidth: 1265 <= 1280`), live multi-turn sequence (`"Hello."` → `"I am Nehal."` → `"I have fever."` → `"Since yesterday."` → `"Tell me about healthy eating."`) verified with `.careai-msg-audio-bar` (`"Read Aloud"`) present and `"New Conversation"` clearing messages cleanly.
  - **Mobile (`390×844`, verified via `evaluate_script` & `take_snapshot`):** `0` console errors, `0` horizontal overflow (`scrollWidth: 390 <= 390`), composer visible and aligned (`width: 368`, reached via vertical scroll below welcome cards).

### Remaining Limitations
- Open-ended non-health or arbitrary complex medical queries outside curated topics still require an active Gemini quota (`429` returns `careai.err_quota_exceeded`).
- CareAI is an educational awareness tool and does not provide clinical diagnosis, triage, or GPT-level open-domain reasoning when Gemini is offline/exhausted.
