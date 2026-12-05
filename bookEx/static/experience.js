(function () {
    "use strict";

    const preferences = window.BookExchangeAppearance;
    if (!preferences) return;

    const christmasToggle = document.getElementById("christmas-toggle");
    const darkToggle = document.getElementById("dark-mode-toggle");
    const snowLayer = document.getElementById("snow-layer");
    const reducedMotion = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    let snowTimer = null;

    function motionReduced() {
        return Boolean(reducedMotion && reducedMotion.matches);
    }

    function snowAllowed() {
        return snowLayer && preferences.isChristmasEnabled() && !motionReduced() && !document.hidden;
    }

    function addSnowflake() {
        const limit = window.innerWidth <= 600 ? 16 : 36;
        if (!snowAllowed() || snowLayer.childElementCount >= limit) return;

        const flake = document.createElement("span");
        flake.className = "snowflake";
        flake.textContent = "❄";
        flake.style.setProperty("--snow-start", (Math.random() * 100).toFixed(2) + "vw");
        flake.style.setProperty("--snow-size", (8 + Math.random() * 10).toFixed(1) + "px");
        flake.style.setProperty("--snow-duration", (6 + Math.random() * 3).toFixed(2) + "s");
        flake.style.setProperty("--snow-drift", (-40 + Math.random() * 80).toFixed(1) + "px");
        flake.addEventListener("animationend", function () { flake.remove(); }, { once: true });
        snowLayer.appendChild(flake);
    }

    function stopSnow() {
        if (snowTimer !== null) window.clearInterval(snowTimer);
        snowTimer = null;
        if (snowLayer) {
            snowLayer.replaceChildren();
            snowLayer.hidden = true;
        }
    }

    function updateSnow() {
        if (!snowAllowed()) {
            stopSnow();
            return;
        }
        snowLayer.hidden = false;
        if (snowTimer !== null) return;
        addSnowflake();
        snowTimer = window.setInterval(addSnowflake, window.innerWidth <= 600 ? 450 : 280);
    }

    function syncControls() {
        if (christmasToggle) christmasToggle.setAttribute("aria-pressed", String(preferences.isChristmasEnabled()));
        if (darkToggle) darkToggle.setAttribute("aria-pressed", String(preferences.getTheme() === "dark"));
        updateSnow();
    }

    if (christmasToggle) christmasToggle.addEventListener("click", function () {
        preferences.setChristmas(!preferences.isChristmasEnabled());
    });
    if (darkToggle) darkToggle.addEventListener("click", function () {
        preferences.setTheme(preferences.getTheme() === "dark" ? "light" : "dark");
    });

    window.addEventListener("bookexchange:appearance", syncControls);
    document.addEventListener("visibilitychange", updateSnow);
    window.addEventListener("pagehide", stopSnow);
    window.addEventListener("pageshow", syncControls);
    window.addEventListener("resize", function () {
        stopSnow();
        updateSnow();
    }, { passive: true });
    if (reducedMotion) {
        if (reducedMotion.addEventListener) reducedMotion.addEventListener("change", updateSnow);
        else if (reducedMotion.addListener) reducedMotion.addListener(updateSnow);
    }
    syncControls();

    // Retain existing notifications even if the Bootstrap CDN is unavailable.
    document.querySelectorAll(".toast").forEach(function (element) {
        if (window.bootstrap && window.bootstrap.Toast) new window.bootstrap.Toast(element).show();
        else element.classList.add("show");
    });

    const backToTop = document.getElementById("backToTop");
    if (backToTop) {
        function updateBackToTop() {
            backToTop.classList.toggle("visible", window.scrollY > 300);
        }
        window.addEventListener("scroll", updateBackToTop, { passive: true });
        backToTop.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: motionReduced() ? "auto" : "smooth" });
        });
        updateBackToTop();
    }
}());
