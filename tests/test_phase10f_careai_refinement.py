from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from app import create_app
from services import auth_service


class Phase10FCareAIRefinementTests(unittest.TestCase):
    def setUp(self) -> None:
        auth_service.reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_10f.db"
        os.environ["AUTH_DB_PATH"] = str(self.db_path)
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = str(self.db_path)
        auth_service.init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        auth_service.reset_all_rate_limits()
        self.tmpdir.cleanup()

    def test_compact_layout_css_and_three_suggestions_with_single_translate_icon(self) -> None:
        html = self.client.get("/care-ai").get_data(as_text=True)

        # Exactly 3 starter prompt buttons
        prompt_keys = re.findall(r'data-prompt-key="([^"]+)"', html)
        self.assertEqual(prompt_keys, ["careai.prompt_1", "careai.prompt_2", "careai.prompt_3"])
        self.assertIn("Explain common health problems.", html)
        self.assertIn("What should I discuss with my doctor?", html)
        self.assertIn("What healthy habits can improve my overall health?", html)

        # Translation icon removed from the doctor-discussion suggested prompt card; checklist translation stays in message bubble
        translate_btns = re.findall(r'id="careai-doctor-translate-trigger"', html)
        self.assertEqual(len(translate_btns), 0)
        self.assertIn('data-doctor-checklist="true"', html)
        self.assertIn("SUGGESTED QUESTIONS", html)
        self.assertIn("careai-prompt-card-composite", html)

        # Immersive viewport CSS & reference visual tokens present
        css = Path("static/css/style.css").read_text(encoding="utf-8")
        self.assertIn("height: 100dvh;", css)
        self.assertIn("body.hb-careai-immersive .hb-topbar,", css)
        self.assertIn(".careai-prompts-stack", css)
        self.assertIn("background: #091323;", css)
        self.assertIn("background: #14243a;", css.lower())
        self.assertIn("background: transparent;", css)
        self.assertIn(".careai-workspace.careai-pharmacy-mode .careai-sidebar", css)

    def test_focused_pharmacy_discovery_and_floating_popover_markup(self) -> None:
        html = self.client.get("/care-ai").get_data(as_text=True)
        for token in (
            'id="careai-pharmacy-panel"',
            "Find pharmacies near me",
            'id="careai-online-pharmacies"',
            "Jan Aushadhi",
            "Apollo Pharmacy",
            "Tata 1mg",
            "PharmEasy",
            'id="careai-pharmacy-chat-fab"',
            'id="careai-pharmacy-chat-popover"',
            'id="careai-pharmacy-popover-close"',
            'id="careai-popover-form"',
        ):
            self.assertIn(token, html)

    def test_careai_js_checklist_translation_and_pharmacy_popover_logic_present(self) -> None:
        js = Path("static/js/care_ai.js").read_text(encoding="utf-8")
        for token in (
            "translateChecklistMessage",
            "msg.originalText",
            "msg.showTranslated",
            "careai-pharmacy-mode",
            "setPopoverOpen",
            "careai.err_translate_failed",
        ):
            self.assertIn(token, js)

    def test_four_locale_key_parity_570(self) -> None:
        def flatten(d: dict, prefix: str = "") -> dict:
            out = {}
            for k, v in d.items():
                nk = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    out.update(flatten(v, nk))
                else:
                    out[nk] = v
            return out

        dicts = {
            lang: flatten(json.loads(Path(f"static/i18n/{lang}.json").read_text(encoding="utf-8")))
            for lang in ("en", "ta", "te", "hi")
        }
        en_keys = set(dicts["en"].keys())
        self.assertEqual(len(en_keys), 617)
        for lang, flat in dicts.items():
            self.assertEqual(set(flat.keys()), en_keys, lang)
            for k, v in flat.items():
                self.assertTrue(str(v).strip(), f"Empty {k} in {lang}")

    def test_careai_error_state_separation_and_pwa_reconnection_via_node(self) -> None:
        import subprocess

        script = r"""
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const enDict = JSON.parse(fs.readFileSync("static/i18n/en.json", "utf8"));

function makeEl() {
  return {
    hidden: false,
    disabled: false,
    textContent: "",
    value: "",
    innerHTML: "",
    className: "",
    scrollTop: 0,
    scrollHeight: 0,
    children: [],
    classList: { toggle() {}, add() {}, remove() {} },
    setAttribute() {},
    appendChild(c) { this.children.push(c); },
    addEventListener() {},
    querySelectorAll() { return []; },
  };
}

const elements = {
  "hb-offline-indicator": makeEl(),
};
const navState = { onLine: true };
const windowListeners = {};

const sandbox = {
  console,
  setTimeout,
  clearTimeout,
  AbortController: function () { this.signal = {}; this.abort = () => {}; },
  navigator: navState,
  fetch: () => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(enDict) }),
  document: {
    readyState: "complete",
    documentElement: { lang: "en" },
    getElementById(id) { return elements[id] || null; },
    querySelector(sel) { return sel === ".careai-workspace" ? makeEl() : null; },
    querySelectorAll() { return []; },
    createElement() { return makeEl(); },
    addEventListener(ev, fn) { if (ev === "DOMContentLoaded") { fn(); } },
  },
  window: {
    navigator: navState,
    location: { reload() {} },
    addEventListener(ev, fn) { windowListeners[ev] = fn; },
    HB_I18N: { dict: enDict, lang: "en" },
  },
};
sandbox.window.window = sandbox.window;

vm.runInNewContext(fs.readFileSync("static/js/care_ai.js", "utf8"), sandbox);
const helpers = sandbox.window.__careAIErrorHelpers;
assert.ok(helpers && typeof helpers.resolveCareAIErrorMessage === "function");

// 1. Online + 503 temporary_service_error
navState.onLine = true;
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(503, { error_key: "careai.err_provider_unavailable", error_category: "temporary_service_error" }, null),
  "I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while."
);

// 2. Online + Timeout (AbortError)
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(0, null, { name: "AbortError" }),
  "CareAI timed out while waiting for a response. Please try again."
);

// 3a. Online + 429 in-app rate limit
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(429, { error_key: "careai.err_rate_limited" }, null),
  "Too many CareAI requests. Please wait a moment and try again."
);

// 3b. Online + 429 upstream Gemini quota exceeded -> friendly neutral fallback (no raw provider/quota text)
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(429, { error_key: "careai.err_quota_exceeded", error_category: "quota_exceeded" }, null),
  "I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while."
);

// 4. Online + Other provider failure (authentication_error) -> friendly neutral fallback
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(503, { error_key: "careai.err_provider_unavailable", error_category: "authentication_error" }, null),
  "I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while."
);

// 5. Online + Server unreachable (TypeError / connection failure, NOT timeout or offline)
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(0, null, new TypeError("Failed to fetch")),
  "Unable to connect to CareAI right now. Please check your connection or try again shortly."
);

// 6. Genuine offline
navState.onLine = false;
assert.strictEqual(
  helpers.resolveCareAIErrorMessage(0, null, new TypeError("Failed to fetch")),
  "You are offline. Please check your internet connection and try again."
);

// 7. PWA offline bar hides on reconnection
const { initPWA } = require("./static/js/pwa.js");
initPWA(sandbox.window, sandbox.document);
assert.strictEqual(elements["hb-offline-indicator"].hidden, false);
navState.onLine = true;
windowListeners.online();
assert.strictEqual(elements["hb-offline-indicator"].hidden, true);
"""
        proc = subprocess.run(
            ["node", "-e", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_brfss_score_info_icon_markup_present(self) -> None:
        resp = self.client.get("/brfss-research")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('id="brfss-score-explain-btn"', html)
        self.assertIn('data-i18n-aria-label="brfss_explorer.explain_score_tooltip"', html)

    def test_voice_input_speech_controls_and_doctor_reply_removal_via_node(self) -> None:
        import subprocess

        resp = self.client.get("/care-ai")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        for removed_token in (
            'id="careai-reply-translate-toggle"',
            'id="careai-reply-modal-backdrop"',
            'id="careai-reply-translate-panel"',
        ):
            self.assertNotIn(removed_token, html)
        for voice_token in ('id="careai-mic-btn"', 'id="careai-voice-status"'):
            self.assertIn(voice_token, html)

        css = Path("static/css/style.css").read_text(encoding="utf-8")
        self.assertNotIn(".careai-modal-backdrop {", css)
        for css_token in (".careai-voice-status {", ".careai-mic-btn {", ".careai-msg-audio-bar {"):
            self.assertIn(css_token, css)

        script = r"""
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const enDict = JSON.parse(fs.readFileSync("static/i18n/en.json", "utf8"));

function makeEl() {
  return {
    hidden: false, disabled: false, textContent: "", value: "", innerHTML: "",
    style: {}, className: "", children: [],
    classList: { toggle() {}, add() {}, remove() {} },
    setAttribute() {}, select() {}, focus() {}, appendChild(c) { this.children.push(c); },
    removeChild() {}, addEventListener() {}, querySelectorAll() { return []; },
  };
}

let copiedValue = null;
let canceledCount = 0;
let pausedCount = 0;
let resumedCount = 0;
let spokenUtterances = [];
const btn1 = makeEl();
const btn2 = makeEl();
const pauseBtn = makeEl();
const inputEl = makeEl();
const voiceStatusEl = makeEl();

const sandbox = {
  console, setTimeout, clearTimeout,
  AbortController: function () { this.signal = {}; this.abort = () => {}; },
  navigator: {
    onLine: true,
    clipboard: {
      writeText(t) { copiedValue = t; return Promise.resolve(); },
    },
  },
  fetch: () => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(enDict) }),
  document: {
    readyState: "complete",
    documentElement: { lang: "en" },
    body: makeEl(),
    getElementById(id) {
      if (id === "careai-input") return inputEl;
      if (id === "careai-voice-status") return voiceStatusEl;
      return null;
    },
    querySelector(sel) { return sel === ".careai-workspace" ? makeEl() : null; },
    querySelectorAll() { return []; },
    createElement() { return makeEl(); },
    addEventListener(ev, fn) { if (ev === "DOMContentLoaded") { fn(); } },
  },
  window: {
    location: { reload() {} },
    addEventListener() {},
    HB_I18N: { dict: enDict, lang: "en" },
    SpeechSynthesisUtterance: function (txt) { this.text = txt; this.lang = ""; },
    speechSynthesis: {
      getVoices() { return [{ lang: "en-IN" }, { lang: "ta-IN" }]; },
      cancel() { canceledCount += 1; },
      pause() { pausedCount += 1; },
      resume() { resumedCount += 1; },
      speak(u) { spokenUtterances.push(u); },
    },
  },
};
sandbox.window.window = sandbox.window;
sandbox.window.navigator = sandbox.navigator;

vm.runInNewContext(fs.readFileSync("static/js/care_ai.js", "utf8"), sandbox);
const h = sandbox.window.__careAIErrorHelpers;

(async () => {
  let lastStatus = null;
  const okCopy = await h.copyTextSafely("Checklist item 1", (m, err) => { lastStatus = { m, err }; });
  assert.strictEqual(okCopy, true);
  assert.strictEqual(copiedValue, "Checklist item 1");
  assert.strictEqual(lastStatus.err, false);

  // Clipboard denied + no execCommand fallback
  sandbox.navigator.clipboard.writeText = () => Promise.reject(new Error("denied"));
  const failCopy = await h.copyTextSafely("Checklist item 1", (m, err) => { lastStatus = { m, err }; });
  assert.strictEqual(failCopy, false);
  assert.strictEqual(lastStatus.err, true);

  // Speech supported (en-IN, ta-IN) + pause/resume + overlap prevention + stop
  assert.strictEqual(h.speakTextSafely("Hello", "ta", btn1, () => {}, pauseBtn), true);
  assert.strictEqual(spokenUtterances[0].lang, "ta-IN");
  assert.strictEqual(h.pauseSpeechSafely(), true);
  assert.strictEqual(pausedCount, 1);
  assert.strictEqual(h.resumeSpeechSafely(), true);
  assert.strictEqual(resumedCount, 1);
  assert.strictEqual(h.speakTextSafely("Next", "en", btn2, () => {}, pauseBtn), true);
  assert.ok(canceledCount >= 2);
  assert.strictEqual(spokenUtterances[1].lang, "en-IN");

  // Missing voice (te-IN not in getVoices) + never fall back to unrelated English voice
  let noVoiceErr = false;
  assert.strictEqual(h.speakTextSafely("Telugu", "te", btn1, (_m, err) => { noVoiceErr = err; }), false);
  assert.strictEqual(noVoiceErr, true);
  assert.strictEqual(h.findVoiceForLang([{ lang: "en-IN" }], "ta-IN"), null);
  assert.strictEqual(h.findVoiceForLang([{ lang: "en-IN" }, { lang: "hi-IN" }], "hi-IN").lang, "hi-IN");
  assert.strictEqual(h.findVoiceForLang([{ lang: "en-IN" }, { lang: "te" }], "te-IN").lang, "te");

  // Voice input error mapping & unsupported fallback
  assert.strictEqual(h.mapVoiceErrorKey("not-allowed"), "careai.voice_permission_denied");
  assert.strictEqual(h.mapVoiceErrorKey("no-speech"), "careai.voice_not_recognised");
  assert.strictEqual(h.mapVoiceErrorKey("network"), "careai.voice_network_error");
  assert.strictEqual(h.toggleVoiceInput(), false);
  assert.strictEqual(voiceStatusEl.hidden, false);

  // Supported SpeechRecognition populates editable input without auto-submitting
  sandbox.window.SpeechRecognition = function () {
    this.start = () => {
      this.onresult({ results: [{ isFinal: true, 0: { transcript: "I have a fever" } }] });
      this.onend();
    };
    this.stop = () => {};
  };
  assert.strictEqual(h.toggleVoiceInput(), true);
  assert.strictEqual(inputEl.value, "I have a fever");
})();
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
