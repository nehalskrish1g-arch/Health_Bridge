from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from app import create_app
from services import auth_service


class Phase10DPasswordVisibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        auth_service.reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_pw_toggle.db"
        os.environ["AUTH_DB_PATH"] = str(self.db_path)
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = str(self.db_path)
        auth_service.init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        auth_service.reset_all_rate_limits()
        self.tmpdir.cleanup()

    def test_all_password_routes_render_accessible_toggles_hidden_by_default(self) -> None:
        # /login, /register, /admin/login
        expected = {
            "/login": ["login-password"],
            "/register": ["reg-password", "reg-confirm"],
            "/admin/login": ["admin-password"],
        }
        for route, field_ids in expected.items():
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, route)
            html = resp.get_data(as_text=True)
            self.assertIn("/static/js/password_toggle.js", html)
            for fid in field_ids:
                self.assertIn(f'id="{fid}"', html)
                self.assertIn('type="password"', html)
                self.assertIn(f'data-password-toggle="{fid}"', html)
                self.assertIn(f'aria-controls="{fid}"', html)
                self.assertIn('aria-label="Show password"', html)
                self.assertIn('data-i18n-aria-label="auth.show_password"', html)
                self.assertIn('type="button"', html)

    def test_light_and_dark_theme_css_rules_present(self) -> None:
        css = Path("static/css/style.css").read_text(encoding="utf-8")
        for token in (
            ".hb-password-wrap",
            "padding-right: 2.9rem;",
            ".hb-password-toggle:focus-visible",
            'html[data-hb-theme="dark"] .hb-auth-form input',
            'html[data-hb-theme="dark"] .hb-password-toggle:hover',
        ):
            self.assertIn(token, css)

    def test_interactive_js_click_keyboard_independent_state_and_no_submit(self) -> None:
        js_path = Path("static/js/password_toggle.js").resolve()
        node_script = f"""
const assert = require('assert');
const {{ initPasswordToggles }} = require({json.dumps(str(js_path))});

function makeEl(tag, attrs = {{}}) {{
  const listeners = {{}};
  const attrMap = {{ ...attrs }};
  return {{
    tagName: tag.toUpperCase(),
    type: attrs.type || '',
    value: attrs.value || '',
    hidden: Boolean(attrs.hidden),
    dataset: {{}},
    children: [],
    parentForm: null,
    getAttribute(k) {{ return k in attrMap ? attrMap[k] : null; }},
    setAttribute(k, v) {{ attrMap[k] = String(v); }},
    addEventListener(ev, fn) {{
      listeners[ev] = listeners[ev] || [];
      listeners[ev].push(fn);
    }},
    dispatchClick() {{
      // Native <button type="button"> never submits its parent form
      if (this.tagName === 'BUTTON' && this.type !== 'button' && this.parentForm) {{
        this.parentForm.submitted = true;
      }}
      (listeners['click'] || []).forEach(fn => fn({{ preventDefault() {{}} }}));
    }},
    dispatchKey(key) {{
      if (key === 'Enter' || key === ' ') {{
        this.dispatchClick();
      }}
    }},
    querySelector(sel) {{
      return this.children.find(c => c.className === sel.replace('.', '')) || null;
    }}
  }};
}}

const form = {{ submitted: false }};
const input1 = makeEl('input', {{ id: 'reg-password', type: 'password', value: 'MySecret!1' }});
const input2 = makeEl('input', {{ id: 'reg-confirm', type: 'password', value: 'MySecret!2' }});

function makeToggle(targetId) {{
  const btn = makeEl('button', {{
    type: 'button',
    'data-password-toggle': targetId,
    'aria-label': 'Show password',
    'aria-pressed': 'false',
    'aria-controls': targetId
  }});
  btn.parentForm = form;
  btn.children = [
    {{ className: 'hb-icon-show', hidden: false }},
    {{ className: 'hb-icon-hide', hidden: true }}
  ];
  return btn;
}}

const btn1 = makeToggle('reg-password');
const btn2 = makeToggle('reg-confirm');

const fakeDoc = {{
  getElementById(id) {{
    if (id === 'reg-password') return input1;
    if (id === 'reg-confirm') return input2;
    return null;
  }},
  querySelectorAll(sel) {{
    if (sel === '[data-password-toggle]') return [btn1, btn2];
    return [];
  }}
}};

initPasswordToggles(fakeDoc);

// 1. Hidden by default
assert.strictEqual(input1.type, 'password');
assert.strictEqual(input2.type, 'password');

// 2. Click btn1 -> shows input1, preserves value, leaves input2 hidden, does not submit form
btn1.dispatchClick();
assert.strictEqual(input1.type, 'text');
assert.strictEqual(input1.value, 'MySecret!1');
assert.strictEqual(btn1.getAttribute('aria-pressed'), 'true');
assert.strictEqual(btn1.getAttribute('aria-label'), 'Hide password');
assert.strictEqual(btn1.querySelector('.hb-icon-show').hidden, true);
assert.strictEqual(btn1.querySelector('.hb-icon-hide').hidden, false);
assert.strictEqual(input2.type, 'password');
assert.strictEqual(form.submitted, false);

// 3. Keyboard Space on btn2 -> toggles input2 independently
btn2.dispatchKey(' ');
assert.strictEqual(input2.type, 'text');
assert.strictEqual(btn2.getAttribute('aria-label'), 'Hide password');
assert.strictEqual(input1.type, 'text');
assert.strictEqual(form.submitted, false);

// 4. Keyboard Enter on btn1 -> hides input1 again
btn1.dispatchKey('Enter');
assert.strictEqual(input1.type, 'password');
assert.strictEqual(btn1.getAttribute('aria-pressed'), 'false');
assert.strictEqual(btn1.getAttribute('aria-label'), 'Show password');
assert.strictEqual(input2.type, 'text');
assert.strictEqual(form.submitted, false);

// 5. Localized aria-label support via window.__HB_I18N_DICT__
global.window = {{
  __HB_I18N_DICT__: {{
    auth: {{
      show_password: 'पासवर्ड दिखाएं',
      hide_password: 'पासवर्ड छिपाएं'
    }}
  }}
}};
btn1.dispatchClick();
assert.strictEqual(input1.type, 'text');
assert.strictEqual(btn1.getAttribute('data-i18n-aria-label'), 'auth.hide_password');
assert.strictEqual(btn1.getAttribute('aria-label'), 'पासवर्ड छिपाएं');
btn1.dispatchClick();
assert.strictEqual(input1.type, 'password');
assert.strictEqual(btn1.getAttribute('data-i18n-aria-label'), 'auth.show_password');
assert.strictEqual(btn1.getAttribute('aria-label'), 'पासवर्ड दिखाएं');
delete global.window;
"""
        proc = subprocess.run(
            ["node", "-e", node_script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
