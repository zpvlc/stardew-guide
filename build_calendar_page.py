#!/usr/bin/env python3
"""Generate the home page (Material Design 3): calendar + search + bundles."""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PREVIEW_DIR = os.path.join(BASE_DIR, "preview")
os.makedirs(PREVIEW_DIR, exist_ok=True)

with open(os.path.join(DATA_DIR, "calendar.json"), encoding="utf-8") as fh:
    data = json.load(fh)
with open(os.path.join(DATA_DIR, "search_index.json"), encoding="utf-8") as fh:
    search = json.load(fh)
with open(os.path.join(DATA_DIR, "bundles.json"), encoding="utf-8") as fh:
    bundles = json.load(fh)

HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stardew Guide — календарь, узелки и гайд</title>
<link rel="icon" type="image/png" href="favicon.png">
<link rel="stylesheet" href="style.css">
<script src="ui.js" defer></script>
<style>
/* Search box (Material filled field with leading icon) */
.searchbox { position: relative; flex: 1 1 auto; min-width: 0; max-width: 560px; margin-left: auto; }
.searchbox input { padding-left: 48px; border-radius: 28px; min-width: 0; }
.search-ico {
  position: absolute; left: 16px; top: 50%; width: 20px; height: 20px;
  transform: translateY(-50%); fill: var(--md-on-surface-variant); pointer-events: none; z-index: 2;
}
.results {
  position: absolute; top: calc(100% + 6px); left: 0; right: 0; z-index: 30;
  background: var(--md-surface-container-high); border: 1px solid var(--md-outline-variant);
  border-radius: 16px; box-shadow: var(--elev3); max-height: 64vh; overflow: auto; display: none;
}
.res-item {
  display: flex; align-items: center; gap: 12px; padding: 10px 14px;
  text-decoration: none; color: var(--md-on-surface);
}
.res-item:hover { background: var(--md-surface-container-highest); text-decoration: none; }
.res-item img { width: 26px; height: 26px; object-fit: contain; flex: 0 0 auto; }
.res-noimg { width: 26px; height: 26px; flex: 0 0 auto; }
.res-item b { color: var(--md-primary); font-weight: 700; }
.res-empty { padding: 12px 14px; color: var(--md-on-surface-variant); }

