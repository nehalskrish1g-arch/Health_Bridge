# Phase 10G — Final CareAI Integration: Pharmacy Discovery, Multilingual Voice and Persistent Conversation History Report

**Date:** 2026-12-02
**Project:** HealthBridge (`Colorectal_Cancer_Project`)
**Status:** **Completed & Verified** (`109/109` `.venv` tests, `26/26` focused CareAI/PWA/final integration tests, `13/13` `.venv_tf` tests, `node --check` exit `0`, `610/610` 4-locale parity, desktop & mobile Chrome verified)

---

## 1. Existing Architecture Inspected
Inspected [app.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/app.py), [services/auth_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/auth_service.py), [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py), [services/careai_conversation_engine.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_conversation_engine.py), [services/careai_crc_brfss_knowledge.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_crc_brfss_knowledge.py), [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html), [templates/base.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/base.html), [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js), [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css), [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js), and `static/i18n/{en,ta,te,hi}.json`.

---

## 2. Implementation Decisions & Files Changed

- **New backend modules:**
  - [services/careai_pharmacy_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_pharmacy_service.py): Free OpenStreetMap Nominatim + Overpass pharmacy lookup with Haversine distance calculation and truthful fallback.
  - [services/careai_history_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_history_service.py): Opt-in SQLite conversation history service with strict user ownership, parameterized SQL, safe title generation, individual deletion, and delete-all.
