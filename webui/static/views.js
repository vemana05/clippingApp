// Screens: Home, the 4 Generate steps (pick type, set up, make it, review and
// send) and Settings. Each video type supplies its own parts (types/*.js).
'use strict';

const FLOW = ['Pick type', 'Set up', 'Make it', 'Review and send'];
function flowLine(cur) {
  return h('ol', { class: 'line', 'aria-label': `Step ${cur + 1} of 4` }, FLOW.map((n, i) =>
    h('li', { class: i < cur ? 'done' : i === cur ? 'cur' : '', 'aria-current': i === cur ? 'step' : null },
      h('span', { class: 'stop' }, i < cur ? icon('check') : String(i + 1)), h('span', { class: 'nm', text: n }))));
}
function flowTop(cur, backHref, backLabel) {
  return h('div', { class: 'flow-top' },
    backHref ? h('a', { class: 'btn quiet', href: backHref }, icon('back'), backLabel || 'Back') : h('span'),
    flowLine(cur));
}

// Video covers: browsers load only ~6 videos at a time, so a shelf of video
// elements leaves most covers blank. Instead grab one frame per video, one
// video at a time, and keep it (memory + localStorage) for next time.
const covers = new Map(Object.entries(local.get('clipping-covers-v1', {})));
const coverQueue = [];
let coverBusy = false;
function cover(src, box, ph) {
  const show = (url) => { const img = h('img', { alt: '', src: url }); img.addEventListener('error', ph); box.replaceChildren(img); };
  if (covers.has(src)) return show(covers.get(src));
  coverQueue.push({ src, box, show });
  setTimeout(pumpCovers, 50); // after the card is on the page
}
function pumpCovers() {
  if (coverBusy) return;
  let job;
  while ((job = coverQueue.shift()) && !job.box.isConnected) {}
  if (!job) return;
  if (covers.has(job.src)) { job.show(covers.get(job.src)); return pumpCovers(); }
  coverBusy = true;
  const v = document.createElement('video');
  v.muted = true; v.preload = 'auto'; v.crossOrigin = 'anonymous';
  let done = false;
  const finish = (url) => {
    if (done) return; done = true;
    v.removeAttribute('src'); v.load();
    if (url) {
      covers.set(job.src, url); job.show(url);
      const keep = Object.fromEntries([...covers].slice(-60));
      local.set('clipping-covers-v1', keep);
    }
    coverBusy = false; pumpCovers();
  };
  v.addEventListener('loadedmetadata', () => { v.currentTime = Math.min(1.5, (v.duration || 2) / 3); });
  v.addEventListener('seeked', () => {
    try {
      const w = 180, c = document.createElement('canvas');
      c.width = w; c.height = Math.round(w * (v.videoHeight || 16) / (v.videoWidth || 9));
      c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
      finish(c.toDataURL('image/jpeg', 0.72));
    } catch (e) { finish(null); }
  });
  v.addEventListener('error', () => finish(null));
  setTimeout(() => finish(null), 15000);
  v.src = job.src;
}

// Small cached GET so Home's type lists can share requests within one refresh.
function getter() { const c = {}; return (p) => (c[p] = c[p] || api(p)); }

