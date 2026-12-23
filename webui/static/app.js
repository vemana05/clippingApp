// Clipping App: shared helpers, the router, toasts, TikTok account state and
// the video-type registry. Screens live in views.js; each video type lives in
// types/<type>.js and registers itself with registerType().
// Text from the server, YouTube or Reddit always goes in through textContent.
'use strict';

// ------------------------------------------------------------------ dom
const $ = (id) => document.getElementById(id);
function h(tag, props, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'text') n.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2), v);
    else if (['value', 'checked', 'disabled', 'selected', 'hidden', 'open', 'muted'].includes(k)) n[k] = v;
    else n.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) n.append(c instanceof Node ? c : String(c));
  return n;
}
const ICONS = {
  back: '<path d="M15 18l-6-6 6-6"/>', chev: '<path d="M9 18l6-6-6-6"/>', check: '<path d="M20 6L9 17l-5-5"/>',
  x: '<path d="M18 6L6 18M6 6l12 12"/>', plus: '<path d="M12 5v14M5 12h14"/>', refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  up: '<path d="M18 15l-6-6-6 6"/>', down: '<path d="M6 9l6 6 6-6"/>', copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>', trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>', film: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4M3 16h4M17 8h4M17 16h4"/>',
  play: '<path d="M7 4l13 8-13 8z"/>', external: '<path d="M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/>',
  pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/>', redo: '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5"/>',
};
function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'i'); s.setAttribute('aria-hidden', 'true');
  s.innerHTML = ICONS[name] || ''; // trusted constants only
  return s;
}

// ------------------------------------------------------------------ http
async function api(path, opts = {}) {
  let res;
  try { res = await fetch(path, { cache: 'no-store', ...opts }); }
  catch (e) { throw new Error("Can't reach the app. Is it still running in Terminal?"); }
  let data = {};
  try { data = await res.json(); } catch (e) {}
  if (!res.ok) {
    const err = new Error(data.error || (res.status === 404 ? 'Not found' : `Something went wrong (${res.status})`));
    err.status = res.status; throw err;
  }
  return data;
}
const postJSON = (path, body) => api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
const postForm = (path, form, headers) => api(path, { method: 'POST', body: form, headers: headers || {} });
const del = (path) => api(path, { method: 'DELETE' });

