/* Progressive enhancement: open the delete-all confirmation as a dialog. Without JS the link
   goes to the confirm page, which does the same thing. */
(function () {
  var dlg = document.getElementById("dlg");
  var open = document.querySelector("[data-open-delete]");
  if (!dlg || !open || typeof dlg.showModal !== "function") return;
  open.addEventListener("click", function (ev) {
    ev.preventDefault();
    dlg.showModal();
    var input = dlg.querySelector("input[name=confirm]");
    if (input) input.focus();
  });
  var close = dlg.querySelector("[data-close-delete]");
  if (close) close.addEventListener("click", function () { dlg.close(); open.focus(); });
})();
