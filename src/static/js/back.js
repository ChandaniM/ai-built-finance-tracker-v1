/* "Go back" links: replaces the old inline script URL, which is blocked by the CSP (T-110).
   Without JS the link falls back to its normal href. */
(function () {
  document.querySelectorAll("[data-history-back]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      if (window.history.length > 1) {
        e.preventDefault();
        window.history.back();
      }
    });
  });
})();
