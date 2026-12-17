/* Site version stamped by scripts/stamp_version.py. Data requests carry it so a new deploy never mixes with old cached files. */
const SITE_VERSION = document.querySelector('meta[name="site-version"]')?.content || 'dev';

'use strict';
const $ = s => document.querySelector(s);
const escapeHTML = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number = n => Number(n).toFixed(2);
const COLORS = ['green','purple','pink','orange','yellow','blue','paper'];
const colorClass = c => `c-${COLORS.includes(c) ? c : 'paper'}`;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
// Deterministic wobble so the layout is identical on every load.
const jitter = (i, spread) => (((Math.sin(i * 12.9898 + 78.233) * 43758.5453) % 1 + 1) % 1 * 2 - 1) * spread;
let stories = [], teams = [], metric = 'luck', opener = null;

/* Hand-scrawled lettering: split [data-letters] text into individually tilted letters.
   Words stay unbreakable; screen readers get the original text once. */
function letterize(el, seed) {
  const original = el.textContent;
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
  let i = seed;
  const decor = document.createElement('span'); decor.setAttribute('aria-hidden', 'true');
  nodes.forEach(node => {
    const frag = document.createDocumentFragment();
    node.textContent.split(/(\s+)/).forEach(part => {
      if (!part) return;
      if (/^\s+$/.test(part)) { frag.append(' '); return; }
      const word = document.createElement('span'); word.className = 'wd';
      for (const ch of part) {
        const l = document.createElement('span'); l.className = 'ltr'; l.textContent = ch; i++;
        l.style.setProperty('--r', `${jitter(i, 5).toFixed(1)}deg`);
        l.style.setProperty('--y', `${jitter(i + 31, 3).toFixed(1)}px`);
        word.append(l);
      }
      frag.append(word);
    });
    node.replaceWith(frag);
  });
  if (el.closest('[aria-hidden="true"]')) return;
  // move the decorated letters into a hidden wrapper and expose the plain text instead
  while (el.firstChild) decor.append(el.firstChild);
  const sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = original;
  el.append(sr, decor);
}
document.querySelectorAll('[data-letters]').forEach((el, n) => letterize(el, n * 17));

/* Category doodles: clicking a filter pops its hand-drawn mascot in beside the heading. */
const DOODLES = {Luck:'d-luck', Playoffs:'d-playoffs', Market:'d-market', Decisions:'d-decisions', Matchups:'d-matchups', Players:'d-players', Health:'d-health'};
const DOODLE_LINES = {Luck:'Four leaves. Zero skill.', Playoffs:'Get in the building.', Market:'Spend it like it’s FAAB.', Decisions:'Weigh it. Bench it. Regret it.', Matchups:'Put ’em up.', Players:'The guys who carried you.', Health:'Somebody get the tape.'};
function showDoodle(category) {
  const stage = $('#doodle-stage'), note = document.querySelector('.scribble-note');
  if (!stage) return;
  const id = DOODLES[category];
  stage.hidden = !id; if (note) note.hidden = !!id;
  if (!id) return;
  stage.querySelector('use').setAttribute('href', '#' + id);
  stage.querySelector('.doodle-label').textContent = DOODLE_LINES[category] || category;
  stage.classList.remove('pop'); void stage.offsetWidth; stage.classList.add('pop');
}

