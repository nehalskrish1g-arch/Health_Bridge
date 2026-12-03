"""
Phase 10G — Section 6A: CareAI Symptom-Specific Self-Care, Precautions and Prevention Tests.
Covers all 11 symptom categories, 4 full multi-turn conversations, 4 languages,
natural phrasings, topic switching, safety boundaries, and Gemini-independent fallback.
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


class Phase10GSection6AGuidanceTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def _run_chat(self, turns: list[str], lang: str = "en") -> list[dict]:
        history: list[dict[str, str]] = []
        outputs: list[dict] = []
        for msg in turns:
            res = process_careai_message(
                {"message": msg, "language": lang, "mode": "chat", "history": list(history)}
            )
            outputs.append(res)
            history.append({"role": "user", "text": msg})
            history.append({"role": "assistant", "text": res.get("response_text", "")})
        return outputs

    def test_cold_and_cough_full_conversation_relief_and_prevention(self) -> None:
        out = self._run_chat(
            [
                "I have a cold and cough.",
                "Since 2 days.",
                "Dry cough.",
                "No fever.",
                "What should I do for some relief?",
                "How can I prevent it from spreading?",
            ]
        )
        relief = out[4]["response_text"].lower()
        self.assertIn("what you can do now", relief)
        self.assertIn("warm shower", relief)
        self.assertIn("what to avoid", relief)
        self.assertNotIn("bowl", relief)

        spread = out[5]["response_text"].lower()
        self.assertIn("precautions and prevention", spread)
        self.assertIn("wash hands", spread)
        self.assertIn("elderly", spread)

    def test_dizziness_full_conversation_and_self_care(self) -> None:
        out = self._run_chat(
            [
                "I feel dizzy.",
                "For the past hour.",
                "It comes and goes.",
                "No.",
                "No.",
                "What should I avoid?",
            ]
        )
        avoid = out[5]["response_text"].lower()
        self.assertIn("driving", avoid)
        self.assertIn("heights", avoid)
        self.assertIn("fainting", avoid)

    def test_fever_and_digestive_full_conversations(self) -> None:
        fever_out = self._run_chat(
            [
                "I have a fever.",
                "Since yesterday.",
                "101 F.",
                "What should I do for some relief?",
            ]
        )
        f_rel = fever_out[3]["response_text"].lower()
        self.assertIn("fluid", f_rel)
        self.assertIn("stiff neck", f_rel)

        dig_out = self._run_chat(
            [
                "I have stomach pain.",
                "Since morning.",
                "Yes, drinking water normally.",
                "No.",
                "How can I feel better?",
            ]
        )
        d_rel = dig_out[4]["response_text"].lower()
        self.assertIn("small, simple", d_rel)
        self.assertIn("dehydration", d_rel)

    def test_all_eleven_categories_guidance_in_four_languages(self) -> None:
        samples = {
            "cold_cough": "I have a cold and cough.",
            "dizziness": "I feel dizzy.",
            "fever": "I have a fever.",
            "headache": "I have a headache.",
            "sore_throat": "I have a sore throat.",
            "digestive": "I have stomach pain.",
            "fatigue": "I feel extreme fatigue.",
            "skin": "I have an itchy skin rash.",
            "musculoskeletal": "I have back pain.",
            "swelling": "I have ankle swelling.",
            "respiratory": "I have chest congestion.",
        }
        for topic, sym_msg in samples.items():
            for lang in ("en", "ta", "te", "hi"):
                hist = [
                    {"role": "user", "text": sym_msg},
                    {"role": "assistant", "text": "How long has this been going on?"},
                ]
                res_rel = process_careai_message(
                    {"message": "What should I do for some relief?", "language": lang, "mode": "chat", "history": hist}
                )
                res_pre = process_careai_message(
                    {"message": "What precautions should I take?", "language": lang, "mode": "chat", "history": hist}
                )
                self.assertEqual(res_rel["language"], lang, msg=topic)
                self.assertEqual(res_pre["language"], lang, msg=topic)
                self.assertFalse(res_rel["persisted"])
                self.assertGreater(len(res_rel["response_text"]), 40, msg=f"{topic}/{lang}")
                self.assertGreater(len(res_pre["response_text"]), 40, msg=f"{topic}/{lang}")
                self.assertNotIn("hot water bowl", res_rel["response_text"].lower())

    def test_natural_phrasings_clarification_topic_switch_and_gemini_fallbacks(self) -> None:
        # Missing topic -> clarification rather than guessing
        clar = process_careai_message(
            {"message": "What should I do for some relief?", "language": "en", "mode": "chat", "history": []}
        )
        self.assertEqual(clar["response_key"], "careai.interactive_clarification")

        # "Can I go outside?" / "Is there anything I should watch out for?" on dizziness
        h_dizzy = [
            {"role": "user", "text": "I feel dizzy."},
            {"role": "assistant", "text": "When did the dizziness start?"},
        ]
        out_watch = process_careai_message(
            {"message": "Is there anything I should watch out for?", "language": "en", "mode": "chat", "history": h_dizzy}
        )
        self.assertIn("fainting", out_watch["response_text"].lower())

        # Topic switch from dizziness to skin rash does not leak dizziness driving advice into skin precautions
        h_switch = h_dizzy + [
            {"role": "user", "text": "Actually I have an itchy skin rash now."},
            {"role": "assistant", "text": "When did the rash first appear?"},
        ]
        skin_pre = process_careai_message(
            {"message": "What precautions should I take?", "language": "en", "mode": "chat", "history": h_switch}
        )
        self.assertIn("scratching", skin_pre["response_text"].lower())
        self.assertNotIn("driving", skin_pre["response_text"].lower())

        # Gemini 429, 503, timeout fallback for relief guidance
        for err in (
            CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "temporary_service_error"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "timeout_error"),
        ):
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "services.careai_service._call_gemini_api",
                side_effect=err,
            ):
                fb = process_careai_message(
                    {"message": "What should I do for some relief?", "language": "en", "mode": "chat", "history": h_dizzy}
                )
                self.assertEqual(fb["status"], "ok")
                self.assertEqual(fb["source_mode"], "curated_educational_library")
                self.assertIn("sit or lie down", fb["response_text"].lower())

        # Unsupported open-ended question still raises CareAIProviderError under 429
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            side_effect=CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
        ):
            with self.assertRaises(CareAIProviderError):
                process_careai_message(
                    {"message": "Explain the history of penicillin discovery in detail.", "language": "en", "mode": "chat", "history": []}
                )


if __name__ == "__main__":
    unittest.main()
