# HealthBridge Production Container (Flask + Isolated Loopback TensorFlow BRFSS Service)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    TF_ENABLE_ONEDNN_OPTS=0 \
    FLASK_ENV=production \
    PORT=10000

WORKDIR /app

# Install runtime Python dependencies (Flask app + Linux TensorFlow CPU)
COPY requirements.txt requirements-tf.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements.txt \
    && pip install -r requirements-tf.txt

# Copy application source, templates, static assets, and required runtime ML artifacts only
COPY app.py config.py start.sh ./
COPY services ./services
COPY templates ./templates
COPY static ./static
COPY model/BRFSS_DL/selected_mlp_model.keras model/BRFSS_DL/selected_model_config.json ./model/BRFSS_DL/
COPY datasets/BRFSS/processed/brfss_preprocessor.joblib ./datasets/BRFSS/processed/

# Ensure instance directory exists for SQLite persistent disk mount and normalize line endings
RUN sed -i 's/\r$//' /app/start.sh \
    && chmod +x /app/start.sh \
    && mkdir -p /app/instance \
    && useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 10000

CMD ["./start.sh"]