function renderStories(category = 'All stories') {
  const selected = stories.filter(s => category === 'All stories' || s.category === category);
  $('#story-count').textContent = `${selected.length} ${selected.length === 1 ? 'story' : 'stories'} shown`;
  $('#story-grid').innerHTML = selected.map((s, i) => {
    const pending = s.status === 'pending';
    const tilt = `--tilt:${jitter(i + 3, 1.8).toFixed(2)}deg;--tape-x:${(30 + jitter(i + 9, 18)).toFixed(0)}%;--tape-r:${jitter(i + 5, 7).toFixed(1)}deg`;
    return `<article class="story-card ${colorClass(s.color)}${pending ? ' is-pending' : ''}" style="${tilt}">`
      + `<div class="card-top"><span class="card-cat">${DOODLES[s.category] ? `<svg class="card-icon" viewBox="0 0 120 120" aria-hidden="true" focusable="false"><use href="#${DOODLES[s.category]}"/></svg>` : ''}${escapeHTML(s.category)}</span><span class="stamp">${escapeHTML(s.stamp)}</span></div>`
      + `<h3>${escapeHTML(s.title)}</h3>`
      + `<p class="card-team">${escapeHTML(s.team)}</p>`
      + `<p class="card-value">${escapeHTML(s.value)}</p>`
      + `<p class="card-unit">${escapeHTML(s.unit)}</p>`
      + `<p class="card-summary">${escapeHTML(s.summary)}</p>`
      + (pending ? '<span class="lock" aria-hidden="true">LOCKED</span>' : '')
      + `<button class="card-button" data-story="${escapeHTML(s.id)}" aria-label="${pending ? 'Locked story, see what’s missing' : 'Read the full story'}: ${escapeHTML(s.title)}">${pending ? 'What’s missing?' : 'Read the whole story'}<span aria-hidden="true">✳</span></button>`
      + `</article>`;
  }).join('') || '<p class="loading">No stories in this pile yet.</p>';
}

/* Tiny TeX -> MathML renderer for the fine print. Builds DOM nodes (never innerHTML), so story text stays inert.
   Supports: {groups} ^ _ \frac \sum \text \mathrm \bar \max \min, symbols below, and plain letters/digits/operators. */
