from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from app import create_app
from services import auth_service


def _extract_csrf_token(html: str) -> str:
    match = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
    if match:
        return match.group(1)
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    return match.group(1) if match else ""


class Phase10DProfileMenuAndRemovalTests(unittest.TestCase):
    def setUp(self) -> None:
        auth_service.reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_profile_menu.db"
        os.environ["AUTH_DB_PATH"] = str(self.db_path)
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = str(self.db_path)
        auth_service.init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        auth_service.reset_all_rate_limits()
        self.tmpdir.cleanup()

    def _get_csrf(self, route: str = "/login") -> str:
        resp = self.client.get(route)
        self.assertEqual(resp.status_code, 200)
        tok = _extract_csrf_token(resp.get_data(as_text=True))
        self.assertTrue(tok)
        return tok

    def test_profile_dropdown_guest_user_admin_and_profile_scoping(self) -> None:
        # Guest view
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="hb-profile-menu-btn"', guest_html)
        self.assertIn('href="/login"', guest_html)
        self.assertIn('href="/register"', guest_html)
        self.assertIn('href="/appearance"', guest_html)
        self.assertNotIn('href="/admin"', guest_html)
        self.assertNotIn('href="/profile"', guest_html)

        # Guest /profile redirects to /login
        prof_guest = self.client.get("/profile", follow_redirects=False)
        self.assertEqual(prof_guest.status_code, 302)
        self.assertIn("/login", prof_guest.headers.get("Location", ""))

        # Logout requires POST + CSRF
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 403)

        # Standard user
        auth_service.register_user(str(self.db_path), "Jane Doe", "jane@example.com", "JanePass123!", "JanePass123!")
        auth_service.register_user(str(self.db_path), "Other User", "other@example.com", "OtherPass123!", "OtherPass123!")
        csrf = self._get_csrf("/login")
        self.client.post("/login", data={"csrf_token": csrf, "email": "jane@example.com", "password": "JanePass123!"})

        user_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Jane Doe", user_html)
        self.assertIn('href="/profile"', user_html)
        self.assertIn('href="/appearance"', user_html)
        self.assertIn('action="/logout"', user_html)
        self.assertNotIn('href="/admin"', user_html)
        self.assertEqual(self.client.get("/admin").status_code, 403)

        prof_html = self.client.get("/profile").get_data(as_text=True)
        self.assertIn("Jane Doe", prof_html)
        self.assertIn("jane@example.com", prof_html)
        self.assertNotIn("other@example.com", prof_html)
        self.assertNotIn("scrypt", prof_html)

        # Admin user sees Admin Dashboard in dropdown
        auth_service.create_admin_user(str(self.db_path), "Admin User", "admin@example.com", "AdminPass123!")
        admin_client = self.app.test_client()
        acsf = _extract_csrf_token(admin_client.get("/admin/login").get_data(as_text=True))
        admin_client.post("/admin/login", data={"csrf_token": acsf, "email": "admin@example.com", "password": "AdminPass123!"})
        admin_home = admin_client.get("/").get_data(as_text=True)
        self.assertIn('href="/admin"', admin_home)
        self.assertIn("Admin Dashboard", admin_home)

    def test_profile_menu_js_open_close_escape_outside_click_and_arrows(self) -> None:
        js_path = Path("static/js/profile_menu.js").resolve()
        node_script = f"""
const assert = require('assert');
const {{ initProfileMenu }} = require({json.dumps(str(js_path))});

function makeNode(attrs = {{}}) {{
  const listeners = {{}};
  const attrMap = {{ ...attrs }};
  let focused = false;
  return {{
    hidden: Boolean(attrs.hidden),
    classList: {{
      classes: new Set(),
      toggle(c, force) {{ force ? this.classes.add(c) : this.classes.delete(c); }}
    }},
    getAttribute(k) {{ return k in attrMap ? attrMap[k] : null; }},
    setAttribute(k, v) {{ attrMap[k] = String(v); }},
    addEventListener(ev, fn) {{ listeners[ev] = listeners[ev] || []; listeners[ev].push(fn); }},
    dispatch(ev, payload = {{}}) {{
      (listeners[ev] || []).forEach(fn => fn({{ preventDefault() {{}}, stopPropagation() {{}}, ...payload }}));
    }},
    focus() {{ focused = true; fakeDoc.activeElement = this; }},
    isFocused() {{ return focused; }},
    contains(target) {{ return this._children ? this._children.includes(target) || target === this : target === this; }},
    querySelectorAll() {{ return this._items || []; }}
  }};
}}

const item1 = makeNode();
const item2 = makeNode();
const trigger = makeNode({{ 'aria-expanded': 'false' }});
const dropdown = makeNode({{ hidden: true }});
dropdown._items = [item1, item2];
const container = makeNode();
container._children = [trigger, dropdown, item1, item2];
const outsideNode = makeNode();
const docListeners = {{}};

const fakeDoc = {{
  activeElement: null,
  getElementById(id) {{
    if (id === 'hb-profile-menu') return container;
    if (id === 'hb-profile-menu-btn') return trigger;
    if (id === 'hb-profile-dropdown') return dropdown;
    return null;
  }},
  addEventListener(ev, fn) {{ docListeners[ev] = docListeners[ev] || []; docListeners[ev].push(fn); }}
}};

initProfileMenu(fakeDoc);
assert.strictEqual(dropdown.hidden, true);
assert.strictEqual(trigger.getAttribute('aria-expanded'), 'false');

trigger.dispatch('click');
assert.strictEqual(dropdown.hidden, false);
assert.strictEqual(trigger.getAttribute('aria-expanded'), 'true');

dropdown.dispatch('keydown', {{ key: 'ArrowDown' }});
assert.strictEqual(fakeDoc.activeElement, item1);
dropdown.dispatch('keydown', {{ key: 'ArrowDown' }});
assert.strictEqual(fakeDoc.activeElement, item2);

dropdown.dispatch('keydown', {{ key: 'Escape' }});
assert.strictEqual(dropdown.hidden, true);
assert.strictEqual(trigger.getAttribute('aria-expanded'), 'false');
assert.strictEqual(fakeDoc.activeElement, trigger);

trigger.dispatch('click');
assert.strictEqual(dropdown.hidden, false);
(docListeners['click'] || []).forEach(fn => fn({{ target: outsideNode }}));
assert.strictEqual(dropdown.hidden, true);
"""
        proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_removed_password_reset_routes_return_404(self) -> None:
        for route in ("/forgot-password", "/reset-password/abc123"):
            self.assertEqual(self.client.get(route).status_code, 404)


if __name__ == "__main__":
    unittest.main()
