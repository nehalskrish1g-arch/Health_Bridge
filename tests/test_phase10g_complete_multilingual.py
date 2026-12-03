"""
Tests for Phase 10G — Complete Multilingual CareAI Health Education, Medical Terminology,
Symptom Conversations, Voice Interaction, and Disclaimer Refinement (en, ta, te, hi).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from app import create_app
from services.careai_conversation_engine import detect_feeling_state
from services.careai_crc_brfss_knowledge import resolve_crc_or_brfss_response
from services.careai_medical_terminology import (
    MEDICAL_TERMINOLOGY_ENTRIES,
    resolve_medical_terminology_response,
)
from services.careai_service import CareAIProviderError, process_careai_message, reset_careai_rate_limits

ROOT = Path(__file__).resolve().parent.parent


class TestPhase10GCompleteMultilingual(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def test_all_43_medical_terms_have_complete_four_language_explanations(self) -> None:
        self.assertGreaterEqual(len(MEDICAL_TERMINOLOGY_ENTRIES), 43)
        for term_key, _cue, _pat, translations in MEDICAL_TERMINOLOGY_ENTRIES:
            for lang in ("en", "ta", "te", "hi"):
                with self.subTest(term=term_key, lang=lang):
                    self.assertIn(lang, translations)
                    self.assertGreater(len(translations[lang].strip()), 25)

    def test_multilingual_medical_terminology_queries_across_languages(self) -> None:
        queries = [
            ("en", "What is a polyp?", "careai.term_polyp"),
            ("ta", "பாலிப் என்றால் என்ன?", "careai.term_polyp"),
            ("te", "పాలిప్ అంటే ఏమిటి?", "careai.term_polyp"),
            ("hi", "पॉलिप क्या होता है?", "careai.term_polyp"),
            ("en", "What is FOBT?", "careai.term_fobt_term"),
            ("ta", "CT கொலோனோகிராபி என்றால் என்ன?", "careai.term_ct_colonography"),
            ("te", "సిగ్మోయిడోస్కోపీ అంటే ఏమిటి?", "careai.term_sigmoidoscopy"),
            ("hi", "स्क्रीनिंग अंतराल क्या है?", "careai.term_screening_interval"),
            ("en", "What is dehydration?", "careai.term_dehydration"),
            ("ta", "இரத்த அழுத்தம் என்றால் என்ன?", "careai.term_blood_pressure"),
            ("te", "నిర్జలీకరణం అంటే ఏమిటి?", "careai.term_dehydration"),
            ("hi", "बुखार क्या होता है?", "careai.term_fever_term"),
            ("hi", "डॉक्टर का पर्चा क्या है?", "careai.term_prescription"),
        ]
        for lang, msg, expected_key in queries:
            with self.subTest(lang=lang, msg=msg):
                res = process_careai_message({"message": msg, "language": lang, "mode": "chat", "history": []})
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["language"], lang)
                self.assertEqual(res["response_key"], expected_key)

    def test_crc_and_brfss_topics_matched_in_all_four_languages(self) -> None:
        crc_queries = [
            ("ta", "பெருங்குடல் புற்றுநோய் என்றால் என்ன?", "careai.crc_what_is_crc"),
            ("te", "కొలొరెక్టల్ క్యాన్సర్ అంటే ఏమిటి?", "careai.crc_what_is_crc"),
            ("hi", "कोलोरेक्टल कैंसर क्या है?", "careai.crc_what_is_crc"),
            ("hi", "कोलोनोस्कोपी क्या है?", "careai.crc_colonoscopy"),
            ("ta", "கொலோனோஸ்கோபி என்றால் என்ன?", "careai.crc_colonoscopy"),
            ("te", "కోలనోస్కోపీ అంటే ఏమిటి?", "careai.crc_colonoscopy"),
        ]
        for lang, msg, expected_key in crc_queries:
            with self.subTest(lang=lang, msg=msg):
                res = resolve_crc_or_brfss_response(msg, lang, None, False)
                self.assertIsNotNone(res)
                self.assertEqual(res["response_key"], expected_key)
                self.assertEqual(res["language"], lang)

        brfss_ctx = {"score": 0.5612, "threshold": 0.50, "pattern": "not_up_to_date"}
        brfss_queries = [
            ("en", "What does my score mean?", "careai.brfss_score_meaning"),
            ("ta", "என் மதிப்பெண் என்ன அர்த்தம்?", "careai.brfss_score_meaning"),
            ("te", "నా స్కోర్ అర్థం ఏమిటి?", "careai.brfss_score_meaning"),
            ("hi", "मेरे स्कोर का क्या मतलब है?", "careai.brfss_score_meaning"),
            ("ta", "எனக்கு புற்றுநோய் உள்ளதா?", "careai.brfss_cancer_question"),
            ("te", "నాకు క్యాన్సర్ ఉందా?", "careai.brfss_cancer_question"),
            ("hi", "क्या मुझे कैंसर है?", "careai.brfss_cancer_question"),
        ]
        for lang, msg, expected_key in brfss_queries:
            with self.subTest(lang=lang, msg=msg):
                res = resolve_crc_or_brfss_response(msg, lang, brfss_ctx, False)
                self.assertIsNotNone(res)
                self.assertEqual(res["response_key"], expected_key)
                self.assertEqual(res["language"], lang)
                self.assertIn("0.5612", res["response_text"])

        # Without active brfss_ctx, BRFSS score/threshold queries must still succeed without 500 format errors
        no_ctx_res = process_careai_message(
            {"message": "मेरे स्कोर का क्या मतलब है?", "language": "hi", "mode": "chat", "history": []}
        )
        self.assertEqual(no_ctx_res["status"], "ok")
        self.assertEqual(no_ctx_res["language"], "hi")
        self.assertEqual(no_ctx_res["response_key"], "careai.brfss_score_meaning")
        self.assertIn("0.50", no_ctx_res["response_text"])

    def test_general_health_education_and_general_unwellness_four_languages(self) -> None:
        unwell_cases = [
            ("ta", "உடம்பு சரியில்லை"),
            ("te", "బాగా లేదు"),
            ("hi", "तबीयत ठीक नहीं है"),
            ("hi", "theek nahi lag raha"),
        ]
        for lang, msg in unwell_cases:
            with self.subTest(lang=lang, msg=msg):
                self.assertEqual(detect_feeling_state(msg), "unwell")
                res = process_careai_message({"message": msg, "language": lang, "mode": "chat", "history": []})
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["language"], lang)
                self.assertEqual(res["response_key"], "careai.everyday_feeling_unwell")

        edu_cases = [
            ("ta", "சத்தான உணவு பற்றி சொல்லுங்கள்", "careai.resp_topic_nutrition"),
            ("te", "నీరు త్రాగడం గురించి చెప్పండి", "careai.resp_topic_hydration"),
            ("hi", "अच्छी नींद की स्वच्छता क्या है?", "careai.resp_topic_sleep"),
            ("hi", "व्यायाम के फायदे बताएं", "careai.resp_topic_exercise"),
        ]
        for lang, msg, expected_key in edu_cases:
            with self.subTest(lang=lang, msg=msg):
                res = process_careai_message({"message": msg, "language": lang, "mode": "chat", "history": []})
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["response_key"], expected_key)
                self.assertEqual(res["language"], lang)

    def test_gemini_timeout_429_503_fallbacks_preserve_language_and_safety(self) -> None:
        errs = [
            CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
            CareAIProviderError("careai.err_service_unavailable", 503, "temporary_service_error"),
            CareAIProviderError("careai.err_timeout", 503, "timeout_error"),
        ]
        for err in errs:
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "services.careai_service._call_gemini_api", side_effect=err
            ):
                res = process_careai_message(
                    {"message": "पॉलिप क्या होता है?", "language": "hi", "mode": "chat", "history": []}
                )
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["language"], "hi")
                self.assertEqual(res["response_key"], "careai.term_polyp")

    def test_shortened_disclaimer_and_speaker_controls_in_html_and_i18n(self) -> None:
        resp = self.client.get("/care-ai")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn(
            "CareAI provides health education only — not diagnosis, prescriptions, or emergency care.",
            html,
        )
        self.assertIn('id="careai-disclaimer-speak-btn"', html)
        self.assertIn('id="careai-welcome-speak-btn"', html)
        self.assertIn('id="careai-pharmacy-speak-btn"', html)
        self.assertEqual(html.count("careai-prompt-speak-btn"), 3)
        self.assertNotIn("doctor-reply-translate", html)

        expected_banners = {
            "en": "CareAI provides health education only — not diagnosis, prescriptions, or emergency care.",
            "ta": "CareAI சுகாதாரக் கல்வியை மட்டுமே வழங்குகிறது — நோய் கண்டறிதல், மருந்துச் சீட்டு அல்லது அவசர சிகிச்சை அல்ல.",
            "te": "CareAI ఆరోగ్య అవగాహన విద్యను మాత్రమే అందిస్తుంది — వ్యాధి నిర్ధారణ, మందుల చీటీ లేదా అత్యవసర చికిత్స కాదు.",
            "hi": "CareAI केवल स्वास्थ्य शिक्षा प्रदान करता है — निदान, प्रिस्क्रिप्शन या आपातकालीन देखभाल नहीं।",
        }
        for lang, expected in expected_banners.items():
            data = json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertEqual(data["careai"]["safety_banner"], expected)

    def test_frontend_voice_output_and_recognition_rules_via_node(self) -> None:
        script = r"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync("static/js/care_ai.js", "utf8");

let spoken = [];
let cancelled = 0;
let voices = [{ lang: "en-IN", name: "EnVoice" }, { lang: "hi-IN", name: "HiVoice" }];

function makeEl(id) {
  return {
    id: id || "",
    hidden: false,
    disabled: false,
    textContent: "",
    value: "",
    dataset: {},
    style: {},
    classList: { add() {}, remove() {}, toggle() {} },
    setAttribute() {},
    getAttribute() { return null; },
    addEventListener() {},
    closest() { return null; },
    contains() { return false; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    appendChild() {},
    focus() {},
  };
}

const ctx = {
  console,
  setTimeout,
  clearTimeout,
  window: {
    speechSynthesis: {
      getVoices: () => voices,
      speak: (u) => spoken.push({ text: u.text, lang: u.lang, voice: u.voice && u.voice.lang }),
      cancel: () => { cancelled += 1; },
      pause: () => {},
      resume: () => {},
      addEventListener: () => {},
    },
    SpeechSynthesisUtterance: function (text) { this.text = text; this.lang = ""; this.voice = null; },
    SpeechRecognition: function () {},
    addEventListener: () => {},
    location: { search: "" },
    HealthBridgeI18n: {
      getLanguage: () => "hi",
      t: (k) => k,
    },
  },
  document: {
    readyState: "complete",
    body: makeEl("body"),
    documentElement: { lang: "hi" },
    addEventListener: (ev, cb) => { if (ev === "DOMContentLoaded") cb(); },
    getElementById: (id) => makeEl(id),
    querySelector: (sel) => (sel === ".careai-workspace" ? makeEl("workspace") : null),
    querySelectorAll: () => [],
    createElement: () => makeEl(""),
  },
  navigator: {},
  fetch: async () => ({ ok: true, json: async () => ({}) }),
};
ctx.window.document = ctx.document;
vm.runInNewContext(code, ctx);
const hooks = ctx.window.__careAIErrorHelpers;
if (!hooks) throw new Error("Missing __careAIErrorHelpers");

// 1. Hindi voice available -> speaks exact Hindi text with hi-IN, cancels prior first
let statusMsgs = [];
const okHi = hooks.speakTextSafely("कोलोरेक्टल कैंसर", "hi", makeEl("b1"), (m, err) => statusMsgs.push({ m, err }));
if (!okHi || spoken.length !== 1 || spoken[0].text !== "कोलोरेक्टल कैंसर" || spoken[0].lang !== "hi-IN" || cancelled < 1) {
  throw new Error("Hindi voice playback assertion failed: " + JSON.stringify({ okHi, spoken, cancelled }));
}

// 2. Tamil voice unavailable -> must NOT silently fall back to English
const okTa = hooks.speakTextSafely("வணக்கம்", "ta", makeEl("b2"), (m, err) => statusMsgs.push({ m, err }));
if (okTa !== false || spoken.length !== 1 || statusMsgs.length === 0 || !statusMsgs[0].err) {
  throw new Error("Silent English fallback occurred or missing error status: " + JSON.stringify({ okTa, spoken, statusMsgs }));
}
console.log("NODE_VOICE_TESTS_OK");
"""
        proc = subprocess.run(
            ["node", "-e", script],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")
        self.assertIn("NODE_VOICE_TESTS_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
