// Light theme by default; dark only when the reader chose it (remembered in localStorage).
// Runs in <head> before the page is drawn, so there is no flash of the wrong theme.
(function () {
  var KEY = "theme", root = document.documentElement;
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function apply(t) {
    if (t === "dark") root.setAttribute("data-theme", "dark"); else root.removeAttribute("data-theme");
  }
  apply(saved());
  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.querySelector(".theme-toggle");
    if (!btn) return;
    function label() {
      var dark = root.getAttribute("data-theme") === "dark";
      var text = dark ? btn.dataset.toLight : btn.dataset.toDark;
      btn.setAttribute("aria-label", text); btn.title = text;
    }
    btn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      apply(next);
      try { localStorage.setItem(KEY, next); } catch (e) {}
      label();
    });
    label();
    btn.hidden = false; // the button only appears when JavaScript can make it work
  });
})();
