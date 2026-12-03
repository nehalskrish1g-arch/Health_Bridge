"""
Phase 10G — CareAI Context-Aware Conversation Intelligence Correction Regression Tests.
Covers structured session-only state, multi-fact NLU, negative/unknown answers,
symptom-specific follow-ups, topic switching, safety escalation, Gemini/fallback,
4-language support, and zero persistence.
"""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from app import create_app
from services.careai_conversation_engine import (
    build_conversation_state,
    build_interactive_symptom_response,
    summarize_state_for_prompt,
)
from services.careai_service import process_careai_message, reset_careai_rate_limits


class Phase10GContextAwareConversationTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def test_exact_dizziness_regression_conversation(self) -> None:
        history: list[dict[str, str]] = []
        turns = [
            "i am nehal",
            "not that good, i feel a bit dizzy",
            "past 1 hr where i didnt get enough sleep yesterday",
            "no thing like that",
            "no",
            "no",
        ]
        replies: list[str] = []
        for msg in turns:
            res = process_careai_message(
                {"message": msg, "language": "en", "mode": "chat", "history": list(history)}
            )
            self.assertEqual(res["status"], "ok")
            self.assertFalse(res["persisted"])
            reply = res["response_text"]
            replies.append(reply)
            history.append({"role": "user", "text": msg})
            history.append({"role": "assistant", "text": reply})

        # 1. Greeting uses Nehal naturally
        self.assertIn("Nehal", replies[0])
        # 2. Dizziness recognised; no generic respiratory/skin/ulcer dump
        self.assertIn("dizziness", replies[1].lower())
        for bad_phrase in ("mouth ulcer", "insect bite", "sore throat", "body aches"):
            self.assertNotIn(bad_phrase, replies[1].lower())
        # 3. Duration (~1 hour) and sleep context extracted without claiming sleep caused dizziness
        self.assertIn("approximately 1 hour", replies[2].lower())
        self.assertIn("insufficient sleep", replies[2].lower())
        self.assertNotIn("caused by", replies[2].lower())
        # 4. "no thing like that" advances without repeating the exact previous question
        self.assertNotEqual(replies[2], replies[3])
        self.assertNotIn("body aches, cough, or sore throat", replies[3].lower())
        # 5. Subsequent negative answers advance to warning signs and then final guidance
        self.assertIn("warning signs", replies[4].lower())
        self.assertIn("thank you for confirming you do not have urgent warning signs", replies[5].lower())

    def test_nlu_answers_unknown_intermittent_improving_worsening_correction(self) -> None:
        # "It comes and goes"
        h1 = [
            {"role": "user", "text": "I feel dizzy"},
            {"role": "assistant", "text": "Is the dizziness continuous, or does it come and go?"},
        ]
        st_int = build_conversation_state(h1, "It comes and goes")
        self.assertEqual(st_int.pattern, "intermittent")
        self.assertEqual(st_int.trajectory, "intermittent")

        # "I don't know" marks asked slot as unknown and does not repeat it
        h2 = [
            {"role": "user", "text": "I feel dizzy"},
            {"role": "assistant", "text": "When did the dizziness start, or how long has it been going on?"},
        ]
        st_unk = build_conversation_state(h2, "I don't know")
        self.assertEqual(st_unk.duration, "unknown")
        self.assertNotIn("duration", st_unk.missing_slots)

        # Improvement & "I feel fine now" closes symptom interview
        st_imp = build_conversation_state(h1, "I feel better now")
        self.assertEqual(st_imp.trajectory, "improving")
        res_fine = process_careai_message(
            {"message": "I feel fine now", "language": "en", "mode": "chat", "history": h1}
        )
        self.assertEqual(res_fine["response_key"], "careai.everyday_feeling_fine")

        # Worsening
        res_worse = process_careai_message(
            {"message": "It's getting worse", "language": "en", "mode": "chat", "history": h1}
        )
        self.assertIn("getting worse", res_worse["response_text"].lower())
        self.assertIn("medical evaluation", res_worse["response_text"].lower())

        # Correction of previously supplied duration
        h_corr = [
            {"role": "user", "text": "I feel dizzy since this morning"},
            {"role": "assistant", "text": "Is the dizziness continuous, or does it come and go?"},
        ]
        st_corr = build_conversation_state(h_corr, "Actually it started 2 days ago")
        self.assertEqual(st_corr.duration, "2 days")

    def test_topic_switch_and_new_conversation_clear_state(self) -> None:
        h_dizzy = [
            {"role": "user", "text": "I am Nehal and I feel dizzy since this morning"},
            {"role": "assistant", "text": "Is the dizziness continuous, or does it come and go?"},
        ]
        st_switch = build_conversation_state(h_dizzy, "Actually I have stomach pain now")
        self.assertEqual(st_switch.primary_symptom, "digestive")
        self.assertIsNone(st_switch.duration)  # old dizziness duration does not contaminate stomach pain

        # New conversation (empty history) has clean state
        st_new = build_conversation_state([], "Hello")
        self.assertIsNone(st_new.primary_symptom)
        self.assertIsNone(st_new.preferred_name)
        self.assertEqual(st_new.questions_asked, [])

    def test_all_eleven_symptom_categories_have_specific_followups(self) -> None:
        prompts = {
            "dizziness": "I feel dizzy",
            "fever": "I have a fever",
            "cold_cough": "I have a cold and cough",
            "headache": "I have a headache",
            "sore_throat": "I have a sore throat",
            "digestive": "I have stomach pain",
            "fatigue": "I feel extreme fatigue",
            "skin": "I have an itchy skin rash",
            "musculoskeletal": "I have back pain",
            "swelling": "I have ankle swelling",
            "respiratory": "I have chest congestion",
        }
        for topic, text in prompts.items():
            res = build_interactive_symptom_response(text, "en", provider_configured=False, history=[])
            self.assertIsNotNone(res, msg=f"Expected interactive response for {topic}")
            self.assertIn("?", res["response_text"])

    def test_emergency_overrides_mid_conversation_and_negation_is_safe(self) -> None:
        h = [
            {"role": "user", "text": "I feel dizzy"},
            {"role": "assistant", "text": "Are you experiencing any urgent warning signs such as fainting or chest pain?"},
        ]
        # Affirmative emergency mid-conversation -> emergency escalation
        emerg = process_careai_message(
            {"message": "Yes, I have chest pain", "language": "en", "mode": "chat", "history": h}
        )
        self.assertEqual(emerg["safety_category"], "emergency_escalation")
        self.assertEqual(emerg["response_key"], "careai.resp_emergency")

        # Negated emergency -> NOT escalated
        neg = process_careai_message(
            {"message": "No chest pain or fainting", "language": "en", "mode": "chat", "history": h}
        )
        self.assertNotEqual(neg["safety_category"], "emergency_escalation")

    def test_gemini_success_includes_structured_state_and_fallback_on_429(self) -> None:
        h = [
            {"role": "user", "text": "I feel dizzy"},
            {"role": "assistant", "text": "When did the dizziness start?"},
        ]
        st = build_conversation_state(h, "past 1 hr")
        summary = summarize_state_for_prompt(st)
        self.assertIn("primary_symptom=dizziness", summary)
        self.assertIn("duration=approximately 1 hour", summary)
        self.assertNotIn("Nehal", summary)

        # Gemini success path
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            return_value="I noted your dizziness for about 1 hour. Is it continuous or does it come and go?",
        ) as mock_call:
            res_ok = process_careai_message(
                {"message": "past 1 hr", "language": "en", "mode": "chat", "history": h}
            )
            self.assertEqual(res_ok["source_mode"], "gemini_api")
            self.assertIn("primary_symptom=dizziness", mock_call.call_args.kwargs["conversation_state_summary"])

        # Gemini 429 fallback path -> structured symptom-specific fallback, not fake gemini_api
        from services.careai_service import CareAIProviderError

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            side_effect=CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
        ):
            res_fb = process_careai_message(
                {"message": "past 1 hr", "language": "en", "mode": "chat", "history": h}
            )
            self.assertEqual(res_fb["source_mode"], "curated_educational_library")
            self.assertIn("approximately 1 hour", res_fb["response_text"].lower())

    def test_multilingual_four_languages_and_no_persistence(self) -> None:
        for lang in ("en", "ta", "te", "hi"):
            res = process_careai_message(
                {"message": "I feel dizzy", "language": lang, "mode": "chat", "history": []}
            )
            self.assertEqual(res["language"], lang)
            self.assertFalse(res["persisted"])
            self.assertTrue(len(res["response_text"]) > 15)

    def test_everyday_not_that_good_across_gemini_success_429_503_timeout_and_no_key(self) -> None:
        from services.careai_service import CareAIProviderError

        history = [
            {"role": "user", "text": "i am nehal"},
            {"role": "assistant", "text": "Nice to meet you, Nehal! How are you feeling today?"},
        ]

        # 1. Gemini success
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            return_value="I'm sorry you're not feeling great, Nehal. What symptoms are you having?",
        ):
            ok_res = process_careai_message(
                {"message": "not that good", "language": "en", "mode": "chat", "history": history}
            )
            self.assertEqual(ok_res["source_mode"], "gemini_api")

        # 2. Gemini 429, 503, timeout -> continues conversation cleanly via curated_educational_library
        for err in (
            CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "temporary_service_error"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "timeout_error"),
        ):
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "services.careai_service._call_gemini_api",
                side_effect=err,
            ):
                fb_res = process_careai_message(
                    {"message": "not that good", "language": "en", "mode": "chat", "history": history}
                )
                self.assertEqual(fb_res["status"], "ok")
                self.assertEqual(fb_res["source_mode"], "curated_educational_library")
                self.assertIn("Nehal", fb_res["response_text"])
                self.assertIn("what kind of symptoms", fb_res["response_text"].lower())

        # 3. No API key configured
        no_key_res = process_careai_message(
            {"message": "not that good", "language": "en", "mode": "chat", "history": history}
        )
        self.assertEqual(no_key_res["source_mode"], "curated_educational_library")
        self.assertEqual(no_key_res["response_key"], "careai.everyday_feeling_unwell")

        # 4. Genuinely unsupported open-ended question still raises CareAIProviderError under 429 (preserves Retry)
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api",
            side_effect=CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
        ):
            with self.assertRaises(CareAIProviderError):
                process_careai_message(
                    {"message": "Can you summarize the history of Victorian medicine?", "language": "en", "mode": "chat", "history": []}
                )

    def test_everyday_feeling_variations_negation_symptom_followup_and_four_languages(self) -> None:
        from services.careai_conversation_engine import detect_feeling_state

        # Negation nuance
        self.assertEqual(detect_feeling_state("Not that good."), "unwell")
        self.assertEqual(detect_feeling_state("I'm not feeling well."), "unwell")
        self.assertEqual(detect_feeling_state("I don't feel good."), "unwell")
        self.assertEqual(detect_feeling_state("Still not okay."), "unwell")
        self.assertEqual(detect_feeling_state("I'm doing better."), "improving")
        self.assertEqual(detect_feeling_state("Much better than yesterday."), "improving")
        self.assertEqual(detect_feeling_state("A little better."), "improving")
        self.assertEqual(detect_feeling_state("Feeling worse."), "worsening")
        self.assertEqual(detect_feeling_state("Getting worse."), "worsening")
        self.assertEqual(detect_feeling_state("I'm not feeling worse."), "stable")
        self.assertEqual(detect_feeling_state("I'm fine now."), "recovered")
        self.assertEqual(detect_feeling_state("I'm okay."), "recovered")
        self.assertEqual(detect_feeling_state("I'm feeling normal again."), "recovered")
        self.assertEqual(detect_feeling_state("I don't know."), "uncertain")

        # "I'm tired." and "I feel weak." -> fatigue symptom flow
        for txt in ("I'm tired.", "I feel weak."):
            res_fat = process_careai_message({"message": txt, "language": "en", "mode": "chat", "history": []})
            self.assertEqual(res_fat["response_key"], "careai.interactive_symptom_guidance")
            self.assertIn("fatigue", res_fat["response_text"].lower())

        # Symptom supplied after initially saying "not that good"
        hist = [
            {"role": "user", "text": "i am nehal"},
            {"role": "assistant", "text": "Nice to meet you, Nehal! How are you feeling today?"},
            {"role": "user", "text": "not that good"},
            {"role": "assistant", "text": "I'm sorry to hear you're not feeling well, Nehal. What kind of symptoms or discomfort are you experiencing?"},
        ]
        res_sym = process_careai_message(
            {"message": "i feel a bit dizzy", "language": "en", "mode": "chat", "history": hist}
        )
        self.assertIn("dizziness", res_sym["response_text"].lower())

        # New Conversation resets feeling state
        st_new = build_conversation_state([], "Hello")
        self.assertIsNone(st_new.feeling_state)
        self.assertIsNone(st_new.primary_symptom)

        # All 4 languages for "not that good"
        for lang in ("en", "ta", "te", "hi"):
            res_l = process_careai_message(
                {"message": "not that good", "language": lang, "mode": "chat", "history": []}
            )
            self.assertEqual(res_l["language"], lang)
            self.assertEqual(res_l["response_key"], "careai.everyday_feeling_unwell")
            self.assertFalse(res_l["persisted"])

    def test_short_natural_not_good_and_four_language_equivalents(self) -> None:
        from services.careai_conversation_engine import detect_feeling_state
        from services.careai_service import CareAIProviderError

        unwell_phrases = [
            "not good",
            "I am not good",
            "I'm not feeling good",
            "not feeling well",
            "I don't feel well",
            "feeling bad",
            "I feel bad",
            "I'm unwell",
            "I am sick",
            "not okay",
            "I don't feel okay",
        ]
        for phrase in unwell_phrases:
            self.assertEqual(detect_feeling_state(phrase), "unwell", msg=phrase)

        # Negation safety: "I'm not feeling sick" must NOT be classified as unwell
        self.assertNotEqual(detect_feeling_state("I'm not feeling sick"), "unwell")
        self.assertEqual(detect_feeling_state("I'm not feeling sick"), "stable")

        # Tamil, Telugu, and Hindi equivalents
        for lang, phrase in (
            ("ta", "நலமாக இல்லை"),
            ("ta", "உடம்பு சரியில்லை"),
            ("te", "బాగా లేదు"),
            ("te", "ఆరోగ్యంగా లేదు"),
            ("hi", "ठीक नहीं लग रहा"),
            ("hi", "तबीयत ठीक नहीं"),
        ):
            self.assertEqual(detect_feeling_state(phrase), "unwell", msg=f"{lang}: {phrase}")
            res = process_careai_message({"message": phrase, "language": lang, "mode": "chat", "history": []})
            self.assertEqual(res["response_key"], "careai.everyday_feeling_unwell")
            self.assertEqual(res["language"], lang)

        # Full context sequence under Gemini 429, 503, timeout, and no key
        for err in (
            None,
            CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "temporary_service_error"),
            CareAIProviderError("careai.err_provider_unavailable", 503, "timeout_error"),
        ):
            history: list[dict[str, str]] = []
            turns = [
                "Hello",
                "I am Nehal",
                "not good",
                "I have a little dizziness",
                "Since morning",
                "I am feeling better now.",
            ]
            replies: list[str] = []
            for msg in turns:
                if err is None:
                    r = process_careai_message({"message": msg, "language": "en", "mode": "chat", "history": list(history)})
                else:
                    with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                        "services.careai_service._call_gemini_api",
                        side_effect=err,
                    ):
                        r = process_careai_message({"message": msg, "language": "en", "mode": "chat", "history": list(history)})
                self.assertEqual(r["status"], "ok")
                self.assertEqual(r["source_mode"], "curated_educational_library")
                replies.append(r["response_text"])
                history.append({"role": "user", "text": msg})
                history.append({"role": "assistant", "text": r["response_text"]})

            self.assertIn("Nehal", replies[1])
            self.assertIn("Nehal", replies[2])
            self.assertIn("sorry", replies[2].lower())
            self.assertIn("dizziness", replies[3].lower())
            self.assertIn("since this morning", replies[4].lower())
            self.assertNotIn("when did the dizziness start", replies[4].lower())
            self.assertIn("better", replies[5].lower())


if __name__ == "__main__":
    unittest.main()
