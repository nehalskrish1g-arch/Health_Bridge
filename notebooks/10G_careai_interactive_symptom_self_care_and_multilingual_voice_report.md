# Phase 10G — CareAI Interactive Symptom Conversations, Self-Care Guidance & Multilingual Voice Enhancement Report

**Status:** Completed
**Scope:** Replace static repeated symptom paragraphs with a session-only interactive symptom-awareness & self-care engine (`services/careai_conversation_engine.py`), enhance multilingual voice input/output in `static/js/care_ai.js`, and verify the 6-turn cold & cough conversation, safety, and all test suites.

---

## 1. Confirmed Cause of Repeated Generic Responses

1. **Broad Shared Matcher:** `TOPIC_MATCHERS` in `services/       careai_service.py` previously grouped `fever`, `temperature`, `cough`, `headache`, `dizziness`, and `fatigue` under a single pattern (`careai.resp_topic_general_symptoms`), returning the identical static paragraph for `"I have a full cold and cough."`, `"I have a fever."`, `"I have a headache."`, and follow-ups.
2. **No Follow-Up State or Self-Care Intent:** `_match_curated_topic_response()` did not track which questions (duration, fever/temperature, dry vs mucus cough, associated symptoms) the user had already answered, and had no intent detection for `"relief"`, `"precautions"`, or `"prevent spreading to family"`—causing `"How can I prevent this from spreading to my family?"` to match `prevention` in `careai.resp_topic_risk_factors` (colorectal cancer risk factors).

---

## 2. Interactive Conversation & Self-Care Architecture

- **New Dedicated Engine (`services/careai_conversation_engine.py`):**
  - `detect_symptom_topic(text)` separates specific symptom topics (`cold_cough`, `fever`, `headache`, `sore_throat`, `digestive`, `fatigue`, `skin`, `musculoskeletal`, `swelling`, `respiratory`) before broad `TOPIC_MATCHERS`.
  - `extract_answered_slots(user_texts)` tracks session-only unverified user context (`duration`, `fever`, `cough_type`, `associated`) across `history` + current `message`.
  - `_build_followup_prompt()` acknowledges the user's concern and already-provided answers, asks **only the missing** follow-up questions, and checks for urgent warning signs (e.g., difficulty breathing, chest pain) without claiming clinical triage.
  - `detect_followup_intent(text)` handles `"relief"` (rest & sleep, hydration & warm fluids, warm salt-water gargles, saline nasal spray, a clean humidifier if available, or a comfortably warm shower, avoiding smoke/irritants), `"precautions"` (avoid smoke/dust/sharing utensils/leftover antibiotics, monitor warning signs), and `"spread_prevention"` (handwashing, covering coughs, ventilation, distancing/masking around vulnerable family members, cleaning surfaces).
  - Supports **English (`en`), Tamil (`ta`), Telugu (`te`), and Hindi (`hi`)**, explicitly tagged `source_mode: "curated_educational_library"` (`persisted: False`).
  - Narrowed `careai.resp_topic_risk_factors` in `services/careai_service.py` so household infection prevention no longer collides with colorectal cancer risk factors.

---

## 3. Safety & Multilingual Voice Verification

- **Safety:** Deterministic pre-response (`EMERGENCY_PATTERNS`, `UNSAFE_MEDICAL_REQUEST_PATTERNS`, `PROMPT_ASSESSMENT_PATTERNS`) and post-response (`_is_safe_generated_text`) checks remain active on every turn; no diagnoses, prescriptions, dosages, antibiotics, or cure guarantees.
- **Multilingual Voice Output (`static/js/care_ai.js`):**
  - Maps `en` → `en-IN`, `ta` → `ta-IN`, `te` → `te-IN`, `hi` → `hi-IN`; caches `voiceschanged` list; uses `findVoiceForLang()` with strict tag/prefix matching (`vl === prefix || vl.startsWith(prefix + "-")`) and **never** falls back to an unrelated English voice for Tamil, Telugu, or Hindi (displays `careai.speech_no_voice` when unavailable).
  - Stores `lang` on each `assistantMsg` so messages are always read in their original language; stops speech/recognition on `#language-select` change and `New Conversation`; provides Play / Pause / Resume / Stop and cancels prior utterances before starting new playback.
- **Voice Input & Privacy:** Uses browser `SpeechRecognition` / `webkitSpeechRecognition` with the selected locale; populates `#careai-input` for review/editing with no auto-submission; handles denied permission and unsupported browsers cleanly. Audio/transcripts are never persisted or sent to Gemini (browser `SpeechRecognition` itself may use browser vendor speech servers).

---

## 4. Verification Results

- **6-Turn Cold & Cough Conversation (tested on Gemini `429 RESOURCE_EXHAUSTED`):**
  1. `"I have a full cold and cough."` → asks duration, fever/temp, dry vs mucus, associated symptoms, and red-flag check.
  2. `"Since yesterday."` → remembers duration (`how long` not repeated), asks remaining missing questions.
  3. `"I have a mild fever and dry cough."` → remembers fever & dry cough (`dry or brings up mucus` not repeated).
  4. `"What should I do for some relief?"` → provides rest, warm fluids, salt-water gargles, saline nasal spray, clean humidifier or comfortably warm shower, and avoiding smoke (no hot-water bowl steam inhalation).
  5. `"What precautions should I take?"` → provides cold & cough precautions and what to avoid.
  6. `"How can I prevent this from spreading to my family?"` → provides household handwashing, ventilation, masking/distancing, and surface cleaning (no colorectal collision).
  - All 6 responses were distinct (`len(set(turn_outputs)) == 6`) and verified in `en`, `ta`, `te`, `hi`.
- **JS Syntax Check:** `node --check static/js/care_ai.js` -> exit `0`.
- **Locale Parity:** `586` leaf keys across `en.json`, `ta.json`, `te.json`, `hi.json` (`0` missing, `0` extra, `0` empty). *(Machine/programmatic translations not human-clinician reviewed.)*
- **Focused CareAI & PWA Tests:** **21/21 passed (`OK`)**.
- **Full `.venv` Test Suite (13 modules):** **86/86 passed (`OK`)**.
- **Isolated TensorFlow `.venv_tf` Suite:** **13/13 passed (`OK`)**.

### Remaining Limitations
- Device/OS speech synthesis voice availability for `ta-IN`, `te-IN`, and `hi-IN` varies by browser and operating system; when no matching voice is installed, CareAI displays `careai.speech_no_voice` and retains the written response.
- Arbitrary open-ended questions outside supported symptom/general-health topics still require active Gemini API quota.
