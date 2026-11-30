/* Step 1: live CTC warning (FR-3, warns, never blocks) and focus on the error summary.
   Strips Indian grouping commas, spaces and the rupee sign BEFORE comparing (prototype bug fix). */
(function () {
  var sal = document.getElementById("salary");
  var ctc = document.getElementById("ctc");
  var box = document.getElementById("ctc-warning");
  var text = document.getElementById("ctc-warning-text");
  if (sal && ctc && box && text) {
    var num = function (s) {
      var t = String(s || "").replace(/[,\s₹]/g, "");
      return /^[0-9]+(\.[0-9]+)?$/.test(t) ? Number(t) : NaN;
    };
    var inr = function (n) {
      var s = String(Math.round(n));
      if (s.length <= 3) return "₹" + s;
      var tail = s.slice(-3), head = s.slice(0, -3), out = [];
      while (head.length > 2) { out.unshift(head.slice(-2)); head = head.slice(0, -2); }
      if (head) out.unshift(head);
      return "₹" + out.join(",") + "," + tail;
    };
    var update = function () {
      var s = num(sal.value), c = num(ctc.value);
      var warn = s > 0 && c > 0 && c < 12 * s;
      box.hidden = !warn;
      if (warn) {
        text.textContent = "12 × your monthly salary is " + inr(12 * s) + ", but CTC is " + inr(c) +
          ". You can still continue; please check both numbers.";
      }
    };
    sal.addEventListener("input", update);
    ctc.addEventListener("input", update);
    update();
  }
  var sum = document.getElementById("errsum");
  if (sum) sum.focus();
  document.querySelectorAll("[data-focus]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      e.preventDefault();
      var el = document.getElementById(a.getAttribute("data-focus"));
      if (el) el.focus();
    });
  });
})();
