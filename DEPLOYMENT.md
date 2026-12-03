# HealthBridge Deployment Guide (GitHub + Render)

## 1. Architecture Overview
HealthBridge deploys as a single Linux Docker web service on Render (`Dockerfile` + `start.sh`):
- **Isolated BRFSS TensorFlow Service (`services/brfss_inference_service.py`):** Binds strictly to `127.0.0.1:5051`, loads `model/BRFSS_DL/selected_mlp_model.keras` (`76.13 KB`) once at startup, and authenticates internal requests via `X-Internal-Auth` (`BRFSS_INFERENCE_TOKEN`).
- **Flask Web Application (`app.py` via `gunicorn`):** Binds to `0.0.0.0:$PORT`, loads `datasets/BRFSS/processed/brfss_preprocessor.joblib` (`3.15 KB`), serves CareAI (with `google-genai` + local NLU/fallback), NHIS/BRFSS research pages, OpenStreetMap pharmacy discovery, and authentication/opt-in chat history (`AUTH_DB_PATH`).
- **Health Check:** `GET /healthz` returns `200 {"status": "ok"}`.

## 2. Required Render Environment Variables
Set these in Render Dashboard (or via `render.yaml` Blueprint):
- `FLASK_ENV=production`
- `FLASK_SECRET_KEY` (auto-generated in `render.yaml`)
- `BRFSS_INFERENCE_TOKEN` (auto-generated in `render.yaml`)
- `BRFSS_INFERENCE_URL=http://127.0.0.1:5051/internal/predict`
- `AUTH_DB_PATH=/app/instance/healthbridge_auth.db`
- `GEMINI_API_KEY` (secret, set manually in Render Dashboard)
- `GEMINI_MODEL=gemini-3.8-flash` (automatically falls back to `gemini-3.5-flash-lite` on `429`)

## 3. Persistent Storage (SQLite vs. PostgreSQL)
- Authentication accounts and opt-in CareAI conversation history are stored in SQLite (`AUTH_DB_PATH`).
- `render.yaml` configures a **1 GB Render Persistent Disk** mounted at `/app/instance` (`--workers 1 --threads 4` in `start.sh` prevents multi-worker SQLite write contention).
- If horizontal scaling (`>1` instance) is ever required in the future, migrate `auth_service.py` / `careai_history_service.py` to PostgreSQL.

## 4. Pushing to GitHub (Manual Approval Required)
Verify `git status` and tracked file sizes before pushing:
```powershell
git init
git branch -M main
git remote add origin https://github.com/nehalskrish1g-arch/Health_Bridge.git
git status
git add .
git commit -m "Prepare HealthBridge for Render Docker deployment"
# Inspect remote first if it already has commits:
# git fetch origin
git push -u origin main
```
