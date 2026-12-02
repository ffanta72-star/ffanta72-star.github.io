(function () {
  var toggle = document.querySelector("[data-nav-toggle]");
  var nav = document.querySelector("[data-nav]");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  document.querySelectorAll("[data-preview]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var note = document.getElementById("preview-note");
      if (!note) return;
      note.hidden = false;
      note.scrollIntoView({ block: "nearest" });
      note.focus();
    });
  });

  document.querySelectorAll("[data-filter]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var key = btn.getAttribute("data-filter");
      document.querySelectorAll("[data-filter]").forEach(function (other) {
        other.classList.toggle("is-on", other === btn);
      });
      document.querySelectorAll("[data-kind]").forEach(function (card) {
        var show = key === "all" || card.getAttribute("data-kind") === key;
        card.hidden = !show;
      });
    });
  });

  document.querySelectorAll("[data-shot]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var main = document.querySelector("[data-gallery-main]");
      if (!main) return;
      main.src = btn.getAttribute("data-shot");
      main.alt = btn.getAttribute("data-alt") || main.alt;
      document.querySelectorAll("[data-shot]").forEach(function (other) {
        other.classList.toggle("is-on", other === btn);
      });
    });
  });
})();
