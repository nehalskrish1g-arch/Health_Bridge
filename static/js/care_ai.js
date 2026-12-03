/**
 * Phase 10D: CareAI Frontend Interaction (Ephemeral In-Memory Session Only)
 * Zero persistence of chat messages, symptom queries, or pharmacy searches.
 */
document.addEventListener("DOMContentLoaded", function () {
  const workspace = document.querySelector(".careai-workspace");
  if (!workspace) {
    return;
  }

  const sidebar = document.getElementById("careai-sidebar");
  const drawerBtn = document.getElementById("careai-mobile-drawer-btn");
  const drawerBackdrop = document.getElementById("careai-drawer-backdrop");
  const collapseBtn = document.getElementById("careai-sidebar-collapse");
  const reopenBtn = document.getElementById("careai-sidebar-reopen");
  const newChatBtn = document.getElementById("careai-new-chat");
  const historyList = document.getElementById("careai-history-list");
  const historyEmpty = document.getElementById("careai-history-empty");
  const authHistoryControls = document.getElementById("careai-auth-history-controls");
  const guestHistoryNote = document.getElementById("careai-guest-history-note");
  const saveHistoryBtn = document.getElementById("careai-save-history-btn");
  const deleteAllHistoryBtn = document.getElementById("careai-delete-all-history");
  const historyStatusEl = document.getElementById("careai-history-status");
  const ephemeralBadgeEl = document.getElementById("careai-ephemeral-badge");

  const historyState = {
    authenticated: false,
    saveEnabled: false,
    savedCount: 0,
    activeConversationId: null,
    savedConversations: [],
  };

  const welcomeEl = document.getElementById("careai-welcome");
  const messagesEl = document.getElementById("careai-messages");
  const scrollEl = document.getElementById("careai-chat-scroll");
  const loadingEl = document.getElementById("careai-loading");
  const errorEl = document.getElementById("careai-error");
  const errorTextEl = document.getElementById("careai-error-text");
  const retryBtn = document.getElementById("careai-retry-btn");

  const composerForm = document.getElementById("careai-composer-form");
  const inputEl = document.getElementById("careai-input");
  const micBtn = document.getElementById("careai-mic-btn");
  const voiceStatusEl = document.getElementById("careai-voice-status");
  const sendBtn = document.getElementById("careai-send-btn");

  const pharmacyToggle = document.getElementById("careai-pharmacy-toggle");
  const pharmacyPanel = document.getElementById("careai-pharmacy-panel");
  const pharmacyClose = document.getElementById("careai-pharmacy-close");
  const pharmacyForm = document.getElementById("careai-pharmacy-form");
  const pharmacyQueryInput = document.getElementById("careai-pharmacy-query");
  const locationBtn = document.getElementById("careai-location-btn");
  const pharmacyResult = document.getElementById("careai-pharmacy-result");

  const doctorTranslateBtn = document.getElementById("careai-doctor-translate-trigger");
  const pharmacyChatFab = document.getElementById("careai-pharmacy-chat-fab");
  const pharmacyPopover = document.getElementById("careai-pharmacy-chat-popover");
  const pharmacyPopoverClose = document.getElementById("careai-pharmacy-popover-close");
  const popoverMessages = document.getElementById("careai-popover-messages");
  const popoverForm = document.getElementById("careai-popover-form");
  const popoverInput = document.getElementById("careai-popover-input");

  const LANG_NAMES = {
    en: "English",
    ta: "Tamil",
    te: "Telugu",
    hi: "Hindi",
  };

  let activeThread = [];
  let sessionThreads = [];
  let lastFailedMessage = "";
  let cachedDict = {};

  function getActiveLang() {
    return document.documentElement.lang || "en";
  }

  function lookupKey(key, fallback) {
    if (!key) {
      return fallback || "";
    }
    const parts = key.split(".");
    let cur = cachedDict;
    for (let i = 0; i < parts.length; i += 1) {
      if (cur && Object.prototype.hasOwnProperty.call(cur, parts[i])) {
        cur = cur[parts[i]];
      } else {
        cur = null;
        break;
      }
    }
    return typeof cur === "string" && cur.trim() ? cur : fallback || key;
  }

  function refreshLocaleCache() {
    const lang = getActiveLang();
    return fetch("/static/i18n/" + lang + ".json")
      .then(function (res) {
        return res.ok ? res.json() : null;
      })
      .then(function (data) {
        if (data) {
          cachedDict = data;
          renderMessages();
        }
      })
      .catch(function () {
        /* Keep existing cachedDict */
      });
  }

  const langSelect = document.getElementById("language-select");
  if (langSelect) {
    langSelect.addEventListener("change", function () {
      stopSpeechSafely();
      stopVoiceInputSafely(true);
      setTimeout(refreshLocaleCache, 120);
    });
  }
  refreshLocaleCache();

  function isBrowserOffline() {
    return typeof navigator !== "undefined" && navigator.onLine === false;
  }

  function resolveCareAIErrorMessage(status, body, err) {
    if (isBrowserOffline()) {
      return lookupKey(
        "careai.err_offline",
        "You are offline. Please check your internet connection and try again."
      );
    }
    const errKey = body && typeof body.error_key === "string" ? body.error_key : "";
    const errCategory = body && typeof body.error_category === "string" ? body.error_category : "";

    if ((err && err.name === "AbortError") || status === 504 || errCategory === "timeout_error") {
      return lookupKey(
        "careai.err_timeout",
        "CareAI timed out while waiting for a response. Please try again."
      );
    }
    if (
      errCategory === "network_error" ||
      status === 0 ||
      (err && err.name === "TypeError")
    ) {
      return lookupKey(
        "careai.err_connection",
        "Unable to connect to CareAI right now. Please check your connection or try again shortly."
      );
    }

    const friendlyFallback = lookupKey(
      "careai.err_quota_exceeded",
      "I'm having a little difficulty processing your request right now. I can still help with available health-awareness information. Please try again in a little while."
    );
    if (errKey === "careai.err_quota_exceeded" || errCategory === "quota_exceeded") {
      return friendlyFallback;
    }
    if (status === 429 || errKey === "careai.err_rate_limited") {
      return lookupKey(
        "careai.err_rate_limited",
        "Too many CareAI requests. Please wait a moment and try again."
      );
    }
    if (
      errCategory === "temporary_service_error" ||
      (status === 503 && !errCategory)
    ) {
      return lookupKey("careai.err_provider_unavailable", friendlyFallback);
    }
    if (
      errCategory === "authentication_error" ||
      errCategory === "model_error" ||
      errCategory === "provider_error" ||
      errCategory === "empty_response" ||
      errCategory === "sdk_missing"
    ) {
      return friendlyFallback;
    }
    if (errKey) {
      return lookupKey(errKey, "Unable to process your message right now. Please try again.");
    }
    if (status >= 500) {
      return lookupKey(
        "careai.err_service_unavailable",
        "CareAI service is currently unavailable. Please try again later."
      );
    }
    return lookupKey("careai.err_generic", "Unable to process your message right now. Please try again.");
  }

  function postCareAIJson(url, payload, timeoutMs) {
    if (isBrowserOffline()) {
      return Promise.reject(new Error(resolveCareAIErrorMessage(0, null, null)));
    }
    const controller = typeof AbortController === "function" ? new AbortController() : null;
    const ms = typeof timeoutMs === "number" ? timeoutMs : 15000;
    const timer = controller ? setTimeout(function () { controller.abort(); }, ms) : null;

    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken(),
      },
      body: JSON.stringify(payload),
      signal: controller ? controller.signal : undefined,
    })
      .then(function (res) {
        return res
          .json()
          .catch(function () {
            return null;
          })
          .then(function (body) {
            return { ok: res.ok, status: res.status, body: body };
          });
      })
      .catch(function (err) {
        throw new Error(resolveCareAIErrorMessage(0, null, err));
      })
      .finally(function () {
        if (timer) {
          clearTimeout(timer);
        }
      });
  }

  const SPEECH_LANG_TAGS = {
    en: "en-IN",
    ta: "ta-IN",
    te: "te-IN",
    hi: "hi-IN",
  };
  let activeSpeechBtn = null;
  let activePauseBtn = null;
  let speechPaused = false;
  let activeRecognition = null;
  let isRecording = false;
  let isSubmitting = false;

  function stopSpeechSafely() {
    if (typeof window !== "undefined" && window.speechSynthesis && typeof window.speechSynthesis.cancel === "function") {
      window.speechSynthesis.cancel();
    }
    if (activeSpeechBtn) {
      if (activeSpeechBtn.dataset && activeSpeechBtn.dataset.iconOnly === "true") {
        activeSpeechBtn.classList.remove("is-speaking");
      } else {
        activeSpeechBtn.textContent = lookupKey("careai.read_aloud_btn", "Read Aloud");
      }
      activeSpeechBtn.setAttribute("aria-pressed", "false");
      activeSpeechBtn = null;
    }
    if (activePauseBtn) {
      activePauseBtn.hidden = true;
      activePauseBtn.textContent = lookupKey("careai.pause_reading_btn", "Pause");
      activePauseBtn.setAttribute("aria-pressed", "false");
      activePauseBtn = null;
    }
    speechPaused = false;
  }

  function pauseSpeechSafely() {
    const synth = typeof window !== "undefined" ? window.speechSynthesis : null;
    if (!synth || typeof synth.pause !== "function" || !activeSpeechBtn || speechPaused) {
      return false;
    }
    synth.pause();
    speechPaused = true;
    if (activePauseBtn) {
      activePauseBtn.textContent = lookupKey("careai.resume_reading_btn", "Resume");
      activePauseBtn.setAttribute("aria-pressed", "true");
    }
    return true;
  }

  function resumeSpeechSafely() {
    const synth = typeof window !== "undefined" ? window.speechSynthesis : null;
    if (!synth || typeof synth.resume !== "function" || !activeSpeechBtn || !speechPaused) {
      return false;
    }
    synth.resume();
    speechPaused = false;
    if (activePauseBtn) {
      activePauseBtn.textContent = lookupKey("careai.pause_reading_btn", "Pause");
      activePauseBtn.setAttribute("aria-pressed", "false");
    }
    return true;
  }

  function togglePauseResumeSpeech() {
    if (speechPaused) {
      return resumeSpeechSafely();
    }
    return pauseSpeechSafely();
  }

  let cachedVoices = [];
  if (
    typeof window !== "undefined" &&
    window.speechSynthesis &&
    typeof window.speechSynthesis.addEventListener === "function"
  ) {
    window.speechSynthesis.addEventListener("voiceschanged", function () {
      if (typeof window.speechSynthesis.getVoices === "function") {
        cachedVoices = window.speechSynthesis.getVoices() || [];
      }
    });
  }

  function findVoiceForLang(voices, bcp47) {
    if (!Array.isArray(voices) || voices.length === 0) {
      return null;
    }
    const lowerTag = bcp47.toLowerCase();
    const prefix = lowerTag.split("-")[0];
    return (
      voices.find(function (v) {
        return v && typeof v.lang === "string" && v.lang.toLowerCase() === lowerTag;
      }) ||
      voices.find(function (v) {
        if (!v || typeof v.lang !== "string") {
          return false;
        }
        const vl = v.lang.toLowerCase();
        return vl === prefix || vl.indexOf(prefix + "-") === 0;
      }) ||
      null
    );
  }

  function speakTextSafely(text, langCode, btnEl, onStatus, pauseBtnEl) {
    const clean = (text || "").trim();
    if (!clean) {
      return false;
    }
    const wasSameBtn = activeSpeechBtn && activeSpeechBtn === btnEl;
    stopSpeechSafely();
    if (wasSameBtn) {
      return false;
    }

    const synth = typeof window !== "undefined" ? window.speechSynthesis : null;
    const UtteranceCtor =
      typeof window !== "undefined" ? window.SpeechSynthesisUtterance : null;
    if (!synth || typeof synth.speak !== "function" || typeof UtteranceCtor !== "function") {
      if (onStatus) {
        onStatus(
          lookupKey("careai.speech_unsupported", "Read-aloud is not supported in this browser."),
          true
        );
      }
      return false;
    }

    const bcp47 = SPEECH_LANG_TAGS[langCode] || "en-IN";
    const liveVoices = typeof synth.getVoices === "function" ? synth.getVoices() : [];
    const voices = Array.isArray(liveVoices) && liveVoices.length > 0 ? liveVoices : cachedVoices;
    const matchedVoice = findVoiceForLang(voices, bcp47);
    if (Array.isArray(voices) && voices.length > 0 && !matchedVoice) {
      if (onStatus) {
        onStatus(
          lookupKey(
            "careai.speech_no_voice",
            "No voice is installed on this device for the selected language."
          ),
          true
        );
      }
      return false;
    }

    const utterance = new UtteranceCtor(clean);
    utterance.lang = bcp47;
    if (matchedVoice) {
      utterance.voice = matchedVoice;
    }
    activeSpeechBtn = btnEl || null;
    activePauseBtn = pauseBtnEl || null;
    speechPaused = false;
    if (btnEl) {
      if (btnEl.dataset && btnEl.dataset.iconOnly === "true") {
        btnEl.classList.add("is-speaking");
      } else {
        btnEl.textContent = lookupKey("careai.stop_reading_btn", "Stop Reading");
      }
      btnEl.setAttribute("aria-pressed", "true");
    }
    if (pauseBtnEl && typeof synth.pause === "function" && typeof synth.resume === "function") {
      pauseBtnEl.hidden = false;
      pauseBtnEl.textContent = lookupKey("careai.pause_reading_btn", "Pause");
      pauseBtnEl.setAttribute("aria-pressed", "false");
    }
    utterance.onend = function () {
      if (activeSpeechBtn === btnEl) {
        stopSpeechSafely();
      }
    };
    utterance.onerror = function () {
      stopSpeechSafely();
      if (onStatus) {
        onStatus(
          lookupKey("careai.speech_error", "Unable to read text aloud on this device."),
          true
        );
      }
    };
    try {
      synth.speak(utterance);
      return true;
    } catch (_err) {
      stopSpeechSafely();
      if (onStatus) {
        onStatus(
          lookupKey("careai.speech_error", "Unable to read text aloud on this device."),
          true
        );
      }
      return false;
    }
  }

  function copyTextSafely(text, onStatus) {
    const clean = (text || "").trim();
    if (!clean) {
      return Promise.resolve(false);
    }
    const navClip =
      typeof navigator !== "undefined" &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function"
        ? navigator.clipboard
        : null;

    if (navClip) {
      return navClip
        .writeText(clean)
        .then(function () {
          if (onStatus) {
            onStatus(lookupKey("careai.copy_success", "Copied to clipboard."), false);
          }
          return true;
        })
        .catch(function () {
          return fallbackExecCopy(clean, onStatus);
        });
    }
    return Promise.resolve(fallbackExecCopy(clean, onStatus));
  }

  function fallbackExecCopy(clean, onStatus) {
    try {
      if (typeof document === "undefined" || typeof document.execCommand !== "function" || !document.body) {
        if (onStatus) {
          onStatus(
            lookupKey("careai.copy_failed", "Unable to copy automatically. Please copy the text manually."),
            true
          );
        }
        return false;
      }
      const ta = document.createElement("textarea");
      ta.value = clean;
      ta.setAttribute("readonly", "readonly");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      const ok = Boolean(document.execCommand("copy"));
      document.body.removeChild(ta);
      if (onStatus) {
        onStatus(
          ok
            ? lookupKey("careai.copy_success", "Copied to clipboard.")
            : lookupKey("careai.copy_failed", "Unable to copy automatically. Please copy the text manually."),
          !ok
        );
      }
      return ok;
    } catch (_err) {
      if (onStatus) {
        onStatus(
          lookupKey("careai.copy_failed", "Unable to copy automatically. Please copy the text manually."),
          true
        );
      }
      return false;
    }
  }

  function getSpeechRecognitionCtor() {
    if (typeof window === "undefined") {
      return null;
    }
    return window.SpeechRecognition || window.webkitSpeechRecognition || null;
  }

  function setVoiceStatus(msg, statusType) {
    if (!voiceStatusEl) {
      return;
    }
    if (!msg) {
      voiceStatusEl.textContent = "";
      voiceStatusEl.hidden = true;
      voiceStatusEl.classList.remove("is-error", "is-gentle");
      return;
    }
    const isGentle = statusType === "gentle";
    const isError = statusType === true || statusType === "error";
    voiceStatusEl.textContent = msg;
    voiceStatusEl.hidden = false;
    voiceStatusEl.classList.toggle("is-gentle", isGentle);
    voiceStatusEl.classList.toggle("is-error", !isGentle && isError);
  }

  function mapVoiceErrorKey(errCode) {
    if (errCode === "not-allowed" || errCode === "service-not-allowed") {
      return "careai.voice_permission_denied";
    }
    if (errCode === "network") {
      return "careai.voice_network_error";
    }
    if (errCode === "no-speech" || errCode === "aborted") {
      return "careai.voice_not_recognised";
    }
    return "careai.voice_failed";
  }

  function updateMicButtonState(recording) {
    if (!micBtn) {
      return;
    }
    micBtn.classList.toggle("is-recording", Boolean(recording));
    micBtn.setAttribute("aria-pressed", recording ? "true" : "false");
    micBtn.setAttribute(
      "aria-label",
      recording
        ? lookupKey("careai.mic_stop_aria", "Stop voice input")
        : lookupKey("careai.mic_start_aria", "Start voice input")
    );
  }

  function stopVoiceInputSafely(clearStatus) {
    if (activeRecognition) {
      const rec = activeRecognition;
      activeRecognition = null;
      try {
        rec.stop();
      } catch (_err) {
        /* Ignore stop errors */
      }
    }
    isRecording = false;
    updateMicButtonState(false);
    if (clearStatus) {
      setVoiceStatus("", false);
    }
  }

  function toggleVoiceInput() {
    if (isRecording) {
      stopVoiceInputSafely(false);
      setVoiceStatus(
        lookupKey("careai.voice_stopped", "Voice recording stopped. Review your message below before sending."),
        false
      );
      return false;
    }
    const RecognitionCtor = getSpeechRecognitionCtor();
    if (!RecognitionCtor) {
      setVoiceStatus(
        lookupKey("careai.voice_unsupported", "Voice input is not supported in this browser. Please type your message instead."),
        true
      );
      return false;
    }

    stopSpeechSafely();
    const recognition = new RecognitionCtor();
    const baseText = inputEl ? inputEl.value.trim() : "";
    let finalTranscript = "";
    let hadResult = false;
    let hadError = false;

    recognition.lang = SPEECH_LANG_TAGS[getActiveLang()] || "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    activeRecognition = recognition;
    isRecording = true;
    updateMicButtonState(true);
    setVoiceStatus(
      lookupKey("careai.voice_listening", "Listening... Speak clearly, then review your text before sending."),
      false
    );

    recognition.onresult = function (event) {
      let interim = "";
      finalTranscript = "";
      if (event && event.results) {
        for (let i = 0; i < event.results.length; i += 1) {
          const res = event.results[i];
          const text = res && res[0] && res[0].transcript ? String(res[0].transcript) : "";
          if (res && res.isFinal) {
            finalTranscript += (finalTranscript ? " " : "") + text.trim();
          } else {
            interim += (interim ? " " : "") + text.trim();
          }
        }
      }
      const spoken = (finalTranscript || interim).trim();
      if (spoken) {
        hadResult = true;
        if (inputEl) {
          inputEl.value = baseText ? baseText + " " + spoken : spoken;
        }
      }
    };

    recognition.onerror = function (event) {
      hadError = true;
      const code = event && event.error ? String(event.error) : "unknown";
      const key = mapVoiceErrorKey(code);
      const fallbackMap = {
        "careai.voice_permission_denied":
          "Microphone permission was denied. Please allow microphone access or type your message.",
        "careai.voice_network_error":
          "Network connection failed during voice recognition. Please check your connection or type your message.",
        "careai.voice_not_recognised": "Not recognised. Please speak clearly and try again.",
        "careai.voice_failed": "Voice recognition could not complete. Please type your message instead.",
      };
      activeRecognition = null;
      isRecording = false;
      updateMicButtonState(false);
      setVoiceStatus(
        lookupKey(key, fallbackMap[key]),
        key === "careai.voice_not_recognised" ? "gentle" : "error"
      );
    };

    recognition.onend = function () {
      activeRecognition = null;
      isRecording = false;
      updateMicButtonState(false);
      if (hadError) {
        return;
      }
      if (!hadResult || !(inputEl && inputEl.value.trim())) {
        setVoiceStatus(
          lookupKey("careai.voice_not_recognised", "Not recognised. Please speak clearly and try again."),
          "gentle"
        );
        return;
      }
      setVoiceStatus(
        lookupKey("careai.voice_review_hint", "Transcript ready in the message box. Review or edit before sending."),
        false
      );
      if (inputEl && typeof inputEl.focus === "function") {
        inputEl.focus();
      }
    };

    try {
      recognition.start();
      return true;
    } catch (_err) {
      activeRecognition = null;
      isRecording = false;
      updateMicButtonState(false);
      setVoiceStatus(
        lookupKey("careai.voice_failed", "Voice recognition could not complete. Please type your message instead."),
        true
      );
      return false;
    }
  }

  if (micBtn) {
    micBtn.addEventListener("click", function () {
      toggleVoiceInput();
    });
  }

  window.__careAIErrorHelpers = {
    resolveCareAIErrorMessage: resolveCareAIErrorMessage,
    copyTextSafely: copyTextSafely,
    speakTextSafely: speakTextSafely,
    stopSpeechSafely: stopSpeechSafely,
    pauseSpeechSafely: pauseSpeechSafely,
    resumeSpeechSafely: resumeSpeechSafely,
    findVoiceForLang: findVoiceForLang,
    mapVoiceErrorKey: mapVoiceErrorKey,
    toggleVoiceInput: toggleVoiceInput,
  };

  function setDrawer(open) {
    if (sidebar) {
      sidebar.classList.toggle("open", open);
    }
    if (drawerBackdrop) {
      drawerBackdrop.hidden = !open;
    }
    if (drawerBtn) {
      drawerBtn.setAttribute("aria-expanded", String(open));
    }
  }

  if (drawerBtn) {
    drawerBtn.addEventListener("click", function () {
      setDrawer(!(sidebar && sidebar.classList.contains("open")));
    });
  }
  if (drawerBackdrop) {
    drawerBackdrop.addEventListener("click", function () {
      setDrawer(false);
    });
  }
  function setSidebarCollapsed(collapsed) {
    workspace.classList.toggle("careai-sidebar-collapsed", collapsed);
    if (collapseBtn) {
      collapseBtn.setAttribute("aria-expanded", String(!collapsed));
    }
    if (reopenBtn) {
      reopenBtn.setAttribute("aria-expanded", String(!collapsed));
    }
  }
  setSidebarCollapsed(true);

  if (collapseBtn) {
    collapseBtn.addEventListener("click", function () {
      if (typeof window !== "undefined" && window.innerWidth <= 900) {
        setDrawer(false);
        return;
      }
      setSidebarCollapsed(!workspace.classList.contains("careai-sidebar-collapsed"));
    });
  }
  if (reopenBtn) {
    reopenBtn.addEventListener("click", function () {
      setSidebarCollapsed(false);
      if (collapseBtn && typeof collapseBtn.focus === "function") {
        collapseBtn.focus();
      }
    });
  }

  function updateHistoryControlsUI() {
    if (authHistoryControls) {
      authHistoryControls.hidden = !historyState.authenticated;
    }
    if (guestHistoryNote) {
      guestHistoryNote.hidden = historyState.authenticated;
    }
    if (saveHistoryBtn) {
      saveHistoryBtn.setAttribute("aria-pressed", historyState.saveEnabled ? "true" : "false");
      saveHistoryBtn.textContent = historyState.saveEnabled
        ? lookupKey("careai.history_save_on_btn", "Save history: ON")
        : lookupKey("careai.history_save_off_btn", "Save history: OFF");
    }
    if (deleteAllHistoryBtn) {
      deleteAllHistoryBtn.hidden = !(
        historyState.authenticated && historyState.savedConversations.length > 0
      );
    }
    if (ephemeralBadgeEl) {
      if (historyState.authenticated && historyState.saveEnabled) {
        ephemeralBadgeEl.textContent = lookupKey(
          "careai.saved_badge",
          "Saved History Enabled · Account Opt-In"
        );
      } else {
        ephemeralBadgeEl.textContent = lookupKey(
          "careai.ephemeral_badge",
          "Ephemeral Session · Not Saved"
        );
      }
    }
  }

  function fetchSavedConversations() {
    if (!historyState.authenticated) {
      historyState.savedConversations = [];
      renderHistory();
      return Promise.resolve();
    }
    return fetch("/api/careai/history/conversations", { method: "GET" })
      .then(function (res) {
        return res.ok ? res.json() : null;
      })
      .then(function (body) {
        if (body && body.status === "ok" && Array.isArray(body.conversations)) {
          historyState.savedConversations = body.conversations;
        }
        renderHistory();
        updateHistoryControlsUI();
      })
      .catch(function () {
        renderHistory();
      });
  }

  function loadHistorySettings() {
    return fetch("/api/careai/history/settings", { method: "GET" })
      .then(function (res) {
        return res.ok ? res.json() : null;
      })
      .then(function (body) {
        if (!body || body.status !== "ok") {
          return;
        }
        historyState.authenticated = Boolean(body.authenticated);
        historyState.saveEnabled = Boolean(body.save_enabled);
        historyState.savedCount = Number(body.saved_count || 0);
        updateHistoryControlsUI();
        if (historyState.authenticated) {
          return fetchSavedConversations();
        }
        renderHistory();
      })
      .catch(function () {
        updateHistoryControlsUI();
      });
  }

  function openSavedConversation(convId) {
    stopSpeechSafely();
    stopVoiceInputSafely(true);
    fetch("/api/careai/history/conversations/" + encodeURIComponent(String(convId)), {
      method: "GET",
    })
      .then(function (res) {
        return res.ok ? res.json() : null;
      })
      .then(function (body) {
        if (!body || body.status !== "ok" || !Array.isArray(body.messages)) {
          return;
        }
        brfssExplainContext = null;
        historyState.activeConversationId = convId;
        activeThread = body.messages.map(function (m) {
          return {
            role: m.role,
            lang: m.language || getActiveLang(),
            responseKey: m.response_key || null,
            disclaimerKey: m.disclaimer_key || null,
            text: m.text,
            isDoctorChecklist: Boolean(m.is_doctor_checklist),
            targetLang: m.language || getActiveLang(),
          };
        });
        if (errorEl) {
          errorEl.hidden = true;
        }
        renderMessages();
        setDrawer(false);
      });
  }

  function deleteSavedConversation(convId) {
    const confirmed = window.confirm(
      lookupKey(
        "careai.history_delete_one_confirm",
        "Permanently delete this saved conversation? This cannot be undone."
      )
    );
    if (!confirmed) {
      return;
    }
    fetch("/api/careai/history/conversations/" + encodeURIComponent(String(convId)), {
      method: "DELETE",
      headers: { "X-CSRF-Token": getCsrfToken() },
    })
      .then(function (res) {
        if (!res.ok) {
          return;
        }
        if (historyState.activeConversationId === convId) {
          stopSpeechSafely();
          stopVoiceInputSafely(true);
          historyState.activeConversationId = null;
          brfssExplainContext = null;
          activeThread = [];
          renderMessages();
        }
        return fetchSavedConversations();
      });
  }

  if (saveHistoryBtn) {
    saveHistoryBtn.addEventListener("click", function () {
      const nextEnabled = !historyState.saveEnabled;
      if (nextEnabled) {
        const ok = window.confirm(
          lookupKey(
            "careai.history_consent_confirm",
            "Enable saving CareAI conversations to your account? Saved chats may contain sensitive health text and remain until you delete them."
          )
        );
        if (!ok) {
          return;
        }
      }
      postCareAIJson("/api/careai/history/settings", {
        save_enabled: nextEnabled,
        consent_acknowledged: nextEnabled,
      }).then(function (result) {
        if (!result.ok || !result.body || result.body.status !== "ok") {
          return;
        }
        historyState.saveEnabled = Boolean(result.body.save_enabled);
        historyState.savedCount = Number(result.body.saved_count || 0);
        updateHistoryControlsUI();
        if (historyStatusEl) {
          historyStatusEl.textContent = historyState.saveEnabled
            ? lookupKey("careai.history_enabled_notice", "Saving is ON. New CareAI chats will be saved to your account.")
            : lookupKey("careai.history_disabled_notice", "Saving is now OFF. New messages will not be saved; existing saved conversations remain until you delete them.");
        }
        fetchSavedConversations();
      });
    });
  }

  if (deleteAllHistoryBtn) {
    deleteAllHistoryBtn.addEventListener("click", function () {
      const ok = window.confirm(
        lookupKey(
          "careai.history_delete_all_confirm",
          "Permanently delete ALL saved CareAI conversations from your account? This cannot be undone."
        )
      );
      if (!ok) {
        return;
      }
      fetch("/api/careai/history/conversations", {
        method: "DELETE",
        headers: { "X-CSRF-Token": getCsrfToken() },
      })
        .then(function (res) {
          return res.ok ? res.json() : null;
        })
        .then(function (body) {
          if (!body || body.status !== "ok") {
            return;
          }
          stopSpeechSafely();
          stopVoiceInputSafely(true);
          historyState.activeConversationId = null;
          historyState.savedConversations = [];
          brfssExplainContext = null;
          activeThread = [];
          renderMessages();
          renderHistory();
          updateHistoryControlsUI();
          if (historyStatusEl) {
            historyStatusEl.textContent = lookupKey(
              "careai.history_deleted_all_notice",
              "All saved CareAI conversations have been deleted."
            );
          }
        });
    });
  }

  function renderHistory() {
    if (!historyList || !historyEmpty) {
      return;
    }
    historyList.innerHTML = "";
    if (historyState.authenticated) {
      if (historyState.savedConversations.length === 0) {
        historyEmpty.hidden = false;
        return;
      }
      historyEmpty.hidden = true;
      historyState.savedConversations.forEach(function (conv) {
        const li = document.createElement("li");
        li.className = "careai-history-row";
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "careai-history-item";
        btn.textContent = conv.title;
        btn.addEventListener("click", function () {
          openSavedConversation(conv.id);
        });
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "careai-history-del-btn";
        delBtn.textContent = "×";
        delBtn.setAttribute("aria-label", lookupKey("careai.history_delete_one_aria", "Delete conversation"));
        delBtn.addEventListener("click", function () {
          deleteSavedConversation(conv.id);
        });
        li.appendChild(btn);
        li.appendChild(delBtn);
        historyList.appendChild(li);
      });
      return;
    }

    if (sessionThreads.length === 0) {
      historyEmpty.hidden = false;
      return;
    }
    historyEmpty.hidden = true;
    sessionThreads.forEach(function (thread) {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "careai-history-item";
      btn.textContent = thread.title;
      btn.addEventListener("click", function () {
        activeThread = thread.messages.slice();
        renderMessages();
        setDrawer(false);
      });
      li.appendChild(btn);
      historyList.appendChild(li);
    });
  }

  function renderMessages() {
    if (!messagesEl || !welcomeEl) {
      return;
    }
    messagesEl.innerHTML = "";
    welcomeEl.hidden = activeThread.length > 0;

    activeThread.forEach(function (msg) {
      const bubble = document.createElement("div");
      bubble.className =
        msg.role === "user" ? "careai-bubble careai-bubble-user" : "careai-bubble careai-bubble-assistant";

      const displayText =
        msg.isDoctorChecklist && msg.showTranslated && msg.translatedText
          ? msg.translatedText
          : msg.responseKey
          ? lookupKey(msg.responseKey, msg.text)
          : msg.text;

      const textP = document.createElement("p");
      textP.style.margin = "0";
      textP.textContent = displayText;
      bubble.appendChild(textP);

      if (msg.role === "assistant") {
        const audioBar = document.createElement("div");
        audioBar.className = "careai-msg-audio-bar";

        const audioStatus = document.createElement("span");
        audioStatus.className = "careai-checklist-status";
        audioStatus.setAttribute("role", "status");
        audioStatus.setAttribute("aria-live", "polite");

        const pauseBtn = document.createElement("button");
        pauseBtn.type = "button";
        pauseBtn.className = "careai-secondary-btn careai-mini-btn";
        pauseBtn.textContent = lookupKey("careai.pause_reading_btn", "Pause");
        pauseBtn.setAttribute("aria-pressed", "false");
        pauseBtn.hidden = true;
        pauseBtn.addEventListener("click", function () {
          togglePauseResumeSpeech();
        });

        const speakBtn = document.createElement("button");
        speakBtn.type = "button";
        speakBtn.className = "careai-secondary-btn careai-mini-btn";
        speakBtn.textContent = lookupKey("careai.read_aloud_btn", "Read Aloud");
        speakBtn.setAttribute("aria-pressed", "false");
        speakBtn.setAttribute("aria-label", lookupKey("careai.play_audio_aria", "Read message aloud"));
        speakBtn.addEventListener("click", function () {
          const speakLang =
            msg.isDoctorChecklist && msg.showTranslated && msg.translatedLang
              ? msg.translatedLang
              : msg.lang || getActiveLang();
          audioStatus.textContent = "";
          speakTextSafely(
            displayText,
            speakLang,
            speakBtn,
            function (statusMsg, isErr) {
              audioStatus.className = isErr ? "careai-translate-error" : "careai-checklist-status";
              audioStatus.textContent = statusMsg;
            },
            pauseBtn
          );
        });

        audioBar.appendChild(speakBtn);
        audioBar.appendChild(pauseBtn);
        audioBar.appendChild(audioStatus);
        bubble.appendChild(audioBar);
      }

      if (msg.role === "assistant" && msg.isDoctorChecklist) {
        const bar = document.createElement("div");
        bar.className = "careai-checklist-translate-bar";

        const select = document.createElement("select");
        select.className = "careai-translate-select";
        select.setAttribute("aria-label", lookupKey("careai.translate_target_aria", "Target language"));
        ["en", "ta", "te", "hi"].forEach(function (code) {
          const opt = document.createElement("option");
          opt.value = code;
          opt.textContent = LANG_NAMES[code];
          if ((msg.targetLang || getActiveLang()) === code) {
            opt.selected = true;
          }
          select.appendChild(opt);
        });
        select.addEventListener("change", function () {
          msg.targetLang = select.value;
        });

        const tBtn = document.createElement("button");
        tBtn.type = "button";
        tBtn.className = "careai-secondary-btn careai-mini-btn";
        tBtn.textContent = msg.translating
          ? lookupKey("careai.translating_btn", "Translating...")
          : lookupKey("careai.translate_btn", "Translate Checklist");
        tBtn.disabled = Boolean(msg.translating);
        tBtn.addEventListener("click", function () {
          translateChecklistMessage(msg, select.value);
        });

        bar.appendChild(select);
        bar.appendChild(tBtn);

        if (msg.translatedText) {
          const toggleViewBtn = document.createElement("button");
          toggleViewBtn.type = "button";
          toggleViewBtn.className = "careai-secondary-btn careai-mini-btn";
          toggleViewBtn.textContent = msg.showTranslated
            ? lookupKey("careai.show_original_btn", "Show Original")
            : lookupKey("careai.show_translated_btn", "Show Translated");
          toggleViewBtn.addEventListener("click", function () {
            stopSpeechSafely();
            msg.showTranslated = !msg.showTranslated;
            renderMessages();
          });
          bar.appendChild(toggleViewBtn);
        }

        const checklistStatus = document.createElement("span");
        checklistStatus.className = "careai-checklist-status";
        checklistStatus.setAttribute("role", "status");
        checklistStatus.setAttribute("aria-live", "polite");

        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "careai-secondary-btn careai-mini-btn";
        copyBtn.textContent = lookupKey("careai.copy_btn", "Copy");
        copyBtn.setAttribute("aria-label", lookupKey("careai.copy_checklist_aria", "Copy checklist"));
        copyBtn.addEventListener("click", function () {
          copyTextSafely(displayText, function (statusMsg, isErr) {
            checklistStatus.className = isErr ? "careai-translate-error" : "careai-checklist-status";
            checklistStatus.textContent = statusMsg;
          });
        });

        bar.appendChild(copyBtn);
        bar.appendChild(checklistStatus);

        if (msg.translationError) {
          const errSpan = document.createElement("span");
          errSpan.className = "careai-translate-error";
          errSpan.textContent = msg.translationError;
          bar.appendChild(errSpan);
        }

        bubble.appendChild(bar);
      }

      if (msg.role === "assistant" && msg.disclaimerKey) {
        const disc = document.createElement("p");
        disc.className = "careai-bubble-disclaimer";
        disc.textContent = lookupKey(
          msg.disclaimerKey,
          "Educational information only — not a diagnosis or prescription."
        );
        bubble.appendChild(disc);
      }

      messagesEl.appendChild(bubble);
    });

    if (scrollEl) {
      scrollEl.scrollTop = scrollEl.scrollHeight;
    }
  }

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  function translateChecklistMessage(msg, targetLang) {
    if (!msg || !msg.text) {
      return;
    }
    const langCode = LANG_NAMES[targetLang] ? targetLang : getActiveLang();
    const origText = msg.originalText || (msg.responseKey ? lookupKey(msg.responseKey, msg.text) : msg.text);
    msg.originalText = origText;
    msg.targetLang = langCode;
    msg.translationError = "";

    if (origText.length > 1200) {
      msg.showTranslated = false;
      msg.translationError = lookupKey(
        "careai.err_translation_too_long",
        "Text exceeds the 1,200-character translation limit. Please shorten it and try again."
      );
      renderMessages();
      return;
    }

    msg.translating = true;
    renderMessages();

    if (msg.isDoctorChecklist) {
      fetch("/static/i18n/" + encodeURIComponent(langCode) + ".json")
        .then(function (res) {
          return res.ok ? res.json() : null;
        })
        .then(function (dict) {
          const localized = dict && dict.careai && dict.careai.resp_topic_doctor;
          if (typeof localized === "string" && localized.trim()) {
            msg.translatedText = localized.trim();
            msg.translatedLang = langCode;
            msg.showTranslated = true;
            msg.translating = false;
            renderMessages();
            return;
          }
          throw new Error("missing_static_checklist");
        })
        .catch(function () {
          postCareAIJson("/api/careai/chat", {
            message: origText,
            language: langCode,
            mode: "checklist_translate",
          })
            .then(function (result) {
              if (!result.ok || !result.body || result.body.status !== "ok") {
                throw new Error(resolveCareAIErrorMessage(result.status, result.body, null));
              }
              msg.translatedText =
                result.body.response_text || lookupKey(result.body.response_key, origText);
              msg.translatedLang = langCode;
              msg.showTranslated = true;
            })
            .catch(function (err) {
              msg.showTranslated = false;
              msg.translationError =
                (err && err.message) ||
                lookupKey("careai.err_translate_failed", "Unable to translate checklist right now.");
            })
            .finally(function () {
              msg.translating = false;
              renderMessages();
            });
        });
      return;
    }

    postCareAIJson("/api/careai/chat", {
      message: origText,
      language: langCode,
      mode: "checklist_translate",
    })
      .then(function (result) {
        if (!result.ok || !result.body || result.body.status !== "ok") {
          throw new Error(resolveCareAIErrorMessage(result.status, result.body, null));
        }
        msg.translatedText =
          result.body.response_text || lookupKey(result.body.response_key, origText);
        msg.translatedLang = langCode;
        msg.showTranslated = true;
      })
      .catch(function (err) {
        msg.showTranslated = false;
        msg.translationError =
          (err && err.message) ||
          lookupKey("careai.err_translate_failed", "Unable to translate checklist right now.");
      })
      .finally(function () {
        msg.translating = false;
        renderMessages();
      });
  }

  let brfssExplainContext = null;

  function parseBrfssContextFromUrl() {
    try {
      if (typeof window === "undefined" || !window.location || !window.location.search) {
        return null;
      }
      const params = new URLSearchParams(window.location.search);
      if (params.get("brfss_explain") !== "1") {
        return null;
      }
      const rawScore = Number(params.get("score"));
      const rawThreshold = Number(params.get("threshold") || "0.50");
      const pattern = params.get("pattern");
      if (
        !Number.isFinite(rawScore) ||
        rawScore < 0 ||
        rawScore > 1 ||
        !Number.isFinite(rawThreshold) ||
        rawThreshold <= 0 ||
        rawThreshold >= 1 ||
        (pattern !== "up_to_date" && pattern !== "not_up_to_date")
      ) {
        return null;
      }
      const roundedScore = Number(rawScore.toFixed(4));
      const roundedThreshold = Number(rawThreshold.toFixed(2));
      const expectedPattern = roundedScore >= roundedThreshold ? "up_to_date" : "not_up_to_date";
      if (pattern !== expectedPattern) {
        return null;
      }
      if (window.history && typeof window.history.replaceState === "function") {
        window.history.replaceState(null, "", window.location.pathname);
      }
      return {
        score: roundedScore,
        threshold: roundedThreshold,
        pattern: pattern,
      };
    } catch (_err) {
      return null;
    }
  }

  function buildBrfssExplanationText(ctx) {
    const scoreStr = ctx.score.toFixed(4);
    const thresholdStr = ctx.threshold.toFixed(2);
    const isUpToDate = ctx.pattern === "up_to_date";
    const heading = lookupKey(
      "careai.brfss_explain_intro",
      "Your BRFSS Screening-Pattern Result"
    );
    const meaning = isUpToDate
      ? lookupKey(
          "careai.brfss_explain_up_to_date",
          "Your displayed score is {score} (at or above the {threshold} cutoff). In this research tool, that suggests the information you entered matches the model's up-to-date colorectal screening-status pattern."
        )
      : lookupKey(
          "careai.brfss_explain_not_up_to_date",
          "Your displayed score is {score} (below the {threshold} cutoff). In this research tool, that suggests the information you entered matches the model's not-up-to-date screening-status pattern."
        );
    const nextStep = isUpToDate
      ? lookupKey(
          "careai.brfss_next_up_to_date",
          "Next step: Keep up with routine preventive care and confirm your personal screening schedule with a qualified healthcare professional."
        )
      : lookupKey(
          "careai.brfss_next_not_up_to_date",
          "Next step: Consider checking with a qualified healthcare professional to see whether you are due for colorectal screening."
        );
    const limitation = lookupKey(
      "careai.brfss_explain_body",
      "Limitation: This is a survey-pattern research result—not a diagnosis, cancer-risk prediction, or confirmation of your actual screening history. The score is an uncalibrated model output, not a real-world probability or confidence percentage. Ask a follow-up question below if you'd like to know more."
    );
    return (
      heading +
      " (" +
      scoreStr +
      " / Threshold " +
      thresholdStr +
      ")\n\n" +
      meaning.replace("{score}", scoreStr).replace("{threshold}", thresholdStr) +
      "\n\n" +
      nextStep +
      "\n\n" +
      limitation
    );
  }

  function sendMessage(rawText, opts) {
    const options = opts || {};
    const text = (rawText || "").trim();
    if (!text || isSubmitting) {
      return;
    }
    stopVoiceInputSafely(true);
    isSubmitting = true;
    lastFailedMessage = "";
    if (errorEl) {
      errorEl.hidden = true;
    }

    const recentHistory = [];
    activeThread.slice(-6).forEach(function (m) {
      if (!m || (m.role !== "user" && m.role !== "assistant") || (!m.text && !m.responseKey)) {
        return;
      }
      const content = m.responseKey ? lookupKey(m.responseKey, m.text || "") : m.text || "";
      const clean = String(content).trim().slice(0, 600);
      if (!clean) {
        return;
      }
      const last = recentHistory[recentHistory.length - 1];
      if (last && last.role === m.role) {
        recentHistory[recentHistory.length - 1] = { role: m.role, text: clean };
      } else {
        recentHistory.push({ role: m.role, text: clean });
      }
    });
    if (recentHistory.length > 0 && recentHistory[recentHistory.length - 1].role !== "assistant") {
      recentHistory.pop();
    }

    activeThread.push({ role: "user", text: text });
    renderMessages();
    if (inputEl) {
      inputEl.value = "";
    }
    if (loadingEl) {
      loadingEl.hidden = false;
    }
    if (sendBtn) {
      sendBtn.disabled = true;
    }

    const payload = {
      message: text,
      language: getActiveLang(),
      history: recentHistory,
    };
    if (brfssExplainContext) {
      payload.brfss_context = brfssExplainContext;
    }
    if (historyState.authenticated && historyState.saveEnabled && historyState.activeConversationId) {
      payload.conversation_id = historyState.activeConversationId;
    }

    postCareAIJson("/api/careai/chat", payload)
      .then(function (result) {
        if (!result.ok || !result.body || result.body.status !== "ok") {
          throw new Error(resolveCareAIErrorMessage(result.status, result.body, null));
        }
        if (result.body.conversation_id) {
          historyState.activeConversationId = result.body.conversation_id;
          fetchSavedConversations();
        }
        const assistantMsg = {
          role: "assistant",
          lang: result.body.language || getActiveLang(),
          responseKey: result.body.response_text ? null : result.body.response_key,
          disclaimerKey: result.body.disclaimer_key,
          text: result.body.response_text || result.body.response_key,
          isDoctorChecklist: Boolean(options.isDoctorChecklist),
          targetLang: getActiveLang(),
        };
        activeThread.push(assistantMsg);
        setVoiceStatus("", false);
        renderMessages();
        if (options.autoTranslate && assistantMsg.isDoctorChecklist) {
          translateChecklistMessage(assistantMsg, getActiveLang());
        }
      })
      .catch(function (err) {
        lastFailedMessage = text;
        if (errorTextEl) {
          errorTextEl.textContent =
            (err && err.message) || lookupKey("careai.err_generic", "Request failed.");
        }
        if (errorEl) {
          errorEl.hidden = false;
        }
        if (brfssExplainContext) {
          activeThread.push({
            role: "assistant",
            text: buildBrfssExplanationText(brfssExplainContext),
            disclaimerKey: "careai.chat_disclaimer",
          });
          renderMessages();
        }
      })
      .finally(function () {
        isSubmitting = false;
        if (loadingEl) {
          loadingEl.hidden = true;
        }
        if (sendBtn) {
          sendBtn.disabled = false;
        }
      });
  }

  if (composerForm) {
    composerForm.addEventListener("submit", function (event) {
      event.preventDefault();
      sendMessage(inputEl ? inputEl.value : "");
    });
  }

  if (inputEl) {
    inputEl.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage(inputEl.value);
      }
    });
  }

  if (retryBtn) {
    retryBtn.addEventListener("click", function () {
      if (lastFailedMessage) {
        sendMessage(lastFailedMessage);
      }
    });
  }

  document.querySelectorAll("[data-prompt-key]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const isDoc = btn.getAttribute("data-doctor-checklist") === "true";
      const textEl = btn.querySelector(".careai-prompt-text");
      const text = textEl ? textEl.textContent.trim() : btn.textContent.trim();
      sendMessage(text, { isDoctorChecklist: isDoc });
    });
  });

  if (doctorTranslateBtn) {
    doctorTranslateBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      const docPromptBtn = document.querySelector('[data-doctor-checklist="true"]');
      const textEl = docPromptBtn ? docPromptBtn.querySelector(".careai-prompt-text") : null;
      const promptText = textEl
        ? textEl.textContent.trim()
        : lookupKey("careai.prompt_2", "What should I discuss with my doctor?");
      sendMessage(promptText, { isDoctorChecklist: true, autoTranslate: true });
    });
  }

  const disclaimerSpeakBtn = document.getElementById("careai-disclaimer-speak-btn");
  if (disclaimerSpeakBtn) {
    disclaimerSpeakBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      const bannerTextEl = document.getElementById("careai-safety-banner-text");
      const text = bannerTextEl ? bannerTextEl.textContent.trim() : "";
      if (text) {
        speakTextSafely(text, getActiveLang(), disclaimerSpeakBtn, setVoiceStatus);
      }
    });
  }

  const welcomeSpeakBtn = document.getElementById("careai-welcome-speak-btn");
  if (welcomeSpeakBtn) {
    welcomeSpeakBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      const titleEl = document.querySelector(".careai-welcome-title");
      const msgEl = document.querySelector(".careai-welcome-msg");
      const parts = [];
      if (titleEl && titleEl.textContent.trim()) {
        parts.push(titleEl.textContent.trim());
      }
      if (msgEl && msgEl.textContent.trim()) {
        parts.push(msgEl.textContent.trim());
      }
      if (parts.length > 0) {
        speakTextSafely(parts.join(". "), getActiveLang(), welcomeSpeakBtn, setVoiceStatus);
      }
    });
  }

  document.querySelectorAll(".careai-prompt-speak-btn").forEach(function (speakBtn) {
    speakBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      const card = speakBtn.closest(".careai-prompt-card");
      const textEl = card ? card.querySelector(".careai-prompt-text") : null;
      const text = textEl ? textEl.textContent.trim() : "";
      if (text) {
        speakTextSafely(text, getActiveLang(), speakBtn, setVoiceStatus);
      }
    });
  });

  const pharmacySpeakBtn = document.getElementById("careai-pharmacy-speak-btn");
  if (pharmacySpeakBtn) {
    pharmacySpeakBtn.addEventListener("click", function (event) {
      event.stopPropagation();
      const titleEl = document.querySelector(".careai-pharmacy-title");
      const descEl = document.querySelector(".careai-pharmacy-desc");
      const parts = [];
      if (titleEl && titleEl.textContent.trim()) {
        parts.push(titleEl.textContent.trim());
      }
      if (descEl && descEl.textContent.trim()) {
        parts.push(descEl.textContent.trim());
      }
      if (parts.length > 0) {
        speakTextSafely(parts.join(". "), getActiveLang(), pharmacySpeakBtn, setVoiceStatus);
      }
    });
  }

  if (newChatBtn) {
    newChatBtn.addEventListener("click", function () {
      if (!historyState.authenticated && activeThread.length > 0) {
        const firstUser = activeThread.find(function (m) {
          return m.role === "user";
        });
        sessionThreads.unshift({
          title: firstUser ? firstUser.text.slice(0, 36) : "Session",
          messages: activeThread.slice(),
        });
        renderHistory();
      }
      stopSpeechSafely();
      stopVoiceInputSafely(true);
      historyState.activeConversationId = null;
      brfssExplainContext = null;
      activeThread = [];
      if (errorEl) {
        errorEl.hidden = true;
      }
      renderMessages();
      setDrawer(false);
    });
  }

  function setPharmacyVisible(visible) {
    workspace.classList.toggle("careai-pharmacy-mode", visible);
    if (pharmacyPanel) {
      pharmacyPanel.hidden = !visible;
    }
    if (!visible && pharmacyPopover) {
      pharmacyPopover.hidden = true;
      if (pharmacyChatFab) {
        pharmacyChatFab.setAttribute("aria-expanded", "false");
      }
    }
    setDrawer(false);
  }

  function setPopoverOpen(open) {
    if (!pharmacyPopover || !pharmacyChatFab) {
      return;
    }
    pharmacyPopover.hidden = !open;
    pharmacyChatFab.setAttribute("aria-expanded", String(open));
    if (open && popoverInput) {
      popoverInput.focus();
    }
  }

  if (pharmacyChatFab) {
    pharmacyChatFab.addEventListener("click", function () {
      setPopoverOpen(pharmacyPopover ? pharmacyPopover.hidden : true);
    });
  }
  if (pharmacyPopoverClose) {
    pharmacyPopoverClose.addEventListener("click", function () {
      setPopoverOpen(false);
    });
  }

  if (popoverForm) {
    popoverForm.addEventListener("submit", function (event) {
      event.preventDefault();
      const text = popoverInput ? popoverInput.value.trim() : "";
      if (!text || !popoverMessages) {
        return;
      }
      const userBubble = document.createElement("div");
      userBubble.className = "careai-bubble careai-bubble-user";
      userBubble.textContent = text;
      popoverMessages.appendChild(userBubble);
      popoverInput.value = "";
      popoverMessages.scrollTop = popoverMessages.scrollHeight;

      postCareAIJson("/api/careai/chat", { message: text, language: getActiveLang() })
        .then(function (result) {
          const reply = document.createElement("div");
          reply.className = "careai-bubble careai-bubble-assistant";
          if (!result.ok || !result.body || result.body.status !== "ok") {
            reply.textContent = resolveCareAIErrorMessage(result.status, result.body, null);
          } else {
            reply.textContent =
              result.body.response_text || lookupKey(result.body.response_key, "Guidance ready.");
          }
          popoverMessages.appendChild(reply);
          popoverMessages.scrollTop = popoverMessages.scrollHeight;
        })
        .catch(function (err) {
          const reply = document.createElement("div");
          reply.className = "careai-bubble careai-bubble-assistant";
          reply.textContent =
            (err && err.message) || lookupKey("careai.err_generic", "Unable to process your message.");
          popoverMessages.appendChild(reply);
        });
    });
  }

  if (pharmacyToggle) {
    pharmacyToggle.addEventListener("click", function () {
      setPharmacyVisible(pharmacyPanel ? pharmacyPanel.hidden : true);
    });
  }
  if (pharmacyClose) {
    pharmacyClose.addEventListener("click", function () {
      setPharmacyVisible(false);
    });
  }

  function buildOsmEmbedUrl(lat, lon) {
    const d = 0.012;
    const bbox = [lon - d, lat - d, lon + d, lat + d].map(function (n) {
      return n.toFixed(5);
    });
    return (
      "https://www.openstreetmap.org/export/embed.html?bbox=" +
      encodeURIComponent(bbox.join(",")) +
      "&layer=mapnik&marker=" +
      encodeURIComponent(lat.toFixed(5) + "," + lon.toFixed(5))
    );
  }

  let pharmacyRequestSeq = 0;
  let pharmacyInFlight = false;
  const pharmacySearchBtn = document.getElementById("careai-pharmacy-search-btn");

  function setPharmacyBusy(busy) {
    pharmacyInFlight = busy;
    if (pharmacySearchBtn) {
      pharmacySearchBtn.disabled = busy;
    }
    if (locationBtn) {
      locationBtn.disabled = busy;
    }
  }

  function createSvgIcon(pathD) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("width", "14");
    svg.setAttribute("height", "14");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    pathD.forEach(function (d) {
      const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    });
    return svg;
  }

  function runPharmacyLookup(payload) {
    if (!pharmacyResult || pharmacyInFlight) {
      return;
    }
    const reqSeq = ++pharmacyRequestSeq;
    setPharmacyBusy(true);
    pharmacyResult.innerHTML = "";
    const loadingBox = document.createElement("div");
    loadingBox.className = "careai-pharmacy-loading-box";
    const spinner = document.createElement("span");
    spinner.className = "careai-pharmacy-spinner";
    spinner.setAttribute("aria-hidden", "true");
    const loadingText = document.createElement("span");
    loadingText.textContent = lookupKey("careai.pharmacy_loading", "Preparing pharmacy map lookup...");
    loadingBox.appendChild(spinner);
    loadingBox.appendChild(loadingText);
    pharmacyResult.appendChild(loadingBox);

    fetch("/api/careai/pharmacy-discovery", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken(),
      },
      body: JSON.stringify(payload),
    })
      .then(function (res) {
        return res.json().then(function (body) {
          return { ok: res.ok, body: body };
        });
      })
      .then(function (result) {
        if (reqSeq !== pharmacyRequestSeq) {
          return;
        }
        setPharmacyBusy(false);
        if (!result.ok || !result.body || result.body.status !== "ok") {
          const errKey = (result.body && result.body.error_key) || "careai.err_pharmacy_invalid";
          pharmacyResult.textContent = lookupKey(errKey, "Please enter a valid area or PIN code.");
          return;
        }
        pharmacyResult.innerHTML = "";
        const notice = document.createElement("p");
        notice.style.margin = "0 0 0.5rem";
        notice.textContent = lookupKey(result.body.notice_key, "External map search prepared.");
        pharmacyResult.appendChild(notice);

        const pharmacies = Array.isArray(result.body.pharmacies) ? result.body.pharmacies : [];
        const center = result.body.center;
        let mapFrame = null;

        const firstWithCoords = pharmacies.find(function (p) {
          return p && typeof p.lat === "number" && Number.isFinite(p.lat) && typeof p.lon === "number" && Number.isFinite(p.lon);
        });
        if ((center && Number.isFinite(center.lat) && Number.isFinite(center.lon)) || firstWithCoords) {
          const initialLat = firstWithCoords ? firstWithCoords.lat : center.lat;
          const initialLon = firstWithCoords ? firstWithCoords.lon : center.lon;
          const mapWrap = document.createElement("div");
          mapWrap.className = "careai-pharmacy-map-wrap";
          mapFrame = document.createElement("iframe");
          mapFrame.id = "careai-pharmacy-map-frame";
          mapFrame.className = "careai-pharmacy-map-frame";
          mapFrame.title = "OpenStreetMap Pharmacy Map";
          mapFrame.loading = "lazy";
          mapFrame.src = buildOsmEmbedUrl(initialLat, initialLon);
          mapWrap.appendChild(mapFrame);
          pharmacyResult.appendChild(mapWrap);
        }

        const nearbySection = document.createElement("section");
        nearbySection.id = "careai-nearby-pharmacies-section";
        nearbySection.className = "careai-nearby-section";
        nearbySection.setAttribute("aria-labelledby", "careai-nearby-heading");

        const nearbyHeading = document.createElement("h3");
        nearbyHeading.id = "careai-nearby-heading";
        nearbyHeading.className = "careai-nearby-heading";
        nearbyHeading.textContent = lookupKey("careai.pharmacy_nearby_heading", "Nearby Pharmacies");
        nearbySection.appendChild(nearbyHeading);

        if (pharmacies.length > 0) {
          const listEl = document.createElement("div");
          listEl.className = "careai-pharmacy-list";
          pharmacies.forEach(function (ph, idx) {
            const card = document.createElement("div");
            card.className = "careai-pharmacy-card" + (idx === 0 ? " is-selected" : "");

            const title = document.createElement("div");
            title.className = "careai-pharmacy-card-title";
            title.appendChild(createSvgIcon(["M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z", "M12 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z"]));
            const nameSpan = document.createElement("span");
            nameSpan.textContent = ph.name;
            title.appendChild(nameSpan);
            card.appendChild(title);

            const addr = document.createElement("p");
            addr.className = "careai-pharmacy-card-meta";
            addr.textContent = ph.address || lookupKey("careai.pharmacy_address_unavailable", "Address unavailable from OpenStreetMap");
            card.appendChild(addr);

            if (ph.phone) {
              const phone = document.createElement("p");
              phone.className = "careai-pharmacy-card-meta";
              phone.textContent = ph.phone;
              card.appendChild(phone);
            } else {
              const phoneMissing = document.createElement("p");
              phoneMissing.className = "careai-pharmacy-card-meta";
              phoneMissing.textContent = lookupKey("careai.pharmacy_phone_unavailable", "Phone not supplied by source");
              card.appendChild(phoneMissing);
            }

            if (typeof ph.distance_km === "number" && Number.isFinite(ph.distance_km)) {
              const dist = document.createElement("p");
              dist.className = "careai-pharmacy-card-meta";
              dist.textContent = lookupKey("careai.pharmacy_distance_label", "Approx. distance: {km} km").replace("{km}", String(ph.distance_km));
              card.appendChild(dist);
            }

            const actions = document.createElement("div");
            actions.className = "careai-pharmacy-card-actions";

            const hasCoords = typeof ph.lat === "number" && Number.isFinite(ph.lat) && typeof ph.lon === "number" && Number.isFinite(ph.lon);
            if (mapFrame && hasCoords) {
              const showBtn = document.createElement("button");
              showBtn.type = "button";
              showBtn.className = "careai-secondary-btn careai-mini-btn";
              showBtn.textContent = lookupKey("careai.pharmacy_select_on_map", "Show on map");
              showBtn.addEventListener("click", function () {
                mapFrame.src = buildOsmEmbedUrl(ph.lat, ph.lon);
                listEl.querySelectorAll(".careai-pharmacy-card").forEach(function (c) {
                  c.classList.remove("is-selected");
                });
                card.classList.add("is-selected");
              });
              actions.appendChild(showBtn);
            }

            if (ph.view_url) {
              const viewLink = document.createElement("a");
              viewLink.href = ph.view_url;
              viewLink.target = "_blank";
              viewLink.rel = "noopener noreferrer";
              viewLink.className = "careai-external-link careai-pharmacy-action-link";
              viewLink.appendChild(createSvgIcon(["M15 3h6v6", "M10 14 21 3", "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"]));
              const viewText = document.createElement("span");
              viewText.textContent = lookupKey("careai.pharmacy_view_btn", "View Pharmacy");
              viewLink.appendChild(viewText);
              actions.appendChild(viewLink);
            }

            if (ph.directions_url) {
              const dirLink = document.createElement("a");
              dirLink.href = ph.directions_url;
              dirLink.target = "_blank";
              dirLink.rel = "noopener noreferrer";
              dirLink.className = "careai-external-link careai-pharmacy-action-link";
              dirLink.appendChild(createSvgIcon(["M3 11l19-9-9 19-2-8-8-2z"]));
              const dirText = document.createElement("span");
              dirText.textContent = lookupKey("careai.pharmacy_directions_btn", "Get Directions");
              dirLink.appendChild(dirText);
              actions.appendChild(dirLink);
            }

            card.appendChild(actions);
            listEl.appendChild(card);
          });
          nearbySection.appendChild(listEl);

          const srcNote = document.createElement("p");
          srcNote.className = "careai-location-note";
          srcNote.textContent =
            (result.body.osm_attribution ? result.body.osm_attribution + " · " : "") +
            lookupKey(
              "careai.pharmacy_source_note",
              "Source: OpenStreetMap (community-maintained; hours and live stock are not verified)."
            );
          nearbySection.appendChild(srcNote);
        } else {
          const emptyNote = document.createElement("p");
          emptyNote.className = "careai-location-note";
          emptyNote.textContent = lookupKey(
            "careai.pharmacy_no_live_results",
            "No individual pharmacy listings could be retrieved for the searched area."
          );
          nearbySection.appendChild(emptyNote);
        }
        pharmacyResult.appendChild(nearbySection);

        const link = document.createElement("a");
        link.href = result.body.external_map_url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.className = "careai-external-link";
        link.textContent =
          lookupKey("careai.pharmacy_open_osm", "Open Nearby Pharmacies in OpenStreetMap") +
          " (" +
          result.body.query_label +
          ")";
        pharmacyResult.appendChild(link);

        const disc = document.createElement("p");
        disc.className = "careai-bubble-disclaimer";
        disc.textContent = lookupKey(
          result.body.disclaimer_key,
          "External link only. Live medicine stock is not verified and CareAI does not prescribe or place orders."
        );
        pharmacyResult.appendChild(disc);
      })
      .catch(function () {
        if (reqSeq !== pharmacyRequestSeq) {
          return;
        }
        setPharmacyBusy(false);
        pharmacyResult.textContent = lookupKey("careai.err_pharmacy_invalid", "Pharmacy lookup failed.");
      });
  }

  if (pharmacyForm) {
    pharmacyForm.addEventListener("submit", function (event) {
      event.preventDefault();
      runPharmacyLookup({
        mode: "manual",
        query: pharmacyQueryInput ? pharmacyQueryInput.value : "",
        language: getActiveLang(),
      });
    });
  }

  if (locationBtn) {
    locationBtn.addEventListener("click", function () {
      if (!navigator.geolocation) {
        if (pharmacyResult) {
          pharmacyResult.textContent = lookupKey(
            "careai.err_geolocation_unsupported",
            "Browser location is unavailable. Please enter an area or PIN code manually."
          );
        }
        return;
      }
      navigator.geolocation.getCurrentPosition(
        function (pos) {
          runPharmacyLookup({
            mode: "location",
            location_consent: true,
            lat: pos.coords.latitude,
            lon: pos.coords.longitude,
            language: getActiveLang(),
          });
        },
        function () {
          if (pharmacyResult) {
            pharmacyResult.textContent = lookupKey(
              "careai.err_geolocation_denied",
              "Location permission was declined. Please enter an area or PIN code manually."
            );
          }
        }
      );
    });
  }

  if (typeof window !== "undefined") {
    window.addEventListener("pagehide", function () {
      stopSpeechSafely();
      stopVoiceInputSafely(true);
    });
    window.addEventListener("beforeunload", function () {
      stopSpeechSafely();
      stopVoiceInputSafely(true);
    });
  }

  loadHistorySettings();

  brfssExplainContext = parseBrfssContextFromUrl();
  if (brfssExplainContext) {
    activeThread.push({
      role: "assistant",
      text: buildBrfssExplanationText(brfssExplainContext),
      disclaimerKey: "careai.chat_disclaimer",
    });
    renderMessages();
  }
});
