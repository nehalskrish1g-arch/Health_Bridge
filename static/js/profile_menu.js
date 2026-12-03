(function () {
  "use strict";

  function initProfileMenu(rootDoc) {
    var doc = rootDoc || document;
    var container = doc.getElementById("hb-profile-menu");
    var trigger = doc.getElementById("hb-profile-menu-btn");
    var dropdown = doc.getElementById("hb-profile-dropdown");
    if (!container || !trigger || !dropdown) {
      return null;
    }

    function setOpen(nextOpen) {
      dropdown.hidden = !nextOpen;
      trigger.setAttribute("aria-expanded", nextOpen ? "true" : "false");
      if (container.classList) {
        container.classList.toggle("open", nextOpen);
      }
    }

    function getMenuItems() {
      return Array.prototype.slice.call(dropdown.querySelectorAll('[role="menuitem"]'));
    }

    trigger.addEventListener("click", function (event) {
      if (event && event.stopPropagation) {
        event.stopPropagation();
      }
      var isOpen = trigger.getAttribute("aria-expanded") === "true";
      setOpen(!isOpen);
    });

    trigger.addEventListener("keydown", function (event) {
      if (!event) {
        return;
      }
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setOpen(true);
        var items = getMenuItems();
        if (items.length && items[0].focus) {
          items[0].focus();
        }
      } else if (event.key === "Escape") {
        setOpen(false);
      }
    });

    dropdown.addEventListener("keydown", function (event) {
      if (!event) {
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
        if (trigger.focus) {
          trigger.focus();
        }
        return;
      }
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        var items = getMenuItems();
        if (!items.length) {
          return;
        }
        event.preventDefault();
        var idx = items.indexOf(doc.activeElement);
        var nextIdx =
          event.key === "ArrowDown"
            ? (idx + 1) % items.length
            : (idx - 1 + items.length) % items.length;
        if (items[nextIdx] && items[nextIdx].focus) {
          items[nextIdx].focus();
        }
      }
    });

    doc.addEventListener("click", function (event) {
      var target = event && event.target;
      if (container.contains && target && !container.contains(target)) {
        setOpen(false);
      }
    });

    return { setOpen: setOpen };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { initProfileMenu: initProfileMenu };
  }

  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        initProfileMenu(document);
      });
    } else {
      initProfileMenu(document);
    }
  }
})();
