# Phase 7G — Step 2: BRFSS Research Explorer Integration Prerequisites and Multilingual Safety Specification

**Project:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Phase:** Phase 7G — Step 2 (Design & Documentation Only)
**Selected Model:** `model/BRFSS_DL/selected_mlp_model.keras` (`mlp_class_weighted`, `3,521` params, threshold `0.50`)
**Readiness Decision for Phase 8E:** **CONDITIONAL PASS** (Design complete; ready for Phase 8E implementation with human translation-review gate before production release)

---

## 1. Final Development and Production Service Architecture

### A. Local Development Architecture
- **Web Tier (`.venv`, Python `3.12.0`, `Flask 3.1.3`):** Public-facing HTTP server on `http://127.0.0.1:5000`. Handles HTML rendering, static i18n, CSRF enforcement, `16 KB` `MAX_CONTENT_LENGTH`, raw-input schema validation, and `brfss_preprocessor.joblib` (`ColumnTransformer`) feature encoding.
- **Inference Tier (`.venv_tf`, Python `3.12.0`, `TensorFlow 2.21.0`, `Keras 3.15.1`):** Separate local WSGI/HTTP inference worker bound strictly to `http://127.0.0.1:5051` (loopback only). Loads `model/BRFSS_DL/selected_mlp_model.keras` once at startup and serves `POST /internal/predict` accepting only validated `float32[1, 13]` arrays.

### B. Production Deployment Architecture
- **Option 1 (Single-Host Co-Located):** Both `.venv` (Flask behind reverse proxy/Gunicorn/Waitress) and `.venv_tf` (internal TF worker) run on the same host communicating over `127.0.0.1` loopback.
- **Option 2 (Private Service-to-Service Networking):** If separated onto distinct containers/hosts, Flask communicates with the `.venv_tf` inference container over a private VPC/internal network with TLS and no public ingress.
- **Why the Inference Service Must Never Be Publicly Exposed:**
  1. It has no user-session CSRF guard, no HTML/i18n layer, and expects pre-validated numeric tensors.
  2. Direct public access would allow unauthenticated automated probing, bypass Flask's `MAX_CONTENT_LENGTH` and input-domain checks, and expose raw model behavior outside the mandatory non-clinical framing.

---

## 2. Authentication, Timeout, and Sanitized Error-Handling Design

- **Service-to-Service Authentication:** Shared secret via environment variable `BRFSS_INFERENCE_TOKEN` sent in header `X-Internal-Auth` and verified in constant time (`hmac.compare_digest`).
  - **Development:** If a per-launch development token is used instead of a static env var, **one trusted launcher/orchestrator** must generate the token once and securely provide that **same** token to both the Flask process and the `.venv_tf` inference service. Each process must **never** generate an independent token.
  - **Production:** Startup must fail fast if `BRFSS_INFERENCE_TOKEN` is missing or whitespace.
- **Timeouts & Overall Request Deadline:**
  - **Connection timeout (`1.0s`):** Maximum wait to establish the TCP loopback/internal connection.
  - **Read timeout (`2.0s`):** Maximum wait between consecutive socket read operations for the inference response.
  - **Overall request deadline (`3.5s` wall-clock cap):** Per-socket `connect_timeout` and `read_timeout` do **not** automatically guarantee a `3.0s` total request duration (for example, across connection setup, multi-chunk reads, or retries). A separate overall wall-clock deadline (`3.5s`) must wrap the entire Flask-to-inference call; `0` retries are permitted on `4xx`, and at most `1` retry on transient connection reset is permitted **only** within the remaining overall deadline.
- **Sanitized Error Mapping (Flask Public API):**
  - Missing/invalid CSRF token → HTTP `403` (`brfss_explorer.err_csrf`)
  - Missing/invalid/out-of-range raw BRFSS fields or malformed JSON → HTTP `400` (`brfss_explorer.err_validation`, returning field/code only, never user values)
  - Inference service down, timeout, auth mismatch, or unexpected exception → HTTP `503` (`brfss_explorer.err_service_unavailable`, no stack trace or internal URL/token leaked)

---

## 3. Exact Research Explorer Input / Output Contract

