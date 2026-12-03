"""
Tests for Phase 10G — Gemini API Failure Diagnosis, Cooldown/Fallback,
Doctor Checklist Independence, and Friendly Error Handling (No Raw Provider Leaks).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import types as py_types
import unittest
from unittest.mock import MagicMock, patch

from app import create_app
from services.careai_service import (
    CareAIProviderError,
    _call_gemini_api,
    _is_model_in_cooldown,
    process_careai_message,
    reset_careai_rate_limits,
    reset_gemini_model_cooldowns,
)

ROOT = Path(__file__).resolve().parent.parent


class TestPhase10GGeminiReliabilityAndFallback(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        reset_gemini_model_cooldowns()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        reset_gemini_model_cooldowns()

    def test_model_fallback_from_429_primary_to_available_secondary_and_cooldown(self) -> None:
        seen_models: list[str] = []

        def fake_generate(model: str, contents, config):
            seen_models.append(model)
            if model == "gemini-3.8-flash":
                raise RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")
            return py_types.SimpleNamespace(text="Hydration and rest can support general comfort.")

        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = fake_generate

        with patch("google.genai.Client", return_value=fake_client):
            out1 = _call_gemini_api("Tell me about hydration", "en", "test-key", "gemini-3.8-flash")
            self.assertIn("Hydration", out1)
            self.assertEqual(seen_models, ["gemini-3.8-flash", "gemini-3.5-flash-lite"])
            self.assertTrue(_is_model_in_cooldown("gemini-3.8-flash"))

            # Second call skips cooled-down gemini-3.8-flash and goes straight to gemini-3.5-flash-lite
            seen_models.clear()
            out2 = _call_gemini_api("Tell me about sleep", "en", "test-key", "gemini-3.8-flash")
            self.assertIn("Hydration", out2)
            self.assertEqual(seen_models, ["gemini-3.5-flash-lite"])

            # Recovery after cooldown reset resumes primary model
            reset_gemini_model_cooldowns()
            self.assertFalse(_is_model_in_cooldown("gemini-3.8-flash"))

    def test_authentication_error_fails_fast_without_trying_other_models(self) -> None:
        seen_models: list[str] = []

        def fake_generate(model: str, contents, config):
            seen_models.append(model)
            raise RuntimeError("401 UNAUTHENTICATED API_KEY_INVALID")

        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = fake_generate

        with patch("google.genai.Client", return_value=fake_client):
            with self.assertRaises(CareAIProviderError) as ctx:
                _call_gemini_api("Hello?", "en", "bad-key", "gemini-3.8-flash")
            self.assertEqual(ctx.exception.category, "authentication_error")
            self.assertEqual(seen_models, ["gemini-3.8-flash"])

    def test_empty_response_falls_back_to_next_model_then_raises_sanitized_503(self) -> None:
        fake_client = MagicMock()
        fake_client.models.generate_content.return_value = py_types.SimpleNamespace(text="   ")

        with patch("google.genai.Client", return_value=fake_client):
            with self.assertRaises(CareAIProviderError) as ctx:
                _call_gemini_api("Random query", "en", "test-key", "gemini-3.8-flash")
            self.assertEqual(ctx.exception.status_code, 503)
            self.assertEqual(ctx.exception.category, "empty_response")

    def test_doctor_checklist_works_without_gemini_and_under_429(self) -> None:
        # 1. No API key
        res_nokey = process_careai_message(
            {"message": "What should I discuss with my doctor?", "language": "en", "mode": "chat", "history": []}
        )
        self.assertEqual(res_nokey["status"], "ok")
        self.assertEqual(res_nokey["response_key"], "careai.resp_topic_doctor")

        # 2. API key configured + Gemini 429 -> still works without calling Gemini!
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            side_effect=AssertionError("Should not call Gemini for static doctor checklist"),
        ):
            res_429 = process_careai_message(
                {"message": "What should I discuss with my doctor?", "language": "ta", "mode": "chat", "history": []}
            )
            self.assertEqual(res_429["status"], "ok")
            self.assertEqual(res_429["response_key"], "careai.resp_topic_doctor")

    def test_no_raw_provider_or_quota_errors_in_frontend_js_or_i18n(self) -> None:
        js = (ROOT / "static" / "js" / "care_ai.js").read_text(encoding="utf-8")
        forbidden_ui_phrases = (
            "AI provider has reached its temporary quota limit",
            "RESOURCE_EXHAUSTED",
            "API_KEY_INVALID",
            "quota_exceeded_raw",
        )
        for phrase in forbidden_ui_phrases:
            self.assertNotIn(phrase, js)

        for lang in ("en", "ta", "te", "hi"):
            data = json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertNotIn("AI provider", data["careai"]["err_quota_exceeded"])
            self.assertNotIn("quota limit", data["careai"]["err_quota_exceeded"].lower())
            self.assertNotIn("AI प्रदाता", data["careai"]["err_quota_exceeded"])
            self.assertNotIn("AI ప్రొవైడర్", data["careai"]["err_quota_exceeded"])
            self.assertNotIn("AI வழங்குநர்", data["careai"]["err_quota_exceeded"])

        en_data = json.loads((ROOT / "static" / "i18n" / "en.json").read_text(encoding="utf-8"))
        self.assertEqual(
            en_data["careai"]["err_quota_exceeded"],
            "I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while.",
        )


if __name__ == "__main__":
    unittest.main()
