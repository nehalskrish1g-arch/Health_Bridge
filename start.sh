#!/usr/bin/env bash
set -euo pipefail

export FLASK_ENV="${FLASK_ENV:-production}"
export BRFSS_INFERENCE_URL="${BRFSS_INFERENCE_URL:-http://127.0.0.1:5051/internal/predict}"
export AUTH_DB_PATH="${AUTH_DB_PATH:-/app/instance/healthbridge_auth.db}"

if [ "${FLASK_ENV}" = "production" ]; then
  if [ -z "${FLASK_SECRET_KEY:-}" ]; then
    echo "ERROR: FLASK_SECRET_KEY must be set in production." >&2
    exit 1
  fi
  if [ -z "${BRFSS_INFERENCE_TOKEN:-}" ]; then
    echo "ERROR: BRFSS_INFERENCE_TOKEN must be set in production." >&2
    exit 1
  fi
fi

mkdir -p "$(dirname "${AUTH_DB_PATH}")"

# Start isolated TensorFlow BRFSS inference service strictly on 127.0.0.1:5051
python -m services.brfss_inference_service &
TF_PID=$!

cleanup() {
  if kill -0 "${TF_PID}" 2>/dev/null; then
    kill "${TF_PID}" 2>/dev/null || true
    wait "${TF_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# Wait for 127.0.0.1:5051 to accept connections (max 30s)
python - <<'PY'
import socket, sys, time
deadline = time.monotonic() + 30.0
while time.monotonic() < deadline:
    try:
        with socket.create_connection(("127.0.0.1", 5051), timeout=1.0):
            sys.exit(0)
    except OSError:
        time.sleep(0.3)
print("ERROR: BRFSS inference service did not become ready on 127.0.0.1:5051", file=sys.stderr)
sys.exit(1)
PY

if ! kill -0 "${TF_PID}" 2>/dev/null; then
  echo "ERROR: BRFSS inference service exited unexpectedly." >&2
  exit 1
fi

# Start Flask app with Gunicorn bound to Render-provided PORT
exec gunicorn \
  --bind "0.0.0.0:${PORT:-10000}" \
  --workers 1 \
  --threads 4 \
  --timeout 60 \
  --access-logfile - \
  --error-logfile - \
  app:app
