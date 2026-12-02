(function () {
  var t = document.querySelector('[data-nav-toggle]'), n = document.querySelector('[data-nav]');
  if (t && n) t.addEventListener('click', function () {
    var o = n.classList.toggle('is-open'); t.setAttribute('aria-expanded', o ? 'true' : 'false'); t.textContent = o ? '닫기' : '메뉴';
  });
  var s = document.querySelector('[data-slides]'), c = document.querySelector('[data-count]');
  if (s && c) {
    var total = s.children.length;
    c.textContent = '1 / ' + total;
    s.addEventListener('scroll', function () {
      var i = Math.round(s.scrollLeft / s.clientWidth) + 1; c.textContent = Math.min(i, total) + ' / ' + total;
    }, { passive: true });
  }
  var m = document.querySelector('[data-more]');
  if (m) m.addEventListener('click', function () {
    document.querySelectorAll('[data-more-item]').forEach(function (el) { el.hidden = false; }); m.parentNode.remove();
  });
})();
