/* Show/hide password toggle (progressive enhancement; the form works without it). */
(function () {
  document.querySelectorAll("[data-showpw]").forEach(function (btn) {
    var input = document.getElementById(btn.getAttribute("data-showpw"));
    if (!input) return;
    btn.hidden = false;
    btn.addEventListener("click", function () {
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
      btn.setAttribute("aria-pressed", String(show));
    });
  });
  var summary = document.getElementById("errsum");
  if (summary) summary.focus();
})();
