(function () {
  "use strict";

  var CACHE_VERSION = "hb-pwa-v5";
  var STATIC_CACHE = "hb-static-" + CACHE_VERSION;
  var PAGES_CACHE = "hb-pages-" + CACHE_VERSION;
  var PAGE_CACHE_TTL_MS = 24 * 60 * 60 * 1000;
  var NETWORK_TIMEOUT_MS = 3500;

  var STATIC_ASSETS = [
    "/static/css/style.css?v=20261202i",
    "/static/js/appearance.js?v=20261202",
    "/static/js/password_toggle.js?v=20261202",
    "/static/js/profile_menu.js?v=20261202",
    "/static/js/pwa.js?v=20261202",
    "/static/js/main.js?v=20261202",
    "/static/js/care_ai.js?v=20261202i",
    "/static/icons/icon-192.png",
    "/static/icons/icon-512.png",
    "/static/i18n/en.json",
    "/static/i18n/ta.json",
    "/static/i18n/te.json",
    "/static/i18n/hi.json"
  ];

  var APPROVED_PUBLIC_PAGES = [
    "/",
    "/health-awareness",
    "/screening-guidance",
    "/nhis-research",
    "/brfss-research"
  ];

  var NETWORK_ONLY_PREFIXES = [
    "/api/",
    "/login",
    "/register",
    "/logout",
    "/admin",
    "/profile",
    "/appearance",
    "/care-ai",
    "/privacy",
    "/disclaimer"
  ];

  var STATIC_PREFIXES = [
    "/static/css/",
    "/static/js/",
    "/static/icons/",
    "/static/i18n/"
  ];

  function classifyRequest(method, pathname, isSameOrigin, hasAuthHeader) {
    if (method !== "GET" || !isSameOrigin || hasAuthHeader) {
      return "network_only";
    }
    if (pathname === "/sw.js" || pathname === "/manifest.webmanifest") {
      return "network_only";
    }
    for (var i = 0; i < NETWORK_ONLY_PREFIXES.length; i += 1) {
      if (pathname === NETWORK_ONLY_PREFIXES[i] || pathname.indexOf(NETWORK_ONLY_PREFIXES[i]) === 0) {
        return "network_only";
      }
    }
    for (var j = 0; j < STATIC_PREFIXES.length; j += 1) {
      if (pathname.indexOf(STATIC_PREFIXES[j]) === 0) {
        return "static_cache_first";
      }
    }
    if (APPROVED_PUBLIC_PAGES.indexOf(pathname) !== -1) {
      return "public_network_first";
    }
    return "network_only";
  }

  function parseCacheControlDirectives(headerValue) {
    var directives = [];
    if (!headerValue || typeof headerValue !== "string") {
      return directives;
    }
    var parts = headerValue.split(",");
    for (var i = 0; i < parts.length; i += 1) {
      var token = parts[i].trim().toLowerCase();
      if (!token) {
        continue;
      }
      var eqIdx = token.indexOf("=");
      var name = eqIdx !== -1 ? token.slice(0, eqIdx).trim() : token;
      if (name) {
        directives.push(name);
      }
    }
    return directives;
  }

  function isCacheableResponse(response) {
    if (!response || !response.ok) {
      return false;
    }
    if (typeof response.status === "number" && response.status !== 200) {
      return false;
    }
    if (response.type && response.type !== "basic") {
      return false;
    }
    if (response.headers && typeof response.headers.get === "function") {
      if (response.headers.get("Set-Cookie")) {
        return false;
      }
      var ccDirectives = parseCacheControlDirectives(response.headers.get("Cache-Control"));
      if (ccDirectives.indexOf("no-store") !== -1 || ccDirectives.indexOf("private") !== -1) {
        return false;
      }
    }
    return true;
  }

  function isCachedPageFresh(response, nowMs) {
    if (!response || !response.headers || typeof response.headers.get !== "function") {
      return false;
    }
    var dateStr = response.headers.get("Date");
    if (!dateStr) {
      return true;
    }
    var ts = Date.parse(dateStr);
    if (isNaN(ts)) {
      return true;
    }
    return (nowMs - ts) <= PAGE_CACHE_TTL_MS;
  }

  function fetchWithTimeout(request, timeoutMs, fetchFn) {
    var doFetch = fetchFn || fetch;
    return new Promise(function (resolve, reject) {
      var timer = setTimeout(function () {
        reject(new Error("Network timeout"));
      }, timeoutMs);
      doFetch(request).then(
        function (res) {
          clearTimeout(timer);
          resolve(res);
        },
        function (err) {
          clearTimeout(timer);
          reject(err);
        }
      );
    });
  }

  function handleFetch(req, deps) {
    var d = deps || {};
    var cachesApi = d.caches || caches;
    var fetchFn = d.fetch || fetch;
    var origin = d.origin || (typeof self !== "undefined" && self.location ? self.location.origin : "http://127.0.0.1:5000");

    var url = new URL(req.url);
    var isSameOrigin = url.origin === origin;
    var hasAuth = Boolean(req.headers && typeof req.headers.get === "function" && req.headers.get("Authorization"));
    var strategy = classifyRequest(req.method, url.pathname, isSameOrigin, hasAuth);

    if (strategy === "network_only") {
      if (req.mode === "navigate") {
        return fetchFn(req).catch(function () {
          return cachesApi.match("/offline");
        });
      }
      return null;
    }

    if (strategy === "static_cache_first") {
      return cachesApi.open(STATIC_CACHE).then(function (cache) {
        return cache.match(req).then(function (cached) {
          if (cached) {
            return cached;
          }
          return fetchFn(req).then(function (netResp) {
            if (isCacheableResponse(netResp)) {
              cache.put(req, netResp.clone());
            }
            return netResp;
          });
        });
      });
    }

    if (strategy === "public_network_first") {
      return cachesApi.open(PAGES_CACHE).then(function (cache) {
        return fetchWithTimeout(req, NETWORK_TIMEOUT_MS, fetchFn)
          .then(function (netResp) {
            if (isCacheableResponse(netResp)) {
              cache.put(req, netResp.clone());
            }
            return netResp;
          })
          .catch(function () {
            return cache.match(req).then(function (cached) {
              if (cached && isCachedPageFresh(cached, Date.now())) {
                return cached;
              }
              return cachesApi.match("/offline");
            });
          });
      });
    }

    return null;
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      CACHE_VERSION: CACHE_VERSION,
      STATIC_CACHE: STATIC_CACHE,
      PAGES_CACHE: PAGES_CACHE,
      APPROVED_PUBLIC_PAGES: APPROVED_PUBLIC_PAGES,
      NETWORK_ONLY_PREFIXES: NETWORK_ONLY_PREFIXES,
      parseCacheControlDirectives: parseCacheControlDirectives,
      classifyRequest: classifyRequest,
      isCacheableResponse: isCacheableResponse,
      isCachedPageFresh: isCachedPageFresh,
      handleFetch: handleFetch
    };
  }

  if (typeof self !== "undefined" && typeof self.addEventListener === "function") {
    self.addEventListener("install", function (event) {
      event.waitUntil(
        Promise.all([
          caches.open(STATIC_CACHE).then(function (cache) {
            return cache.addAll(STATIC_ASSETS);
          }),
          caches.open(PAGES_CACHE).then(function (cache) {
            return cache.add("/offline");
          })
        ])
      );
    });

    self.addEventListener("activate", function (event) {
      event.waitUntil(
        caches.keys().then(function (keys) {
          return Promise.all(
            keys.map(function (key) {
              if (key !== STATIC_CACHE && key !== PAGES_CACHE) {
                return caches.delete(key);
              }
              return Promise.resolve();
            })
          );
        }).then(function () {
          return self.clients.claim();
        })
      );
    });

    self.addEventListener("message", function (event) {
      if (event && event.data && event.data.type === "SKIP_WAITING") {
        self.skipWaiting();
      }
    });

    self.addEventListener("fetch", function (event) {
      var responsePromise = handleFetch(event.request, {
        caches: caches,
        fetch: fetch,
        origin: self.location.origin
      });
      if (responsePromise) {
        event.respondWith(responsePromise);
      }
    });
  }
})();
