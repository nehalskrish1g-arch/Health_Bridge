# Phase 10G — CareAI Context-Aware Conversation Intelligence Correction Report

**Date:** 2026-12-02
**Project:** HealthBridge (`Colorectal_Cancer_Project`)
**Status:** **Completed & Verified** (`94/94` `.venv` tests, `25/25` focused CareAI tests, `13/13` `.venv_tf` tests, `node --check` exit `0`)

---

## 1. Root Cause of the Repeated-Question Bug

Reproducing the exact regression conversation (`"i am nehal"` -> `"not that good, i feel a bit dizzy"` -> `"past 1 hr where i didnt get enough sleep yesterday"` -> `"no thing like that"`) revealed four underlying defects in `services/careai_conversation_engine.py`:

1. **No question-to-answer binding:** `extract_answered_slots()` only scanned `user_texts` for 6 coarse booleans (`duration`, `fever`, `cough_type`, `severity`, `hydration`, `associated`) without tracking which question the assistant had just asked.
2. **Rigid duration & context parsing:** `_DURATION_RE` missed `"past 1 hr"` (abbreviated `hr`), accidentally matched `"yesterday"` inside `"didnt get enough sleep yesterday"`, and ignored sleep/meal context completely.
3. **No negative or uncertain answer handling:** `_FOLLOWUP_ANSWER_RE` did not recognise `"no thing like that"`, `"nothing like that"`, `"not really"`, `"i don't have any of those"`, or `"i don't know"`, and never marked the previously asked slot as `absent` or `unknown`. Consequently, `slots["associated"]` stayed `False` and CareAI repeated the same question verbatim.
4. **Generic symptom follow-up template:** `_build_followup_prompt()` appended the same respiratory/viral associated-symptom list (`"headache, body aches, cough, or sore throat"`) regardless of whether the user reported dizziness, swelling, skin irritation, or digestive discomfort.

---

## 2. Structured Session-Only Conversation State Design

Implemented `ConversationState` and `build_conversation_state(history, current_message)` in [services/careai_conversation_engine.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_conversation_engine.py):

- **Tracked fields (in-memory only, zero persistence):**
  - `preferred_name` (respecting opt-out phrases)
  - `primary_symptom` and `current_topic`
  - `duration` (updated when corrected by the user)
  - `severity`, `pattern` (`continuous` / `intermittent`), `trajectory` (`improving` / `stable` / `intermittent` / `worsening`)
  - `temperature`, `cough_type`, `hydration`, `location_trigger`
  - `associated_status` (`present` / `absent` / `unknown` / `not_asked`) and `associated_items`
  - `context_notes` (e.g., `"insufficient sleep the previous night"`, `"missed meals or low fluid intake"`) — explicitly kept non-causal
  - `warning_signs_asked` and `warning_signs_status` (`present` / `absent` / `unknown` / `not_asked`)
  - `questions_asked`, `last_asked_slots`, `missing_slots`, `symptom_interview_closed`
- **Question-clause inference (`_infer_asked_slots_from_assistant`):** Inspects only question clauses (before `?`) in assistant turns so acknowledgement phrases do not trigger false slot tracking.
- **Topic switching vs additive symptoms:** Additive phrases (`"I also have a headache"`) attach to `associated_items` under the active `primary_symptom`, whereas distinct new complaints reset symptom-specific slots cleanly. New Conversation (empty `history`) starts with a completely clean state.

---

## 3. Natural-Language & Negative-Answer Handling

Added structured NLU extractors in [services/careai_conversation_engine.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_conversation_engine.py):

- **Negative replies:** `"no"`, `"nope"`, `"nothing like that"`, `"no thing like that"`, `"not really"`, `"i don't have any of those"`, `"none"` bind directly to `state.last_asked_slots` (marking `warning_signs_status = "absent"`, `associated_status = "absent"`, etc.).
- **Uncertain replies:** `"i don't know"`, `"not sure"`, `"idk"` mark the asked slot as `"unknown"` so it is never asked repeatedly.
- **Temporal & trajectory expressions:** `"for the past hour"` / `"past 1 hr"` -> `"approximately 1 hour"`, `"since morning"`, `"it comes and goes"` -> `intermittent`, `"i feel better now"` -> `improving`, `"it's getting worse"` -> `worsening`, `"i feel fine now"` -> closes the symptom interview (`careai.everyday_feeling_fine`).
- **Multi-fact extraction & non-causal context:** `"past 1 hr where i didnt get enough sleep yesterday"` extracts `duration = "approximately 1 hour"` and `context_notes = ["insufficient sleep the previous night"]` while explicitly noting that only a healthcare professional can determine the actual cause.

