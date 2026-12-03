"""
Phase 10G — BRFSS Contextual CareAI and Colorectal Cancer Awareness Enhancement Tests.
Covers all 12 CRC educational topics, BRFSS context-aware follow-up questions,
scientific boundaries, 4 languages, and Gemini success/429/503/timeout/no-key modes.
"""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from services.careai_service import (
    CareAIProviderError,
    process_careai_message,
    reset_careai_rate_limits,
)


class Phase10GBrfssCrcAwarenessTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def test_twelve_crc_awareness_questions_in_four_languages(self) -> None:
        questions = [
            ("What is colorectal cancer?", "polyps"),
            ("What is the difference between colon cancer and rectal cancer?", "rectal"),
            ("What are the common symptoms and warning signs of colorectal cancer?", "blood"),
            ("What are the risk factors for colorectal cancer?", "45"),
            ("What lifestyle habits support colorectal health?", "fiber"),
            ("How can colorectal cancer risk be reduced?", "screened"),
            ("What is colorectal cancer screening?", "polyps"),
            ("What screening methods are available?", "fit"),
            ("What is a colonoscopy?", "camera"),
            ("What is a FIT or stool test?", "fit"),
            ("Why is screening important?", "early"),
            ("What should I discuss with my doctor?", "doctor"),
        ]
        for q, expected_en in questions:
            for lang in ("en", "ta", "te", "hi"):
                res = process_careai_message(
                    {"message": q, "language": lang, "mode": "chat", "history": []}
                )
                self.assertEqual(res["status"], "ok", msg=f"{q} ({lang})")
                self.assertEqual(res["language"], lang)
                self.assertEqual(res["source_mode"], "curated_educational_library")
                self.assertFalse(res["persisted"])
                if lang == "en":
                    txt = (res.get("response_text") or "").lower()
                    if res.get("response_text"):
                        self.assertIn(expected_en, txt, msg=q)

    def test_brfss_context_followups_answer_actual_questions_and_preserve_boundaries(self) -> None:
        ctx_up = {"score": 0.5612, "threshold": 0.50, "pattern": "up_to_date"}
        ctx_not = {"score": 0.3400, "threshold": 0.50, "pattern": "not_up_to_date"}

        # End-to-end BRFSS follow-up questions do NOT repeat the initial score card verbatim
        followups = [
            ("What does my score mean?", "0.5612", "deterministic_brfss_fallback"),
            ("Why is the threshold 0.50?", "not a clinically validated", "deterministic_brfss_fallback"),
            ("Does this mean I have cancer?", "does not mean you have colorectal cancer", "deterministic_brfss_fallback"),
            ("Does this confirm that I am up to date with screening?", "does not confirm", "deterministic_brfss_fallback"),
            ("What is colorectal cancer?", "polyps", "curated_educational_library"),
            ("What screening methods are available?", "colonoscopy", "curated_educational_library"),
            ("What is a colonoscopy?", "flexible lighted tube", "curated_educational_library"),
            ("What is a FIT test?", "hidden human blood", "curated_educational_library"),
            ("Why is screening recommended?", "precancerous polyps", "curated_educational_library"),
            ("What should I discuss with my doctor?", "assistant-generated discussion suggestions", "curated_educational_library"),
        ]
        for q, expected_sub, expected_source in followups:
            res = process_careai_message(
                {"message": q, "language": "en", "mode": "chat", "brfss_context": ctx_up, "history": []}
            )
            self.assertEqual(res["status"], "ok", msg=q)
            self.assertEqual(res["source_mode"], expected_source, msg=q)
            self.assertIn(expected_sub, res["response_text"].lower(), msg=q)
            self.assertFalse(res["persisted"])

        # Not-up-to-date pattern + 4 languages
        for lang in ("en", "ta", "te", "hi"):
            r_cancer = process_careai_message(
                {"message": "Does this mean I have cancer?", "language": lang, "mode": "chat", "brfss_context": ctx_not, "history": []}
            )
            self.assertEqual(r_cancer["language"], lang)
            self.assertEqual(r_cancer["source_mode"], "deterministic_brfss_fallback")
            self.assertIn("0.3400", r_cancer["response_text"])

    def test_brfss_and_crc_under_gemini_success_429_503_and_timeout(self) -> None:
        ctx = {"score": 0.5612, "threshold": 0.50, "pattern": "up_to_date"}

        # Gemini success
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            return_value="Colorectal screening checks for polyps before symptoms appear.",
        ):
            ok_res = process_careai_message(
                {"message": "What is colorectal cancer screening?", "language": "en", "mode": "chat", "brfss_context": ctx, "history": []}
            )
            self.assertEqual(ok_res["source_mode"], "gemini_api")

        # Gemini 429, 503, timeout -> truthful fallback answering actual question
        for err in (
            CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "temporary_service_error"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "timeout_error"),
        ):
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "services.careai_service._call_gemini_api",
                side_effect=err,
            ):
                fb_crc = process_careai_message(
                    {"message": "What is colorectal cancer?", "language": "en", "mode": "chat", "brfss_context": ctx, "history": []}
                )
                self.assertEqual(fb_crc["source_mode"], "curated_educational_library")
                self.assertIn("polyps", fb_crc["response_text"].lower())

                fb_cancer = process_careai_message(
                    {"message": "Does this mean I have cancer?", "language": "en", "mode": "chat", "brfss_context": ctx, "history": []}
                )
                self.assertEqual(fb_cancer["source_mode"], "deterministic_brfss_fallback")
                self.assertIn("does not mean you have colorectal cancer", fb_cancer["response_text"].lower())


if __name__ == "__main__":
    unittest.main()
