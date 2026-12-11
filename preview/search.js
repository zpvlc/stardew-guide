// Offline search for every page. Expects window.SV_SEARCH (from search-index.js)
// and an optional window.SV_BASE prefix ('../' on article pages, '' on the root).
(function () {
  'use strict';

  var S = window.SV_SEARCH || [];
  var BASE = window.SV_BASE || '';
  var q = document.getElementById('sv-q') || document.getElementById('q');
  var r = document.getElementById('sv-results') || document.getElementById('results');
  if (!q || !r) return;

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function render() {
    var v = q.value.trim().toLowerCase();
    if (!v) { r.style.display = 'none'; r.innerHTML = ''; return; }
    var hits = S.filter(function (x) {
      return x.t.toLowerCase().indexOf(v) !== -1;
    }).slice(0, 40);
    if (!hits.length) {
      r.innerHTML = '<div class="res-empty">Ничего не найдено</div>';
      r.style.display = 'block';
      return;
    }
    r.innerHTML = hits.map(function (x) {
      var i = x.t.toLowerCase().indexOf(v);
      var title = esc(x.t.slice(0, i)) + '<b>' + esc(x.t.slice(i, i + v.length)) + '</b>'
        + esc(x.t.slice(i + v.length));
      var img = x.i ? '<img src="' + BASE + 'images/' + x.i + '" alt="">'
        : '<span class="res-noimg"></span>';
      return '<a class="res-item" href="' + BASE + 'pages/' + x.p + '.html">' + img
        + '<span>' + title + '</span></a>';
    }).join('');
    r.style.display = 'block';
  }

  q.addEventListener('input', render);
  q.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      var a = r.querySelector('.res-item');
      if (a) location.href = a.getAttribute('href');
    }
    if (e.key === 'Escape') { q.value = ''; render(); }
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.searchbox')) r.style.display = 'none';
  });
})();