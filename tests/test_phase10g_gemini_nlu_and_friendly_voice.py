"""
Tests for CareAI — Gemini-Powered Multilingual Speech Recognition, Flexible Vocabulary
Understanding, Structured Symptom Interpretation, Friendly Feedback & Permanent Disclaimer.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from app import create_app
from services.careai_conversation_engine import build_conversation_state
from services.careai_gemini_nlu import (
    clear_gemini_nlu_cache,
    interpret_message_with_gemini,
    validate_gemini_nlu_payload,
)
from services.careai_service import CareAIProviderError, process_careai_message, reset_careai_rate_limits

ROOT = Path(__file__).resolve().parent.parent


class TestPhase10GGeminiNLUAndFriendlyVoice(unittest.TestCase):
    def setUp(self) -> None:
        clear_gemini_nlu_cache()
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        clear_gemini_nlu_cache()
        os.environ.pop("GEMINI_API_KEY", None)
        reset_careai_rate_limits()

    def test_validate_gemini_nlu_payload_rejects_invalid_json_and_unsafe_claims(self) -> None:
        self.assertIsNone(validate_gemini_nlu_payload("{not valid json"))
        self.assertIsNone(validate_gemini_nlu_payload(["not", "a", "dict"]))
        self.assertIsNone(
            validate_gemini_nlu_payload(
                {
                    "detected_language": "en",
                    "normalized_meaning": "Prescribe 500 mg antibiotic immediately",
                    "primary_symptom": "fever",
                    "uncertainty": False,
                    "clarification_required": False,
                }
            )
        )

        ok = validate_gemini_nlu_payload(
            {
                "detected_language": "ta",
                "normalized_meaning": "Colloquial burning sensation in stomach",
                "primary_symptom": "digestive",
                "body_area": "stomach",
                "duration": "2 days",
                "severity": "moderate",
                "frequency": "intermittent",
                "progression": "worsening",
                "associated_symptoms": ["nausea"],
                "negated_symptoms": ["fever"],
                "missing_information": ["hydration"],
                "uncertainty": False,
                "clarification_required": False,
                "possible_emergency": False,
            }
        )
        self.assertIsNotNone(ok)
        self.assertEqual(ok["primary_symptom"], "digestive")
        self.assertEqual(ok["negated_symptoms"], ["fever"])

    def test_flexible_colloquial_romanised_and_mixed_vocabulary_via_gemini_nlu(self) -> None:
        colloquial_cases = [
            ("ta", "vayiru romba eriyudhu from morning", "digestive", "stomach", "since morning"),
            ("te", "kadupu lo manta ga undi", "digestive", "stomach", None),
            ("hi", "pet mein ajeeb jalan aur gas si lag rahi hai", "digestive", "stomach", None),
            ("en", "my tummy feels uneasy and bubbly since last nite", "digestive", "stomach", "since last night"),
        ]
        for lang, msg, sym, area, dur in colloquial_cases:
            with self.subTest(lang=lang, msg=msg):
                clear_gemini_nlu_cache()
                nlu_result = {
                    "detected_language": lang,
                    "normalized_meaning": f"User reports {sym} discomfort",
                    "primary_symptom": sym,
                    "body_area": area,
                    "duration": dur,
                    "severity": None,
                    "frequency": None,
                    "progression": None,
                    "associated_symptoms": [],
                    "negated_symptoms": [],
                    "missing_information": ["hydration", "warning_signs"],
                    "uncertainty": False,
                    "clarification_required": False,
                    "suggested_followup_question": None,
                    "possible_emergency": False,
                }
                with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                    "services.careai_gemini_nlu._call_gemini_nlu_sdk", return_value=nlu_result
                ), patch(
                    "services.careai_service._call_gemini_api",
                    return_value=f"I understand you are having {sym} discomfort. Are you able to keep fluids down?",
                ) as mock_chat:
                    res = process_careai_message({"message": msg, "language": lang, "mode": "chat", "history": []})
                    self.assertEqual(res["status"], "ok")
                    self.assertEqual(res["source_mode"], "gemini_api")
                    self.assertIn(f"primary_symptom={sym}", mock_chat.call_args.kwargs["conversation_state_summary"])

    def test_ambiguous_message_triggers_friendly_clarification_instead_of_guessing(self) -> None:
        ambiguous_nlu = {
            "detected_language": "ta",
            "normalized_meaning": "Ambiguous discomfort expression",
            "primary_symptom": "none",
            "body_area": None,
            "duration": None,
            "severity": None,
            "frequency": None,
            "progression": None,
            "associated_symptoms": [],
            "negated_symptoms": [],
            "missing_information": [],
            "uncertainty": True,
            "clarification_required": True,
            "suggested_followup_question": "உங்களுக்கு எந்த இடத்தில் அல்லது किस तरह की அசௌகரியம் உள்ளது?",
            "possible_emergency": False,
        }
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_gemini_nlu._call_gemini_nlu_sdk",
            return_value={**ambiguous_nlu, "suggested_followup_question": "உங்களுக்கு எந்த இடத்தில் வலி அல்லது அசௌகரியம் உள்ளது?"},
        ):
            res = process_careai_message(
                {"message": "ஏதோ ஒரு மாதிரி இருக்கு", "language": "ta", "mode": "chat", "history": []}
            )
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["source_mode"], "gemini_nlu_clarification")
            self.assertEqual(res["response_key"], "careai.clarification_prompt")
            self.assertEqual(res["language"], "ta")

    def test_duplicate_request_dedup_timeout_and_emergency_safety_preserved(self) -> None:
        # 1. Duplicate identical request hits NLU cache (SDK called once)
        nlu_ok = {
            "detected_language": "en",
            "normalized_meaning": "mild stomach discomfort",
            "primary_symptom": "digestive",
            "body_area": "stomach",
            "duration": None,
            "severity": "mild",
            "frequency": None,
            "progression": None,
            "associated_symptoms": [],
            "negated_symptoms": [],
            "missing_information": [],
            "uncertainty": False,
            "clarification_required": False,
            "suggested_followup_question": None,
            "possible_emergency": False,
        }
        with patch("services.careai_gemini_nlu._call_gemini_nlu_sdk", return_value=nlu_ok) as mock_sdk:
            r1 = interpret_message_with_gemini("tummy feels weird", "en", [], "test-key", "gemini-2.5-flash")
            r2 = interpret_message_with_gemini("tummy feels weird", "en", [], "test-key", "gemini-2.5-flash")
            self.assertEqual(r1["primary_symptom"], "digestive")
            self.assertEqual(r2["primary_symptom"], "digestive")
            self.assertEqual(mock_sdk.call_count, 1)

        # 2. Emergency NEVER bypassed even when Gemini NLU is mocked or fails
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_gemini_nlu._call_gemini_nlu_sdk", side_effect=TimeoutError("503 timed out")
        ):
            em = process_careai_message(
                {"message": "I have severe chest pain and can't breathe", "language": "en", "mode": "chat", "history": []}
            )
            self.assertEqual(em["safety_category"], "emergency_escalation")

        # 3. Gemini 429 fallback uses local NLU without inventing data
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
            "services.careai_gemini_nlu._call_gemini_nlu_sdk", side_effect=RuntimeError("429 quota")
        ), patch(
            "services.careai_service._call_gemini_api",
            side_effect=CareAIProviderError("careai.err_quota_exceeded", 429, "quota_exceeded"),
        ):
            fb = process_careai_message({"message": "मुझे बुखार है", "language": "hi", "mode": "chat", "history": []})
            self.assertEqual(fb["status"], "ok")
            self.assertEqual(fb["language"], "hi")
            self.assertEqual(fb["source_mode"], "curated_educational_library")

    def test_conversation_state_merges_gemini_nlu_negation_without_inventing_absent_symptoms(self) -> None:
        h = [
            {"role": "user", "text": "I have stomach pain"},
            {"role": "assistant", "text": "How long have you had this stomach discomfort?"},
        ]
        nlu = {
            "primary_symptom": "digestive",
            "duration": "Two days",
            "severity": None,
            "frequency": None,
            "progression": "improving",
            "associated_symptoms": [],
            "negated_symptoms": ["fever"],
            "uncertainty": False,
        }
        st = build_conversation_state(h, "Two days, pain is reducing and no fever", gemini_nlu=nlu)
        self.assertEqual(st.primary_symptom, "digestive")
        self.assertEqual(st.duration, "Two days")
        self.assertEqual(st.trajectory, "improving")
        self.assertIn(st.temperature, ("absent", "no fever"))
        self.assertNotIn("duration", st.missing_slots)

    def test_permanent_accuracy_disclaimer_and_four_language_keys(self) -> None:
        html = self.client.get("/care-ai").get_data(as_text=True)
        self.assertIn('id="careai-accuracy-disclaimer"', html)
        self.assertIn(
            "CareAI may sometimes misunderstand your message or interpret symptoms incorrectly.",
            html,
        )
        for lang in ("en", "ta", "te", "hi"):
            data = json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
            for k in ("voice_not_recognised", "voice_network_error", "accuracy_disclaimer", "clarification_prompt"):
                self.assertIn(k, data["careai"])
                self.assertTrue(data["careai"][k].strip())

    def test_speech_recognition_gentle_feedback_locales_and_no_auto_submit_via_node(self) -> None:
        script = r"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync("static/js/care_ai.js", "utf8");

function makeClassList() {
  const set = new Set();
  return {
    add: (...cls) => cls.forEach((c) => set.add(c)),
    remove: (...cls) => cls.forEach((c) => set.delete(c)),
    toggle: (c, force) => {
      if (force === undefined) { set.has(c) ? set.delete(c) : set.add(c); }
      else if (force) { set.add(c); }
      else { set.delete(c); }
    },
    contains: (c) => set.has(c),
    _set: set,
  };
}

const elements = {};
function makeEl(id) {
  const el = {
    id: id || "",
    hidden: false,
    disabled: false,
    textContent: "",
    value: "",
    dataset: {},
    style: {},
    classList: makeClassList(),
    handlers: {},
    setAttribute() {},
    getAttribute() { return null; },
    addEventListener(ev, cb) { this.handlers[ev] = cb; },
    closest() { return null; },
    contains() { return false; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    appendChild() {},
    focus() {},
  };
  if (id) elements[id] = el;
  return el;
}

let lastRec = null;
let fetchCount = 0;

function MockRecognition() {
  this.lang = "";
  this.interimResults = false;
  this.continuous = false;
  this.maxAlternatives = 1;
  this.start = () => {};
  this.stop = () => {};
  lastRec = this;
}

const ctx = {
  console,
  setTimeout,
  clearTimeout,
  window: {
    speechSynthesis: { getVoices: () => [], speak: () => {}, cancel: () => {}, addEventListener: () => {} },
    SpeechSynthesisUtterance: function (t) { this.text = t; },
    SpeechRecognition: MockRecognition,
    addEventListener: () => {},
    location: { search: "" },
  },
  document: {
    readyState: "complete",
    body: makeEl("body"),
    documentElement: { lang: "ta" },
    addEventListener: (ev, cb) => { if (ev === "DOMContentLoaded") cb(); },
    getElementById: (id) => elements[id] || makeEl(id),
    querySelector: (sel) => (sel === ".careai-workspace" ? makeEl("workspace") : null),
    querySelectorAll: () => [],
    createElement: () => makeEl(""),
  },
  navigator: {},
  fetch: async () => { fetchCount += 1; return { ok: true, json: async () => ({}) }; },
};
ctx.window.document = ctx.document;
vm.runInNewContext(code, ctx);

const micBtn = elements["careai-mic-btn"];
const statusEl = elements["careai-voice-status"];
const inputEl = elements["careai-input"];
const initialFetch = fetchCount;

// 1. Start recording in Tamil -> ta-IN locale
micBtn.handlers.click();
if (lastRec.lang !== "ta-IN") throw new Error("Expected ta-IN, got " + lastRec.lang);

// 2. Ordinary empty/no-speech error -> gentle white/grey message (is-gentle), NO is-error
lastRec.onerror({ error: "no-speech" });
if (!statusEl.classList.contains("is-gentle") || statusEl.classList.contains("is-error")) {
  throw new Error("Expected is-gentle without is-error: " + JSON.stringify([...statusEl.classList._set]));
}
if (!statusEl.textContent.includes("Not recognised")) {
  throw new Error("Unexpected message: " + statusEl.textContent);
}

// 3. Genuine permission denied -> technical is-error
micBtn.handlers.click();
lastRec.onerror({ error: "not-allowed" });
if (!statusEl.classList.contains("is-error") || statusEl.classList.contains("is-gentle")) {
  throw new Error("Expected is-error for permission denied");
}

// 4. Transcript populates editable input without auto-submitting (no extra fetch)
micBtn.handlers.click();
lastRec.onresult({ results: [{ isFinal: true, 0: { transcript: "எனக்கு காய்ச்சல்" } }] });
lastRec.onend();
if (inputEl.value !== "எனக்கு காய்ச்சல்" || fetchCount !== initialFetch) {
  throw new Error("Transcript not preserved or auto-submitted!");
}

console.log("NODE_SPEECH_UI_TESTS_OK");
"""
        proc = subprocess.run(
            ["node", "-e", script],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")
        self.assertIn("NODE_SPEECH_UI_TESTS_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
