/**
 * Phase 8C — Vanilla JavaScript for UI Interactions & Static JSON i18n
 * Strictly excluded: ML predictions, model loading, backend API calls,
 * screening intervals, risk calculations, runtime machine translation,
 * or persistence of questionnaire/health data.
 */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Responsive Mobile Drawer & Desktop Sidebar Collapse
  const navToggle = document.getElementById("nav-toggle");
  const mainNav = document.getElementById("main-nav");
  const hbSidebar = document.getElementById("hb-sidebar");
  const sidebarBackdrop = document.getElementById("sidebar-backdrop");
  const sidebarCollapseBtn = document.getElementById("sidebar-collapse-btn");

  function setDrawerOpen(open) {
    if (hbSidebar) {
      hbSidebar.classList.toggle("open", open);
    }
    if (mainNav) {
      mainNav.classList.toggle("open", open);
    }
    if (sidebarBackdrop) {
      sidebarBackdrop.hidden = !open;
    }
    if (navToggle) {
      navToggle.setAttribute("aria-expanded", String(open));
    }
  }

  if (navToggle) {
    navToggle.addEventListener("click", function () {
      const isOpen = hbSidebar
        ? !hbSidebar.classList.contains("open")
        : mainNav
        ? !mainNav.classList.contains("open")
        : false;
      setDrawerOpen(isOpen);
    });
  }

  if (sidebarBackdrop) {
    sidebarBackdrop.addEventListener("click", function () {
      setDrawerOpen(false);
    });
  }

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && hbSidebar && hbSidebar.classList.contains("open")) {
      setDrawerOpen(false);
    }
  });

  if (sidebarCollapseBtn) {
    sidebarCollapseBtn.addEventListener("click", function () {
      const collapsed = document.body.classList.toggle("hb-sidebar-collapsed");
      sidebarCollapseBtn.setAttribute("aria-expanded", String(!collapsed));
    });
  }

  // 2. Screening-Guidance Foundation Submission (Transient in-memory POST with CSRF)
  const previewBtn = document.getElementById("prototype-preview-btn");
  const prototypeNotice = document.getElementById("prototype-submit-notice");
  const prototypeNoticeBody = prototypeNotice
    ? prototypeNotice.querySelector("p")
    : null;
  const prototypeNoticeTitle = prototypeNotice
    ? prototypeNotice.querySelector("strong")
    : null;

  function getActiveTranslationDict() {
    const activeLang = document.documentElement.lang || "en";
    return translationCache[activeLang] || translationCache.en || null;
  }

  function showGuidanceFeedback(messageKey, fallbackText) {
    if (!prototypeNotice) {
      return;
    }
    const dict = getActiveTranslationDict();
    const localized = dict ? getNestedValue(dict, messageKey) : null;
    if (prototypeNoticeBody) {
      prototypeNoticeBody.textContent = localized || fallbackText;
    }
    if (prototypeNoticeTitle && dict) {
      const titleText = getNestedValue(dict, "guidance.submit_notice_title");
      if (titleText) {
        prototypeNoticeTitle.textContent = titleText;
      }
    }
    prototypeNotice.classList.add("visible");
    prototypeNotice.focus();
  }

  if (previewBtn && prototypeNotice) {
    previewBtn.addEventListener("click", function () {
      if (previewBtn.disabled) {
        return;
      }

      const csrfMeta = document.querySelector('meta[name="csrf-token"]');
      const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";
      if (!csrfToken) {
        showGuidanceFeedback(
          "guidance.err_request_failed",
          "Backend validation is not available in this static preview."
        );
        return;
      }

      previewBtn.disabled = true;

      const ageEl = document.getElementById("age-range");
      const priorEl = document.querySelector(
        'input[name="prior_screening"]:checked'
      );
      const testTypeEl = document.getElementById("test-type");
      const yearEl = document.getElementById("last-test-year");
      const riskEls = document.querySelectorAll(
        'input[name="risk_context"]:checked'
      );

      const riskContext = [];
      for (let i = 0; i < riskEls.length; i += 1) {
        riskContext.push(riskEls[i].value);
      }

      const payload = {
        age_range: ageEl ? ageEl.value : "",
        prior_screening: priorEl ? priorEl.value : "",
        test_type: testTypeEl ? testTypeEl.value : "",
        last_test_year: yearEl ? yearEl.value : "",
        risk_context: riskContext,
      };

      fetch("/api/screening-guidance", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken,
        },
        body: JSON.stringify(payload),
      })
        .then(function (response) {
          return response.json().then(function (data) {
            return { ok: response.ok, data: data };
          });
        })
        .then(function (result) {
          previewBtn.disabled = false;
          if (result.ok && result.data && result.data.guidance_key) {
            showGuidanceFeedback(
              result.data.guidance_key,
              "Your responses were validated in memory. Authoritative screening-guideline rules are deferred to a later phase."
            );
          } else {
            const errKey =
              (result.data && result.data.error_key) ||
              "guidance.err_request_failed";
            showGuidanceFeedback(
              errKey,
              "Please complete the required selections with valid values."
            );
          }
        })
        .catch(function () {
          previewBtn.disabled = false;
          showGuidanceFeedback(
            "guidance.err_request_failed",
            "Unable to reach the validation service. Please try again."
          );
        });
    });
  }

  // 2b. BRFSS Research Explorer Submission (POST /api/brfss-research-explorer)
  const explorerBtn = document.getElementById("brfss-explorer-submit-btn");
  const explorerStatus = document.getElementById("brfss-explorer-status");
  const explorerStatusText = document.getElementById("brfss-explorer-status-text");
  const explorerResult = document.getElementById("brfss-explorer-result");
  const explorerScoreVal = document.getElementById("brfss-explorer-score-value");
  const explorerExplainBtn = document.getElementById("brfss-score-explain-btn");
  const explorerThresholdVal = document.getElementById("brfss-explorer-threshold-value");
  const explorerPattern = document.getElementById("brfss-explorer-pattern");
  const explorerDisclaimer = document.getElementById("brfss-explorer-disclaimer");
  let latestBrfssExplainContext = null;

  function getLocalizedText(keyPath, fallbackText) {
    const dict = getActiveTranslationDict();
    const localized = dict ? getNestedValue(dict, keyPath) : null;
    return localized || fallbackText;
  }

  function isValidExplorerResponse(data) {
    return Boolean(
      data &&
      data.status === "ok" &&
      typeof data.research_score === "number" &&
      Number.isFinite(data.research_score) &&
      typeof data.threshold === "number" &&
      Number.isFinite(data.threshold) &&
      typeof data.pattern_key === "string" &&
      data.pattern_key.length > 0 &&
      typeof data.disclaimer_key === "string" &&
      data.disclaimer_key.length > 0
    );
  }

  function showExplorerStatus(messageKey, fallbackText) {
    latestBrfssExplainContext = null;
    if (explorerExplainBtn) {
      explorerExplainBtn.hidden = true;
    }
    if (explorerResult) {
      explorerResult.classList.remove("visible");
    }
    if (explorerStatusText) {
      explorerStatusText.setAttribute("data-i18n", messageKey);
      explorerStatusText.textContent = getLocalizedText(messageKey, fallbackText);
    }
    if (explorerStatus) {
      explorerStatus.classList.add("visible");
      explorerStatus.focus();
    }
  }

  function showExplorerResult(data) {
    if (explorerStatus) {
      explorerStatus.classList.remove("visible");
    }
    if (explorerScoreVal) {
      explorerScoreVal.textContent = Number(data.research_score).toFixed(4);
    }
    latestBrfssExplainContext = {
      score: Number(data.research_score).toFixed(4),
      threshold: Number(data.threshold).toFixed(2),
      pattern:
        data.pattern_key === "brfss_explorer.pattern_up_to_date_aligned"
          ? "up_to_date"
          : "not_up_to_date",
    };
    if (explorerExplainBtn) {
      explorerExplainBtn.hidden = false;
    }
    if (explorerThresholdVal) {
      explorerThresholdVal.textContent = Number(data.threshold).toFixed(2);
    }
    if (explorerPattern) {
      explorerPattern.setAttribute("data-i18n", data.pattern_key);
      explorerPattern.textContent = getLocalizedText(
        data.pattern_key,
        "Survey-pattern alignment result received."
      );
    }
    if (explorerDisclaimer) {
      explorerDisclaimer.setAttribute("data-i18n", data.disclaimer_key);
      explorerDisclaimer.textContent = getLocalizedText(
        data.disclaimer_key,
        "This score is an uncalibrated survey-pattern model output, not a calibrated probability, cancer-risk estimate, diagnosis, or verification of your actual screening status."
      );
    }
    if (explorerResult) {
      explorerResult.classList.add("visible");
      explorerResult.focus();
    }
  }

  function parseSelectInt(elementId) {
    const el = document.getElementById(elementId);
    if (!el || el.value === "") {
      return null;
    }
    const parsed = Number(el.value);
    return Number.isInteger(parsed) ? parsed : null;
  }

  if (explorerExplainBtn) {
    explorerExplainBtn.addEventListener("click", function () {
      if (!latestBrfssExplainContext) {
        return;
      }
      const params = new URLSearchParams({
        brfss_explain: "1",
        score: latestBrfssExplainContext.score,
        threshold: latestBrfssExplainContext.threshold,
        pattern: latestBrfssExplainContext.pattern,
      });
      window.location.href = "/care-ai?" + params.toString();
    });
  }

  if (explorerBtn && explorerStatus && explorerResult) {
    explorerBtn.addEventListener("click", function () {
      if (explorerBtn.disabled) {
        return;
      }

      const csrfMeta = document.querySelector('meta[name="csrf-token"]');
      const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";
      if (!csrfToken) {
        showExplorerStatus(
          "brfss_explorer.err_csrf",
          "Security verification failed or expired. Refresh the page and try again."
        );
        return;
      }

      const payload = {
        _AGE80: parseSelectInt("brfss-age"),
        _SEX: parseSelectInt("brfss-sex"),
        _BMI5CAT: parseSelectInt("brfss-bmi"),
        _SMOKER3: parseSelectInt("brfss-smoker"),
        DIABETES: parseSelectInt("brfss-diabetes"),
        EXERCISE: parseSelectInt("brfss-exercise"),
      };

      explorerBtn.disabled = true;
      showExplorerStatus(
        "brfss_explorer.loading",
        "Computing survey-pattern research score..."
      );

      fetch("/api/brfss-research-explorer", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken,
        },
        body: JSON.stringify(payload),
      })
        .then(function (response) {
          return response
            .json()
            .then(function (data) {
              return { status: response.status, ok: response.ok, data: data };
            })
            .catch(function () {
              return { status: response.status, ok: false, data: null };
            });
        })
        .then(function (result) {
          explorerBtn.disabled = false;
          if (result.ok && isValidExplorerResponse(result.data)) {
            showExplorerResult(result.data);
            return;
          }

          if (result.status === 403) {
            showExplorerStatus(
              "brfss_explorer.err_csrf",
              "Security verification failed or expired. Refresh the page and try again."
            );
          } else if (result.status === 400 || result.status === 413) {
            showExplorerStatus(
              "brfss_explorer.err_validation",
              "Please enter valid survey-profile values for all six required fields (age 45–75)."
            );
          } else {
            showExplorerStatus(
              "brfss_explorer.err_service_unavailable",
              "The BRFSS research inference service is currently unavailable. Please try again later."
            );
          }
        })
        .catch(function () {
          explorerBtn.disabled = false;
          showExplorerStatus(
            "brfss_explorer.err_service_unavailable",
            "The BRFSS research inference service is currently unavailable. Please try again later."
          );
        });
    });
  }

  // 3. Static JSON Multilingual Support (en, ta, te, hi)
  const SUPPORTED_LANGS = ["en", "ta", "te", "hi"];
  const STORAGE_KEY = "preferred_language";
  const FALLBACK_MSG_DEFAULT =
    "The selected language file could not be loaded. Displaying English as the fallback language.";
  const langSelect = document.getElementById("language-select");
  const langStatus = document.getElementById("language-placeholder-status");
  const translationCache = {};
  let latestRequestId = 0;

  function getNestedValue(obj, keyPath) {
    const parts = keyPath.split(".");
    let current = obj;
    for (let i = 0; i < parts.length; i += 1) {
      if (current && Object.prototype.hasOwnProperty.call(current, parts[i])) {
        current = current[parts[i]];
      } else {
        return null;
      }
    }
    return typeof current === "string" ? current : null;
  }

  function getSavedLanguage() {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved && SUPPORTED_LANGS.indexOf(saved) !== -1) {
        return saved;
      }
    } catch (_err) {
      // Ignore storage errors if blocked by browser privacy settings
    }
    return "en";
  }

  function saveLanguage(lang) {
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
    } catch (_err) {
      // Ignore storage errors if blocked by browser privacy settings
    }
  }

  function applyTranslations(dict, lang) {
    document.documentElement.lang = lang;
    window.__HB_I18N_DICT__ = dict;

    const titleEl = document.querySelector("title[data-i18n-title]");
    if (titleEl) {
      const titleKey = titleEl.getAttribute("data-i18n-title");
      const titleVal = getNestedValue(dict, titleKey);
      if (titleVal !== null) {
        document.title = titleVal;
      }
    }

    const textEls = document.querySelectorAll("[data-i18n]");
    for (let i = 0; i < textEls.length; i += 1) {
      const key = textEls[i].getAttribute("data-i18n");
      const val = getNestedValue(dict, key);
      if (val !== null) {
        textEls[i].textContent = val;
      }
    }

    const htmlEls = document.querySelectorAll("[data-i18n-html]");
    for (let i = 0; i < htmlEls.length; i += 1) {
      const key = htmlEls[i].getAttribute("data-i18n-html");
      const val = getNestedValue(dict, key);
      if (val !== null) {
        htmlEls[i].innerHTML = val;
      }
    }

    const placeholderEls = document.querySelectorAll("[data-i18n-placeholder]");
    for (let i = 0; i < placeholderEls.length; i += 1) {
      const key = placeholderEls[i].getAttribute("data-i18n-placeholder");
      const val = getNestedValue(dict, key);
      if (val !== null) {
        placeholderEls[i].setAttribute("placeholder", val);
      }
    }

    const ariaEls = document.querySelectorAll("[data-i18n-aria-label]");
    for (let i = 0; i < ariaEls.length; i += 1) {
      const key = ariaEls[i].getAttribute("data-i18n-aria-label");
      const val = getNestedValue(dict, key);
      if (val !== null) {
        ariaEls[i].setAttribute("aria-label", val);
      }
    }

    const titleAttrEls = document.querySelectorAll("[data-i18n-title]:not(title)");
    for (let i = 0; i < titleAttrEls.length; i += 1) {
      const key = titleAttrEls[i].getAttribute("data-i18n-title");
      const val = getNestedValue(dict, key);
      if (val !== null) {
        titleAttrEls[i].setAttribute("title", val);
      }
    }
  }

  function fetchTranslation(lang) {
    if (translationCache[lang]) {
      return Promise.resolve(translationCache[lang]);
    }
    return fetch("/static/i18n/" + lang + ".json")
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (json) {
        translationCache[lang] = json;
        return json;
      });
  }

  function showFallbackNotice(enDict) {
    if (langStatus) {
      const msg =
        (enDict && getNestedValue(enDict, "meta.lang_fallback_notice")) ||
        FALLBACK_MSG_DEFAULT;
      langStatus.textContent = msg;
      langStatus.classList.add("visible");
    }
  }

  function clearFallbackNotice() {
    if (langStatus) {
      langStatus.textContent = "";
      langStatus.classList.remove("visible");
    }
  }

  function switchLanguage(requestedLang) {
    const targetLang =
      SUPPORTED_LANGS.indexOf(requestedLang) !== -1 ? requestedLang : "en";
    latestRequestId += 1;
    const requestId = latestRequestId;

    return fetchTranslation(targetLang)
      .then(function (dict) {
        if (requestId !== latestRequestId) {
          return null;
        }
        applyTranslations(dict, targetLang);
        if (langSelect) {
          langSelect.value = targetLang;
        }
        saveLanguage(targetLang);
        clearFallbackNotice();
        return null;
      })
      .catch(function () {
        if (requestId !== latestRequestId) {
          return null;
        }
        if (langSelect) {
          langSelect.value = "en";
        }
        document.documentElement.lang = "en";
        saveLanguage("en");
        if (targetLang !== "en") {
          return fetchTranslation("en")
            .then(function (enDict) {
              if (requestId !== latestRequestId) {
                return;
              }
              applyTranslations(enDict, "en");
              showFallbackNotice(enDict);
            })
            .catch(function () {
              if (requestId !== latestRequestId) {
                return;
              }
              showFallbackNotice(null);
            });
        }
        showFallbackNotice(null);
        return null;
      });
  }

  let initialTranslationPromise = Promise.resolve(null);

  if (langSelect) {
    const initialLang = getSavedLanguage();
    langSelect.value = initialLang;

    if (initialLang !== "en") {
      initialTranslationPromise = switchLanguage(initialLang);
    } else {
      document.documentElement.lang = "en";
      const initialRequestId = latestRequestId;
      initialTranslationPromise = fetchTranslation("en")
        .then(function (dict) {
          if (
            initialRequestId !== latestRequestId ||
            (document.documentElement.lang &&
              document.documentElement.lang !== "en")
          ) {
            return null;
          }
          applyTranslations(dict, "en");
          return dict;
        })
        .catch(function () {
          return null;
        });
    }

    langSelect.addEventListener("change", function () {
      switchLanguage(langSelect.value);
    });
  }

  window.__initialTranslationPromise = initialTranslationPromise;
});
