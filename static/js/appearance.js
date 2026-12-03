(function () {
  "use strict";

  var STORAGE_KEY = "hb_appearance_prefs";

  var DEFAULTS = {
    theme: "light",
    text_size: "medium",
    font_style: "default",
    line_spacing: "normal",
    text_spacing: "normal"
  };

  var ALLOWLISTS = {
    theme: ["light", "dark", "system"],
    text_size: ["small", "medium", "large"],
    font_style: ["default", "readable"],
    line_spacing: ["compact", "normal", "relaxed"],
    text_spacing: ["normal", "increased"]
  };

  function sanitizePrefs(raw) {
    var clean = {};
    var source = raw && typeof raw === "object" ? raw : {};
    Object.keys(DEFAULTS).forEach(function (key) {
      var val = source[key];
      if (typeof val === "string" && ALLOWLISTS[key].indexOf(val) !== -1) {
        clean[key] = val;
      } else {
        clean[key] = DEFAULTS[key];
      }
    });
    return clean;
  }

  function resolveTheme(themeValue) {
    if (themeValue === "system") {
      if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
        return "dark";
      }
      return "light";
    }
    return themeValue === "dark" ? "dark" : "light";
  }

  function applyPrefs(prefs) {
    var clean = sanitizePrefs(prefs);
    var root = document.documentElement;
    root.setAttribute("data-hb-theme-mode", clean.theme);
    root.setAttribute("data-hb-theme", resolveTheme(clean.theme));
    root.setAttribute("data-hb-text-size", clean.text_size);
    root.setAttribute("data-hb-font-style", clean.font_style);
    root.setAttribute("data-hb-line-spacing", clean.line_spacing);
    root.setAttribute("data-hb-text-spacing", clean.text_spacing);
    return clean;
  }

  function loadStoredPrefs() {
    if (window.__HB_AUTH_USER__ && window.__HB_USER_APPEARANCE__) {
      return sanitizePrefs(window.__HB_USER_APPEARANCE__);
    }
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        return sanitizePrefs(JSON.parse(raw));
      }
    } catch (_err) {
      // Ignore storage errors in restricted environments
    }
    return sanitizePrefs(DEFAULTS);
  }

  function saveLocalPrefs(prefs) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch (_err) {
      // Ignore storage errors
    }
  }

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") || "" : "";
  }

  function persistPrefs(prefs, statusEl) {
    var clean = applyPrefs(prefs);
    saveLocalPrefs(clean);

    if (!window.__HB_AUTH_USER__) {
      return Promise.resolve(clean);
    }

    return fetch("/api/appearance", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken()
      },
      body: JSON.stringify(clean)
    })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("Failed to save preferences");
        }
        return resp.json();
      })
      .then(function (data) {
        var serverPrefs = data && (data.preferences || data.appearance);
        if (serverPrefs) {
          var serverClean = applyPrefs(serverPrefs);
          window.__HB_USER_APPEARANCE__ = serverClean;
          saveLocalPrefs(serverClean);
          if (statusEl && statusEl.dataset && statusEl.dataset.savedText) {
            statusEl.textContent = statusEl.dataset.savedText;
          }
          return serverClean;
        }
        return clean;
      })
      .catch(function () {
        return clean;
      });
  }

  function syncFormInputs(form, prefs) {
    if (!form) {
      return;
    }
    Object.keys(DEFAULTS).forEach(function (key) {
      var inputs = form.querySelectorAll('input[name="' + key + '"]');
      inputs.forEach(function (input) {
        input.checked = input.value === prefs[key];
      });
    });
  }

  function initAppearance() {
    var currentPrefs = applyPrefs(loadStoredPrefs());

    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      var onSystemChange = function () {
        if (currentPrefs.theme === "system") {
          applyPrefs(currentPrefs);
        }
      };
      if (mq.addEventListener) {
        mq.addEventListener("change", onSystemChange);
      } else if (mq.addListener) {
        mq.addListener(onSystemChange);
      }
    }

    var form = document.getElementById("appearance-form");
    var resetBtn = document.getElementById("appearance-reset-btn");
    var statusEl = document.getElementById("appearance-status");

    if (!form) {
      return;
    }

    syncFormInputs(form, currentPrefs);

    form.addEventListener("change", function (event) {
      var target = event.target;
      if (!target || !target.name || !(target.name in DEFAULTS)) {
        return;
      }
      var nextPrefs = Object.assign({}, currentPrefs);
      nextPrefs[target.name] = target.value;
      currentPrefs = sanitizePrefs(nextPrefs);
      persistPrefs(currentPrefs, statusEl);
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        currentPrefs = sanitizePrefs(DEFAULTS);
        syncFormInputs(form, currentPrefs);
        persistPrefs(currentPrefs, statusEl);
      });
    }
  }

  window.HBAppearance = {
    DEFAULTS: DEFAULTS,
    ALLOWLISTS: ALLOWLISTS,
    sanitizePrefs: sanitizePrefs,
    applyPrefs: applyPrefs
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAppearance);
  } else {
    initAppearance();
  }
})();