// ================================================================== HOME
Views.home = async (view) => {
  const shelf = h('div', { class: 'shelf' }, [0, 1, 2, 3].map(() => h('div', { class: 'skel', style: 'aspect-ratio:9/16' })));
  const listBox = h('div', { class: 'list' });
  const filters = h('div', { class: 'filters', role: 'group', 'aria-label': 'Show' });
  const nowBox = h('div', { class: 'stack' });
  const srcBox = h('div', { class: 'panel' });
  let filter = local.get('clipping-home-filter', 'all'), items = [];
  [['all', 'All'], ['clips', 'Streamer clips'], ['top5', 'Top 5'], ['stories', 'Horror'], ['discarded', 'Discarded']].forEach(([k, n]) =>
    filters.append(h('button', { 'data-f': k, 'aria-pressed': String(filter === k), onclick: () => { filter = k; local.set('clipping-home-filter', k); paintList(); } }, n)));
  const waitCount = h('span', { class: 'count' });

  view.append(h('div', { class: 'home' },
    h('div', {},
      h('div', { class: 'home-head' }, h('h1', {}, 'Waiting for you', waitCount)),
      shelf,
      h('div', { class: 'section' },
        h('div', { class: 'section-head' }, h('h2', { text: 'Recent videos' }), filters),
        listBox)),
    h('aside', { class: 'side' }, nowBox, srcBox)));

  function thumb(t, cls) {
    const outer = h('div', { class: cls });
    const box = h('div', { class: 'media' });
    outer.append(box);
    const ph = () => box.replaceChildren(h('span', { class: 'ph' }, icon('film')));
    ph();
    if (t && t.img) {
      const img = h('img', { alt: '', loading: 'lazy', src: t.img });
      img.addEventListener('error', () => t.video ? cover(t.video, box, ph) : ph());
      box.replaceChildren(img);
    } else if (t && t.video) cover(t.video, box, ph);
    return outer;
  }
  function paintShelf() {
    const rank = { needs: 0, failed: 1, review: 2 };
    const waiting = items.filter(i => i.state in rank).sort((a, b) => rank[a.state] - rank[b.state] || b.when - a.when);
    waitCount.textContent = waiting.length ? String(waiting.length) : '';
    if (!waiting.length) {
      shelf.replaceChildren(h('div', { class: 'empty', style: 'grid-column:1/-1' }, h('b', { text: 'Nothing to review' }),
        'New videos from the daily check land here. Or press Generate video to make one now.'));
      return;
    }
    const more = waiting.length > 12 ? h('p', { class: 'hint', style: 'grid-column:1/-1', text: `${waiting.length - 12} more in Recent videos below.` }) : null;
    shelf.replaceChildren(...waiting.slice(0, 12).map(i => {
      const t = thumb(i.thumb, 'thumb');
      t.append(sticker(i.state));
      return h(i.href ? 'a' : 'div', { class: 'tape', href: i.href },
        t, h('div', { class: 'label' }, h('div', { class: 'kind', text: Types[i.type].name }), h('div', { class: 'title', text: i.title || 'Untitled' })));
    }), ...(more ? [more] : []));
  }
  function paintList() {
    filters.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.f === filter)));
    const shown = items.filter(i => filter === 'discarded' ? i.state === 'discarded' : i.state !== 'discarded' && (filter === 'all' || i.type === filter))
      .sort((a, b) => b.when - a.when).slice(0, 60);
    if (!shown.length) { listBox.replaceChildren(h('p', { class: 'hint', style: 'padding:16px 6px', text: filter === 'discarded' ? 'Nothing discarded.' : 'No videos yet.' })); return; }
    listBox.replaceChildren(...shown.map(i => h(i.href ? 'a' : 'div', { class: 'item', href: i.href },
      thumb(i.thumb, 'mini'),
      h('div', {}, h('div', { class: 't', text: i.title || 'Untitled' }),
        h('div', { class: 's', text: [Types[i.type].name, i.note || i.sub].filter(Boolean).join(' · ') })),
      h('div', { class: 'row', style: 'gap:10px' },
        ...(i.actions || []).map(a => h('button', { class: 'quiet', style: 'min-height:30px', onclick: (e) => { e.preventDefault(); busy(e.currentTarget, async () => { await a.run(); toast('ok', 'Done.'); refresh(); }); } }, a.label)),
        sticker(i.state, 'inline-sticker')),
      h('span', { class: 'when', text: ago(i.when) }))));
  }
  function paintNow() {
    const making = items.filter(i => i.state === 'making');
    nowBox.replaceChildren(...making.map(i => h('a', { class: 'panel now', href: i.href },
      h('span', { class: 'spin', 'aria-hidden': 'true' }), h('b', { text: `Making: ${Types[i.type].name}` }),
      h('span', { class: 'small mut', style: 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap', text: i.title + (i.sub ? ` · ${i.sub}` : '') }))));
  }
  let first = true, lastSig = '';
  async function refresh() {
    const get = getter();
    const lists = await Promise.all(typeOrder.map(id => Types[id].list(get).catch(e => { if (first) toast('err', `${Types[id].name}: ${e.message}`); return []; })));
    first = false;
    const next = lists.flat();
    const sig = JSON.stringify(next.map(i => [i.id, i.state, i.title, i.sub, i.note]));
    if (sig === lastSig) return;
    lastSig = sig; items = next;
    paintShelf(); paintList(); paintNow();
  }
  await refresh();
  sources(srcBox);
  every(() => { if (!document.hidden) refresh(); }, 8000);
};

// Sources panel: approved channels, on/off, last checked, Check now, add.
function sources(box) {
  const meta = h('div', { class: 'src-meta' });
  const ul = h('ul', { class: 'src-list' });
  const check = h('button', { onclick: (e) => busy(e.currentTarget, async () => { await postJSON('/api/finder/check'); toast('ok', 'Checking your channels now. New picks appear in the list below.'); load(); }) }, icon('refresh'), 'Check now');
  const link = h('input', { type: 'text', id: 'srcLink', placeholder: 'YouTube channel link or @handle' });
  const kind = h('select', { id: 'srcKind', 'aria-label': 'Used for' }, h('option', { value: 'clips', text: 'Streamer clips' }), h('option', { value: 'top5', text: 'Top 5' }));
  const add = h('button', { onclick: (e) => busy(e.currentTarget, async () => {
    const v = link.value.trim();
    if (!v) throw new Error('Paste a YouTube channel link or @handle.');
    const c = kind.value === 'top5' ? (await postJSON('/api/rankings/channels', { channel: v })).channel : await postJSON('/api/finder/channels', { link: v });
    link.value = ''; toast('ok', `Added ${c.name || c.nickname}.`); load();
  }) }, icon('plus'), 'Add');
  link.addEventListener('keydown', (e) => { if (e.key === 'Enter') add.click(); });
  box.replaceChildren(
    h('div', { class: 'panel-head' }, h('h2', { text: 'Sources' }), check), meta, ul,
    h('div', { class: 'src-add' }, h('label', { class: 'sr', for: 'srcLink', text: 'Channel link' }), link,
      h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('div', { class: 'grow' }, kind), add)));
  let checking = false;
  async function load() {
    const [f, r] = await Promise.all([api('/api/finder').catch(() => null), api('/api/rankings/channels').catch(() => ({ channels: [] }))]);
    if (!f) { meta.textContent = "Couldn't load your channels."; return; }
    checking = f.checking;
    check.disabled = f.checking; check.lastChild.textContent = f.checking ? 'Checking…' : 'Check now';
    const lc = f.last_check;
    meta.textContent = f.checking ? 'Checking your channels now…'
      : [lc ? `Checked ${ago(lc.at)}${lc.picked && lc.picked.length ? `, picked ${lc.picked.length}` : ''}` : 'Not checked yet',
        f.settings.daily_check_on && f.next_check ? `next ${when(f.next_check)}` : 'daily check off'].join(' · ');
    const rows = f.channels.map(c => {
      const sw = h('input', { type: 'checkbox', checked: c.enabled !== false, 'aria-label': `Daily check for ${c.nickname || c.name}` });
      sw.addEventListener('change', () => postJSON(`/api/finder/channels/${c.channel_id}`, { enabled: sw.checked })
        .then(() => toast('ok', `${c.nickname || c.name} is ${sw.checked ? 'on' : 'off'} for the daily check.`))
        .catch(e => { sw.checked = !sw.checked; toast('err', e.message); }));
      return h('li', { class: 'src' },
        h('a', { class: 'n', href: c.url, target: '_blank', rel: 'noopener', title: c.handle || '', text: c.nickname || c.name, style: 'text-decoration:none' }),
        h('label', { class: 'switch', title: 'Daily check' }, sw, h('span', { class: 'track' })),
        removeBtn(c.nickname || c.name, `/api/sources/${c.channel_id}`));
    });
    const top5 = r.channels.map(c => h('li', { class: 'src' },
      h('span', { class: 'n2' }, h('a', { class: 'n', href: c.url, target: '_blank', rel: 'noopener', text: c.name, style: 'text-decoration:none' }), h('span', { class: 'tag', text: 'Top 5' })),
      h('span'), removeBtn(c.name, `/api/rankings/channels/${c.channel_id}`)));
    ul.replaceChildren(...rows, ...top5);
    if (!rows.length && !top5.length) ul.append(h('li', { class: 'hint', style: 'padding:8px 12px', text: 'No channels yet. Add one below.' }));
    const errs = (lc && lc.errors) || [];
    box.querySelector('.notice')?.remove();
    if (errs.length) meta.after(h('div', { class: 'notice warn', style: 'margin:0 22px 12px', text: `${errs.length} channel(s) couldn't be checked: ` + errs.map(e => e.channel || e.channel_id || e.error).join(', ') }));
  }
  function removeBtn(name, path) {
    return h('button', { class: 'quiet icon-btn x', 'aria-label': `Remove ${name}`, title: 'Remove', onclick: (e) => {
      if (!confirm(`Remove ${name} from your sources?`)) return;
      busy(e.currentTarget, async () => { await del(path); toast('ok', `Removed ${name}.`); load(); });
    } }, icon('x'));
  }
  load();
  every(() => { if (!document.hidden && checking) load(); }, 4000);
  every(() => { if (!document.hidden) load(); }, 60000);
}

// ============================================================= GENERATE
Views.generate = async (view, [typeId], { back }) => {
  view.append(h('div', { class: 'flow' }));
  const flow = view.firstChild;
  if (!typeId || !Types[typeId]) {
    flow.append(flowTop(0, '#/home', 'Home'),
      h('div', { class: `step${back ? ' back' : ''}` },
        h('div', { class: 'step-head' }, h('h1', { text: 'What do you want to make?' })),
        h('div', { class: 'types' }, typeOrder.map(id => {
          const t = Types[id];
          return h('button', { class: 'type', onclick: () => go(`#/generate/${id}`) },
            h('div', { class: 'art' }, t.art()),
            h('div', { class: 'label' }, h('div', { class: 'title', text: t.name }), h('p', { text: t.blurb })));
        }))));
    return;
  }
  const t = Types[typeId];
  const form = h('div', { class: 'form' });
  const ctl = t.setup(form);
  const start = h('button', { class: 'primary big', id: 'startBtn', onclick: (e) => busy(e.currentTarget, async () => go(await ctl.start())) }, 'Make it');
  form.append(h('div', { class: 'actions' }, start, h('a', { class: 'btn quiet', href: '#/generate' }, 'Cancel')));
  flow.append(flowTop(1, '#/generate', 'Back'),
    h('div', { class: `step${back ? ' back' : ''}` },
      h('div', { class: 'step-head' }, h('h1', { text: t.name }), h('p', { text: t.blurb })), form));
};

// ============================================================ MAKE IT
Views.making = async (view, [typeId, id, sub]) => {
  const t = Types[typeId];
  if (!t || !id) return go('#/home', true);
  const flow = h('div', { class: 'flow' });
  view.append(flow);
  const head = h('div', { class: 'step-head' });
  const steps = h('ol', { class: 'steps' });
  const aside = h('div', { class: 'stack' });
  const body = h('div', { class: 'step' }, h('div', { class: 'make-grid' }, h('div', {}, head, steps), aside));
  flow.append(flowTop(2, '#/home', 'Home'), body);

  if (sub === 'edit' && t.needs) {
    body.replaceChildren();
    await t.needs(body, id, () => go(`#/making/${typeId}/${id}`, true));
    return;
  }
  const cancelBtn = h('button', { class: 'danger', onclick: (e) => {
    if (!confirm('Stop making this video? What is done so far is thrown away.')) return;
    busy(e.currentTarget, async () => { await t.cancel(id); toast('ok', 'Stopped.'); tick(); });
  } }, 'Cancel');
  const elapsed = h('span', { class: 'elapsed' });
  let shownNeeds = false;
  // Time left = time so far x (part still to do / part done), smoothed so it
  // doesn't jump around between updates. Each type's poll() gives `fraction`.
  let eta = null, etaAt = 0;
  function etaBox(s) {
    const box = h('div', { class: 'panel eta' });
    const f = s.fraction;
    if (!(f >= 0.04 && s.elapsed > 20)) {
      box.append(h('div', { class: 'eta-big', text: 'Working out time left…' }),
        h('div', { class: 'hint', text: s.elapsed ? `${clock(s.elapsed)} so far` : '' }));
      return box;
    }
    const raw = s.elapsed * (1 - Math.min(f, 0.995)) / f;
    const now = Date.now();
    eta = eta == null ? raw : 0.75 * Math.max(0, eta - (now - etaAt) / 1000) + 0.25 * raw;
    etaAt = now;
    const min = Math.round(eta / 60);
    const left = eta < 45 ? 'Almost done' : min < 60 ? `About ${Math.max(1, min)} min left` : `About ${Math.floor(min / 60)} h ${min % 60} min left`;
    const done = new Date(now + eta * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    box.append(h('div', { class: 'eta-big', text: left }),
      h('div', { class: 'hint', text: `Done around ${done} · ${clock(s.elapsed)} so far` }));
    return box;
  }
  async function tick() {
    let s;
    try { s = await t.poll(id); } catch (e) { head.replaceChildren(h('h1', { text: 'Making your video' }), h('p', { text: e.message })); return; }
    if (s.state === 'done') { toast('ok', 'Your video is ready.'); return go(s.next, true); }
    if (s.state === 'needs' && t.needs) {
      if (shownNeeds) return; shownNeeds = true;
      body.replaceChildren();
      await t.needs(body, id, () => { shownNeeds = false; body.replaceChildren(h('div', { class: 'make-grid' }, h('div', {}, head, steps), aside)); tick(); });
      return;
    }
    const cur = s.state === 'running' ? s.step : -1;
    head.replaceChildren(h('h1', { text: s.state === 'failed' ? 'It didn’t finish' : s.state === 'cancelled' ? 'Stopped' : 'Making your video' }),
      h('p', { text: s.title }));
    steps.replaceChildren(...t.steps.map((n, i) => h('li', { class: i < cur || s.state === 'done' ? 'done' : i === cur ? 'cur' : '' },
      h('span', { class: 'b' }, i < cur ? icon('check') : ''), h('span', {}, n, i === cur && s.detail && s.detail !== n ? h('div', { class: 'd', text: s.detail }) : null),
      i === cur ? elapsed : h('span'))));
    elapsed.textContent = s.elapsed ? clock(s.elapsed) : '';
    aside.replaceChildren();
    for (const n of s.notes || []) aside.append(h('div', { class: 'notice warn', text: n }));
    if (s.state === 'running') {
      aside.append(etaBox(s));
      aside.append(h('p', { class: 'hint', text: 'You can leave this page. It keeps going, and the video shows up on Home when it’s ready.' }));
      if (s.canCancel && t.cancel) aside.append(h('div', {}, cancelBtn));
      else if (s.cancelNote) aside.append(h('p', { class: 'hint', text: s.cancelNote }));
      later(tick, 2000);
    } else {
      if (s.error) aside.append(h('div', { class: 'notice err', text: s.error }));
      const acts = h('div', { class: 'row' });
      if (s.resume) acts.append(h('a', { class: 'btn primary', href: s.resume }, 'Check the moments again'));
      if (s.retry) acts.append(h('button', { class: s.resume ? '' : 'primary', onclick: () => go(s.retry()) }, 'Try again'));
      acts.append(h('a', { class: 'btn quiet', href: '#/home' }, 'Back to Home'));
      aside.append(acts);
    }
  }
  every(() => { if (elapsed.isConnected && elapsed.textContent) {
    const p = elapsed.textContent.split(':'); if (p.length === 2) { const sec = +p[0] * 60 + +p[1] + 1; elapsed.textContent = clock(sec); }
  } }, 1000);
  await tick();
};

// ============================================================ REVIEW
Views.review = async (view, [typeId, ...rest]) => {
  const t = Types[typeId];
  if (!t) return go('#/home', true);
  const r = await t.review(rest);
  const flow = h('div', { class: 'flow', style: 'max-width:1100px' });
  view.append(flow);
  flow.append(flowTop(3, '#/home', 'Home'));

  const vid = h('video', { src: r.src, controls: true, playsinline: true, preload: 'metadata' });
  const left = h('div', {}, h('div', { class: 'player' }, vid));
  if (r.siblings) left.append(h('div', { class: 'sibs' }, r.siblings.map(s =>
    h('button', { 'aria-pressed': String(!!s.current), title: s.title || null, onclick: () => go(s.href, true) }, s.label, s.sent ? icon('check') : null))));

  const stick = h('span', {}, sticker(r.state, 'inline-sticker stamp'));
  const cap = h('textarea', { id: 'caption', rows: '4', maxlength: '2200' });
  cap.value = r.caption;
  const capHint = h('span', { class: 'hint', text: 'Hashtags go at the end. TikTok shows this as the post text.' });
  let saved = r.caption, saveT;
  cap.addEventListener('input', () => { clearTimeout(saveT); capHint.textContent = 'Not saved yet…';
    saveT = setTimeout(() => r.saveCaption(cap.value).then(() => { saved = cap.value; capHint.textContent = 'Saved.'; }).catch(e => { capHint.textContent = `Not saved: ${e.message}`; }), 900); });
  const capBox = h('label', { class: 'field' }, h('span', { text: 'Caption and hashtags' }), cap, capHint);
  const reviseBox = r.revise ? (() => {
    const ask = h('input', { type: 'text', placeholder: 'e.g. shorter, funnier, ask a question', 'aria-label': 'How to change the caption' });
    const btn = h('button', { onclick: (e) => busy(e.currentTarget, async () => {
      if (!ask.value.trim()) throw new Error('Say how to change the caption first.');
      cap.value = await r.revise(ask.value.trim()); saved = cap.value; ask.value = ''; capHint.textContent = 'Rewritten and saved.';
    }) }, icon('pen'), 'Rewrite');
    ask.addEventListener('keydown', (e) => { if (e.key === 'Enter') btn.click(); });
    return h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('div', { class: 'grow' }, ask), btn);
  })() : null;

  const acct = accountPicker(r.accountKind);
  const sendBtn = h('button', { class: 'primary big', onclick: (e) => busy(e.currentTarget, async () => {
    if (!acct.current()) throw new Error('Connect a TikTok account in Settings first.');
    clearTimeout(saveT);
    await r.send(acct.current(), cap.value);
    toast('ok', 'Sending to TikTok drafts. Open the TikTok app to finish posting.');
    acct.refresh();
    later(() => go(location.hash, true), 2500);
  }) }, r.state === 'sent' ? 'Send again' : r.state === 'failed' ? 'Try sending again' : 'Approve and send to drafts');
  if (r.state === 'sending') { sendBtn.disabled = true; later(() => go(location.hash, true), 4000); } // show the result when TikTok finishes
  const status = r.message ? h('div', { class: `notice ${r.state === 'failed' ? 'err' : r.state === 'sent' ? 'ok' : ''}`, text: r.message }) : null;
  const sendBox = h('div', { class: 'panel send-box' },
    h('div', { class: 'send-row' }, h('label', { class: 'field' }, h('span', { text: 'Send to account' }), acct.sel), sendBtn),
    acct.left, status,
    r.ai ? h('p', { class: 'hint', text: 'This video will be labeled as AI-generated on TikTok.' }) : null);

  const more = h('div', { class: 'more-acts' },
    r.makeAgain ? h('button', { onclick: () => go(r.makeAgain()) }, icon('redo'), r.makeAgainLabel || 'Make again') : null,
    h('a', { class: 'btn', href: r.download, download: r.downloadName || '' }, icon('download'), 'Download'),
    r.discard ? h('button', { class: 'quiet danger', onclick: (e) => busy(e.currentTarget, async () => {
      await r.discard();
      stick.replaceChildren(sticker('discarded', 'inline-sticker stamp'));
      toast('ok', 'Discarded. You can find it under Discarded on Home.');
      later(() => go('#/home'), 900);
    }) }, icon('trash'), 'Discard') : null,
    r.restore ? h('button', { onclick: (e) => busy(e.currentTarget, async () => { await r.restore(); toast('ok', 'Restored.'); go(location.hash, true); }) }, 'Restore') : null);

  const right = h('div', { class: 'rv' },
    h('div', { class: 'rv-head' },
      h('div', { class: 'row', style: 'margin-bottom:10px' }, h('span', { class: 'small mut', text: r.typeName }), stick),
      h('h1', { text: r.title || 'Untitled' })),
    h('div', { class: 'facts' }, r.facts.map(([k, v]) => h('span', {}, h('b', { text: k + ' ' }), v))),
    h('div', { class: 'stack' }, capBox, reviseBox),
    sendBox, more);
  if (r.extra) r.extra(right);
  flow.append(h('div', { class: 'step review' }, left, right));
  window.addEventListener('beforeunload', () => { if (cap.value !== saved) r.saveCaption(cap.value); }, { once: true });
};

// ============================================================ SETTINGS
Views.settings = async (view, [section]) => {
  const secs = [['tiktok', 'TikTok accounts'], ['daily', 'Daily check'], ['voices', 'Voices'], ['health', 'System check'], ['activity', 'Activity']];
  const main = h('div', {});
  view.append(h('div', { class: 'stack', style: 'gap:28px' }, h('h1', { text: 'Settings' }),
    h('div', { class: 'settings' }, h('nav', { 'aria-label': 'Settings sections' }, secs.map(([k, n]) => h('a', { href: `#/settings/${k}`, text: n }))), main)));
  const sec = (k, title, hint) => { const s = h('section', { id: `set-${k}` }, h('h2', { text: title }), hint ? h('p', { class: 'hint', text: hint }) : null); main.append(s); return s; };

  // TikTok accounts
  const tk = sec('tiktok', 'TikTok accounts', 'Videos go to the account’s drafts. You finish posting in the TikTok app. Each account takes about 5 drafts a day.');
  const tkBox = h('div', { class: 'panel' });
  tk.append(tkBox, h('div', { style: 'margin-top:12px' }, h('a', { class: 'btn', href: '/tiktok/connect' }, icon('plus'), 'Add account')),
    h('p', { class: 'hint', style: 'margin-top:8px', text: 'To add a second account, log out of TikTok in your browser first (or use a private window), then press Add account.' }));
  async function paintTk() {
    const s = await loadTikTok();
    if (!s) { tkBox.replaceChildren(h('p', { class: 'panel-pad hint', text: "Couldn't load TikTok accounts." })); return; }
    if (!s.configured) { tkBox.replaceChildren(h('p', { class: 'panel-pad', text: 'TikTok isn’t set up on this Mac yet. Follow SETUP_TIKTOK.md once, then come back here.' })); return; }
    const names = { review: 'Streamer clips', rankings: 'Top 5', stories: 'Horror', town: 'In this town' };
    const accs = s.accounts || [];
    if (!accs.length) { tkBox.replaceChildren(h('p', { class: 'panel-pad hint', text: 'No accounts connected yet.' })); return; }
    tkBox.replaceChildren(...accs.map(a => {
      const usedFor = Object.entries(s.for_kind || {}).filter(([, id]) => id === a.id).map(([k]) => names[k]).filter(Boolean);
      return h('div', { class: 'acct-row' },
        h('div', {}, h('b', { text: a.display_name || 'TikTok account' }),
          h('div', { class: 'hint', text: [a.connected ? (a.quota ? `${a.quota.remaining} of ${a.quota.limit} drafts left today` : 'Connected') : 'Needs reconnecting',
            usedFor.length ? `last used for ${usedFor.join(', ')}` : ''].filter(Boolean).join(' · ') })),
        a.connected ? h('span', { class: 'sticker sent inline-sticker', text: 'Connected' }) : h('a', { class: 'btn', href: '/tiktok/connect' }, 'Reconnect'),
        h('button', { class: 'quiet danger', onclick: (e) => {
          if (!confirm(`Disconnect ${a.display_name}? Videos can’t be sent to it until you connect it again.`)) return;
          busy(e.currentTarget, async () => { await postJSON('/api/tiktok/disconnect', { account: a.id }); toast('ok', 'Disconnected.'); paintTk(); });
        } }, 'Disconnect'));
    }));
  }
  paintTk();

  // Daily check
  const daily = sec('daily', 'Daily check', 'Once a day the app looks at your Sources for new videos and makes clips from the best ones. They land on Home for you to review.');
  const f = await api('/api/finder').catch(() => null);
  if (f) {
    const s = f.settings;
    const on = h('input', { type: 'checkbox', checked: s.daily_check_on });
    const time = h('input', { type: 'time', value: s.daily_time, style: 'width:140px' });
    const per = h('input', { type: 'number', class: 'num-input', min: '0', max: '10', value: String(s.videos_per_day) });
    const look = h('input', { type: 'number', class: 'num-input', min: '1', max: '30', value: String(s.lookback_days) });
    const minM = h('input', { type: 'number', class: 'num-input', min: '0', value: String(s.min_minutes) });
    const maxH = h('input', { type: 'number', class: 'num-input', min: '0.5', step: '0.5', value: String(s.max_hours) });
    const save = h('button', { class: 'primary', onclick: (e) => busy(e.currentTarget, async () => {
      await postJSON('/api/finder/settings', { daily_check_on: on.checked, daily_time: time.value, videos_per_day: Number(per.value), lookback_days: Number(look.value),
        min_minutes: Number(minM.value), max_hours: Number(maxH.value) });
      toast('ok', 'Daily check saved.');
    }) }, 'Save');
    const fld = (label, input, hint) => h('label', { class: 'field' }, h('span', { text: label }), input, hint ? h('span', { class: 'hint', text: hint }) : null);
    daily.append(h('div', { class: 'panel panel-pad form', style: 'max-width:none' },
      h('label', { class: 'switch' }, on, h('span', { class: 'track' }), h('span', { text: 'Check my channels every day' })),
      h('div', { class: 'row', style: 'gap:28px;align-items:start' }, fld('Time', time), fld('Videos to clip per day', per)),
      h('details', { class: 'more' }, h('summary', {}, icon('chev'), 'More options'),
        h('div', { class: 'more-body' }, h('div', { class: 'row', style: 'gap:28px;align-items:start' },
          fld('Look back (days)', look), fld('Shortest video (minutes)', minM), fld('Longest video (hours)', maxH)))),
      h('div', {}, save)));
  }

  // Voices
  const vo = sec('voices', 'Voices', 'The voice horror stories start with. You can still change it for each story.');
  const st = Types.stories;
  if (st) {
    const d = local.get('clipping-voice-default', { voice: 'Onyx', level: '2' });
    const voice = h('select', {}, st.VOICES.map(n => h('option', { value: n, text: st.voiceName(n) })));
    voice.value = d.voice;
    const level = h('select', {}, h('option', { value: '0', text: 'Natural' }), h('option', { value: '1', text: 'Subtle suspense' }), h('option', { value: '2', text: 'Deep horror' }));
    level.value = d.level;
    const persist = () => { local.set('clipping-voice-default', { voice: voice.value, level: level.value }); toast('ok', 'Default voice saved.', 2500); };
    voice.addEventListener('change', persist);
    level.addEventListener('change', persist);
    vo.append(h('div', { class: 'panel panel-pad form', style: 'max-width:none' },
      h('div', { class: 'row', style: 'gap:20px;align-items:start' }, h('label', { class: 'field grow' }, h('span', { text: 'Default voice' }), voice),
        h('label', { class: 'field grow' }, h('span', { text: 'Voice effect' }), level)),
      h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Listen' }), st.samples(() => level.value, voice))));
  }

  // System check
  const he = sec('health', 'System check', 'What this Mac can do right now.');
  const hb = h('div', { class: 'panel panel-pad health' }, h('p', { class: 'hint', text: 'Checking…' }));
  he.append(hb);
  Promise.all([api('/stories/health').catch(() => null), api('/api/stories').catch(() => null)]).then(([s, meta]) => {
    const line = (ok, text) => h('div', {}, h('span', { class: ok ? 'ok' : 'no' }, icon(ok ? 'check' : 'x')), text);
    const rows = [line(!!(tiktok && tiktok.configured), 'TikTok app keys are set up')];
    if (meta && !meta.available) rows.push(line(false, `Horror stories: ${meta.error || 'not available'}`));
    if (s) rows.push(line(s.writer === 'ready', s.writer === 'ready' ? 'Story writer is ready' : `Story writer: ${s.writer}`),
      line(!!s.encoder, 'Video encoder for stories'), line(!!s.captions, 'Word-by-word captions'),
      line(!!s.narration, s.narration ? 'Narration voice' : 'Narration voice (starts the first time a story is made)'));
    hb.replaceChildren(...rows);
  });

  // Activity
  const ac = sec('activity', 'Activity', 'Recent sends to TikTok and what the daily check did.');
  const sendsBox = h('div', { class: 'tbl' });
  const logBox = h('div', { class: 'tbl', style: 'margin-top:22px' });
  ac.append(h('h3', { text: 'Sent to TikTok', style: 'margin:6px 0 8px' }), sendsBox, h('h3', { text: 'Daily check log', style: 'margin:22px 0 8px' }), logBox);
  api('/api/tiktok/sends').then(d => {
    const rows = (d.sends || []).slice(0, 30);
    sendsBox.replaceChildren(rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['When', 'Account', 'Caption', 'Result'].map(x => h('th', { text: x })))),
      h('tbody', {}, rows.map(s => h('tr', {}, h('td', { text: when(s.updated || s.started), style: 'white-space:nowrap' }), h('td', { text: s.account || '' }),
        h('td', { text: (s.post_text || s.caption || '').slice(0, 90) }), h('td', { text: s.message || s.state || '' })))))
      : h('p', { class: 'hint', text: 'Nothing sent yet.' }));
  }).catch(() => {});
  api('/api/finder/log').then(d => {
    const rows = (d.events || []).slice(0, 40);
    logBox.replaceChildren(rows.length ? h('table', {}, h('tbody', {}, rows.map(e => h('tr', {}, h('td', { text: when(e.at || e.time), style: 'white-space:nowrap' }),
      h('td', { text: String(e.event || e.kind || '').replace(/_/g, ' ') }), h('td', { class: 'mut', text: Object.entries(e).filter(([k]) => !['at', 'time', 'event', 'kind'].includes(k)).map(([k, v]) => `${k.replace(/_/g, ' ')}: ${typeof v === 'object' ? JSON.stringify(v) : v}`).join(' · ').slice(0, 200) })))))
      : h('p', { class: 'hint', text: 'No daily checks yet.' }));
  }).catch(() => {});

  if (section) later(() => $(`set-${section}`)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }), 50);
};
