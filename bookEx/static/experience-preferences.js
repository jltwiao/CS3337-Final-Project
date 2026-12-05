(function () {
    "use strict";

    const root = document.documentElement;
    const themeKey = "bookexchange.theme";
    const christmasKey = "bookexchange.christmas";
    const systemTheme = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

    function read(key) {
        try {
            return window.localStorage.getItem(key);
        } catch (error) {
            return null;
        }
    }

    function write(key, value) {
        try {
            window.localStorage.setItem(key, value);
        } catch (error) {
            // The controls still work when browser storage is unavailable.
        }
    }

    function validTheme(value) {
        return value === "light" || value === "dark";
    }

    function deviceTheme() {
        return systemTheme && systemTheme.matches ? "dark" : "light";
    }

    const storedTheme = read(themeKey);
    let explicitTheme = validTheme(storedTheme);
    let theme = explicitTheme ? storedTheme : deviceTheme();
    let christmas = read(christmasKey) === "true";

    function apply() {
        root.setAttribute("data-bs-theme", theme);
        root.setAttribute("data-christmas", String(christmas));
        root.style.colorScheme = theme;
        window.dispatchEvent(new CustomEvent("bookexchange:appearance"));
    }

    window.BookExchangeAppearance = Object.freeze({
        getTheme: function () { return theme; },
        isChristmasEnabled: function () { return christmas; },
        setTheme: function (value) {
            if (!validTheme(value)) return;
            theme = value;
            explicitTheme = true;
            write(themeKey, theme);
            apply();
        },
        setChristmas: function (enabled) {
            christmas = Boolean(enabled);
            write(christmasKey, String(christmas));
            apply();
        }
    });

    function followDeviceTheme() {
        if (!explicitTheme) {
            theme = deviceTheme();
            apply();
        }
    }

    if (systemTheme) {
        if (systemTheme.addEventListener) systemTheme.addEventListener("change", followDeviceTheme);
        else if (systemTheme.addListener) systemTheme.addListener(followDeviceTheme);
    }

    window.addEventListener("storage", function (event) {
        if (event.key === themeKey || event.key === null) {
            const value = event.key === null ? read(themeKey) : event.newValue;
            explicitTheme = validTheme(value);
            theme = explicitTheme ? value : deviceTheme();
        }
        if (event.key === christmasKey || event.key === null) {
            christmas = (event.key === null ? read(christmasKey) : event.newValue) === "true";
        }
        if (event.key === themeKey || event.key === christmasKey || event.key === null) apply();
    });

    // Runs in the head before stylesheets so a saved theme paints immediately.
    apply();
}());