---

## 4. Symptom-Specific Follow-Up Flows

Added `_SYMPTOM_SLOT_PLANS`, `_EN_SLOT_QUESTIONS`, and `_LOCALIZED_SLOT_QUESTIONS` (`ta`, `te`, `hi`) for all 11 symptom categories:

- `dizziness`: `duration` -> `pattern` -> `associated` (nausea, vomiting, headache, ringing/hearing changes) -> `warning_signs` (fainting, chest pain, trouble breathing, sudden weakness/numbness, difficulty speaking, severe headache, new vision problems)
- `fever`, `cold_cough`, `headache`, `sore_throat`, `digestive`, `fatigue`, `skin`, `musculoskeletal`, `swelling`, `respiratory`: each follows its own ordered slot plan and asks **one** unanswered question at a time until essential slots are covered, then provides cautious educational comfort guidance (without hot-bowl steam inhalation).

---

## 5. Reproduced vs. Corrected Regression Conversation

### Before (Reproduced Failure)
- User `"past 1 hr where i didnt get enough sleep yesterday"` -> Assistant missed `1 hr`, misread `yesterday`, ignored sleep context, and asked `"any other symptoms such as headache, body aches, cough, or sore throat?"`.
- User `"no thing like that"` -> Assistant repeated the exact same `"any other symptoms such as headache, body aches, cough, or sore throat?"` question.

### After (Corrected Behaviour Verified in `test_exact_dizziness_regression_conversation`)
1. User: `"i am nehal"` -> `"Nice to meet you, Nehal! How are you feeling today?"`
2. User: `"not that good, i feel a bit dizzy"` -> `"Sorry you're not feeling well, Nehal. I understand you are dealing with dizziness. When did the dizziness start, or how long has it been going on?"`
3. User: `"past 1 hr where i didnt get enough sleep yesterday"` -> `"I understand, Nehal: you are experiencing dizziness for approximately 1 hour. I also noted your mention of insufficient sleep the previous night (only a healthcare professional can determine the actual cause). Is the dizziness continuous, or does it come and go (for example, when standing up or moving your head)?"`
4. User: `"no thing like that"` -> Advances to dizziness-specific `associated` question (never repeats `pattern` or generic `body aches, cough, or sore throat`).
5. User: `"no"` -> Advances to dizziness-specific `warning_signs` question.
6. User: `"no"` -> `"Thank you for confirming you do not have urgent warning signs."` + cautious dizziness safety & comfort guidance.

---

## 6. Gemini, Safety, Privacy & Test Verification

- **Gemini integration ([services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py)):** Passes `summarize_state_for_prompt(state)` (non-PII; excludes `preferred_name`) into `_build_system_instruction()` so Gemini respects answered/absent/unknown slots. On `429`/`503`/timeout/auth/network errors, CareAI falls back cleanly to `build_interactive_symptom_response()` (`source_mode: "curated_educational_library"`).
- **Privacy:** Bounded in-memory `history` (max 6 turns, max 600 chars/turn) is sent to Gemini only when `GEMINI_API_KEY` is configured; zero conversation state is persisted to DB, cookies, `localStorage`, `sessionStorage`, or PWA caches (`persisted: False`). Browser `SpeechRecognition` audio is not sent to Gemini.
- **Automated Test Results (run after final edit):**
  - `node --check static/js/care_ai.js` — exit `0`
  - Focused CareAI & Phase 10G suite (`tests/test_phase10d_careai.py`, `tests/test_phase10f_careai_refinement.py`, `tests/test_phase10g_context_aware_conversation.py`): **25/25 passed (`OK`)**
  - Full 14-module `.venv` suite: **94/94 passed (`OK`)**
  - `.venv_tf` BRFSS inference suite (`tests/test_brfss_inference_service.py`): **13/13 passed (`OK`)**
- **Remaining Limitations:** Deterministic NLU patterns cover common English and key Tamil/Telugu/Hindi expressions; complex free-form phrasing in regional languages relies on Gemini when configured, with structured slot-by-slot fallback when Gemini is unavailable.
