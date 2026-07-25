/* Theme picker — dropdown UI + persistence. The actual "apply theme
   before first paint" logic lives in a tiny inline script in
   base.html's <head> (see comment there) so there's no flash of the
   wrong theme; this file only handles the dropdown interactions. */

const THEMES = [
    { id: "pitch", label: "Pitch (Default)", swatch: "#C6FF3D", light: false },
    { id: "chalk", label: "Chalk Day", swatch: "#2F7D46", light: true },
    { id: "stadium", label: "Stadium Night", swatch: "#7DD3FC", light: false },
    { id: "maroon", label: "Scarlet Willow", swatch: "#F2B705", light: false },
    { id: "ocean", label: "Ocean Blue", swatch: "#22D3EE", light: false },
    { id: "sunset", label: "Sunset Orange", swatch: "#FB923C", light: false },
    { id: "violet", label: "Purple Haze", swatch: "#E879F9", light: false },
    { id: "midnight", label: "Midnight Gold", swatch: "#F2C744", light: false },
    { id: "cyber", label: "Neon Cyber", swatch: "#39FF88", light: false },
    { id: "slate", label: "Forest Slate", swatch: "#6EE7B7", light: false },
    { id: "pavilion", label: "Crimson Pavilion", swatch: "#D4AF37", light: false },
    { id: "monokai", label: "Monokai", swatch: "#A6E22E", light: false },
    { id: "deepblack", label: "Deep Black", swatch: "#7DF9FF", light: false },
    { id: "graphite", label: "Graphite Noir", swatch: "#5EC8FA", light: false },
    { id: "cwc2023", label: "ICC CWC 2023", swatch: "#F5A623", light: false },
];

const STORAGE_KEY = "wc_theme";

function applyTheme(id) {
    document.documentElement.setAttribute("data-theme", id);
    try { localStorage.setItem(STORAGE_KEY, id); } catch (e) { /* storage disabled — theme just won't persist */ }
    document.querySelectorAll(".theme-option").forEach((el) => {
        el.classList.toggle("selected", el.dataset.themeId === id);
    });
}

function buildThemeMenu() {
    const menu = document.getElementById("themeMenu");
    if (!menu) return;
    const current = document.documentElement.getAttribute("data-theme") || "pitch";

    THEMES.forEach((t) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "theme-option" + (t.id === current ? " selected" : "");
        btn.dataset.themeId = t.id;
        btn.innerHTML =
            '<span class="swatch" style="background:' + t.swatch + '"></span>' +
            "<span>" + t.label + "</span>" +
            '<span class="check-mark">&#10003;</span>';
        btn.addEventListener("click", () => {
            applyTheme(t.id);
            closeMenu();
        });
        menu.appendChild(btn);
    });
}

function toggleMenu() {
    document.getElementById("themePicker").classList.toggle("open");
}
function closeMenu() {
    document.getElementById("themePicker").classList.remove("open");
}

document.addEventListener("DOMContentLoaded", () => {
    buildThemeMenu();

    const picker = document.getElementById("themePicker");
    const toggleBtn = document.getElementById("themeToggle");
    if (!picker || !toggleBtn) return;

    toggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        toggleMenu();
    });

    document.addEventListener("click", (e) => {
        if (!picker.contains(e.target)) closeMenu();
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") closeMenu();
    });
});
