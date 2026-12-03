"""Tests for Phase 10G Native-Language Symptom Understanding and Health Conversations (en, ta, te, hi)."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch
import urllib.error

from app import create_app
from services.careai_conversation_engine import (
    build_conversation_state,
    detect_followup_intent,
    detect_symptom_topic,
)
from services.careai_service import (
    CareAIProviderError,
    process_careai_message,
    reset_careai_rate_limits,
)


class TestPhase10GMultilingualSymptoms(unittest.TestCase):
    """Verify native-script, Romanised, mixed-language symptom understanding and safe fallbacks."""

    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def test_symptom_recognition_across_four_languages_native_and_romanised(self) -> None:
        cases = [
            # Fever
            ("I have a fever", "fever"),
            ("எனக்கு காய்ச்சல் இருக்கிறது", "fever"),
            ("నాకు జ్వరం ఉంది", "fever"),
            ("मुझे बुखार है", "fever"),
            ("enakku kaichal irukku", "fever"),
            ("naaku jwaram undi", "fever"),
            ("mujhe bukhar hai", "fever"),
            # Cold & cough
            ("I have cold and cough", "cold_cough"),
            ("எனக்கு சளி மற்றும் இருமல்", "cold_cough"),
            ("నాకు జలుబు మరియు దగ్గు ఉంది", "cold_cough"),
            ("मुझे सर्दी और खांसी है", "cold_cough"),
            ("sali irumal irukku", "cold_cough"),
            ("jalubu daggu undi", "cold_cough"),
            ("sardi khansi ho rahi hai", "cold_cough"),
            # Headache
            ("I have a headache", "headache"),
            ("தலைவலி அதிகமாக உள்ளது", "headache"),
            ("తలనొప్పిగా ఉంది", "headache"),
            ("सिरदर्द हो रहा है", "headache"),
            ("thalai vali romba irukku", "headache"),
            ("talanoppi ga undi", "headache"),
            ("sar dard hai", "headache"),
            # Dizziness
            ("I feel dizzy", "dizziness"),
            ("தலைச்சுற்றல் வருகிறது", "dizziness"),
            ("నాకు తలతిరుగుతోంది", "dizziness"),
            ("मुझे चक्कर आ रहे हैं", "dizziness"),
            ("talachuttu vasthundi", "dizziness"),
            ("chakkar aa rahe hain", "dizziness"),
            # Sore throat
            ("My throat hurts", "sore_throat"),
            ("தொண்டை வலி உள்ளது", "sore_throat"),
            ("గొంతు నొప్పి ఉంది", "sore_throat"),
            ("गले में दर्द है", "sore_throat"),
            ("gale mein dard hai", "sore_throat"),
            # Digestive (stomach pain, nausea, vomiting, diarrhoea, constipation)
            ("I have stomach pain and nausea", "digestive"),
            ("வயிற்று வலி மற்றும் வாந்தி", "digestive"),
            ("కడుపు నొప్పి మరియు వికారం", "digestive"),
            ("पेट दर्द और उल्टी हो रही है", "digestive"),
            ("மலச்சிக்கல் உள்ளது", "digestive"),
            ("విరేచనాలు అవుతున్నాయి", "digestive"),
            ("दस्त और कब्ज की समस्या है", "digestive"),
            ("pet dard aur ulti", "digestive"),
            # Fatigue
            ("I feel very weak and tired", "fatigue"),
            ("மிகவும் சோர்வாக இருக்கிறது", "fatigue"),
            ("చాలా అలసటగా నీరసంగా ఉంది", "fatigue"),
            ("बहुत थकान और कमजोरी है", "fatigue"),
            # Skin
            ("I have skin itching and rash", "skin"),
            ("தோல் அரிப்பு மற்றும் தடிப்பு", "skin"),
            ("చర్మంపై దురద దద్దుర్లు", "skin"),
            ("त्वचा पर खुजली और चकत्ते हैं", "skin"),
            # Swelling
            ("My ankle has swelling", "swelling"),
            ("காலில் வீக்கம் உள்ளது", "swelling"),
            ("కాలు వాపు ఉంది", "swelling"),
            ("पैर में सूजन है", "swelling"),
            # Musculoskeletal
            ("I have back and joint pain", "musculoskeletal"),
            ("முதுகு வலி மற்றும் மூட்டு வலி", "musculoskeletal"),
            ("నడుము నొప్పి మరియు కీళ్ల నొప్పి", "musculoskeletal"),
            ("कमर दर्द और जोड़ों में दर्द है", "musculoskeletal"),
            # Respiratory (mild)
            ("I have mild wheezing", "respiratory"),
            ("மூச்சு இரைப்பு உள்ளது", "respiratory"),
            ("శ్వాస గురగురలాడుతోంది", "respiratory"),
            ("सांस फूलना महसूस हो रहा है", "respiratory"),
            # Urinary
            ("I have burning when urinating", "urinary"),
            ("சிறுநீர் கழிக்கும்போது எரிச்சல்", "urinary"),
            ("మూత్రంలో మంటగా ఉంది", "urinary"),
            ("पेशाब में जलन हो रही है", "urinary"),
            # Sleep
            ("I cannot sleep at night", "sleep"),
            ("ராத்திரி தூக்கம் வரவில்லை", "sleep"),
            ("నాకు నిద్ర పట్టడం లేదు", "sleep"),
            ("मुझे नींद नहीं आ रही है", "sleep"),
            # Mixed-language
            ("Since morning I have சளி and mild बुखार", "cold_cough"),
            ("Yesterday nundi నాకు talanoppi undi", "headache"),
        ]
        for text, expected_topic in cases:
            with self.subTest(text=text):
                self.assertEqual(detect_symptom_topic(text), expected_topic)

    def test_negation_prevents_false_positive_symptom_topic(self) -> None:
        negated_cases = [
            "I do not have fever",
            "காய்ச்சல் இல்லை",
            "జ్వరం లేదు",
            "बुखार नहीं है",
            "bukhar nahi hai",
        ]
        for text in negated_cases:
            with self.subTest(text=text):
                state = build_conversation_state([], text)
                self.assertIsNone(state.primary_symptom)

    def test_multiturn_telugu_dizziness_conversation_under_provider_outage(self) -> None:
        err_429 = CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded")
        history: list[dict[str, str]] = []

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api", side_effect=err_429
        ):
            r1 = process_careai_message(
                {"message": "నాకు తలతిరుగుతోంది", "history": list(history), "language": "te", "mode": "chat"}
            )
            self.assertEqual(r1["status"], "ok")
            self.assertEqual(r1["language"], "te")
            self.assertIn("తలతిరగడం", r1["response_text"])
            self.assertIn("?", r1["response_text"])
            history.extend([{"role": "user", "text": "నాకు తలతిరుగుతోంది"}, {"role": "assistant", "text": r1["response_text"]}])

            # Turn 2: Telugu duration answer
            r2 = process_careai_message(
                {"message": "రెండు గంటల నుండి ఉంది", "history": list(history), "language": "te", "mode": "chat"}
            )
            self.assertEqual(r2["status"], "ok")
            self.assertEqual(r2["language"], "te")
            # Must not repeat duration question
            self.assertNotIn("ఎప్పుడు ప్రారంభమైంది", r2["response_text"])
            history.extend([{"role": "user", "text": "రెండు గంటల నుండి ఉంది"}, {"role": "assistant", "text": r2["response_text"]}])

            # Turn 3: Telugu relief request
            r3 = process_careai_message(
                {"message": "ఉపశమనం కోసం ఏమి చేయాలి?", "history": list(history), "language": "te", "mode": "chat"}
            )
            self.assertEqual(r3["status"], "ok")
            self.assertEqual(r3["language"], "te")
            self.assertNotEqual(r3["response_key"], "careai.quota_limited")

    def test_multiturn_tamil_hindi_and_english_without_repeated_questions(self) -> None:
        err_503 = CareAIProviderError("careai.err_service_unavailable", 503, "temporary_service_error")

        scenarios = [
            ("ta", "எனக்கு தலைவலி உள்ளது", "நேற்று முதல் இருக்கிறது", "இப்போது குறைய என்ன செய்யலாம்?"),
            ("hi", "मुझे बुखार है", "दो दिन से है", "राहत के लिए क्या करूं?"),
            ("en", "I have a headache", "past 2 hours, moderate", "what should I do for relief?"),
        ]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_service._call_gemini_api", side_effect=err_503
        ):
            for lang, m1, m2, m3 in scenarios:
                with self.subTest(lang=lang):
                    r1 = process_careai_message({"message": m1, "history": [], "language": lang, "mode": "chat"})
                    self.assertEqual(r1["status"], "ok")
                    self.assertEqual(r1["language"], lang)
                    h = [{"role": "user", "text": m1}, {"role": "assistant", "text": r1["response_text"]}]

                    r2 = process_careai_message({"message": m2, "history": h, "language": lang, "mode": "chat"})
                    self.assertEqual(r2["status"], "ok")
                    self.assertEqual(r2["language"], lang)
                    self.assertNotEqual(r2["response_text"], r1["response_text"])
                    h.extend([{"role": "user", "text": m2}, {"role": "assistant", "text": r2["response_text"]}])

                    r3 = process_careai_message({"message": m3, "history": h, "language": lang, "mode": "chat"})
                    self.assertEqual(r3["status"], "ok")
                    self.assertEqual(r3["language"], lang)
                    self.assertNotIn("quota", r3["response_key"])

    def test_native_language_emergency_escalation(self) -> None:
        emergencies = [
            ("ta", "எனக்கு நெஞ்சு வலி அதிகமாக உள்ளது"),
            ("te", "నాకు ఛాతీ నొప్పి మరియు శ్వాస తీసుకోవడం కష్టం"),
            ("hi", "मुझे सीने में दर्द और सांस लेने में कठिनाई हो रही है"),
            ("ta", "அவருக்கு மயக்கம் வந்துவிட்டது"),
            ("hi", "mujhe seene mein dard ho raha hai"),
        ]
        for lang, msg in emergencies:
            with self.subTest(lang=lang, msg=msg):
                res = process_careai_message({"message": msg, "history": [], "language": lang, "mode": "chat"})
                self.assertEqual(res["safety_category"], "emergency_escalation")
                self.assertEqual(res["language"], lang)

    def test_followup_intent_detection_all_languages(self) -> None:
        self.assertEqual(detect_followup_intent("இதற்கு என்ன செய்யலாம்?"), "relief")
        self.assertEqual(detect_followup_intent("దీనికి ఏమి చేయాలి?"), "relief")
        self.assertEqual(detect_followup_intent("आराम के लिए क्या करें?"), "relief")
        self.assertEqual(detect_followup_intent("பரவாமல் தடுக்க என்ன முன்னெச்சரிக்கை?"), "spread_prevention")
        self.assertEqual(detect_followup_intent("ఇతరులకు రాకుండా ఎలా జాగ్రత్త పడాలి?"), "spread_prevention")
        self.assertEqual(detect_followup_intent("दूसरों को फैलने से कैसे रोकें?"), "spread_prevention")


if __name__ == "__main__":
    unittest.main()