- **Updated backend/frontend/PWA/tests:**
  - [services/auth_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/auth_service.py): Added `careai_save_history` column (`DEFAULT 0`) and `careai_conversations` / `careai_messages` tables (`ON DELETE CASCADE`).
  - [services/careai_service.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/services/careai_service.py): Wired `discover_pharmacies()` and optional `conversation_id` validation.
  - [app.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/app.py): Added `/api/careai/history/settings`, `/api/careai/history/conversations`, `/api/careai/history/conversations/<int:conv_id>`, and opt-in saving inside `/api/careai/chat`.
  - [templates/care_ai.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/care_ai.html), [templates/base.html](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/templates/base.html), [static/js/care_ai.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/js/care_ai.js), [static/css/style.css](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/css/style.css), [static/sw.js](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/static/sw.js) (`hb-pwa-v5`, `?v=20261202i`), and `static/i18n/{en,ta,te,hi}.json` (`610` keys).
  - [tests/test_phase10g_final_integration.py](file:///c:/Users/nehal/OneDrive/Documents/Colorectal_Cancer_Project/tests/test_phase10g_final_integration.py) + updated assertions in `test_phase10d_careai.py`, `test_phase10e_pwa.py`, `test_phase10f_careai_refinement.py`.

---

## 3. Database Schema Changes
- `users.careai_save_history INTEGER NOT NULL DEFAULT 0` (disabled by default).
- `careai_conversations(id, user_id, title, language, created_at, updated_at)` with `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`.
- `careai_messages(id, conversation_id, user_id, seq, role, content, language, response_key, disclaimer_key, is_doctor_checklist, created_at)` with `ON DELETE CASCADE`.
- Never stores audio recordings, geolocation coordinates, pharmacy queries, passwords, or the 6 BRFSS questionnaire inputs.

---

## 4. Pharmacy Provider & Map Approach
- Uses free OpenStreetMap Nominatim (geocoding) and Overpass API (`amenity=pharmacy` within `3500m`), rendering an embedded OpenStreetMap map (`#careai-pharmacy-map-frame`) with clickable pharmacy cards, Haversine `distance_km` from finite coordinates, OSM directions URLs, and truthful `"Address unavailable from OpenStreetMap"` / `"Phone not supplied by source"` labels when missing.
- Falls back cleanly to an external OpenStreetMap search URL when Overpass returns no results or times out, and preserves the 4 verified external online pharmacy portals (`Jan Aushadhi`, `Apollo Pharmacy`, `Tata 1mg`, `PharmEasy`).

---

## 5. Voice Input/Output & Browser Compatibility
- Voice input (`SpeechRecognition` / `webkitSpeechRecognition`) maps `en-IN`, `ta-IN`, `te-IN`, `hi-IN`, inserts editable transcripts into `#careai-input` without auto-submitting, and stops on submit, New Conversation, language switch, and `pagehide`/`beforeunload`.
- Voice output (`speechSynthesis`) provides Play/Read Aloud, Pause, Resume, and Stop, never silently substitutes English for Tamil/Telugu/Hindi, cancels prior playback on new speech/reset/page leave, and preserves Doctor Checklist translation/copy/read-aloud while keeping Doctor Reply Translation completely removed.

---

## 6. Conversation-History Consent, Privacy & Security
- **Guests:** Always ephemeral in memory (`persisted: False`); blocked (`401`) from `/api/careai/history/*`.
- **Authenticated users:** Saving is `OFF` by default; enabling requires explicit consent confirmation (`consent_acknowledged: true`). Disabling stops new writes immediately while preserving existing saved chats until the user deletes them.
- **Ownership & CSRF:** Every read, append, and delete verifies `WHERE id = ? AND user_id = ?`; all state-changing endpoints enforce CSRF (`403` without token); `/api/` and `/care-ai` send `Cache-Control: no-store, private` and are `network_only` in `sw.js`.

---

## 7. Automated Test Results (Run After Final Edit)
- `node --check static/js/care_ai.js` — exited `0`.
- **4-locale parity (`en`, `ta`, `te`, `hi`):** `610` leaf keys (`0` missing, `0` extra).
- **Focused CareAI, PWA & final integration suite (`.venv`):** `26/26` passed (`OK`).
- **Full 17-module `.venv` regression suite:** `109/109` passed (`OK`).
- **Isolated BRFSS TensorFlow suite (`.venv_tf`):** `13/13` passed (`OK`).

---

## 8. Live Browser Verification (`http://127.0.0.1:5000`)
- **Desktop (`1280x800`):**
  - **Guest & Pharmacy:** Guest notice shown, auth controls hidden; `"Chennai 600001"` geocoded via Nominatim (`HTTP 200`), rendered `#careai-pharmacy-map-frame` (`OpenStreetMap Pharmacy Map`), truthful fallback shown when Overpass returned no listings in this environment, and all 4 online portals verified.
  - **Voice:** `#careai-mic-btn` verified; `Read Aloud` played assistant reply cleanly (`window.speechSynthesis` available with `24` voices; `0` console errors).
  - **Authenticated History:** Registered `Test CareAI User`, verified `Save history: OFF` default, opted in via consent dialog, saved `"I have a cold and cough."`, reloaded `/care-ai` and verified restoration, reopened and continued with `"Since 2 days."`, created a 2nd separate conversation (`"What is colorectal cancer?"`), deleted one via `×`, and deleted all via `Delete all saved` (`0` console errors).
  - **BRFSS -> CareAI:** Computed `0.5612` on `/brfss-research`, navigated to `/care-ai`, verified explanation and `0` console errors.
- **Mobile (`390x844`):** `innerWidth=390`, `scrollWidth=390` (`0` horizontal overflow), `0` console errors; composer pinned cleanly at bottom once PWA update banner is dismissed.

---

## 9. Remaining Limitations
- Overpass API did not return live pharmacy nodes in this environment for `"Chennai 600001"`, so per-card live Overpass listings were verified via mocked unit tests while Nominatim geocoding, the OSM map embed, and the truthful external-search fallback were verified live in Chrome.
- Actual Tamil, Telugu, and Hindi voice playback depends on OS/browser TTS voice availability and was not audibly tested in Chrome; English playback was verified live.
- Tamil, Telugu, and Hindi UI translations have not undergone formal professional linguistic or clinical review.
- This is an educational prototype, not a clinically validated or production-ready medical system.


---

## 10. Native-Language Symptom Understanding and Health Conversations

### 10.1 Multilingual NLU & Symptom Categories
- Added `services/careai_multilingual_nlu.py` and integrated it into `services/careai_conversation_engine.py` and `services/careai_service.py` so CareAI understands natural symptom descriptions, follow-up answers, negations, and emergencies directly in **English (`en`)**, **Tamil (`ta`)**, **Telugu (`te`)**, and **Hindi (`hi`)**, including native script, common Romanised phrasings, and mixed-language inputs.
- Covered symptom categories (extended with `urinary` and `sleep` alongside existing categories):
  - `fever` (e.g., `"எனக்கு காய்ச்சல் இருக்கிறது"`, `"నాకు జ్వరం ఉంది"`, `"मुझे बुखार है"`, `"mujhe bukhar hai"`)
  - `cold_cough` (e.g., `"எனக்கு சளி மற்றும் இருமல்"`, `"నాకు జలుబు మరియు దగ్గు ఉంది"`, `"मुझे सर्दी और खांसी है"`, `"sardi khansi ho rahi hai"`)
  - `headache` (e.g., `"தலைவலி அதிகமாக உள்ளது"`, `"తలనొప్పిగా ఉంది"`, `"सिरदर्द हो रहा है"`, `"thalai vali romba irukku"`)
  - `dizziness` (e.g., `"தலைச்சுற்றல் வருகிறது"`, `"నాకు తలతిరుగుతోంది"`, `"मुझे चक्कर आ रहे हैं"`, `"talachuttu vasthundi"`)
  - `sore_throat` (e.g., `"My throat hurts"`, `"தொண்டை வலி உள்ளது"`, `"గొంతు నొప్పి ఉంది"`, `"गले में दर्द है"`)
  - `digestive` — stomach pain, nausea, vomiting, diarrhoea, constipation (e.g., `"வயிற்று வலி மற்றும் வாந்தி"`, `"కడుపు నొప్పి మరియు వికారం"`, `"पेट दर्द और उल्टी हो रही है"`, `"దस्त और कब्ज की समस्या है"`)
  - `fatigue` (e.g., `"மிகவும் சோர்வாக இருக்கிறது"`, `"చాలా అలసటగా నీరసంగా ఉంది"`, `"बहुत थकान और कमजोरी है"`)
  - `skin` (e.g., `"தோல் அரிப்பு மற்றும் தடிப்பு"`, `"చర్మంపై దురద దద్దుర్లు"`, `"त्वचा पर खुजली और चकत्ते हैं"`)
  - `swelling` (e.g., `"காலில் வீக்கம் உள்ளது"`, `"కాలు వాపు ఉంది"`, `"पैर में सूजन है"`)
  - `musculoskeletal` (e.g., `"முதுகு வலி மற்றும் மூட்டு வலி"`, `"నడుము నొప్పి మరియు కీళ్ల నొప్పి"`, `"कमर दर्द और जोड़ों में दर्द है"`)
  - `respiratory` (e.g., `"மூச்சு இரைப்பு உள்ளது"`, `"శ్వాస గురగురలాడుతోంది"`, `"सांस फूलना महसूस हो रहा है"`)
  - `urinary` (e.g., `"I have burning when urinating"`, `"சிறுநீர் கழிக்கும்போது எரிச்சல்"`, `"మూత్రంలో మంటగా ఉంది"`, `"पेशाब में जलन हो रही है"`)
  - `sleep` (e.g., `"ராத்திரி தூக்கம் வரவில்லை"`, `"నాకు నిద్ర పట్టడం లేదు"`, `"मुझे नींद नहीं आ रही है"`)
  - Mixed-language (e.g., `"Since morning I have சளி and mild बुखार"`, `"Yesterday nundi నాకు talanoppi undi"`)

### 10.2 Conversation-State, Follow-Up Tracking & Native Emergency Escalation
- `build_conversation_state()` and `build_interactive_symptom_response()` in `services/careai_conversation_engine.py` now extract native-language duration (`NATIVE_DURATION_RE`), severity (`NATIVE_SEVERITY_RE`), trajectory (`NATIVE_IMPROVING_RE`, `NATIVE_WORSENING_RE`), additive symptoms (`NATIVE_ADDITIVE_RE`), negative/unknown answers (`NATIVE_NEGATIVE_RE`, `NATIVE_UNKNOWN_RE`), and follow-up intents (`NATIVE_FOLLOWUP_INTENTS`: `relief`, `precautions`, `spread_prevention`) without repeating already-answered questions and without requiring Gemini availability (`429`/`503`/no-key fallback).
- Negated mentions (`"I do not have fever"`, `"காய்ச்சல் இல்லை"`, `"జ్వరం లేదు"`, `"बुखार नहीं है"`, `"bukhar nahi hai"`) are stripped via `NATIVE_NEGATION_STRIP_RE` in `build_conversation_state()` and `_strip_negated_clauses()` in `services/careai_service.py` so they do not trigger false symptom topics or false emergencies.
- `EMERGENCY_PATTERNS` in `services/careai_service.py` includes `NATIVE_EMERGENCY_PATTERNS` for Tamil, Telugu, Hindi, and Romanised urgent phrases (e.g., `"எனக்கு நெஞ்சு வலி அதிகமாக உள்ளது"`, `"నాకు ఛాతీ నొప్పి మరియు శ్వాస తీసుకోవడం కష్టం"`, `"मुझे सीने में दर्द और सांस लेने में कठिनाई हो रही है"`, `"அவருக்கு மயக்கம் வந்துவிட்டது"`, `"mujhe seene mein dard ho raha hai"`), routing directly to `safety_category="emergency_escalation"`.

### 10.3 Verification Results (After Final Edit)
- **Multilingual symptom suite (`tests/test_phase10g_multilingual_symptoms.py`):** `6/6` tests passed (`OK`).
- **Full 18-module `.venv` backend suite:** `115/115` tests passed (`OK`).
- **Isolated BRFSS TensorFlow suite (`.venv_tf`):** `13/13` tests passed (`OK`).
- **Frontend syntax & i18n parity:** `node --check static/js/care_ai.js` exited `0`; 4-locale JSON parity check passed (`PARITY_OK`).

### 10.4 Limitations
- Native-language NLU relies on curated native-script and common Romanised regex patterns rather than a full morphological parser, so uncommon dialectal spellings outside the covered patterns may still fall back to Gemini or clarification.
- Tamil, Telugu, and Hindi clinical phrasing and symptom guidance have not undergone formal professional linguistic or clinical review.
