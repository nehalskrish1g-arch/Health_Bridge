(function () {
  "use strict";

  function getLocalizedLabel(key, fallback) {
    var dict = typeof window !== "undefined" ? window.__HB_I18N_DICT__ : null;
    if (dict && typeof dict === "object") {
      var parts = key.split(".");
      var cur = dict;
      for (var i = 0; i < parts.length; i += 1) {
        if (cur && typeof cur === "object" && Object.prototype.hasOwnProperty.call(cur, parts[i])) {
          cur = cur[parts[i]];
        } else {
          cur = null;
          break;
        }
      }
      if (typeof cur === "string" && cur.trim()) {
        return cur;
      }
    }
    return fallback;
  }

  function togglePasswordField(btn, rootDoc) {
    var doc = rootDoc || document;
    if (!btn) {
      return false;
    }
    var targetId = btn.getAttribute("data-password-toggle");
    if (!targetId) {
      return false;
    }
    var input = doc.getElementById(targetId);
    if (!input) {
      return false;
    }

    var nextVisible = input.type === "password";
    var labelKey = nextVisible ? "auth.hide_password" : "auth.show_password";
    var fallback = nextVisible ? "Hide password" : "Show password";
    input.type = nextVisible ? "text" : "password";
    btn.setAttribute("aria-pressed", nextVisible ? "true" : "false");
    btn.setAttribute("data-i18n-aria-label", labelKey);
    btn.setAttribute("aria-label", getLocalizedLabel(labelKey, fallback));

    var showIcon = btn.querySelector(".hb-icon-show");
    var hideIcon = btn.querySelector(".hb-icon-hide");
    if (showIcon) {
      showIcon.hidden = nextVisible;
    }
    if (hideIcon) {
      hideIcon.hidden = !nextVisible;
    }
    return nextVisible;
  }

  function initPasswordToggles(rootDoc) {
    var doc = rootDoc || document;
    var buttons = doc.querySelectorAll("[data-password-toggle]");
    buttons.forEach(function (btn) {
      if (btn.dataset && btn.dataset.pwToggleBound === "1") {
        return;
      }
      if (btn.dataset) {
        btn.dataset.pwToggleBound = "1";
      }
      btn.addEventListener("click", function () {
        togglePasswordField(btn, doc);
      });
    });
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      togglePasswordField: togglePasswordField,
      initPasswordToggles: initPasswordToggles
    };
  }

  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        initPasswordToggles(document);
      });
    } else {
      initPasswordToggles(document);
    }
  }
})();
