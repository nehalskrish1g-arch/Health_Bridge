 <div align="center">

# 🩺 HealthBridge

### Multilingual Deep Learning-Based Multi-Cancer Health Awareness & Colorectal Guidance System

**Understand health research. Explore screening patterns. Get clear, multilingual health education.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![TensorFlow](https://img.shields.io/badge/Deep%20Learning-TensorFlow-FF6F00?logo=tensorflow&logoColor=white)](https://www.tensorflow.org/)
[![Deployment](https://img.shields.io/badge/Deployment-Railway-7B2EFF?logo=railway&logoColor=white)](https://railway.app/)

[🌐 Live Application](https://healthbridge-careai-production.up.railway.app/) · [📦 GitHub Repository](https://github.com/nehalskrish1g-arch/Health_Bridge)

</div>

---

## 🌟 About the Project

**HealthBridge** is an academic healthcare-awareness prototype that combines public-health survey research, a deep-learning model, multilingual health education, and colorectal screening guidance in one web application.

The project uses two separate US public-health surveys for two different research tasks:

- **NHIS 2024** — explores patterns associated with respondents' self-reported history of a cancer diagnosis.
- **BRFSS 2024** — studies self-reported colorectal cancer screening status among eligible respondents.

The BRFSS deep-learning model is integrated into a Flask application through a separate TensorFlow inference service. **CareAI**, the multilingual health assistant, helps explain research outputs and provides general health education in English, Tamil, Telugu, and Hindi.

> **Important:** HealthBridge is an educational and research prototype. It does not diagnose cancer, estimate an individual's clinical cancer risk, confirm screening history, prescribe treatment, or replace a qualified healthcare professional.

## ✨ Key Features

| Feature | Description |
|---|---|
| 🧠 BRFSS deep-learning research | Uses a trained Multilayer Perceptron (MLP) to study survey-derived colorectal screening-status patterns. |
| 📊 NHIS research component | Explores factors associated with self-reported cancer history using a separate survey dataset and classical machine-learning analysis. |
| 💬 CareAI assistant | Explains research results and provides general health education with an AI-assisted conversational interface. |
| 🌐 Four languages | English, Tamil, Telugu, and Hindi text support. |
| 🩺 Screening guidance | Provides a separate educational colorectal screening guide. |
| 🎙️ Voice interaction | Includes browser/device-dependent voice input and read-aloud controls. |
| 🔐 Accounts and conversations | Includes authentication and optional conversation-saving functionality. Availability depends on deployment configuration. |
| 📱 Responsive interface | Designed for desktop and mobile browser use. |

## 🧠 Research & Model Overview

### 1. NHIS 2024 — Cancer-history research

The National Health Interview Survey (NHIS) component studies **self-reported history of a cancer diagnosis**. It is a separate research task from the BRFSS screening model.

- Raw sample-adult records: **32,629**
- Complete-case records used in the documented preprocessing: **31,260**
- Target: self-reported cancer history
- Features include age, sex, BMI categories, smoking status, and diabetes.

This component describes statistical associations in survey data. It does not predict future cancer or establish that a factor causes cancer.

### 2. BRFSS 2024 — Colorectal screening-status research

The Behavioral Risk Factor Surveillance System (BRFSS) component focuses on eligible respondents aged **45–75** with valid screening-status information.

- Raw BRFSS records: **457,670**
- Eligible target cohort: **227,647**
- Complete-case records: **211,169**
- Model inputs: **13 processed features**
- Architecture: **Multilayer Perceptron (MLP)**
- Hidden layers: **64 → 32 → 16 neurons**
- Trainable parameters: **3,521**
- Output: one model score with a fixed **0.50 classification threshold**

The 13 inputs are derived from age, sex, BMI category, smoking status, diabetes, and exercise.

### BRFSS held-out test results

| Metric | Reported result |
|---|---:|
| Accuracy | **67.66%** |
| F1-score | **76.53%** |
| ROC-AUC | **0.6929** |

The BRFSS model's score is an **uncalibrated model output**, not a medical probability. The 0.50 threshold is a research classification threshold. A class label or score does not confirm whether an individual has completed screening.

### Dataset and interpretation notes

- NHIS and BRFSS are independent datasets with different respondents, variables, and target definitions.
- Both datasets are US public-health surveys and rely on self-reported information.
- The research samples should not be interpreted as representative estimates for India.
- Cross-sectional survey analysis cannot establish causation or predict future cancer.
- Missing data, reporting errors, selection bias, and differences between populations can affect results.

## 🏗️ System Architecture

```text
                         ┌────────────────────────┐
                         │      User Browser      │
                         │  HealthBridge Frontend │
                         └───────────┬────────────┘
                                     │
                                     ▼
                         ┌────────────────────────┐
                         │      Flask Backend     │
                         │ Routes · Auth · APIs   │
                         └───────┬────────┬───────┘
                                 │        │
                    ┌────────────┘        └────────────────┐
                    ▼                                      ▼
       ┌────────────────────────┐             ┌──────────────────────┐
       │ TensorFlow Inference   │             │       CareAI         │
       │ Service                │             │ Gemini integration  │
       │ 127.0.0.1:5051         │             │ Safety checks        │
       └───────────┬────────────┘             └──────────────────────┘
                   │
                   ▼
       ┌────────────────────────┐
       │ BRFSS MLP Model        │
       │ + Frozen Preprocessor  │
       └────────────────────────┘

          ┌─────────────────────────────┐
          │ SQLite Authentication Data  │
          │ Persistent storage required │
          └─────────────────────────────┘
```

The Flask application communicates with the separate TensorFlow inference process through an internal endpoint protected by `BRFSS_INFERENCE_TOKEN`. The inference service is intended to listen only on `127.0.0.1:5051`; the public web application listens on the hosting platform's assigned port.

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python 3.12, Flask |
| Deep learning | TensorFlow, Keras |
| Machine learning / preprocessing | scikit-learn, pandas, NumPy, joblib |
| Conversational AI | Google Gemini API (`google-genai`) |
| Database | SQLite |
| Application server | Gunicorn |
| Deployment | Docker, Railway |
| Research data | NHIS 2024, BRFSS 2024 |

## 🚀 Live Demo

**Open HealthBridge:** https://healthbridge-careai-production.up.railway.app/

The public homepage has been reported accessible. Full cloud inference, authentication persistence, and all CareAI workflows should be tested on the live deployment before being treated as verified. External API quotas, hosting resources, and browser/device capabilities can affect availability.

## 💻 Local Development

### Prerequisites

- Windows, macOS, or Linux
- Python **3.12**
- Git
- The project repository
- Required model and preprocessing artifacts
- API credentials for features that require external services

### Clone the repository

```bash
git clone https://github.com/nehalskrish1g-arch/Health_Bridge.git
cd Health_Bridge
```

### Configure environment variables

Create a local `.env` file based on `.env.example` and provide your own values. Never commit `.env` or paste secret values into issue reports.

The application uses configuration values such as:

| Variable | Purpose |
|---|---|
| `FLASK_ENV` | Flask environment; use `production` for deployment. |
| `FLASK_SECRET_KEY` | Secret used by Flask for session/security functionality. Use a strong, unique value. |
| `BRFSS_INFERENCE_TOKEN` | Shared secret protecting internal Flask-to-inference communication. |
| `BRFSS_INFERENCE_URL` | Internal TensorFlow inference endpoint. |
| `AUTH_DB_PATH` | Path to the SQLite authentication database. |
| `GEMINI_API_KEY` | Google AI Studio API key for Gemini-backed CareAI functionality. |
| `GEMINI_MODEL` | Gemini model identifier configured for the application. |

Example values for local development only:

```env
FLASK_ENV=development
FLASK_SECRET_KEY=replace-with-a-long-random-secret
BRFSS_INFERENCE_TOKEN=replace-with-a-separate-random-token
BRFSS_INFERENCE_URL=http://127.0.0.1:5051/internal/predict
AUTH_DB_PATH=instance/healthbridge_auth.db
GEMINI_API_KEY=your-google-ai-studio-key
GEMINI_MODEL=your-configured-gemini-model
```

Do not use these placeholders as production secrets. Keep the inference token and Flask secret separate. Do not expose the Gemini API key in frontend JavaScript.

### Run the existing local environment

The documented local development command is:

```powershell
.\.venv\Scripts\python.exe launch_dev.py
```

Then open:

```text
http://127.0.0.1:5000
```

Use `launch_dev.py` rather than starting `app.py` directly: the launcher is configured to coordinate the Flask application and the separate BRFSS inference service.

> A fresh-environment installation sequence is not fully documented in the project report. Use the repository's current dependency files and setup instructions, and verify the required Python environments before running the launcher.

## 🚂 Deployment — Railway

The repository includes Docker deployment configuration. The documented Railway deployment uses the repository's Dockerfile.

High-level deployment steps:

1. Sign in to Railway with GitHub.
2. Create a project and deploy the `main` branch of this repository.
3. Confirm Railway detects and builds the root-level `Dockerfile`.
4. Add the required environment variables in the service's **Variables** tab.
5. Attach a persistent volume for the SQLite database.
6. Set the volume mount path to `/app/instance`.
7. Set `AUTH_DB_PATH` to `/app/instance/healthbridge_auth.db`.
8. Configure the health-check path as `/healthz`.
9. Deploy and inspect the build and runtime logs.
10. Test the homepage, authentication, BRFSS inference, and CareAI workflows independently.

Railway injects the public service port through the `PORT` environment variable. Do not hardcode a public port. The internal TensorFlow service uses its separate loopback address and port.

**Storage and permissions:** Ensure the application process can write to the mounted volume. Validate this from deployment logs and a real database write/read test. Do not assume that a successful image build proves the database is writable.

Official documentation: [Railway](https://docs.railway.com/).

## 🧪 Testing & Verification

The project report records the following **local** test results:

| Test suite | Reported result |
|---|---:|
| Main backend and frontend tests | **122 / 122 passed** |
| TensorFlow inference tests | **13 / 13 passed** |
| JavaScript syntax check | **Passed** |
| Desktop and mobile layout checks | **Passed locally** |

These are reported local results, not independent cloud test results. Re-run the tests against the current code before relying on them.

Recommended deployment smoke tests:

- [ ] Homepage loads over HTTPS.
- [ ] Registration and login work.
- [ ] SQLite records persist after a service restart.
- [ ] A valid BRFSS request reaches the TensorFlow service.
- [ ] Invalid input is rejected safely.
- [ ] The result displays the research-score disclaimer.
- [ ] CareAI explains the supplied research context.
- [ ] Emergency red-flag handling works independently of Gemini.
- [ ] English, Tamil, Telugu, and Hindi text interactions are checked.
- [ ] Voice features are checked on supported browsers/devices.
- [ ] Mobile layout is usable.
- [ ] No API keys, tokens, or personal information appear in logs or screenshots.

## ⚕️ Safety, Ethics & Limitations

HealthBridge is not a medical device or a clinical decision-support system.

- It does **not** diagnose cancer or estimate an individual's future cancer risk.
- The BRFSS score is not a calibrated probability and does not confirm an individual's screening history.
- The NHIS component studies self-reported cancer history; it does not predict new cancer cases.
- The surveys are cross-sectional and cannot establish causal relationships.
- CareAI provides general educational information, not diagnosis, prescriptions, or treatment decisions.
- Users should consult qualified healthcare professionals for personal medical concerns.
- Emergency warning signs require appropriate urgent professional care; an AI response must not delay it.
- Regional-language medical content requires qualified translation and clinical review.
- The prototype requires further privacy, security, fairness, usability, clinical, and regulatory evaluation before use beyond an academic demonstration.

## 🔮 Future Improvements

- Independent clinical review of health education and screening content.
- Professional review of Tamil, Telugu, and Hindi medical translations.
- Model calibration and additional external validation.
- Fairness and subgroup-performance evaluation.
- Cloud inference, latency, uptime, and persistence testing.
- Improved accessibility and device-specific voice support.
- User feedback studies with informed consent.
- Stronger production security, monitoring, and operational controls.

## 👥 Project Team

Developed as a **Deep Learning (CDS301), Semester V, 2026–27 academic project** at the School of Computing and Data Science, Sai University.

The project report describes shared work across project planning, dataset preparation, model development and evaluation, frontend/backend integration, testing, deployment, and documentation. Team members should verify the final contribution statement before submission.

## 📚 References & Data Sources

1. **CDC / NCHS — National Health Interview Survey (NHIS):** https://www.cdc.gov/nchs/nhis/
2. **CDC — Behavioral Risk Factor Surveillance System (BRFSS):** https://www.cdc.gov/brfss/
3. **US Preventive Services Task Force — Colorectal Cancer: Screening:** https://www.uspreventiveservicestaskforce.org/
4. **TensorFlow:** https://www.tensorflow.org/
5. **Flask:** https://flask.palletsprojects.com/
6. **scikit-learn:** https://scikit-learn.org/
7. **Google Gemini API:** https://ai.google.dev/

Dataset definitions, preprocessing, model evaluation, and project-specific results are described in the accompanying HealthBridge project reports.

---

<div align="center">

**HealthBridge — Making health research easier to explore and understand.**

*Built for academic research, health awareness, and multilingual education.*

</div>