// ---------------------------------------------------------------- format
const toMs = (t) => t == null ? 0 : typeof t === 'number' ? (t < 1e12 ? t * 1000 : t) : (Date.parse(t) || 0);
function ago(t) {
  const ms = toMs(t); if (!ms) return '';
  const s = (Date.now() - ms) / 1000;
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  if (s < 86400 * 7) return `${Math.round(s / 86400)} d ago`;
  return new Date(ms).toLocaleDateString([], { month: 'short', day: 'numeric' });
}
function when(t) {
  const ms = toMs(t); if (!ms) return '-';
  return new Date(ms).toLocaleString([], { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}
function clock(sec) {
  if (sec == null || isNaN(sec)) return '';
  sec = Math.max(0, Math.round(sec));
  const m = Math.floor(sec / 60), s = sec % 60;
  return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}:${String(s).padStart(2, '0')}`;
}
const num = (n) => n == null ? '-' : Number(n).toLocaleString(undefined, { maximumFractionDigits: 0 });

// ------------------------------------------------------------- captions
// One caption box everywhere: hashtags at the end of the text are split off
// for video types that store them separately.
function splitTags(text) {
  const words = (text || '').trim().split(/\s+/);
  const tags = [];
  while (words.length && /^#\w+$/.test(words[words.length - 1])) tags.unshift(words.pop());
  return { caption: words.join(' '), hashtags: tags.map(t => t.slice(1)) };
}
const joinTags = (caption, tags) => [caption || '', ...(tags || []).map(t => '#' + String(t).replace(/^#/, ''))].join(' ').trim();

// ---------------------------------------------------------------- toasts
function toast(kind, text, ms = 6000) {
  const box = $('toasts');
  const t = h('div', { class: `toast ${kind}` }, h('div', { class: 'grow', text }),
    h('button', { 'aria-label': 'Dismiss', onclick: () => close() }, icon('x')));
  const close = () => { t.classList.add('out'); setTimeout(() => t.remove(), 170); };
  box.append(t);
  if (ms) setTimeout(close, kind === 'err' ? ms * 2 : ms);
  return close;
}
// Runs an async action from a button: spinner while it runs, error toast if it fails.
async function busy(btn, fn) {
  if (btn) { btn.disabled = true; btn.classList.add('busy'); }
  try { return await fn(); }
  catch (e) { toast('err', e.message); return undefined; }
  finally { if (btn && btn.isConnected) { btn.disabled = false; btn.classList.remove('busy'); } }
}

// ------------------------------------------------------- local memory
const local = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
};
// Discarded Top 5 and story videos are hidden in this browser (their back
// ends have no discard). Stories share the key the old Stories tab used.
const HIDE_KEYS = { top5: 'clipping-discarded-top5-v1', stories: 'reddit-removed-videos-v1' };
const hidden = {
  has: (type, id) => local.get(HIDE_KEYS[type], []).includes(id),
  set(type, id, on) {
    const s = new Set(local.get(HIDE_KEYS[type], []));
    on ? s.add(id) : s.delete(id);
    local.set(HIDE_KEYS[type], [...s]);
  },
};
// Values handed from one screen to the next (e.g. "Make again" fills setup).
const prefill = {
  set(type, v) { try { sessionStorage.setItem('prefill-' + type, JSON.stringify(v)); } catch (e) {} },
  take(type) { try { const v = sessionStorage.getItem('prefill-' + type); sessionStorage.removeItem('prefill-' + type); return v ? JSON.parse(v) : {}; } catch (e) { return {}; } },
};

// ------------------------------------------------------- TikTok accounts
let tiktok = null;
async function loadTikTok() {
  try { tiktok = await api('/api/tiktok/status'); } catch (e) { return tiktok; }
  const live = (tiktok.accounts || []).filter(a => a.connected);
  $('acct').classList.toggle('on', live.length > 0);
  $('acctText').textContent = !tiktok.configured ? 'TikTok not set up' : !live.length ? 'TikTok not connected'
    : live.length === 1 ? live[0].display_name : `${live.length} TikTok accounts`;
  return tiktok;
}
// "Send to account" dropdown. kind: review | rankings | stories (each remembers its last pick).
function accountPicker(kind, onChange) {
  const sel = h('select', { id: 'sendAccount' });
  const left = h('div', { class: 'hint' });
  const fill = () => {
    const live = ((tiktok && tiktok.accounts) || []).filter(a => a.connected);
    const keep = sel.value;
    sel.replaceChildren(...live.map(a => h('option', { value: a.id, text: a.display_name })));
    if (!live.length) sel.append(h('option', { value: '', text: 'No TikTok account connected' }));
    const want = [keep, (tiktok && tiktok.for_kind || {})[kind]].find(id => id && live.some(a => a.id === id));
    if (want) sel.value = want;
    sel.disabled = !live.length;
    const a = live.find(x => x.id === sel.value);
    left.textContent = a && a.quota ? `${a.quota.remaining} of ${a.quota.limit} drafts left today` + (a.quota.remaining ? '' : `. Free again ${a.quota.next_free_at || 'tomorrow'}.`)
      : live.length ? '' : 'Connect an account in Settings.';
    if (onChange) onChange(a);
  };
  sel.addEventListener('change', fill);
  fill();
  loadTikTok().then(fill);
  return { sel, left, refresh: () => loadTikTok().then(fill), current: () => sel.value };
}

// ---------------------------------------------------------- video types
// A type is { id, name, blurb, art(), setup(box) -> {start()}, steps, poll(id),
// cancel?(id), needs?(box, id), list(), review(params) }. Adding a type (gym,
// love stories) means one new types/<id>.js file and a <script> tag.
const Types = {};
const typeOrder = [];
function registerType(t) { Types[t.id] = t; typeOrder.push(t.id); }

// Status vocabulary shared by every screen.
const STATES = {
  queued: { label: 'Up next', cls: 'off' },
  making: { label: 'Making', cls: 'making' },
  needs: { label: 'Needs you', cls: 'needs' },
  review: { label: 'Ready', cls: '' },
  sending: { label: 'Sending', cls: 'making' },
  sent: { label: 'In drafts', cls: 'sent' },
  failed: { label: 'Failed', cls: 'fail' },
  cancelled: { label: 'Cancelled', cls: 'off' },
  discarded: { label: 'Discarded', cls: 'off' },
};
const sticker = (state, extra) => h('span', { class: `sticker ${STATES[state]?.cls || ''} ${extra || ''}` }, STATES[state]?.label || state);
// Maps publisher.py send states onto the shared vocabulary.
function sendState(s) {
  const st = s && s.state;
  if (st === 'in_inbox' || st === 'posted') return 'sent';
  if (st === 'uploading' || st === 'processing') return 'sending';
  if (st === 'failed' || st === 'blocked' || st === 'not_connected') return 'failed';
  return null;
}

// ---------------------------------------------------------------- router
// Hash routes: #/home, #/generate[/type], #/making/type/id, #/review/type/id[/sub],
// #/settings[/section]. Old tab links (#review, #sources, ...) still land somewhere sensible.
const Views = {};
let timers = [];
function every(fn, ms) { const t = setInterval(fn, ms); timers.push(t); return t; }
function later(fn, ms) { const t = setTimeout(fn, ms); timers.push(t); return t; }
function go(hash, replace) { if (replace) history.replaceState(null, '', hash); else location.hash = hash; if (replace) route(); }
let lastRoute = '';
function route() {
  timers.forEach(t => { clearInterval(t); clearTimeout(t); }); timers = [];
  let hash = location.hash || '#/home';
  const legacy = { '#review': '#/home', '#sources': '#/home', '#automation': '#/settings/automation', '#rankings': '#/generate/top5',
    '#generate': '#/generate', '#stories': '#/generate/stories' };
  if (legacy[hash]) { history.replaceState(null, '', legacy[hash]); hash = legacy[hash]; }
  const parts = hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  const name = Views[parts[0]] ? parts[0] : 'home';
  document.querySelectorAll('[data-nav]').forEach(a => { if (a.dataset.nav !== name) a.removeAttribute('aria-current'); else a.setAttribute('aria-current', 'page'); });
  $('genBtn').hidden = name === 'generate' || name === 'making';
  const root = $('app');
  const view = h('div', { class: 'view' });
  root.replaceChildren(view);
  const back = lastRoute.startsWith('#/' + parts[0]) && hash.length < lastRoute.length;
  lastRoute = hash;
  window.scrollTo({ top: 0 });
  Promise.resolve(Views[name](view, parts.slice(1), { back })).catch(e => {
    view.replaceChildren(h('div', { class: 'notice err' }, e.message));
  });
}
window.addEventListener('hashchange', route);
window.addEventListener('DOMContentLoaded', () => {
  const q = new URLSearchParams(location.search);
  if (q.get('tiktok_connected')) { toast('ok', 'TikTok account connected.'); history.replaceState(null, '', '/#/settings/tiktok'); }
  if (q.get('tiktok_error')) { toast('err', `TikTok didn't connect: ${q.get('tiktok_error')}. Try Add account again.`); history.replaceState(null, '', '/#/settings/tiktok'); }
  loadTikTok();
  setInterval(loadTikTok, 60000);
  route();
});
