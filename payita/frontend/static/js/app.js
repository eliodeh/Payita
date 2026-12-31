/* Payita static frontend bootstrap.
 *
 * The page is fully static and may be served from a different origin than the
 * FastAPI API (Vercel vs Render). By default the API is assumed to be
 * same-origin (""). To point at a remote API set the global BEFORE this file
 * loads:
 *
 *   <script>window.PAYITA_API_BASE = "https://payita-api.onrender.com";</script>
 *   <script src="/static/js/app.js" defer></script>
 */
(function () {
  "use strict";

  // Default to same-origin; preserve an explicitly configured override.
  window.PAYITA_API_BASE =
    typeof window.PAYITA_API_BASE === "string" ? window.PAYITA_API_BASE : "";

  function setStatus(text, state) {
    var el = document.getElementById("api-status");
    if (!el) {
      return;
    }
    el.textContent = text;
    if (state) {
      el.setAttribute("data-state", state);
    }
  }

  function healthUrl() {
    var base = (window.PAYITA_API_BASE || "").replace(/\/+$/, "");
    return base + "/health";
  }

  async function pingHealth() {
    try {
      setStatus("Checking API…", "pending");

      var controller =
        typeof AbortController !== "undefined" ? new AbortController() : null;
      var timer = null;
      if (controller) {
        timer = setTimeout(function () {
          controller.abort();
        }, 6000);
      }

      var response = await fetch(healthUrl(), {
        method: "GET",
        headers: { Accept: "application/json" },
        signal: controller ? controller.signal : undefined,
      });

      if (timer) {
        clearTimeout(timer);
      }

      if (!response.ok) {
        throw new Error("Health check returned HTTP " + response.status);
      }

      var data = {};
      try {
        data = await response.json();
      } catch (parseError) {
        data = {};
      }

      var status = data && data.status ? String(data.status) : "online";
      setStatus("API: " + status, "ok");
    } catch (error) {
      // A cross-origin / offline API must never break the static page.
      setStatus("API offline (static preview)", "error");
      if (typeof console !== "undefined" && console.warn) {
        console.warn("Payita API health check failed:", error);
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", pingHealth);
  } else {
    pingHealth();
  }
})();
