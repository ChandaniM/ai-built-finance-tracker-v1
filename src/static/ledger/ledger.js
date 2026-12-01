/* Expenses form: after a failed submit, move focus to the error summary so it is announced. */
(function () {
  var summary = document.getElementById("errsum");
  if (summary) { summary.focus(); }
})();
