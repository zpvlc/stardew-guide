// Progressive enhancement for the offline wiki: ripple effect for Material
// buttons, horizontal scroll cards around wide tables and collapsible tables
// (mw-collapsible) that MediaWiki would normally handle with its own JS.
(function () {
  'use strict';

  /* ---------- ripple ---------- */
  function attachRipple(el) {
    if (el.dataset.ripple) return;
    el.dataset.ripple = '1';
    el.classList.add('ripple');
    el.addEventListener('pointerdown', function (e) {
      var rect = el.getBoundingClientRect();
      var size = Math.max(rect.width, rect.height) * 2;
      var wave = document.createElement('span');
      wave.className = 'ripple-wave';
      wave.style.width = wave.style.height = size + 'px';
      wave.style.left = (e.clientX - rect.left - size / 2) + 'px';
      wave.style.top = (e.clientY - rect.top - size / 2) + 'px';
      el.appendChild(wave);
      setTimeout(function () { wave.remove(); }, 600);
    });
  }

  function scanRipple(root) {
    (root || document).querySelectorAll('button, .res-item, a.md-btn, .season-btn').forEach(attachRipple);
  }

  /* ---------- wide tables get a scroll card ---------- */
  function wrapTables() {
    document.querySelectorAll('table').forEach(function (table) {
      if (table.closest('#infoboxborder, #navbox, .tablewrap')) return;
      if (table.classList.contains('croptable')) return; // styled on the home page
      if (!table.rows.length) return;
      var parent = table.parentElement;
      if (parent && parent.closest('table')) return; // nested layout table
      var wrap = document.createElement('div');
      wrap.className = 'tablewrap';
      parent.insertBefore(wrap, table);
      wrap.appendChild(table);
      // Top-level tables without the wiki class still get the data-table look.
      if (!table.classList.contains('wikitable') && !table.classList.contains('roundedborder')) {
        table.classList.add('data-table');
      }
    });
  }

  /* ---------- mw-collapsible tables ---------- */
  function setupCollapsible() {
    document.querySelectorAll('table.mw-collapsible').forEach(function (table) {
      if (table.dataset.collapsibleReady) return;
      table.dataset.collapsibleReady = '1';

      var rows = Array.prototype.slice.call(table.rows);
      if (!rows.length) return;
      var head = rows[0];
      var body = rows.slice(1);
      var cell = head.cells[head.cells.length - 1];
      if (!cell) return;

      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tbl-toggle ripple';
      btn.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
        + '<path fill="currentColor" d="M7.41 8.59 12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z"/></svg>';
      cell.appendChild(btn);
      head.classList.add('tbl-head');
      head.tabIndex = 0;

      function apply(collapsed) {
        body.forEach(function (row) { row.style.display = collapsed ? 'none' : ''; });
        table.classList.toggle('mw-collapsed', collapsed);
        btn.setAttribute('aria-expanded', String(!collapsed));
        btn.title = collapsed ? 'Развернуть таблицу' : 'Свернуть таблицу';
        btn.setAttribute('aria-label', btn.title);
      }

      function toggle(e) {
        if (e && e.target.closest('a')) return;
        apply(!table.classList.contains('mw-collapsed'));
      }

      apply(table.classList.contains('mw-collapsed'));
      head.addEventListener('click', toggle);
      head.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(e); }
      });
    });
  }

  function init() {
    wrapTables();
    setupCollapsible();
    scanRipple(document);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // Re-scan after dynamic renders (search results, calendar, bundles).
  new MutationObserver(function () { scanRipple(document); })
    .observe(document.documentElement, { childList: true, subtree: true });
})();