/* Service worker registration, offline banner and install prompt (all pages). */
(function () {
  function setOffline() {
    var b = document.getElementById("offline-banner");
    if (b) b.classList.toggle("on", !navigator.onLine);
  }
  window.addEventListener("online", setOffline);
  window.addEventListener("offline", setOffline);

  var deferred = null;
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    deferred = e;
    var btn = document.getElementById("install");
    if (btn) btn.hidden = false;
  });
  document.addEventListener("click", function (e) {
    var btn = e.target && e.target.closest ? e.target.closest("#install") : null;
    if (btn && deferred) {
      deferred.prompt();
      deferred = null;
      btn.hidden = true;
    }
  });

  // ?static=1 freezes animations so a headless screenshot is never mid-fade
  if (/[?&]static=1/.test(location.search)) {
    var st = document.createElement("style");
    st.textContent = ".screen{animation:none !important}.toast{transition:none !important}" +
      "*{transition:none !important;animation:none !important}";
    document.head.appendChild(st);
  }

  document.addEventListener("DOMContentLoaded", function () {
    setOffline();
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(function () { /* http or private mode */ });
    }
  });

  window.WaraqUI = {
    toast: function (msg, ms) {
      var el = document.getElementById("toast");
      if (!el) { try { alert(msg); } catch (e) {} return; }
      el.textContent = msg;
      el.classList.add("on");
      clearTimeout(window.__waraqToast);
      window.__waraqToast = setTimeout(function () { el.classList.remove("on"); }, ms || 2600);
    },
    esc: function (s) {
      return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    },
    skeleton: function (n) {
      var out = "";
      for (var i = 0; i < (n || 3); i++) out += '<div class="sk"></div><div class="sk sm"></div>';
      return out;
    },
    errorBox: function (msg, retryLabel, onRetry) {
      var box = document.createElement("div");
      box.className = "errorbox";
      box.setAttribute("role", "alert");
      box.innerHTML = "<span>" + window.WaraqUI.esc(msg) + "</span>";
      if (onRetry) {
        var b = document.createElement("button");
        b.type = "button";
        b.textContent = retryLabel || "Retry";
        b.onclick = onRetry;
        box.appendChild(b);
      }
      return box;
    }
  };
})();
