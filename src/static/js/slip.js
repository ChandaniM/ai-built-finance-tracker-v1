/* Salary slip drop zone (S2-1). Progressive enhancement: without this script the native file
   input stays visible and the form posts as before. Checks here are HINTS only; the server
   re-checks type (by content) and size and is the only authority. */
(function () {
  var drop = document.getElementById("slip-drop");
  var input = document.getElementById("slip");
  if (!drop || !input) return;
  var chip = document.getElementById("slip-chip");
  var nameEl = document.getElementById("slip-name");
  var sizeEl = document.getElementById("slip-size");
  var removeBtn = document.getElementById("slip-remove");
  var ce = document.getElementById("slip-ce");
  var ceText = document.getElementById("slip-ce-text");
  var maxBytes = parseInt(drop.getAttribute("data-max-bytes"), 10) || 10 * 1024 * 1024;
  var okExt = ["pdf", "jpg", "jpeg", "png"];
  var base = input.getAttribute("aria-describedby") || "";
  var serverErr = !!document.getElementById("slip-e");

  drop.classList.add("enhanced");

  var size = function (n) {
    return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
  };
  var describe = function (withClientError) {
    var ids = base.split(/\s+/).filter(function (x) { return x && x !== "slip-ce"; });
    if (withClientError) ids.push("slip-ce");
    input.setAttribute("aria-describedby", ids.join(" "));
    if (withClientError) input.setAttribute("aria-invalid", "true");
    else if (!serverErr) input.removeAttribute("aria-invalid");
  };
  var showHint = function (msg) {
    ceText.textContent = msg;
    ce.hidden = false;
    describe(true);
  };
  var clearHint = function () {
    ce.hidden = true;
    ceText.textContent = "";
    describe(false);
  };
  var reset = function () {
    input.value = "";
    chip.hidden = true;
    drop.classList.remove("has-file");
  };
  var check = function () {
    var f = input.files && input.files[0];
    if (!f) { reset(); clearHint(); return; }
    var ext = (f.name.split(".").pop() || "").toLowerCase();
    var problem = "";
    if (okExt.indexOf(ext) === -1) problem = "That file is not a PDF, JPG or PNG. Only those three are accepted. Choose the file again.";
    else if (f.size === 0) problem = "That file is empty. Choose a PDF, JPG or PNG salary slip.";
    else if (f.size > maxBytes) problem = "That file is " + (f.size / 1048576).toFixed(1) + " MB. The limit is 10 MB. Choose the file again.";
    if (problem) { reset(); showHint(problem); return; }
    clearHint();
    nameEl.textContent = f.name;
    sizeEl.textContent = size(f.size);
    chip.hidden = false;
    drop.classList.add("has-file");
  };

  input.addEventListener("change", check);
  removeBtn.addEventListener("click", function () {
    reset();
    clearHint();
    input.focus();
  });
  ["dragenter", "dragover"].forEach(function (ev) {
    drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("over"); });
  });
  ["dragleave", "drop"].forEach(function (ev) {
    drop.addEventListener(ev, function (e) {
      e.preventDefault();
      if (ev === "dragleave" && drop.contains(e.relatedTarget)) return;
      drop.classList.remove("over");
    });
  });
  drop.addEventListener("drop", function (e) {
    var files = e.dataTransfer && e.dataTransfer.files;
    if (!files || !files.length) return;
    input.files = files; // only the first file is posted by a single-file input
    check();
  });
})();
