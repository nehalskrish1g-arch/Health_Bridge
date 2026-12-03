(function () {
  "use strict";

  function initPWA(win, doc) {
    var w = win || (typeof window !== "undefined" ? window : null);
    var d = doc || (typeof document !== "undefined" ? document : null);
    if (!w || !d) {
      return null;
    }

    var installBtn = d.getElementById("hb-pwa-install-btn");
    var offlineBar = d.getElementById("hb-offline-indicator");
    var updateBar = d.getElementById("hb-pwa-update-banner");
    var updateBtn = d.getElementById("hb-pwa-update-btn");
    var dismissUpdateBtn = d.getElementById("hb-pwa-dismiss-btn");

    var deferredPrompt = null;
    var waitingWorker = null;
    var refreshing = false;

    function syncOnlineStatus() {
      if (!offlineBar) {
        return;
      }
      var isOnline = w.navigator && typeof w.navigator.onLine === "boolean" ? w.navigator.onLine : true;
      offlineBar.hidden = isOnline;
    }

    syncOnlineStatus();
    if (w.addEventListener) {
      w.addEventListener("online", syncOnlineStatus);
      w.addEventListener("offline", syncOnlineStatus);

      w.addEventListener("beforeinstallprompt", function (event) {
        if (event && event.preventDefault) {
          event.preventDefault();
        }
        deferredPrompt = event;
        if (installBtn) {
          installBtn.hidden = false;
        }
      });

      w.addEventListener("appinstalled", function () {
        deferredPrompt = null;
        if (installBtn) {
          installBtn.hidden = true;
        }
      });
    }

    if (installBtn) {
      installBtn.addEventListener("click", function () {
        if (!deferredPrompt || typeof deferredPrompt.prompt !== "function") {
          return;
        }
        deferredPrompt.prompt();
        if (deferredPrompt.userChoice && typeof deferredPrompt.userChoice.then === "function") {
          deferredPrompt.userChoice.then(function () {
            deferredPrompt = null;
            installBtn.hidden = true;
          }).catch(function () {
            deferredPrompt = null;
          });
        } else {
          deferredPrompt = null;
          installBtn.hidden = true;
        }
      });
    }

    if (updateBtn) {
      updateBtn.addEventListener("click", function () {
        if (waitingWorker && typeof waitingWorker.postMessage === "function") {
          waitingWorker.postMessage({ type: "SKIP_WAITING" });
        }
        if (updateBar) {
          updateBar.hidden = true;
        }
      });
    }

    if (dismissUpdateBtn && updateBar) {
      dismissUpdateBtn.addEventListener("click", function () {
        updateBar.hidden = true;
      });
    }

    if (w.navigator && w.navigator.serviceWorker && typeof w.navigator.serviceWorker.register === "function") {
      var registerSw = function () {
        w.navigator.serviceWorker.register("/sw.js").then(function (reg) {
          if (!reg) {
            return;
          }
          if (reg.waiting && w.navigator.serviceWorker.controller && updateBar) {
            waitingWorker = reg.waiting;
            updateBar.hidden = false;
          }
          if (typeof reg.addEventListener === "function") {
            reg.addEventListener("updatefound", function () {
              var newWorker = reg.installing;
              if (!newWorker || typeof newWorker.addEventListener !== "function") {
                return;
              }
              newWorker.addEventListener("statechange", function () {
                if (newWorker.state === "installed" && w.navigator.serviceWorker.controller) {
                  waitingWorker = newWorker;
                  if (updateBar) {
                    updateBar.hidden = false;
                  }
                }
              });
            });
          }
        }).catch(function () {
          // Graceful fallback if service worker registration is unsupported or blocked
        });
      };

      if (typeof w.navigator.serviceWorker.addEventListener === "function") {
        w.navigator.serviceWorker.addEventListener("controllerchange", function () {
          if (refreshing || !waitingWorker) {
            return;
          }
          refreshing = true;
          if (w.location && typeof w.location.reload === "function") {
            w.location.reload();
          }
        });
      }

      if (d.readyState === "complete") {
        registerSw();
      } else if (w.addEventListener) {
        w.addEventListener("load", registerSw);
      }
    }

    return {
      syncOnlineStatus: syncOnlineStatus
    };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { initPWA: initPWA };
  }

  if (typeof window !== "undefined" && typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        initPWA(window, document);
      });
    } else {
      initPWA(window, document);
    }
  }
})();