### A. Input Payload (`POST /api/brfss-research-explorer`)
All 6 raw BRFSS fields are required; no missing/unknown codes are accepted:
```json
{
  "_AGE80": 58,
  "_SEX": 2,
  "_BMI5CAT": 2,
  "_SMOKER3": 4,
  "DIABETES": 0,
  "EXERCISE": 1
}
```
- `_AGE80`: integer `45`–`75` inclusive
- `_SEX`: `{1, 2}` (`1 = Male`, `2 = Female`)
- `_BMI5CAT`: `{1, 2, 3, 4}` (`1 = Underweight`, `2 = Normal`, `3 = Overweight`, `4 = Obese`)
- `_SMOKER3`: `{1, 2, 3, 4}` (`1 = Everyday`, `2 = Someday`, `3 = Former`, `4 = Never`)
- `DIABETES`: `{0, 1}` — research binary encoding from BRFSS `DIABETE4` (`1` = BRFSS-reported diagnosed diabetes [`DIABETE4` code `1`]; `0` = the other included `DIABETE4` responses [`2`, `3`, `4`] mapped to zero by this project's binary preprocessing, with `7`/`9` excluded). This binary encoding is a research feature transformation, not a complete clinical classification, and does **not** imply that prediabetes is clinically equivalent to having no diabetes-related history.
- `EXERCISE`: `{0, 1}` (`1 = Active`, `0 = Inactive`)

### B. Output Payload (HTTP `200`)
```json
{
  "status": "ok",
  "score_label_key": "brfss_explorer.score_label",
  "research_score": 0.6142,
  "threshold": 0.5,
  "pattern_key": "brfss_explorer.pattern_up_to_date_aligned",
  "disclaimer_key": "brfss_explorer.result_disclaimer",
  "clinical_guidance_independent": true,
  "rules_implemented": false
}
```
- `research_score` is the raw model sigmoid output (`0.0000`–`1.0000`), **not** a calibrated probability, **not** an individual's actual screening status, and **not** a cancer-risk estimate.
- `pattern_key` resolves to:
  - `brfss_explorer.pattern_up_to_date_aligned` when `research_score >= 0.50`
  - `brfss_explorer.pattern_not_up_to_date_aligned` when `research_score < 0.50`
- `/screening-guidance` remains completely independent.

---

## 4. Static Multilingual i18n Key Specification (`brfss_explorer.*`)

All keys below are specified for future insertion into `static/i18n/{en,ta,te,hi}.json` (not inserted in this step):

1. `brfss_explorer.title` — Section heading
2. `brfss_explorer.desc` — Research Explorer description
3. `brfss_explorer.hypothetical_notice` — Hypothetical/sample survey-profile notice
4. `brfss_explorer.lbl_age` — `_AGE80` input label (`45–75`)
5. `brfss_explorer.lbl_sex` — `_SEX` input label
6. `brfss_explorer.lbl_bmi` — `_BMI5CAT` input label
7. `brfss_explorer.lbl_smoker` — `_SMOKER3` input label
8. `brfss_explorer.lbl_diabetes` — `DIABETES` input label
9. `brfss_explorer.lbl_exercise` — `EXERCISE` input label
10. `brfss_explorer.submit_btn` — Action button
11. `brfss_explorer.score_label` — `BRFSS 2024 Survey-Pattern Research Score`
12. `brfss_explorer.pattern_up_to_date_aligned` — Pattern `>= 0.50`
13. `brfss_explorer.pattern_not_up_to_date_aligned` — Pattern `< 0.50`
14. `brfss_explorer.result_disclaimer` — Non-clinical scope disclaimer
15. `brfss_explorer.err_validation` — Invalid input message
16. `brfss_explorer.err_service_unavailable` — Model service unavailable message
17. `brfss_explorer.err_csrf` — CSRF failure message
18. `brfss_explorer.link_guidance` — Link text to `/screening-guidance`
19. `brfss_explorer.link_disclaimer` — Link text to `/disclaimer`

---

## 5. English, Tamil, Telugu, and Hindi Translation Drafts

> **Review Notice:** Tamil (`ta`), Telugu (`te`), and Hindi (`hi`) strings below are unreviewed draft translations and **have NOT received fluent human approval**.

| Key | English (`en`) | Tamil Draft (`ta`) | Telugu Draft (`te`) | Hindi Draft (`hi`) |
| :--- | :--- | :--- | :--- | :--- |
| `title` | `BRFSS 2024 Survey-Pattern Research Explorer` | `BRFSS 2024 கணக்கெடுப்பு முறை ஆராய்ச்சி ஆய்வாளர்` | `BRFSS 2024 సర్వే-నమూనా పరిశోధన అన్వేషకం` | `BRFSS 2024 सर्वेक्षण-पैटर्न अनुसंधान एक्सप्लोरर` |
| `desc` | `Explore how the trained BRFSS 2024 deep learning model responds to hypothetical survey-style demographic and lifestyle profiles.` | `கற்பனையான கணக்கெடுப்பு மாதிரி விவரங்களுக்கு BRFSS 2024 ஆழ்கற்றல் மாதிரி எவ்வாறு பதிலளிக்கிறது என்பதை ஆராயுங்கள்.` | `కల్పిత సర్వే-శైలి ప్రొఫైల్‌లకు శిక్షణ పొందిన BRFSS 2024 డీప్ లెర్నింగ్ మోడల్ ఎలా స్పందిస్తుందో అన్వేషించండి.` | `काल्पनिक सर्वेक्षण-शैली प्रोफ़ाइलों पर प्रशिक्षित BRFSS 2024 डीप लर्निंग मॉडल कैसे प्रतिक्रिया देता है, इसका अन्वेषण करें।` |
| `hypothetical_notice` | `For research demonstration only: enter hypothetical or sample survey profiles (ages 45–75). This is not a personal health assessment.` | `ஆராய்ச்சி செயல்விளக்கத்திற்கு மட்டும்: கற்பனையான அல்லது மாதிரி கணக்கெடுப்பு விவரங்களை உள்ளிடவும் (வயது 45–75). இது தனிப்பட்ட சுகாதார மதிப்பீடு அல்ல.` | `పరిశోధన ప్రదర్శన కోసం మాత్రమే: కల్పిత లేదా నమూనా సర్వే ప్రొఫైల్‌లను నమోదు చేయండి (వయస్సు 45–75). ఇది వ్యక్తిగత ఆరోగ్య అంచనా కాదు.` | `केवल अनुसंधान प्रदर्शन के लिए: काल्पनिक या नमूना सर्वेक्षण प्रोफ़ाइल दर्ज करें (आयु 45–75)। यह व्यक्तिगत स्वास्थ्य मूल्यांकन नहीं है।` |
| `lbl_age` | `Age (45–75 years)` | `வயது (45–75 ஆண்டுகள்)` | `వయస్సు (45–75 సంవత్సరాలు)` | `आयु (45–75 वर्ष)` |
| `lbl_sex` | `Survey Sex Category` | `கணக்கெடுப்பு பாலின வகை` | `సర్వే లింగ వర్గం` | `सर्वेक्षण लिंग श्रेणी` |
| `lbl_bmi` | `BMI Category` | `BMI வகை` | `BMI వర్గం` | `BMI श्रेणी` |
| `lbl_smoker` | `Smoking Status` | `புகைபிடித்தல் நிலை` | `ధూమపాన స్థితి` | `धूम्रपान स्थिति` |
| `lbl_diabetes` | `BRFSS Diabetes Indicator (Diagnosed vs. Other Included Survey Responses)` | `BRFSS நீரிழிவு குறியீடு (கண்டறியப்பட்ட நீரிழிவு vs. பிற உள்ளடக்கப்பட்ட கணக்கெடுப்பு பதில்கள்)` | `BRFSS మధుమేహ సూచిక (నిర్ధారించబడిన మధుమేహం vs. ఇతర చేర్చబడిన సర్వే సమాధానాలు)` | `BRFSS मधुमेह संकेतक (निदान किया गया मधुमेह बनाम अन्य शामिल सर्वेक्षण उत्तर)` |
| `lbl_exercise` | `Leisure Physical Activity` | `ஓய்வு நேர உடற்பயிற்சி` | `విరామ శారీరక శ్రమ` | `अवकाश शारीरिक गतिविधि` |
| `submit_btn` | `Compute Research Score` | `ஆராய்ச்சி மதிப்பெண்ணைக் கணக்கிடு` | `పరిశోధన స్కోరును లెక్కించండి` | `अनुसंधान स्कोर की गणना करें` |
| `score_label` | `BRFSS 2024 Survey-Pattern Research Score` | `BRFSS 2024 கணக்கெடுப்பு-முறை ஆராய்ச்சி மதிப்பெண்` | `BRFSS 2024 సర్వే-నమూనా పరిశోధన స్కోరు` | `BRFSS 2024 सर्वेक्षण-पैटर्न अनुसंधान स्कोर` |
| `pattern_up_to_date_aligned` | `Higher statistical alignment with the Up-to-Date BRFSS 2024 survey cohort (threshold 0.50)` | `புதுப்பிக்கப்பட்ட BRFSS 2024 கணக்கெடுப்புக் குழுவுடன் அதிக புள்ளிவிவர ஒத்திசைவு (வரம்பு 0.50)` | `అప్-టు-డేట్ BRFSS 2024 సర్వే సమూహంతో అధిక గణాంక అనుసంధానం (పరిమితి 0.50)` | `अप-टू-डेट BRFSS 2024 सर्वेक्षण समूह के साथ उच्च सांख्यिकीय संरेखण (सीमा 0.50)` |
| `pattern_not_up_to_date_aligned` | `Lower statistical alignment with the Up-to-Date BRFSS 2024 survey cohort (threshold 0.50)` | `புதுப்பிக்கப்பட்ட BRFSS 2024 கணக்கெடுப்புக் குழுவுடன் குறைந்த புள்ளிவிவர ஒத்திசைவு (வரம்பு 0.50)` | `అప్-టు-డేట్ BRFSS 2024 సర్వే సమూహంతో తక్కువ గణాంక అనుసంధానం (పరిమితి 0.50)` | `अप-टू-डेट BRFSS 2024 सर्वेक्षण समूह के साथ कम सांख्यिकीय संरेखण (सीमा 0.50)` |
| `result_disclaimer` | `This score is an uncalibrated survey-pattern model output, not a calibrated probability, cancer-risk estimate, diagnosis, or verification of your actual screening status.` | `இந்த மதிப்பெண் ஒரு அளவீடு செய்யப்படாத கணக்கெடுப்பு-முறை வெளியீடு மட்டுமே; இது துல்லியமான நிகழ்தகவு, புற்றுநோய் அபாய மதிப்பீடு, நோய் கண்டறிதல், அல்லது உங்கள் உண்மையான பரிசோதனை நிலையின் சரிபார்ப்பு அல்ல.` | `ఈ స్కోరు క్యాలిబ్రేట్ చేయని సర్వే-నమూనా మోడల్ అవుట్‌పుట్ మాత్రమే; ఇది కచ్చితమైన సంభావ్యత, క్యాన్సర్ ప్రమాద అంచనా, రోగ నిర్ధారణ లేదా మీ అసలు స్క్రీనింగ్ స్థితి నిర్ధారణ కాదు.` | `यह स्कोर एक अनकैलिब्रेटेड सर्वेक्षण-पैटर्न मॉडल आउटपुट है, न कि कैलिब्रेटेड प्रायिकता, कैंसर-जोखिम अनुमान, निदान, या आपकी वास्तविक स्क्रीनिंग स्थिति का सत्यापन।` |
| `err_validation` | `Please enter valid survey-profile values for all six required fields (age 45–75).` | `தேவையான ஆறு புலங்களுக்கும் செல்லுபடியாகும் கணக்கெடுப்பு மதிப்புகளை உள்ளிடவும் (வயது 45–75).` | `దయచేసి అవసరమైన ఆరు ఫీల్డ్‌లకు చెల్లుబాటు అయ్యే సర్వే విలువలను నమోదు చేయండి (వయస్సు 45–75).` | `कृपया सभी छह आवश्यक फ़ील्ड के लिए मान्य सर्वेक्षण मान दर्ज करें (आयु 45–75)।` |
| `err_service_unavailable` | `The BRFSS research inference service is currently unavailable. Please try again later.` | `BRFSS ஆராய்ச்சி கணிப்பு சேவை தற்போது கிடைக்கவில்லை. பின்னர் மீண்டும் முயற்சிக்கவும்.` | `BRFSS పరిశోధన ఇన్ఫరెన్స్ సేవ ప్రస్తుతం అందుబాటులో లేదు. దయచేసి తర్వాత మళ్లీ ప్రయత్నించండి.` | `BRFSS अनुसंधान इन्फ़रेंस सेवा वर्तमान में उपलब्ध नहीं है। कृपया बाद में पुनः प्रयास करें।` |
| `err_csrf` | `Security verification failed or expired. Refresh the page and try again.` | `பாதுகாப்புச் சரிபார்ப்பு தோல்வியடைந்தது அல்லது காலாவதியானது. பக்கத்தைப் புதுப்பித்து மீண்டும் முயற்சிக்கவும்.` | `భద్రతా ధృవీకరణ విఫలమైంది లేదా గడువు ముగిసింది. పేజీని రిఫ్రెష్ చేసి మళ్లీ ప్రయత్నించండి.` | `सुरक्षा सत्यापन विफल रहा या समाप्त हो गया। पृष्ठ को रीफ़्रेश करें और पुनः प्रयास करें।` |
| `link_guidance` | `Go to Screening-Awareness Guide` | `பரிசோதனை விழிப்புணர்வு வழிகாட்டிக்குச் செல்லவும்` | `స్క్రీనింగ్ అవగాహన గైడ్‌కు వెళ్లండి` | `स्क्रीनिंग जागरूकता गाइड पर जाएं` |
| `link_disclaimer` | `Read Medical Disclaimer` | `மருத்துவ மறுப்பைப் படிக்கவும்` | `వైద్య నిరాకరణను చదవండి` | `चिकित्सा अस्वीकरण पढ़ें` |

---

## 6. Human Translation Review Checklist

All Tamil (`ta`), Telugu (`te`), and Hindi (`hi`) translations remain **unreviewed drafts** and have **not** received fluent human approval. Fluent human review is **mandatory** before deployment for all medical-safety and research-interpretation strings, including these specific flagged items:
- [ ] **Tamil `brfss_explorer.title`:** Review `ஆய்வாளர்` — may refer to a researcher rather than a research-explorer tool.
- [ ] **Tamil `brfss_explorer.link_disclaimer`:** Review `மருத்துவ மறுப்பைப் படிக்கவும்` — may imply medical refusal rather than a disclaimer.
- [ ] **Telugu `brfss_explorer.link_disclaimer`:** Review `వైద్య నిరాకరణను చదవండి` — same possible ambiguity between refusal and disclaimer.
- [ ] `brfss_explorer.hypothetical_notice` (ensures "hypothetical" and "not a personal health assessment" are unambiguous)
- [ ] `brfss_explorer.score_label` (ensures "Survey-Pattern Research Score" is not read as a clinical score)
- [ ] `brfss_explorer.pattern_up_to_date_aligned` & `brfss_explorer.pattern_not_up_to_date_aligned` (ensures "statistical alignment with survey cohort" is not read as personal screening status)
- [ ] `brfss_explorer.result_disclaimer` (ensures "uncalibrated", "not a cancer-risk estimate", and "not a diagnosis" are crystal clear)
- [ ] `brfss_explorer.lbl_diabetes` (ensures the binary research encoding is not presented as a clinical equivalence)
- [ ] `brfss_explorer.err_service_unavailable` & `brfss_explorer.err_csrf`

---

## 7. Remaining Implementation Prerequisites (For Phase 8E)

1. Implement isolated `.venv_tf` loopback inference service (`127.0.0.1:5051`) with `X-Internal-Auth` and `selected_mlp_model.keras`.
2. Implement Flask `POST /api/brfss-research-explorer` with strict 6-field validation, `brfss_preprocessor.joblib` transform, `1.0s` connection timeout, `2.0s` read timeout, `3.5s` overall wall-clock request deadline (with any permitted retry bounded within the remaining overall deadline), and sanitized `503` handling.
3. Add Research Explorer UI section to `templates/brfss_research.html` and JS handler in `static/js/main.js`, keeping `/screening-guidance` untouched.
4. Insert `brfss_explorer.*` keys into `static/i18n/{en,ta,te,hi}.json` and complete fluent human review.

---

## 8. Exact Files Inspected and Created

- **Inspected (Read-Only):** `notebooks/07G_brfss_safe_live_workflow_architecture_report.md`, `notebooks/07F_*` reports, `model/BRFSS_DL/selected_model_config.json`, `notebooks/05_brfss_preprocessing.py`, `datasets/BRFSS/processed/brfss_preprocessor.joblib`, `app.py`, `static/i18n/en.json`.
- **Created:** `notebooks/07G_brfss_integration_prerequisites_report.md` (this report).
- **Modified:** None.

---

## 9. Final Readiness Decision for Phase 8E

**CONDITIONAL PASS** — All architectural, authentication, timeout, input/output contract, and multilingual i18n prerequisites are specified. Ready to begin Phase 8E implementation, with fluent Tamil, Telugu, and Hindi human review required as a release gate.