const MML = 'http://www.w3.org/1998/Math/MathML';
const TEX_SYMBOLS = {times:'×',div:'÷',cdot:'·',le:'≤',ge:'≥',lt:'<',gt:'>',ne:'≠',approx:'≈',minus:'−',pm:'±',to:'→',in:'∈',ldots:'…',Delta:'Δ',sum:'∑'};
const TEX_OPS = new Set(['+','−','-','=','(',')','[',']','×','÷','·','≤','≥','<','>','≠','≈','±','→','∈',',','|','/','…']);
function texToMathML(tex) {
  let i = 0;
  const el = (tag, kids = [], text) => { const n = document.createElementNS(MML, tag); if (text != null) n.textContent = text; kids.forEach(k => n.append(k)); return n; };
  const row = kids => kids.length === 1 ? kids[0] : el('mrow', kids);
  const readBraced = () => { // raw text inside {...}
    while (tex[i] === ' ') i++;
    if (tex[i] !== '{') return tex[i++] || '';
    let depth = 0, out = ''; 
    for (; i < tex.length; i++) { const c = tex[i]; if (c === '{' && depth++ === 0) continue; if (c === '}' && --depth === 0) { i++; break; } out += c; }
    return out;
  };
  function atom() {
    while (tex[i] === ' ') i++;
    const c = tex[i];
    if (c == null) return null;
    if (c === '{') { i++; const kids = seq('}'); i++; return row(kids); }
    if (c === '\\') {
      const m = /^\\([a-zA-Z]+|.)/.exec(tex.slice(i)); i += m[0].length; const cmd = m[1];
      if (cmd === 'frac') { const a = atom(), b = atom(); return el('mfrac', [a, b]); }
      if (cmd === 'text' || cmd === 'mathrm' || cmd === 'operatorname') return el(cmd === 'text' ? 'mtext' : 'mi', [], readBraced().replace(/\\([%$_&#])/g, '$1'));
      if (cmd === 'bar') return el('mover', [atom(), el('mo', [], '¯')]);
      if (cmd === 'max' || cmd === 'min') return el('mi', [], cmd);
      if (cmd === 'sum') return el('mo', [], '∑');
      if (cmd === ',' || cmd === ';' || cmd === 'quad') { const sp = el('mspace'); sp.setAttribute('width', cmd === 'quad' ? '1em' : '0.25em'); return sp; }
      if (TEX_SYMBOLS[cmd]) return el('mo', [], TEX_SYMBOLS[cmd]);
      return el('mtext', [], cmd);
    }
    i++;
    if (/[0-9.]/.test(c)) { let n = c; while (/[0-9.]/.test(tex[i] || '')) n += tex[i++]; return el('mn', [], n); }
    if (/[A-Za-z]/.test(c)) return el('mi', [], c);
    return el('mo', [], c === '-' ? '−' : c);
  }
  function seq(stop) {
    const out = [];
    while (i < tex.length && tex[i] !== stop) {
      let base = atom(); if (!base) break;
      while (tex[i] === ' ') i++;
      let sub = null, sup = null;
      for (let k = 0; k < 2; k++) {
        if (tex[i] === '_') { i++; sub = atom(); } else if (tex[i] === '^') { i++; sup = atom(); }
        while (tex[i] === ' ') i++;
      }
      const big = base.localName === 'mo' && base.textContent === '∑';
      if (sub && sup) base = el(big ? 'munderover' : 'msubsup', [base, sub, sup]);
      else if (sub) base = el(big ? 'munder' : 'msub', [base, sub]);
      else if (sup) base = el(big ? 'mover' : 'msup', [base, sup]);
      out.push(base);
    }
    return out;
  }
  const math = el('math', [row(seq())]);
  math.setAttribute('display', 'block');
  return math;
}
const formulaList = v => Array.isArray(v) ? v.filter(f => f && typeof f.tex === 'string' && f.tex.trim()) : [];

const textList = v => Array.isArray(v) ? v.filter(p => typeof p === 'string' && p.trim()) : [];
function openStory(id) {
  const s = stories.find(s => s.id === id); if (!s) return;
  const pending = s.status === 'pending';
  const issue = String(stories.indexOf(s) + 1).padStart(2, '0');
  const str = v => typeof v === 'string' && v.trim() ? v : '';
  // Narrative: plain paragraphs, or {heading, text} sections whose headings tell the story on their own.
  const sections = Array.isArray(s.narrative) ? s.narrative.map(p => typeof p === 'string' ? {heading: '', text: p} : {heading: str(p && p.heading), text: str(p && p.text)}).filter(p => p.text) : [];
  const evidence = Array.isArray(s.evidence) ? s.evidence.filter(e => e && str(e.label) && e.value != null && String(e.value).trim()) : [];
  const explainers = Array.isArray(s.explainers) ? s.explainers.filter(x => x && str(x.question) && str(x.answer)) : [];
  const formulas = [...formulaList(s.formulas), ...explainers.filter(x => str(x.tex)).map(x => ({label: x.question, tex: x.tex}))];
  const verdict = str(s.verdict), runnerUp = str(s.runner_up);
  $('#dialog-content').innerHTML = `<article class="zine ${colorClass(s.color)}${pending ? ' is-pending' : ''}">`
    + `<header class="zine-mast"><span>Issue #${issue}</span><span>${escapeHTML(s.category)}</span><span>${pending ? 'Research pending' : 'Weeks 1–14'}</span><span>${escapeHTML(s.stamp)}</span></header>`
    + `<h2 id="dialog-title" class="zine-title">${escapeHTML(s.title)}</h2>`
    + `<div class="zine-hit"><div class="zine-value">${escapeHTML(s.value)}</div><div><p class="zine-team">${escapeHTML(s.team)}</p><p class="zine-unit">${escapeHTML(s.unit)}</p></div></div>`
    + (sections.length ? `<div class="zine-body">${sections.map(p => `<section>${p.heading ? `<h3 class="zine-kicker">${escapeHTML(p.heading)}</h3>` : ''}<p>${escapeHTML(p.text)}</p></section>`).join('')}</div>` : `<p class="zine-lede">${escapeHTML(s.summary)}</p>`)
    + (verdict ? `<p class="zine-verdict">${escapeHTML(verdict)}</p>` : '')
    + (pending && !sections.length ? '<p class="zine-pending">This chapter is still locked. It stays unwritten until the evidence exists.</p>' : '')
    + (evidence.length ? `<section class="zine-evidence" aria-labelledby="evidence-title"><h3 id="evidence-title">The receipts</h3><dl>${evidence.map(e => `<div><dt>${escapeHTML(e.label)}</dt><dd>${escapeHTML(e.value)}</dd>${str(e.context) ? `<p class="receipt-context">${escapeHTML(e.context)}</p>` : ''}</div>`).join('')}</dl></section>` : '')
    + (runnerUp ? `<p class="runner-up"><b>Runner-up</b>${escapeHTML(runnerUp)}</p>` : '')
    + `<section class="zine-fine" aria-labelledby="fine-title"><h3 id="fine-title">The fine print</h3>`
    + (explainers.length ? `<dl class="explainers">${explainers.map(x => `<div><dt>${escapeHTML(x.question)}</dt><dd>${escapeHTML(x.answer)}</dd></div>`).join('')}</dl>` : '')
    + `<details class="methodology"><summary>Show the math, sources and limits</summary>`
    + (formulas.length ? `<dl class="formulas">${formulas.map((f, n) => `<div>${f.label ? `<dt>${escapeHTML(f.label)}</dt>` : ''}<dd data-formula="${n}"></dd></div>`).join('')}</dl>` : '')
    + `<p>${escapeHTML(s.method)}</p><p class="source">Research query: ${escapeHTML(s.source)}</p></details></section>`
    + `</article>`;
  document.querySelectorAll('#dialog-content [data-formula]').forEach(dd => {
    const f = formulas[Number(dd.dataset.formula)];
    try { dd.append(texToMathML(f.tex)); } catch { dd.textContent = f.tex; }
  });
  const dialog = $('#story-dialog');
  opener = document.activeElement;
  dialog.showModal(); dialog.scrollTop = 0;
}

function renderTable() {
  const search = $('#team-search').value.trim().toLowerCase();
  const sorted = [...teams].sort((a,b) => metric === 'luck' ? b.schedule_luck_wins-a.schedule_luck_wins : metric === 'faab' ? (b.paid_points_per_100_faab ?? -1)-(a.paid_points_per_100_faab ?? -1) : a.h2h_rank-b.h2h_rank);
  const headers = metric === 'luck' ? ['#','Team','H2H wins','Expected wins','Schedule luck'] : metric === 'faab' ? ['#','Team','FAAB spent','Starter points','Points / 100 FAAB'] : ['Rank','Team','H2H record','Points for','With median rank','Playoff change'];
  $('#table-head').innerHTML = `<tr>${headers.map(h=>`<th scope="col">${h}</th>`).join('')}</tr>`;
  const rows = sorted.map((t,i)=>({t,i})).filter(({t})=>t.team_name.toLowerCase().includes(search));
  $('#table-body').innerHTML = rows.map(({t,i}) => {
    let cells;
    if(metric === 'luck') cells = [t.h2h_W,number(t.expected_h2h_wins),`<span class="${t.schedule_luck_wins>=0?'positive':'negative'}">${t.schedule_luck_wins>=0?'+':''}${number(t.schedule_luck_wins)}</span>`];
    else if(metric === 'faab') cells = [t.successful_bid_spend,number(t.paid_waiver_points),t.paid_points_per_100_faab === null ? 'N/A' : number(t.paid_points_per_100_faab)];
    else cells = [`${t.h2h_W}–${t.h2h_L}${t.h2h_T?`–${t.h2h_T}`:''}`,number(t.points_for),t.median_rank,t.qualified_without_median&&!t.qualified_with_median?'<strong class="positive">Enters</strong>':!t.qualified_without_median&&t.qualified_with_median?'<strong class="negative">Exits</strong>':t.qualified_without_median?'Stays in':'Stays out'];
    return `<tr><td>${i+1}</td><td>${escapeHTML(t.team_name)}</td>${cells.map(v=>`<td>${v}</td>`).join('')}</tr>`;
  }).join('') || `<tr><td colspan="${headers.length}">No teams match “${escapeHTML(search)}”. Try another name.</td></tr>`;
  $('#metric-description').textContent = metric === 'luck' ? 'Actual head-to-head wins minus expected wins against random weekly opponents.\nPositive = a kinder schedule.' : metric === 'faab' ? 'Conservatively attributed starter points per 100 FAAB spent on successful paid waiver claims. Free pickups and trades are separate.' : 'Same scores. Same opponents. Remove the median game, then rank by head-to-head win percentage and points for.';
  $('#table-note').textContent = metric === 'luck' ? 'Opponent draw only. This is not a measure of injury luck.' : metric === 'faab' ? 'Acquisition and removal weeks excluded. Realized points are not bid optimality. N/A = no paid claims.' : 'Six playoff spots. This is a standings recalculation, not a simulation of different manager decisions.';
}

/* Googly eyes: pupils follow the pointer. With reduced motion they stay put, slightly cross-eyed. */
function setupEyes() {
  const eyes = [...document.querySelectorAll('.eye')].map((g, i) => {
    const white = g.querySelector('circle'), pupil = g.querySelector('.pupil');
    const room = Number(white.getAttribute('r')) - Number(pupil.getAttribute('r')) - 3;
    return {g, pupil, room, i};
  });
  const rest = () => eyes.forEach(({pupil, room, i}) => { pupil.setAttribute('cx', (jitter(i + 2, 1) * room * .7).toFixed(1)); pupil.setAttribute('cy', (room * .45).toFixed(1)); });
  rest();
  let frame = 0, px = 0, py = 0;
  const look = () => {
    frame = 0;
    eyes.forEach(({g, pupil, room}) => {
      const r = g.getBoundingClientRect(); if (!r.width) return;
      const dx = px - (r.left + r.width / 2), dy = py - (r.top + r.height / 2), d = Math.hypot(dx, dy) || 1;
      const k = Math.min(1, d / 120) * room;
      pupil.setAttribute('cx', (dx / d * k).toFixed(1)); pupil.setAttribute('cy', (dy / d * k).toFixed(1));
    });
  };
  window.addEventListener('pointermove', e => {
    if (reduceMotion.matches) return;
    px = e.clientX; py = e.clientY; if (!frame) frame = requestAnimationFrame(look);
  }, {passive: true});
  reduceMotion.addEventListener?.('change', rest);
}

async function init() {
  try {
    const responses = await Promise.all(['./data/stories.json','./data/league.json'].map(p=>fetch(`${p}?v=${SITE_VERSION}`)));
    if(responses.some(r=>!r.ok)) throw new Error('Content could not load');
    const [content,league] = await Promise.all(responses.map(r=>r.json())); stories=content;teams=league.teams;
    const categories = ['All stories',...new Set(stories.map(s=>s.category))];
    $('#filters').innerHTML = categories.map((c,i)=>`<button aria-pressed="${i===0}" data-category="${escapeHTML(c)}">${DOODLES[c] ? `<svg class="doodle-mini" viewBox="0 0 120 120" aria-hidden="true" focusable="false"><use href="#${DOODLES[c]}"/></svg>` : ''}${escapeHTML(c)}</button>`).join('');
    renderStories(); renderTable();
  } catch (error) {
    $('#story-grid').innerHTML = '<p>Couldn’t open the evidence. Reload this page to try again. For local previews, serve this folder over HTTP as described in README.md.</p>';
    $('#table-body').innerHTML = '<tr><td>League data is unavailable.</td></tr>';
    console.error(error);
  }
}
$('#filters').addEventListener('click',e=>{const b=e.target.closest('[data-category]');if(!b)return;$('#filters').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));renderStories(b.dataset.category);showDoodle(b.dataset.category);});
// The whole card opens its story (the button stays as the keyboard and screen-reader target).
$('#story-grid').addEventListener('click',e=>{
  const card=e.target.closest('.story-card'); if(!card) return;
  if(!e.target.closest('[data-story]') && String(getSelection())) return;  // let people select text without opening
  const b=card.querySelector('[data-story]'); if(b) openStory(b.dataset.story);
});
$('.tabs').addEventListener('click',e=>{const b=e.target.closest('[data-metric]');if(!b)return;metric=b.dataset.metric;$('.tabs').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));renderTable();});
$('#team-search').addEventListener('input',renderTable);
$('.close').addEventListener('click',()=>$('#story-dialog').close());
$('#story-dialog').addEventListener('close',()=>{if(opener&&opener.isConnected&&opener!==document.body)opener.focus();opener=null;});
$('#story-dialog').addEventListener('click',e=>{if(e.target===$('#story-dialog')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();}});
setupEyes();
init();