/* Calendar */
.cal-controls { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 14px; }
#seasons, #roomTabs { display: flex; gap: 8px; flex-wrap: wrap; }
.cal-controls .spacer { flex: 1 1 auto; }
.calwrap { overflow-x: auto; }
.calgrid { display: grid; grid-template-columns: repeat(7, minmax(96px, 1fr)); gap: 8px; min-width: 720px; }
.calhead { text-align: center; font-weight: 500; color: var(--md-on-surface-variant); padding: 4px; font-size: 13px; }
.day {
  display: flex; flex-direction: column; height: 158px; overflow: hidden;
  border: 1px solid var(--md-outline-variant); border-radius: 14px;
  background: var(--md-surface-container); padding: 8px; cursor: pointer;
  font: inherit; color: var(--md-on-surface); text-align: left;
  transition: border-color .15s, background .15s, box-shadow .15s;
}
.day:hover { border-color: var(--md-primary); box-shadow: var(--elev1); }
.day.sel { border-color: var(--md-primary); box-shadow: inset 0 0 0 1px var(--md-primary); }
.day.fest { background: color-mix(in srgb, var(--md-primary) 10%, var(--md-surface-container)); }
.num { flex: 0 0 auto; font-weight: 500; color: var(--md-on-surface); font-size: 15px; line-height: 1.1; }
.evts { flex: 1 1 auto; display: flex; flex-direction: column; gap: 4px; margin-top: 6px; overflow: hidden; }
.evt { display: flex; align-items: flex-start; gap: 5px; font-size: 11px; line-height: 1.2; min-width: 0; }
.evt img { width: 16px; height: 16px; object-fit: contain; flex: 0 0 auto; }
.evt .t { overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.evt.bday .t { color: var(--md-primary); }
.evt.fest .t { color: #eac46a; }
.evt.other .t { color: var(--md-on-surface-variant); }
.evt.crop .t { color: #e0a15c; }
.evt.merch .t { color: #c9a6ff; }
.evt.book .t { color: #6fd6d6; }
.more { font-size: 10px; color: var(--md-on-surface-variant); }
.detail { margin-top: 18px; }
.detail ul { list-style: none; padding: 0; margin: 8px 0; }
.detail li { display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--md-outline-variant); }
.detail li img { width: 26px; height: 26px; object-fit: contain; }
.prog { color: var(--md-on-surface-variant); font-size: 14px; font-weight: 400; }
.progress-note { color: var(--md-on-surface-variant); font-size: 13px; margin: 6px 0 10px; }
.section-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 30px 0 12px; }
.section-head h2 { margin: 0; }

/* Bundles */
.bundles { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
.bundle {
  border: 1px solid var(--md-outline-variant); border-radius: 16px;
  background: var(--md-surface-container); padding: 14px 16px;
}
.bundle:hover { box-shadow: var(--elev1); }
.bundle.done { border-color: var(--md-primary); background: color-mix(in srgb, var(--md-primary) 12%, var(--md-surface-container)); }
.bundle h4 { margin: 0 0 8px; font-size: 14px; font-weight: 500; display: flex; justify-content: space-between; gap: 8px; }
.item { display: flex; align-items: center; gap: 10px; padding: 5px 0; font-size: 13px; cursor: pointer; min-width: 0; }
.item input { appearance: none; -webkit-appearance: none; width: 18px; height: 18px; flex: 0 0 auto;
  border: 2px solid var(--md-outline); border-radius: 4px; background: transparent; position: relative; cursor: pointer; }
.item input:checked { background: var(--md-primary); border-color: var(--md-primary); }
.item input:checked::after { content: ""; position: absolute; left: 5px; top: 1px; width: 4px; height: 9px;
  border: solid var(--md-on-primary); border-width: 0 2px 2px 0; transform: rotate(45deg); }
.item img { width: 22px; height: 22px; object-fit: contain; flex: 0 0 auto; }
.item span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.item .ilink { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1 1 auto; color: inherit; text-decoration: none; }
.item .ilink:hover span { color: var(--md-primary); text-decoration: underline; }
.item.checked span { text-decoration: line-through; color: var(--md-on-surface-variant); }
.bneed { font-size: 12px; color: var(--md-on-surface-variant); margin: -2px 0 8px; }
</style>
</head>
<body>
<header class="topbar">
  <a class="brand" href="index.html"><img class="logo" src="logo.png" alt=""> Stardew Guide</a>
  <div class="searchbox">
    <svg class="search-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27a6.5 6.5 0 1 0-.7.7l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14z"/></svg>
    <input id="q" class="md-field" type="search" placeholder="Поиск: предмет, житель, страница…" autocomplete="off">
    <div id="results" class="results"></div>
  </div>
</header>
<main class="article">
<h1 class="pagetitle">Календарь по дням</h1>
<div class="legend" id="legend"></div>

<div class="cal-controls">
  <span id="seasons"></span>
  <span class="spacer"></span>
  <button id="dl" class="md-btn tonal" title="Скачать календарь выбранного сезона картинкой">⬇ Скачать календарь</button>
</div>
<div class="calwrap"><div class="calgrid" id="grid"></div></div>
<div class="detail" id="detail"></div>

<div class="section-head">
  <h2>Посадка культур <span id="seasonName" class="prog"></span></h2>
  <button id="dlCrops" class="md-btn tonal" title="Скачать таблицу культур картинкой">⬇ Таблица культур</button>
</div>
<p class="progress-note">«Последний день посадки» — крайний день, когда культуру
ещё можно посадить, чтобы успеть собрать урожай до конца сезона.</p>
<div class="tablewrap"><table class="croptable" id="crops"></table></div>

<h2>Узелки <span id="bundleProgress" class="prog"></span></h2>
<div class="cal-controls" id="roomTabs"></div>
<div class="bundles" id="bundleGrid"></div>
</main>
<footer class="foot">Текст: Stardew Valley Wiki (ru) · CC BY-NC-SA 3.0 · спрайты © ConcernedApe<br>
<a href="all.html">Все страницы</a></footer>
<script>
const DATA = __DATA__;
const SEARCH = __SEARCH__;
const BUNDLES = __BUNDLES__;
const WEEK = ['Пн','Вт','Ср','Чт','Пт','Сб','Вс'];
const ORDER = ['spring','summer','fall','winter'];
const IMG = f => f ? `images/${f}` : '';
let season = 'spring', day = 1;

const inRange = (d, r) => d >= r[0] && d <= r[1];
const link = (pid, inner) => pid ? `<a href="pages/${pid}.html">${inner}</a>` : inner;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

/* ---- search ---- */
const qEl = document.getElementById('q');
const rEl = document.getElementById('results');
function renderResults(){
  const v = qEl.value.trim().toLowerCase();
  if(!v){ rEl.style.display='none'; rEl.innerHTML=''; return; }
  const hits = SEARCH.filter(x => x.t.toLowerCase().includes(v)).slice(0, 40);
  if(!hits.length){ rEl.innerHTML='<div class="res-empty">Ничего не найдено</div>'; rEl.style.display='block'; return; }
  rEl.innerHTML = hits.map(x => {
    const i = x.t.toLowerCase().indexOf(v);
    const title = esc(x.t.slice(0,i)) + '<b>' + esc(x.t.slice(i, i+v.length)) + '</b>' + esc(x.t.slice(i+v.length));
    const img = x.i ? `<img src="images/${x.i}" alt="">` : '<span class="res-noimg"></span>';
    return `<a class="res-item" href="pages/${x.p}.html">${img}<span>${title}</span></a>`;
  }).join('');
  rEl.style.display='block';
}
qEl.addEventListener('input', renderResults);
qEl.addEventListener('keydown', e => {
  if(e.key === 'Enter'){ const a = rEl.querySelector('.res-item'); if(a) location.href = a.getAttribute('href'); }
  if(e.key === 'Escape'){ qEl.value=''; renderResults(); }
});
document.addEventListener('click', e => { if(!e.target.closest('.searchbox')) rEl.style.display='none'; });

/* ---- calendar ---- */
function eventsFor(sk, d){
  const s = DATA.seasons[sk];
  return {
    fest: s.festivals.filter(f => inRange(d, f.days)),
    bday: s.birthdays.filter(b => b.day === d),
    other: s.other.filter(o => inRange(d, o.days)),
    crop: (DATA.crops[sk]||[]).filter(c => c.last_plant_day === d),
    merch: DATA.weekly.filter(w => w.days.includes(d)),
    book: (s.bookseller && s.bookseller.days.includes(d)) ? s.bookseller : null,
  };
}
function evt(cls, img, html){
  return `<span class="evt ${cls}"><img src="${IMG(img)}" alt="">`
       + `<span class="t">${html}</span></span>`;
}
function renderSeasons(){
  document.getElementById('seasons').innerHTML = ORDER.map(k =>
    `<button class="season-btn ${k===season?'active':''}" data-k="${k}">${DATA.seasons[k].name}</button>`
  ).join('');
  document.querySelectorAll('.season-btn[data-k]').forEach(b =>
    b.onclick = () => { season = b.dataset.k; day = 1; renderAll(); });
}
function renderLegend(){
  const b = DATA.seasons.spring.birthdays.find(x => x.img);
  const o = DATA.seasons.spring.other.find(x => x.img);
  const cr = DATA.crops.spring.find(x => x.img);
  document.getElementById('legend').innerHTML =
    `<span><img src="${IMG(DATA.seasons.spring.festivals[0]?.img)}">праздник</span>`
  + `<span><img src="${IMG(b&&b.img)}">день рождения</span>`
  + `<span><img src="${IMG(o&&o.img)}">событие</span>`
  + `<span><img src="${IMG(cr&&cr.img)}">последний день посадки</span>`
  + `<span><img src="${IMG(DATA.weekly[0].img)}">торговка</span>`
  + `<span><img src="${IMG(DATA.seasons.spring.bookseller.img)}">продавец книг</span>`;
}
function renderGrid(){
  let h = WEEK.map(w => `<div class="calhead">${w}</div>`).join('');
  for(let d = 1; d <= DATA.seasons[season].length; d++){
    const e = eventsFor(season, d);
    const rows = [];
    e.fest.forEach(f => rows.push(evt('fest', f.img, link(f.pageid, f.name))));
    e.bday.forEach(b => rows.push(evt('bday', b.img, link(b.pageid, b.npc))));
    e.other.forEach(o => rows.push(evt('other', o.img, link(o.pageid, o.text))));
    e.crop.forEach(c => rows.push(evt('crop', c.img, link(c.pageid, c.name))));
    e.merch.forEach(m => rows.push(evt('merch', m.img, 'торговка')));
    if(e.book) rows.push(evt('book', e.book.img, 'продавец книг'));
    const shown = rows.slice(0, 4).join('');
    const more = rows.length > 4 ? `<span class="more">ещё ${rows.length-4}…</span>` : '';
    h += `<button class="day ${d===day?'sel':''} ${e.fest.length?'fest':''}" data-d="${d}">
      <span class="num">${d}</span><span class="evts">${shown}${more}</span></button>`;
  }
  document.getElementById('grid').innerHTML = h;
  document.querySelectorAll('.day').forEach(b =>
    b.onclick = () => { day = +b.dataset.d; renderGrid(); renderDetail(); renderCrops(); });
}
function renderDetail(){
  const e = eventsFor(season, day);
  const rows = [];
  e.fest.forEach(f => rows.push(`<li><img src="${IMG(f.img)}"><span>Праздник: ${link(f.pageid, '<b>'+esc(f.name)+'</b>')}</span></li>`));
  e.bday.forEach(b => rows.push(`<li><img src="${IMG(b.img)}"><span>День рождения: ${link(b.pageid, '<b>'+esc(b.npc)+'</b>')}</span></li>`));
  e.other.forEach(o => rows.push(`<li><img src="${IMG(o.img)}"><span>${link(o.pageid, esc(o.text))}</span></li>`));
  e.crop.forEach(c => rows.push(`<li><img src="${IMG(c.img)}"><span>Последний день, чтобы посадить ${link(c.pageid, '<b>'+esc(c.name)+'</b>')} и успеть собрать урожай</span></li>`));
  e.merch.forEach(m => rows.push(`<li><img src="${IMG(m.img)}"><span>${link(m.pageid, esc(m.name))} (${m.weekdays.join(', ')})</span></li>`));
  if(e.book) rows.push(`<li><img src="${IMG(e.book.img)}"><span>Возможный день ${link(e.book.pageid, esc(e.book.name))} — приезжает 2 раза за сезон в случайные дни</span></li>`);
  document.getElementById('detail').innerHTML =
    `<h3>${DATA.seasons[season].name}, день ${day}</h3>`
    + (rows.length ? `<ul>${rows.join('')}</ul>` : '<p>Обычный день — ничего особенного.</p>');
}
function renderCrops(){
  const crops = [...(DATA.crops[season]||[])].sort((a,b)=>(b.last_plant_day||0)-(a.last_plant_day||0));
  document.getElementById('seasonName').textContent = '· ' + DATA.seasons[season].name;
  let h = '<tr><th>Культура</th><th class="c">Дней<br>роста</th><th>Последний день посадки</th>'
        + '<th class="c">Макс.<br>урожаев</th><th class="c">Цена<br>семян</th><th class="c">Цена<br>продажи</th></tr>';
  if(!crops.length) h += '<tr><td colspan="6">В этом сезоне культур нет.</td></tr>';
  for(const c of crops){
    const today = c.last_plant_day === day ? ' class="today"' : '';
    const last = c.last_plant_day ? (c.last_plant_day === day ? `день ${c.last_plant_day} (сегодня!)` : `день ${c.last_plant_day}`) : '—';
    const nm = link(c.pageid, `<img src="${IMG(c.img)}"> ${esc(c.name)}`);
    const tags = (c.multi?' <small>(многоурожайная)</small>':'')
               + (c.from_year?` <small>(семена со ${c.from_year}-го года)</small>`:'');
    h += `<tr${today}><td>${nm}${tags}</td>`
       + `<td class="c">${c.growth_days ?? '—'}</td><td>${last}</td>`
       + `<td class="c">${c.max_harvests ?? '—'}</td><td class="c">${c.seed_price ?? '—'}</td>`
       + `<td class="c">${c.sell_price ?? '—'}</td></tr>`;
  }
  document.getElementById('crops').innerHTML = h;
}

/* ---- bundles ---- */
const bstate = JSON.parse(localStorage.getItem('sv-bundles') || '{}');
let room = (BUNDLES.rooms[0] || {}).name;
const bkey = (r,b,i) => r + '|' + b + '|' + i;
function renderBundles(){
  document.getElementById('roomTabs').innerHTML = BUNDLES.rooms.map(r =>
    `<button class="season-btn ${r.name===room?'active':''}" data-r="${esc(r.name)}">${esc(r.name)}</button>`
  ).join('');
  document.querySelectorAll('#roomTabs .season-btn').forEach(b =>
    b.onclick = () => { room = b.dataset.r; renderBundles(); });
  const r = BUNDLES.rooms.find(x => x.name === room);
  if(!r) return;
  let total = 0, done = 0;
  const cards = r.bundles.map(b => {
    const need = b.need || b.items.length;
    const items = b.items.map((it, i) => {
      const k = bkey(room, b.name, i), c = !!bstate[k];
      const inner = (it.img ? `<img src="images/${it.img}" alt="">` : '')
        + `<span>${esc(it.name)}</span>`;
      const body = it.pid
        ? `<a class="ilink" href="pages/${it.pid}.html">${inner}</a>`
        : `<span class="ilink">${inner}</span>`;
      return `<label class="item ${c?'checked':''}" data-k="${esc(k)}">`
        + `<input type="checkbox" ${c?'checked':''}>${body}</label>`;
    }).join('');
    const bd = b.items.filter((_, i) => bstate[bkey(room, b.name, i)]).length;
    total += need; done += Math.min(bd, need);
    const hint = need < b.items.length
      ? `<div class="bneed">нужно собрать ${need} из ${b.items.length}</div>` : '';
    return `<div class="bundle ${bd>=need?'done':''}">`
      + `<h4>${esc(b.name)} <span class="prog">${Math.min(bd,need)}/${need}</span></h4>`
      + hint + items + `</div>`;
  }).join('');
  document.getElementById('bundleGrid').innerHTML = cards;
  document.getElementById('bundleProgress').textContent = `собрано ${done} из ${total}`;
  document.querySelectorAll('#bundleGrid .item input').forEach(inp => {
    inp.onchange = () => {
      const k = inp.closest('.item').dataset.k;
      if(inp.checked) bstate[k] = 1; else delete bstate[k];
      localStorage.setItem('sv-bundles', JSON.stringify(bstate));
      renderBundles();
    };
  });
}

/* ---- PNG export ---- */
function imgToDataURL(src){
  return fetch(src).then(r => r.blob()).then(b => new Promise((res, rej) => {
    const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(b);
  })).catch(() => null);
}

async function inlineImages(root){
  await Promise.all([...root.querySelectorAll('img')].map(async im => {
    const src = im.getAttribute('src');
    if(!src || src.startsWith('data:')) return;
    const d = await imgToDataURL(src);
    if(d) im.src = d;
  }));
}

/* Bundle Roboto into the exported SVG so the PNG matches the page even
   without the font installed on the system. */
let fontCssPromise = null;
function getFontCss(){
  if(fontCssPromise) return fontCssPromise;
  fontCssPromise = (async () => {
    try {
      const cssUrl = new URL('fonts/roboto.css', location.href).href;
      let css = await (await fetch(cssUrl)).text();
      const urls = [...new Set([...css.matchAll(/url\\(([^)]+)\\)/g)]
        .map(m => m[1].replace(/["']/g, '').trim()))];
      const data = {};
      await Promise.all(urls.map(async u => {
        try {
          const blob = await (await fetch(new URL(u, cssUrl))).blob();
          data[u] = await new Promise((res, rej) => {
            const fr = new FileReader();
            fr.onload = () => res(fr.result);
            fr.onerror = rej;
            fr.readAsDataURL(blob);
          });
        } catch(e) { data[u] = u; }
      }));
      css = css.replace(/url\\(([^)]+)\\)/g, (m, u) => {
        const key = u.replace(/["']/g, '').trim();
        return `url("${data[key] || key}")`;
      });
      return css;
    } catch(e) { return ''; }
  })();
  return fontCssPromise;
}

async function exportNode(node, filename){
  const holder = document.createElement('div');
  holder.style.cssText = 'position:fixed;left:-100000px;top:0';
  holder.appendChild(node);
  document.body.appendChild(holder);
  try {
    if(document.fonts && document.fonts.ready) await document.fonts.ready;
    await inlineImages(node);
    const w = node.offsetWidth, h = node.offsetHeight;
    node.setAttribute('xmlns', 'http://www.w3.org/1999/xhtml');
    const ser = new XMLSerializer().serializeToString(node);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">`
      + `<foreignObject x="0" y="0" width="${w}" height="${h}">${ser}</foreignObject></svg>`;
    const url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    const image = new Image();
    await new Promise((res, rej) => { image.onload = res; image.onerror = rej; image.src = url; });
    const scale = 2;
    const canvas = document.createElement('canvas');
    canvas.width = w * scale; canvas.height = h * scale;
    const ctx = canvas.getContext('2d');
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.drawImage(image, 0, 0);
    const a = document.createElement('a');
    a.download = filename;
    a.href = canvas.toDataURL('image/png');
    a.click();
  } finally {
    holder.remove();
  }
}

function legendItems(){
  const sp = DATA.seasons.spring;
  return [
    [sp.festivals[0] && sp.festivals[0].img, 'праздник'],
    [(sp.birthdays.find(x => x.img) || {}).img, 'день рождения'],
    [(sp.other.find(x => x.img) || {}).img, 'событие'],
    [((DATA.crops.spring || []).find(x => x.img) || {}).img, 'последний день посадки'],
    [DATA.weekly[0].img, 'торговка'],
    [sp.bookseller.img, 'продавец книг'],
  ];
}

const CAL_CSS = `
.cal-export .head { display:flex; align-items:baseline; justify-content:space-between; gap:12px; }
.cal-export h1 { margin:0; font-size:27px; font-weight:500; }
.cal-export .sub { color:#c0c9b9; font-size:13px; }
.cal-export .legend { display:flex; flex-wrap:wrap; gap:6px 16px; margin:14px 0 10px; font-size:12px; color:#c0c9b9; }
.cal-export .legend span { display:inline-flex; align-items:center; gap:6px; }
.cal-export .legend img { width:18px; height:18px; object-fit:contain; }
.cal-export table { width:100%; table-layout:fixed; border-collapse:separate; border-spacing:8px; }
.cal-export th { color:#c0c9b9; font-size:13px; font-weight:500; padding:2px 0 6px; text-align:center; }
.cal-export td { height:150px; vertical-align:top; background:#1b211b; border:1px solid #414a3f; border-radius:12px; padding:8px 9px; }
.cal-export td.fest { background:#243021; }
.cal-export td.sel { border:2px solid #9ddc8f; padding:7px 8px; }
.cal-export .num { font-size:16px; font-weight:600; line-height:1.1; margin-bottom:4px; }
.cal-export .evt { display:flex; align-items:flex-start; gap:4px; font-size:11px; line-height:1.2; margin-top:3px; }
.cal-export .evt img { width:15px; height:15px; object-fit:contain; flex:0 0 auto; }
.cal-export .evt span { overflow:hidden; }
.cal-export .evt.bday span { color:#9ddc8f; }
.cal-export .evt.fest span { color:#eac46a; }
.cal-export .evt.other span { color:#c0c9b9; }
.cal-export .evt.crop span { color:#e0a15c; }
.cal-export .evt.merch span { color:#c9a6ff; }
.cal-export .evt.book span { color:#6fd6d6; }
.cal-export .foot { margin-top:12px; color:#c0c9b9; font-size:12px; }
`;

async function downloadCalendar(){
  const btn = document.getElementById('dl');
  const label = btn.textContent;
  btn.disabled = true; btn.textContent = 'Готовим…';
  try {
    const css = await getFontCss();
    const s = DATA.seasons[season];
    const evt = (cls, img, text) => `<div class="evt ${cls}">`
      + (img ? `<img src="images/${img}" alt="">` : '')
      + `<span>${esc(text)}</span></div>`;
    let rows = '';
    for(let w = 0; w < 4; w++){
      rows += '<tr>';
      for(let i = 0; i < 7; i++){
        const d = w * 7 + i + 1;
        if(d > s.length){ rows += '<td></td>'; continue; }
        const e = eventsFor(season, d);
        const cells = [];
        e.fest.forEach(f => cells.push(evt('fest', f.img, f.name)));
        e.bday.forEach(b => cells.push(evt('bday', b.img, b.npc)));
        e.other.forEach(o => cells.push(evt('other', o.img, o.text)));
        e.crop.forEach(c => cells.push(evt('crop', c.img, c.name)));
        e.merch.forEach(m => cells.push(evt('merch', m.img, 'торговка')));
        if(e.book) cells.push(evt('book', e.book.img, 'продавец книг'));
        rows += `<td class="${d === day ? 'sel' : ''} ${e.fest.length ? 'fest' : ''}">`
          + `<div class="num">${d}</div>${cells.join('')}</td>`;
      }
      rows += '</tr>';
    }
    const legend = legendItems().map(([img, text]) =>
      `<span>${img ? `<img src="images/${img}" alt="">` : ''}${text}</span>`).join('');
    const card = `<div class="cal-export" style="box-sizing:border-box;width:1500px;background:#171c16;color:#e2e4dc;`
      + `font-family:Roboto,'Segoe UI',system-ui,sans-serif;padding:28px 30px;border:1px solid #414a3f;border-radius:24px">`
      + `<style>${css}${CAL_CSS}</style>`
      + `<div class="head"><h1>Календарь по дням — ${esc(s.name)}</h1><div class="sub">Stardew Guide</div></div>`
      + `<div class="legend">${legend}</div>`
      + `<table><thead><tr>${WEEK.map(w => `<th>${w}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>`
      + `<div class="foot">Stardew Valley Wiki (ru) · CC BY-NC-SA 3.0 · спрайты © ConcernedApe</div></div>`;
    const tpl = document.createElement('template');
    tpl.innerHTML = card;
    await exportNode(tpl.content.firstElementChild, `stardew-calendar-${season}.png`);
  } catch (err) {
    alert('Не удалось сохранить картинку: ' + err);
  } finally {
    btn.disabled = false; btn.textContent = label;
  }
}

async function downloadCrops(){
  const btn = document.getElementById('dlCrops');
  const label = btn.textContent;
  btn.disabled = true; btn.textContent = 'Готовим…';
  try {
    const css = await getFontCss();
    const s = DATA.seasons[season];
    const crops = [...(DATA.crops[season] || [])].sort((a, b) => (b.last_plant_day || 0) - (a.last_plant_day || 0));
    const th = 'padding:12px 16px;border-bottom:1px solid #414a3f;background:#262c25;color:#c0c9b9;text-align:left;font-weight:500;font-size:13px';
    const td = 'padding:12px 16px;border-bottom:1px solid #414a3f';
    const tdc = td + ';text-align:center';
    const rows = crops.map(c => {
      const today = c.last_plant_day === day;
      const last = c.last_plant_day ? (today ? `день ${c.last_plant_day} (сегодня!)` : `день ${c.last_plant_day}`) : '—';
      const tags = (c.multi ? ' (многоурожайная)' : '') + (c.from_year ? ` (семена со ${c.from_year}-го года)` : '');
      const icon = c.img ? `<img src="images/${c.img}" style="width:22px;height:22px;vertical-align:middle;margin-right:8px">` : '';
      return `<tr style="background:${today ? '#2b3a26' : '#1b211b'}">`
        + `<td style="${td}">${icon}${esc(c.name)}${tags}</td>`
        + `<td style="${tdc}">${c.growth_days ?? '—'}</td><td style="${td}">${last}</td>`
        + `<td style="${tdc}">${c.max_harvests ?? '—'}</td><td style="${tdc}">${c.seed_price ?? '—'}</td>`
        + `<td style="${tdc}">${c.sell_price ?? '—'}</td></tr>`;
    }).join('');
    const inner = `<div style="box-sizing:border-box;width:860px;background:#171c16;color:#e2e4dc;`
      + `font-family:Roboto,'Segoe UI',system-ui,sans-serif;padding:28px;border:1px solid #414a3f;border-radius:24px">`
      + `<style>${css}</style>`
      + `<div style="font-size:24px;font-weight:500;margin-bottom:4px">Посадка культур — ${esc(s.name)}</div>`
      + `<div style="color:#c0c9b9;font-size:13px;margin-bottom:16px">«Последний день посадки» — крайний день, когда культуру ещё можно посадить, чтобы успеть собрать урожай до конца сезона.</div>`
      + `<table style="width:100%;border-collapse:collapse;font-size:14px;border:1px solid #414a3f;border-radius:12px;overflow:hidden">`
      + `<tr><th style="${th}">Культура</th><th style="${th};text-align:center">Дней роста</th>`
      + `<th style="${th}">Последний день посадки</th><th style="${th};text-align:center">Макс. урожаев</th>`
      + `<th style="${th};text-align:center">Цена семян</th><th style="${th};text-align:center">Цена продажи</th></tr>`
      + rows + `</table>`
      + `<div style="margin-top:18px;color:#c0c9b9;font-size:12px">Stardew Valley Wiki (ru) · CC BY-NC-SA 3.0 · спрайты © ConcernedApe</div></div>`;
    const tpl = document.createElement('template');
    tpl.innerHTML = inner;
    await exportNode(tpl.content.firstElementChild, `stardew-${season}-crops.png`);
  } catch (err) {
    alert('Не удалось сохранить картинку: ' + err);
  } finally {
    btn.disabled = false; btn.textContent = label;
  }
}

document.getElementById('dl').onclick = downloadCalendar;
document.getElementById('dlCrops').onclick = downloadCrops;

function renderAll(){ renderSeasons(); renderLegend(); renderGrid(); renderDetail(); renderCrops(); renderBundles(); }
renderAll();
</script>
</body>
</html>
"""

html = HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False))
html = html.replace("__SEARCH__", json.dumps(search, ensure_ascii=False))
html = html.replace("__BUNDLES__", json.dumps(bundles, ensure_ascii=False))
for name in ("index.html", "calendar.html"):
    with open(os.path.join(PREVIEW_DIR, name), "w", encoding="utf-8") as fh:
        fh.write(html)
print("wrote preview/index.html and preview/calendar.html (Material design)")
