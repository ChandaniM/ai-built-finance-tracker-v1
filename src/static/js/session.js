/* Idle-timeout warning (T-018). The SERVER decides when the session ends; this script only
   asks it how much time is left (status polling does not count as activity) and shows a
   warning dialog. "Stay signed in" is the user's activity: it posts the keep-alive. */
(function () {
  var dlg = document.getElementById("session-dialog");
  if (!dlg || typeof dlg.showModal !== "function") return;
  var left = document.getElementById("session-left");
  var stay = document.getElementById("session-stay");
  var warn = parseInt(dlg.getAttribute("data-warn-seconds"), 10) || 300;
  var remaining = null, deadline = 0, timer = null;

  function fmt(s) { var m = Math.floor(s / 60), r = s % 60; return m + ":" + (r < 10 ? "0" : "") + r; }
  function csrf() { var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/); return m ? m[1] : ""; }
  function expired() { window.location.href = dlg.getAttribute("data-expired-url"); }

  function apply(seconds) {
    remaining = seconds;
    deadline = Date.now() + seconds * 1000;
    if (seconds > warn && dlg.open) dlg.close();
  }
  function ask(method) {
    var opts = { method: method, credentials: "same-origin", headers: { Accept: "application/json" } };
    if (method === "POST") opts.headers["X-CSRFToken"] = csrf();
    var url = dlg.getAttribute(method === "POST" ? "data-keepalive-url" : "data-status-url");
    return fetch(url, opts).then(function (r) {
      if (r.status === 401) { expired(); return null; }
      return r.json();
    }).then(function (j) { if (j) apply(j.seconds_left); }).catch(function () { /* offline: keep last known deadline */ });
  }
  function tick() {
    if (remaining === null) return;
    var s = Math.max(0, Math.round((deadline - Date.now()) / 1000));
    if (s <= 0) { expired(); return; }
    if (s <= warn) {
      left.textContent = fmt(s);
      if (!dlg.open) { dlg.showModal(); }
    }
  }
  stay.addEventListener("click", function () { ask("POST").then(function () { dlg.close(); }); });
  dlg.addEventListener("cancel", function (e) { e.preventDefault(); }); /* Esc must not hide a live warning */
  ask("GET");
  timer = setInterval(tick, 1000);
  setInterval(function () { ask("GET"); }, 60000);
  void timer;
})();
