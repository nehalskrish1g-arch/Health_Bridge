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
    return match.group(1) if match else ""


class Phase10EPWATests(unittest.TestCase):
    def setUp(self) -> None:
        auth_service.reset_all_rate_limits()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_pwa.db"
        os.environ["AUTH_DB_PATH"] = str(self.db_path)
        self.app = create_app("testing")
        self.app.config["AUTH_DB_PATH"] = str(self.db_path)
        auth_service.init_auth_db(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.environ.pop("AUTH_DB_PATH", None)
        auth_service.reset_all_rate_limits()
        self.tmpdir.cleanup()

    def test_manifest_icons_sw_and_offline_routes(self) -> None:
        m_resp = self.client.get("/manifest.webmanifest")
        self.assertEqual(m_resp.status_code, 200)
        self.assertIn("manifest+json", m_resp.content_type)
        manifest = json.loads(m_resp.get_data(as_text=True))
        self.assertEqual(manifest["short_name"], "HealthBridge")
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["start_url"], "/")
        self.assertTrue(manifest["theme_color"])
        self.assertTrue(manifest["background_color"])
        self.assertGreaterEqual(len(manifest["icons"]), 2)
        for icon in manifest["icons"]:
            icon_resp = self.client.get(icon["src"])
            self.assertEqual(icon_resp.status_code, 200, icon["src"])

        sw_resp = self.client.get("/sw.js")
        self.assertEqual(sw_resp.status_code, 200)
        self.assertEqual(sw_resp.headers.get("Service-Worker-Allowed"), "/")
        self.assertIn("no-cache", sw_resp.headers.get("Cache-Control", ""))

        off_resp = self.client.get("/offline")
        self.assertEqual(off_resp.status_code, 200)
        off_html = off_resp.get_data(as_text=True)
        self.assertIn("You Are Currently Offline", off_html)
        self.assertIn("not simulated offline", off_html)

        home_html = self.client.get("/").get_data(as_text=True)
        self.assertIn('rel="manifest" href="/manifest.webmanifest"', home_html)
        self.assertIn("/static/js/pwa.js", home_html)

    def test_sensitive_and_authenticated_routes_send_no_store_private(self) -> None:
        for route in ("/login", "/register", "/admin/login", "/care-ai", "/privacy", "/disclaimer"):
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, route)
            cc = r.headers.get("Cache-Control", "")
            self.assertIn("no-store", cc, route)
            self.assertIn("private", cc, route)

        # Unauthenticated / should NOT have no-store so approved public page can be NetworkFirst cached
        guest_home = self.client.get("/")
        self.assertNotIn("no-store", guest_home.headers.get("Cache-Control", ""))

        # Authenticated / MUST have no-store, private so user session HTML is never cached
        auth_service.register_user(str(self.db_path), "PWA User", "pwa@example.com", "PwaPass123!", "PwaPass123!")
        csrf = _extract_csrf_token(self.client.get("/login").get_data(as_text=True))
        self.client.post("/login", data={"csrf_token": csrf, "email": "pwa@example.com", "password": "PwaPass123!"})
        auth_home = self.client.get("/")
        self.assertIn("no-store", auth_home.headers.get("Cache-Control", ""))
        self.assertIn("private", auth_home.headers.get("Cache-Control", ""))

    def test_sw_cache_rules_and_pwa_js_behaviour_via_node(self) -> None:
        sw_path = Path("static/sw.js").resolve()
        pwa_path = Path("static/js/pwa.js").resolve()
        node_script = f"""
const assert = require('assert');
const sw = require({json.dumps(str(sw_path))});
const {{ initPWA }} = require({json.dumps(str(pwa_path))});

// 1. SW versioning & classification
assert.strictEqual(sw.CACHE_VERSION, 'hb-pwa-v5');
assert.strictEqual(sw.classifyRequest('GET', '/static/css/style.css', true, false), 'static_cache_first');
assert.strictEqual(sw.classifyRequest('GET', '/static/js/main.js', true, false), 'static_cache_first');
assert.strictEqual(sw.classifyRequest('GET', '/static/icons/icon-192.png', true, false), 'static_cache_first');
assert.strictEqual(sw.classifyRequest('GET', '/static/i18n/ta.json', true, false), 'static_cache_first');

for (const pub of ['/', '/health-awareness', '/screening-guidance', '/nhis-research', '/brfss-research']) {{
  assert.strictEqual(sw.classifyRequest('GET', pub, true, false), 'public_network_first');
}}

for (const priv of [
  '/login', '/register', '/logout', '/admin', '/admin/login', '/profile',
  '/appearance', '/care-ai', '/privacy', '/disclaimer',
  '/api/careai/chat', '/api/careai/pharmacy-discovery',
  '/api/brfss-research-explorer', '/api/screening-guidance', '/api/appearance'
]) {{
  assert.strictEqual(sw.classifyRequest('GET', priv, true, false), 'network_only', priv);
}}

// Non-GET, cross-origin, and Authorization header must be network_only
assert.strictEqual(sw.classifyRequest('POST', '/api/careai/chat', true, false), 'network_only');
assert.strictEqual(sw.classifyRequest('GET', '/', false, false), 'network_only');
assert.strictEqual(sw.classifyRequest('GET', '/', true, true), 'network_only');

// 2. Response cacheability checks & multi-directive Cache-Control parsing
const makeResp = (ok, type, headers = {{}}, body = 'ok', status = 200) => ({{
  ok,
  status,
  type,
  body,
  headers: {{ get: (k) => headers[k] || null }},
  clone() {{ return makeResp(ok, type, headers, body, status); }}
}});
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'basic', {{}})), true);
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'basic', {{ 'Set-Cookie': 'session=abc' }})), false);
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'basic', {{ 'Cache-Control': 'public, max-age=0, NO-STORE' }})), false);
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'basic', {{ 'Cache-Control': 'PRIVATE, must-revalidate' }})), false);
assert.strictEqual(sw.isCacheableResponse(makeResp(false, 'basic', {{}})), false);
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'cors', {{}})), false);
assert.strictEqual(sw.isCacheableResponse(makeResp(true, 'basic', {{}}, 'partial', 206)), false);

// 3. Page expiry check (>24h expired)
const now = Date.now();
const freshDate = new Date(now - 60 * 1000).toUTCString();
const staleDate = new Date(now - 25 * 60 * 60 * 1000).toUTCString();
assert.strictEqual(sw.isCachedPageFresh(makeResp(true, 'basic', {{ Date: freshDate }}), now), true);
assert.strictEqual(sw.isCachedPageFresh(makeResp(true, 'basic', {{ Date: staleDate }}), now), false);

// 4. pwa.js registration, install prompt, offline indicator, and update banner
function makeEl(hidden = true) {{
  const listeners = {{}};
  return {{
    hidden,
    addEventListener(ev, fn) {{ listeners[ev] = listeners[ev] || []; listeners[ev].push(fn); }},
    dispatch(ev) {{ (listeners[ev] || []).forEach(fn => fn()); }}
  }};
}}
const installBtn = makeEl(true);
const offlineBar = makeEl(true);
const updateBar = makeEl(true);
const updateBtn = makeEl(false);
const dismissBtn = makeEl(false);
const winListeners = {{}};
let registeredPath = null;
let prompted = false;
let postedMsg = null;

const fakeWin = {{
  navigator: {{
    onLine: false,
    serviceWorker: {{
      controller: {{}},
      register(p) {{
        registeredPath = p;
        return Promise.resolve({{
          waiting: {{ postMessage(m) {{ postedMsg = m; }} }},
          addEventListener() {{}}
        }});
      }},
      addEventListener() {{}}
    }}
  }},
  addEventListener(ev, fn) {{ winListeners[ev] = winListeners[ev] || []; winListeners[ev].push(fn); }}
}};
const fakeDoc = {{
  readyState: 'complete',
  getElementById(id) {{
    if (id === 'hb-pwa-install-btn') return installBtn;
    if (id === 'hb-offline-indicator') return offlineBar;
    if (id === 'hb-pwa-update-banner') return updateBar;
    if (id === 'hb-pwa-update-btn') return updateBtn;
    if (id === 'hb-pwa-dismiss-btn') return dismissBtn;
    return null;
  }}
}};

initPWA(fakeWin, fakeDoc);
assert.strictEqual(offlineBar.hidden, false);
fakeWin.navigator.onLine = true;
(winListeners['online'] || []).forEach(fn => fn());
assert.strictEqual(offlineBar.hidden, true);

(winListeners['beforeinstallprompt'] || []).forEach(fn => fn({{
  preventDefault() {{}},
  prompt() {{ prompted = true; }},
  userChoice: Promise.resolve({{ outcome: 'accepted' }})
}}));
assert.strictEqual(installBtn.hidden, false);
installBtn.dispatch('click');
assert.strictEqual(prompted, true);

setTimeout(() => {{
  assert.strictEqual(registeredPath, '/sw.js');
  assert.strictEqual(updateBar.hidden, false);
  updateBtn.dispatch('click');
  assert.deepStrictEqual(postedMsg, {{ type: 'SKIP_WAITING' }});
  assert.strictEqual(updateBar.hidden, true);
}}, 20);
"""
        proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_simulated_cache_api_privacy_and_isolation_via_node(self) -> None:
        sw_path = Path("static/sw.js").resolve()
        node_script = f"""
const assert = require('assert');
const sw = require({json.dumps(str(sw_path))});

function makeResp(body, headers = {{}}, ok = true, status = 200, type = 'basic') {{
  return {{
    ok, status, type, body,
    headers: {{
      get(k) {{
        const target = k.toLowerCase();
        for (const [hk, hv] of Object.entries(headers)) {{
          if (hk.toLowerCase() === target) return hv;
        }}
        return null;
      }}
    }},
    clone() {{ return makeResp(body, headers, ok, status, type); }}
  }};
}}

function makeSimulatedCaches() {{
  const stores = new Map();
  const putLog = [];
  function getStore(name) {{
    if (!stores.has(name)) stores.set(name, new Map());
    const map = stores.get(name);
    return {{
      async match(req) {{ return map.get(typeof req === 'string' ? req : req.url) || null; }},
      async put(req, resp) {{
        const key = typeof req === 'string' ? req : req.url;
        putLog.push({{ cache: name, key }});
        map.set(key, resp);
      }}
    }};
  }}
  return {{
    putLog,
    async open(name) {{ return getStore(name); }},
    async match(key) {{
      for (const s of stores.values()) {{
        if (s.has(key)) return s.get(key);
      }}
      return null;
    }}
  }};
}}

(async () => {{
  const caches = makeSimulatedCaches();
  const origin = 'http://127.0.0.1:5000';
  const makeReq = (path, mode = 'navigate') => ({{
    url: origin + path,
    method: 'GET',
    mode,
    headers: {{ get: () => null }}
  }});

  // 1. Response with Cache-Control: no-store is NOT cached
  let r = await sw.handleFetch(makeReq('/'), {{
    caches, origin,
    fetch: async () => makeResp('secret', {{ 'Cache-Control': 'no-store' }})
  }});
  assert.strictEqual(r.body, 'secret');
  assert.strictEqual(caches.putLog.length, 0);

  // 2. Response with Cache-Control: private is NOT cached
  r = await sw.handleFetch(makeReq('/health-awareness'), {{
    caches, origin,
    fetch: async () => makeResp('private-page', {{ 'Cache-Control': 'private, max-age=60' }})
  }});
  assert.strictEqual(r.body, 'private-page');
  assert.strictEqual(caches.putLog.length, 0);

  // 3. Response containing Set-Cookie is NOT cached
  r = await sw.handleFetch(makeReq('/nhis-research'), {{
    caches, origin,
    fetch: async () => makeResp('cookie-page', {{ 'Set-Cookie': 'session=xyz; HttpOnly' }})
  }});
  assert.strictEqual(r.body, 'cookie-page');
  assert.strictEqual(caches.putLog.length, 0);

  // 4. Ordinary approved public response IS cached
  r = await sw.handleFetch(makeReq('/'), {{
    caches, origin,
    fetch: async () => makeResp('guest-public-home', {{ 'Cache-Control': 'public, max-age=60' }})
  }});
  assert.strictEqual(r.body, 'guest-public-home');
  assert.strictEqual(caches.putLog.length, 1);

  // 5. Authenticated response on '/' (no-store, private) is NOT cached AND previous guest cache does NOT override it
  r = await sw.handleFetch(makeReq('/'), {{
    caches, origin,
    fetch: async () => makeResp('authenticated-alice-home', {{ 'Cache-Control': 'no-store, private' }})
  }});
  assert.strictEqual(r.body, 'authenticated-alice-home');
  assert.strictEqual(caches.putLog.length, 1); // still 1, not 2!
  const cachedHome = await (await caches.open(sw.PAGES_CACHE)).match(origin + '/');
  assert.strictEqual(cachedHome.body, 'guest-public-home');
}})().catch(err => {{ console.error(err); process.exit(1); }});
"""
        proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
