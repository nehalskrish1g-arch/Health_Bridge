"""
Deployment readiness tests for HealthBridge (Phase 1 GitHub & Render preparation).
Verifies /healthz, ProductionConfig env var enforcement, runtime artifacts,
and Docker/Render/gitignore safety without modifying datasets or secrets.
"""
from __future__ import annotations

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from app import create_app
from config import ProductionConfig
from services.brfss_research_explorer_service import (
    load_brfss_preprocessor,
    resolve_preprocessor_path,
    transform_brfss_features,
)

ROOT = Path(__file__).resolve().parent.parent


class TestDeploymentReadiness(unittest.TestCase):
    def test_healthz_endpoint_returns_200_ok(self) -> None:
        app = create_app("testing")
        res = app.test_client().get("/healthz")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json(), {"status": "ok"})

    def test_production_config_requires_flask_secret_and_brfss_token(self) -> None:
        with patch.dict(os.environ, {"FLASK_SECRET_KEY": "", "BRFSS_INFERENCE_TOKEN": ""}, clear=False):
            with self.assertRaises(RuntimeError):
                ProductionConfig()

        with patch.dict(os.environ, {"FLASK_SECRET_KEY": "prod-secret", "BRFSS_INFERENCE_TOKEN": ""}, clear=False):
            with self.assertRaises(RuntimeError):
                ProductionConfig()

        with patch.dict(
            os.environ,
            {"FLASK_SECRET_KEY": "prod-secret", "BRFSS_INFERENCE_TOKEN": "prod-token"},
            clear=False,
        ):
            cfg = ProductionConfig()
            self.assertEqual(cfg.SECRET_KEY, "prod-secret")
            self.assertEqual(cfg.BRFSS_INFERENCE_TOKEN, "prod-token")
            self.assertTrue(cfg.IS_PRODUCTION)
            self.assertTrue(cfg.SESSION_COOKIE_SECURE)

    def test_runtime_ml_artifacts_exist_and_preprocessor_transforms(self) -> None:
        keras_path = ROOT / "model" / "BRFSS_DL" / "selected_mlp_model.keras"
        cfg_path = ROOT / "model" / "BRFSS_DL" / "selected_model_config.json"
        prep_path = resolve_preprocessor_path()

        self.assertTrue(keras_path.is_file())
        self.assertTrue(cfg_path.is_file())
        self.assertTrue(prep_path.is_file())

        proc = load_brfss_preprocessor(prep_path)
        feats = transform_brfss_features(
            {"_AGE80": 55, "_SEX": 1, "_BMI5CAT": 3, "_SMOKER3": 4, "DIABETES": 0, "EXERCISE": 1},
            preprocessor=proc,
        )
        self.assertEqual(len(feats), 13)

    def test_deployment_files_present_and_free_of_secrets(self) -> None:
        required_files = (
            "Dockerfile",
            ".dockerignore",
            "start.sh",
            "render.yaml",
            ".env.example",
            "requirements.txt",
            "requirements-tf.txt",
            "DEPLOYMENT.md",
            ".gitignore",
        )
        for rel in required_files:
            self.assertTrue((ROOT / rel).is_file(), f"Missing {rel}")

        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("selected_mlp_model.keras", dockerfile)
        self.assertIn("brfss_preprocessor.joblib", dockerfile)
        self.assertNotIn("COPY .env ", dockerfile)

        start_sh = (ROOT / "start.sh").read_text(encoding="utf-8")
        self.assertIn("BRFSS_INFERENCE_TOKEN", start_sh)
        self.assertNotIn("BRFSS_INTERNAL_TOKEN", start_sh)
        self.assertIn("services.brfss_inference_service", start_sh)
        self.assertIn("gunicorn", start_sh)
        self.assertNotIn("\r\n", start_sh)  # Must be LF for Linux

        render_yaml = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("healthCheckPath: /healthz", render_yaml)
        self.assertIn("BRFSS_INFERENCE_TOKEN", render_yaml)

        env_ex = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertNotIn("AIza", env_ex)
        self.assertNotIn("re_", env_ex)


if __name__ == "__main__":
    unittest.main()