/* Bonus round: "Smack the group chat", an original whack-a-manager game using the league's own avatars. */
const GAME_TEAMS = [
  ['chickenburrito1', 'chickenburrito1', 'Three median rescues. They all count.'],
  ['miami', 'Miami FEETBALLERS', 'Dak in Round 7. Respect.'],
  ['onjah', 'On jah', '+2.18 wins of pure schedule.'],
  ['jettas', 'Jettas is Bettas', 'Paid $160 for Ollie Gordon. Traded him.'],
  ['faith', 'faith hurts sometimes', '$1,000 of FAAB, still in the wrapper.'],
  ['mcchuds', 'McChuds', 'Eight bidding wars lost.'],
  ['clankerdraft', 'clankerdraft', 'Lost by 0.18. Ouch.'],
  ['luke', 'LukeOfLegends', 'Healthiest team in the league. 9-19.'],
  ['jeantynal', 'Jeantynal Addict', '47 moves. 23-5. Annoying.'],
  ['puka', 'Puka n Buka', '270.64 points on the bench.'],
  ['chubahut', 'Chuba Hut', 'Drafted Chuba Hubbard. Obviously.'],
  ['ganjas', 'Ganjas City Kiefs', '$350 for 2.50 points.'],
];
function setupGame() {
  const grid = $('#game-grid'); if (!grid) return;
  const GOLD = 'gold';
  grid.innerHTML = Array.from({length: 9}, (_, i) => `<button class="hole" type="button" data-hole="${i}" aria-label="Hole ${i + 1}, empty"><span class="hole-pit" aria-hidden="true"></span><span class="mole" aria-hidden="true"></span></button>`).join('');
  const holes = [...grid.querySelectorAll('.hole')];
  const state = holes.map(() => ({who: null, timer: 0}));
  let score = 0, timeLeft = 30, running = false, spawnTimer = 0, clock = 0, started = 0;
  const best = () => Number(localStorage.getItem('smack-best') || 0);
  $('#game-best').textContent = best();
  const setScore = v => { score = v; $('#game-score').textContent = score; };
  function hide(i) {
    clearTimeout(state[i].timer); state[i].who = null;
    holes[i].classList.remove('up', 'hit', 'is-gold');
    holes[i].setAttribute('aria-label', `Hole ${i + 1}, empty`);
  }
  function show(i) {
    const gold = Math.random() < 0.07;
    const team = gold ? GOLD : GAME_TEAMS[Math.floor(Math.random() * GAME_TEAMS.length)];
    state[i].who = team;
    const mole = holes[i].querySelector('.mole');
    mole.innerHTML = gold
      ? '<svg viewBox="0 0 120 80"><path d="M8 40 C30 -2 90 -2 112 40 C90 82 30 82 8 40Z" fill="#f6e21c" stroke="#0b0a0c" stroke-width="7"/><path d="M40 40 H80 M48 32 v16 M60 32 v16 M72 32 v16" stroke="#fff" stroke-width="5" fill="none"/></svg>'
      : `<img src="./img/avatars/${team[0]}.png" alt="" width="92" height="92">`;
    holes[i].classList.toggle('is-gold', gold);
    holes[i].classList.add('up');
    holes[i].setAttribute('aria-label', gold ? `Hole ${i + 1}: golden football, smack it for 100` : `Hole ${i + 1}: ${team[1]}, smack it`);
    const elapsed = (Date.now() - started) / 1000;
    const upFor = Math.max(560, 1150 - elapsed * 20) * (gold ? 0.75 : 1);
    state[i].timer = setTimeout(() => hide(i), upFor);
  }
  function spawn() {
    if (!running) return;
    const free = state.map((s, i) => s.who ? -1 : i).filter(i => i >= 0);
    if (free.length) show(free[Math.floor(Math.random() * free.length)]);
    const elapsed = (Date.now() - started) / 1000;
    spawnTimer = setTimeout(spawn, Math.max(380, 820 - elapsed * 16));
  }
  function pop(i, text) {
    const f = document.createElement('span'); f.className = 'pop-score'; f.textContent = text; f.setAttribute('aria-hidden', 'true');
    holes[i].append(f); setTimeout(() => f.remove(), 700);
  }
  function smack(i) {
    const who = state[i].who; if (!running || !who || holes[i].classList.contains('hit')) return;
    clearTimeout(state[i].timer);
    holes[i].classList.add('hit');
    if (who === GOLD) { setScore(score + 100); pop(i, '+100'); $('#game-roast').textContent = 'QB tackle bonus! +100. The commissioner allows it.'; }
    else { setScore(score + 10); pop(i, '+10'); $('#game-roast').textContent = `${who[1]}: ${who[2]}`; }
    state[i].timer = setTimeout(() => hide(i), 260);
  }
  function rankFor(s) { return s >= 600 ? 'League MVP.' : s >= 400 ? 'Locked-in starter.' : s >= 220 ? 'FLEX play.' : s >= 100 ? 'Bench depth.' : 'Waiver wire.'; }
  function end() {
    running = false; clearTimeout(spawnTimer); clearInterval(clock); holes.forEach((_, i) => hide(i));
    const prev = best(); if (score > prev) localStorage.setItem('smack-best', score);
    $('#game-best').textContent = best();
    $('#game-roast').textContent = `Final: ${score}. ${rankFor(score)}${score > prev ? ' New personal best.' : ''}`;
    $('#game-start').innerHTML = 'Play again <span aria-hidden="true">✳</span>';
    $('#game-start').disabled = false;
  }
  function start() {
    holes.forEach((_, i) => hide(i)); setScore(0); timeLeft = 30; $('#game-time').textContent = timeLeft;
    running = true; started = Date.now(); $('#game-start').disabled = true;
    $('#game-roast').textContent = 'Go. Smack everyone.';
    clock = setInterval(() => { timeLeft -= 1; $('#game-time').textContent = timeLeft; if (timeLeft <= 0) end(); }, 1000);
    spawn();
  }
  grid.addEventListener('pointerdown', e => { const h = e.target.closest('.hole'); if (h) { e.preventDefault(); smack(Number(h.dataset.hole)); } });
  grid.addEventListener('click', e => { const h = e.target.closest('.hole'); if (h && e.detail === 0) smack(Number(h.dataset.hole)); });
  document.addEventListener('keydown', e => {
    if (!running || !/^[1-9]$/.test(e.key) || e.target.closest('input, textarea, dialog[open]')) return;
    smack(Number(e.key) - 1);
  });
  $('#game-start').addEventListener('click', start);
}
setupGame();

/* If the site is updated while a tab is open (phones keep tabs for days), offer a reload. */
function watchForUpdates() {
  if (SITE_VERSION === 'dev' || location.protocol === 'file:') return;
  let shown = false;
  const check = async () => {
    if (shown || document.visibilityState !== 'visible') return;
    try {
      const r = await fetch(`./version.json?t=${Date.now()}`, {cache: 'no-store'});
      const {version} = await r.json();
      if (version && version !== SITE_VERSION) {
        shown = true;
        const bar = document.createElement('div');
        bar.className = 'update-bar'; bar.setAttribute('role', 'status');
        bar.innerHTML = '<span>Fresh receipts just dropped.</span><button type="button">Reload</button>';
        bar.querySelector('button').addEventListener('click', () => location.reload());
        document.body.append(bar);
      }
    } catch { /* offline or blocked: try again later */ }
  };
  document.addEventListener('visibilitychange', check);
  setInterval(check, 5 * 60 * 1000);
}
watchForUpdates();

