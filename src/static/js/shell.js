/* Sidebar collapse toggle. Choice kept in localStorage (UI preference only, no user data). */
(function () {
  var app = document.getElementById("appshell");
  var btn = document.getElementById("sidebar-toggle");
  if (!app || !btn) return;
  var label = btn.querySelector(".lbl");
  function apply(collapsed) {
    app.classList.toggle("collapsed", collapsed);
    btn.setAttribute("aria-expanded", String(!collapsed));
    var text = collapsed ? "Expand sidebar" : "Collapse sidebar";
    btn.title = text;
    label.textContent = text;
  }
  try { apply(localStorage.getItem("sidebarCollapsed") === "1"); } catch (e) { /* storage blocked */ }
  btn.addEventListener("click", function () {
    var collapsed = !app.classList.contains("collapsed");
    apply(collapsed);
    try { localStorage.setItem("sidebarCollapsed", collapsed ? "1" : "0"); } catch (e) { /* ignore */ }
  });
})();
