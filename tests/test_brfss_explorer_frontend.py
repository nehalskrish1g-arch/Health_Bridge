r"""
tests/test_brfss_explorer_frontend.py
=============================================================================
Phase 8E — Step 3 Automated Tests for BRFSS Research Explorer Frontend,
JavaScript Handler, and Multilingual Parity (run in `.venv`).
=============================================================================
"""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from app import create_app

REQUIRED_19_EXPLORER_KEYS = (
    "title",
    "desc",
    "hypothetical_notice",
    "lbl_age",
    "lbl_sex",
    "lbl_bmi",
    "lbl_smoker",
    "lbl_diabetes",
    "lbl_exercise",
    "submit_btn",
    "score_label",
    "threshold_label",
    "pattern_up_to_date_aligned",
    "pattern_not_up_to_date_aligned",
    "result_disclaimer",
    "err_validation",
    "err_service_unavailable",
    "err_csrf",
    "link_guidance",
    "link_disclaimer",
)


class BrfssExplorerFrontendTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app("testing")
        self.client = self.app.test_client()
        self.root = Path(__file__).resolve().parent.parent

    def test_brfss_research_page_renders_six_inputs_and_safety_elements(self) -> None:
        resp = self.client.get("/brfss-research")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        # Preserve no-<form> constraint and CSRF meta tag
        self.assertNotIn("<form", html.lower())
        self.assertIn('<meta name="csrf-token"', html)

        # All 6 required controls + submit button + status/result containers
        for element_id in (
            "brfss-age",
            "brfss-sex",
            "brfss-bmi",
            "brfss-smoker",
            "brfss-diabetes",
            "brfss-exercise",
            "brfss-explorer-submit-btn",
            "brfss-explorer-status",
            "brfss-explorer-result",
            "brfss-explorer-threshold-value",
        ):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn('data-i18n="brfss_explorer.threshold_label"', html)

        # Age options 45 and 75 present; 44 and 76 absent
        self.assertIn('<option value="45">45</option>', html)
        self.assertIn('<option value="75">75</option>', html)
        self.assertNotIn('<option value="44">', html)
        self.assertNotIn('<option value="76">', html)

        # Diabetes zero option does not mislabel as "No diabetes"
        self.assertNotIn("No diabetes", html)
        self.assertIn("Other included BRFSS survey responses", html)

        # Independent Screening Guidance & Disclaimer links present
        self.assertIn('href="/screening-guidance"', html)
        self.assertIn('href="/disclaimer"', html)

    def test_main_js_explorer_integration_safety_and_no_persistence(self) -> None:
        js = (self.root / "static" / "js" / "main.js").read_text(encoding="utf-8")

        self.assertIn('fetch("/api/brfss-research-explorer"', js)
        self.assertIn('"X-CSRF-Token": csrfToken', js)
        self.assertIn("parseSelectInt", js)
        self.assertIn("explorerBtn.disabled = true", js)
        self.assertIn("brfss_explorer.loading", js)
        self.assertIn("result.status === 403", js)
        self.assertIn("result.status === 400 || result.status === 413", js)
        self.assertIn("brfss_explorer.err_service_unavailable", js)
        self.assertNotIn("(threshold:", js)
        self.assertIn("isValidExplorerResponse", js)

        # Must never call inference service directly or store health inputs
        self.assertNotIn("5051", js)
        self.assertNotIn("/internal/predict", js)
        self.assertNotIn("BRFSS_INFERENCE_TOKEN", js)
        self.assertNotIn("sessionStorage", js)
        # Only preferred_language may use localStorage
        self.assertEqual(js.count("localStorage"), 2)

    def test_multilingual_19_explorer_keys_and_full_parity(self) -> None:
        dicts = {}
        for lang in ("en", "ta", "te", "hi"):
            p = self.root / "static" / "i18n" / f"{lang}.json"
            dicts[lang] = json.loads(p.read_text(encoding="utf-8"))
            self.assertIn("brfss_explorer", dicts[lang])
            for key in REQUIRED_19_EXPLORER_KEYS:
                val = dicts[lang]["brfss_explorer"].get(key, "")
                self.assertIsInstance(val, str)
                self.assertTrue(val.strip(), f"Empty {lang}.brfss_explorer.{key}")

        # Identical recursive keys across all 4 languages
        def collect_keys(obj, prefix=""):
            out = set()
            for k, v in obj.items():
                full = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    out |= collect_keys(v, full)
                else:
                    out.add(full)
            return out

        base = collect_keys(dicts["en"])
        for lang in ("ta", "te", "hi"):
            self.assertEqual(collect_keys(dicts[lang]), base)

    def test_privacy_disclaimer_and_screening_guidance_content_accuracy(self) -> None:
        r_priv = self.client.get("/privacy")
        self.assertEqual(r_priv.status_code, 200)
        priv_html = r_priv.get_data(as_text=True)
        self.assertNotIn("no application database or backend form-submission handler is implemented", priv_html)
        self.assertIn("Screening Guidance questionnaire", priv_html)
        self.assertIn("BRFSS Research Explorer", priv_html)
        self.assertIn("TensorFlow inference service", priv_html)

        r_disc = self.client.get("/disclaimer")
        self.assertEqual(r_disc.status_code, 200)
        disc_html = r_disc.get_data(as_text=True)
        disc_text = " ".join(disc_html.split())
        self.assertIn("NHIS Research vs. BRFSS Research", disc_text)
        self.assertIn("Balanced Logistic Regression", disc_text)
        self.assertIn("TensorFlow/Keras deep-learning", disc_text)
        self.assertIn("uncalibrated survey-pattern research score", disc_text)

        r_guid = self.client.get("/screening-guidance")
        self.assertEqual(r_guid.status_code, 200)
        guid_html = r_guid.get_data(as_text=True)
        self.assertIn("Preview Notice", guid_html)
        self.assertNotIn("Backend Validation Active", guid_html)
        self.assertIn("High-Risk &amp; Symptomatic Situations Require Clinician-Directed Guidance", guid_html)
        self.assertIn("rectal bleeding", guid_html)

    def test_main_js_execution_threshold_validation_and_dynamic_language_switch(self) -> None:
        if shutil.which("node") is None:
            self.skipTest("Node.js not available for JS execution test")

        node_script = r"""
const fs = require("fs");
const assert = require("assert");
const enDict = JSON.parse(fs.readFileSync("static/i18n/en.json", "utf8"));
const taDict = JSON.parse(fs.readFileSync("static/i18n/ta.json", "utf8"));

const flushPromises = () => new Promise((resolve) => setImmediate(resolve));

function makeClassList() {
  const s = new Set();
  return {
    add: (c) => s.add(c),
    remove: (c) => s.delete(c),
    contains: (c) => s.has(c),
    toggle: (c) => (s.has(c) ? (s.delete(c), false) : (s.add(c), true)),
  };
}

function makeEl(id, initialVal = "", attrs = {}) {
  const listeners = {};
  const attrMap = Object.assign({}, attrs);
  return {
    id,
    value: initialVal,
    textContent: "",
    disabled: false,
    classList: makeClassList(),
    focus: () => {},
    setAttribute: (k, v) => { attrMap[k] = String(v); },
    getAttribute: (k) => (k in attrMap ? attrMap[k] : null),
    addEventListener: (ev, fn) => { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatch: (ev) => Promise.all((listeners[ev] || []).map((fn) => fn())),
  };
}

function setupEnv(enFetchImpl) {
  const els = {
    "language-select": makeEl("language-select", "en"),
    "language-placeholder-status": makeEl("language-placeholder-status"),
    "brfss-age": makeEl("brfss-age", "58"),
    "brfss-sex": makeEl("brfss-sex", "2"),
    "brfss-bmi": makeEl("brfss-bmi", "2"),
    "brfss-smoker": makeEl("brfss-smoker", "4"),
    "brfss-diabetes": makeEl("brfss-diabetes", "0"),
    "brfss-exercise": makeEl("brfss-exercise", "1"),
    "brfss-explorer-submit-btn": makeEl("brfss-explorer-submit-btn"),
    "brfss-explorer-status": makeEl("brfss-explorer-status"),
    "brfss-explorer-status-text": makeEl("brfss-explorer-status-text"),
    "brfss-explorer-result": makeEl("brfss-explorer-result"),
    "brfss-explorer-score-value": makeEl("brfss-explorer-score-value"),
    "brfss-explorer-threshold-value": makeEl("brfss-explorer-threshold-value"),
    "brfss-explorer-pattern": makeEl("brfss-explorer-pattern"),
    "brfss-explorer-disclaimer": makeEl("brfss-explorer-disclaimer"),
    "brfss-explorer-threshold-label": makeEl("brfss-explorer-threshold-label", "", { "data-i18n": "brfss_explorer.threshold_label" }),
  };

  let domReadyCb = null;
  const csrfMeta = makeEl("csrf", "", { content: "test-csrf-token" });
  global.window = { localStorage: { getItem: () => "en", setItem: () => {} } };
  global.document = {
    documentElement: { lang: "en" },
    title: "",
    addEventListener: (ev, fn) => { if (ev === "DOMContentLoaded") domReadyCb = fn; },
    getElementById: (id) => els[id] || null,
    querySelector: (sel) => (sel === 'meta[name="csrf-token"]' ? csrfMeta : null),
    querySelectorAll: (sel) => {
      if (sel === "[data-i18n]") {
        return Object.values(els).filter((e) => e.getAttribute("data-i18n") !== null);
      }
      return [];
    },
  };

  const apiQueue = [
    { status: "ok", research_score: 0.61, pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
    { status: "ok", research_score: 0.61, threshold: null, pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
    { status: "ok", research_score: 0.61, threshold: "0.50", pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
    { status: "ok", research_score: 0.61, threshold: NaN, pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
    { status: "ok", research_score: 0.6123, threshold: 0.50, pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
    { status: "ok", research_score: 0.61, threshold: "bad", pattern_key: "brfss_explorer.pattern_up_to_date_aligned", disclaimer_key: "brfss_explorer.result_disclaimer" },
  ];
  let apiCalls = 0;

  global.fetch = async (url) => {
    if (url === "/static/i18n/en.json") return enFetchImpl();
    if (url === "/static/i18n/ta.json") return { ok: true, status: 200, json: async () => taDict };
    if (url === "/api/brfss-research-explorer") {
      apiCalls += 1;
      const payload = apiQueue.shift();
      return { ok: true, status: 200, json: async () => payload };
    }
    throw new Error("Unexpected fetch: " + url);
  };

  eval(fs.readFileSync("static/js/main.js", "utf8"));
  domReadyCb();
  return { els, getApiCalls: () => apiCalls };
}

(async () => {
  // Scenario A: Deferred en.json resolves AFTER result is rendered; verify auto-update without fallback stuck
  let resolveEn;
  const enPromise = new Promise((r) => { resolveEn = r; });
  const envA = setupEnv(() => enPromise);

  // 1. All 4 invalid threshold responses must show status error and hide result
  for (let i = 0; i < 4; i++) {
    await envA.els["brfss-explorer-submit-btn"].dispatch("click");
    await flushPromises();
    assert.strictEqual(envA.els["brfss-explorer-result"].classList.contains("visible"), false);
    assert.strictEqual(envA.els["brfss-explorer-status"].classList.contains("visible"), true);
    assert.strictEqual(envA.els["brfss-explorer-status-text"].getAttribute("data-i18n"), "brfss_explorer.err_service_unavailable");
  }

  // 2. Valid response rendered while en.json is still pending -> shows fallback initially
  await envA.els["brfss-explorer-submit-btn"].dispatch("click");
  await flushPromises();
  assert.strictEqual(envA.els["brfss-explorer-result"].classList.contains("visible"), true);
  assert.strictEqual(envA.els["brfss-explorer-score-value"].textContent, "0.6123");
  assert.strictEqual(envA.els["brfss-explorer-threshold-value"].textContent, "0.50");

  // 3. Now resolve initial en.json fetch and await __initialTranslationPromise
  resolveEn({ ok: true, status: 200, json: async () => enDict });
  await global.window.__initialTranslationPromise;
  await flushPromises();
  assert.strictEqual(envA.els["brfss-explorer-pattern"].textContent, enDict.brfss_explorer.pattern_up_to_date_aligned);
  assert.strictEqual(envA.els["brfss-explorer-disclaimer"].textContent, enDict.brfss_explorer.result_disclaimer);
  assert.strictEqual(envA.els["brfss-explorer-score-value"].textContent, "0.6123");
  assert.strictEqual(envA.els["brfss-explorer-threshold-value"].textContent, "0.50");

  // 4. Subsequent language switch to Tamil updates dynamic text with zero extra API calls
  const callsBeforeSwitch = envA.getApiCalls();
  envA.els["language-select"].value = "ta";
  await envA.els["language-select"].dispatch("change");
  await flushPromises();

  assert.strictEqual(envA.getApiCalls(), callsBeforeSwitch);
  assert.strictEqual(envA.els["brfss-explorer-score-value"].textContent, "0.6123");
  assert.strictEqual(envA.els["brfss-explorer-threshold-value"].textContent, "0.50");
  assert.strictEqual(envA.els["brfss-explorer-pattern"].textContent, taDict.brfss_explorer.pattern_up_to_date_aligned);
  assert.strictEqual(envA.els["brfss-explorer-disclaimer"].textContent, taDict.brfss_explorer.result_disclaimer);
  assert.strictEqual(envA.els["brfss-explorer-threshold-label"].textContent, taDict.brfss_explorer.threshold_label);
  assert.strictEqual(envA.els["brfss-explorer-status-text"].textContent, taDict.brfss_explorer.loading);

  // 5. Status element updates dynamically after error + switch back to English
  await envA.els["brfss-explorer-submit-btn"].dispatch("click");
  await flushPromises();
  assert.strictEqual(envA.els["brfss-explorer-status-text"].textContent, taDict.brfss_explorer.err_service_unavailable);
  envA.els["language-select"].value = "en";
  await envA.els["language-select"].dispatch("change");
  await flushPromises();
  assert.strictEqual(envA.els["brfss-explorer-status-text"].textContent, enDict.brfss_explorer.err_service_unavailable);

  // Scenario B: User switches to Tamil while initial en.json is still pending; late en.json must NOT override Tamil
  let resolveSlowEn;
  const slowEnPromise = new Promise((r) => { resolveSlowEn = r; });
  const envB = setupEnv(() => slowEnPromise);
  envB.els["language-select"].value = "ta";
  await envB.els["language-select"].dispatch("change");
  await flushPromises();
  assert.strictEqual(global.document.documentElement.lang, "ta");

  resolveSlowEn({ ok: true, status: 200, json: async () => enDict });
  await global.window.__initialTranslationPromise;
  await flushPromises();
  assert.strictEqual(global.document.documentElement.lang, "ta");
  assert.strictEqual(envB.els["brfss-explorer-threshold-label"].textContent, taDict.brfss_explorer.threshold_label);

  console.log("NODE_JS_EXECUTION_OK");
})();
"""
        proc = subprocess.run(
            ["node", "-e", node_script],
            cwd=str(self.root),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("NODE_JS_EXECUTION_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
