/* Apply saved theme before first paint without inline script tags (CSP safe) */
(function () {
  try {
    var saved = localStorage.getItem("cifar10_vision_theme");
    if (saved === "light" || saved === "dark") {
      document.documentElement.setAttribute("data-theme", saved);
    }
  } catch (_err) {
    // Ignore storage access errors in private browsing contexts.
  }
})();
