// Top 5 countdown videos (rankings/). Back end: rankings/web.py
// (/api/rankings/...): auto or hand-picked sources, find moments, check and
// edit them, render versions A, B and C, send each version to drafts.
'use strict';
(function () {
  const STEPS = ['Finding the best moments', 'Checking the moments', 'Rendering 3 versions'];
  const R = '/api/rankings';

  function art() {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 320 150'); s.setAttribute('aria-hidden', 'true');
    const rows = [5, 4, 3, 2, 1].map((n, i) => `<g transform="translate(70 ${16 + i * 24})">
      <text x="0" y="16" font-family="Archivo, sans-serif" font-weight="800" font-size="18" fill="${n === 1 ? '#ece6da' : '#6b665f'}">#${n}</text>
      <rect x="34" y="4" width="${150 - i * 14}" height="14" rx="3" fill="${n === 1 ? '#ece6da' : '#2b292e'}"/></g>`).join('');
    s.innerHTML = `<rect width="320" height="150" fill="#0b0a0c"/>${rows}`;
    return s;
  }

  // ---------------------------------------------------------------- setup
  function setup(box) {
    let mode = 'auto';
    const chan = h('select', { id: 'rkChannel' }, h('option', { value: '', text: 'Any of my Top 5 channels' }));
    const topicA = h('input', { type: 'text', id: 'rkTopicAuto', placeholder: 'Leave empty to use the video’s title' });
    const topic = h('input', { type: 'text', id: 'rkTopic', placeholder: 'e.g. Top 5 craziest Speed moments' });
    const links = h('textarea', { id: 'rkLinks', rows: '4', placeholder: 'One YouTube link per line' });
    const files = h('input', { type: 'file', id: 'rkFiles', accept: 'video/*', multiple: true });
    const n = h('input', { type: 'number', id: 'rkN', class: 'num-input', min: '3', max: '10', value: '5' });
    const noChan = h('div', { class: 'notice warn', hidden: true, text: 'You have no Top 5 channels yet. Add one in Sources on Home (choose "Top 5"), or choose the videos yourself.' });
    api(`${R}/channels`).then(d => {
      chan.append(...d.channels.map(c => h('option', { value: c.channel_id, text: c.name })));
      noChan.hidden = d.channels.length > 0;
    }).catch(e => { noChan.textContent = `Couldn't load your channels: ${e.message}`; noChan.hidden = false; });
    const autoBox = h('div', { class: 'stack' }, noChan,
      h('label', { class: 'field' }, h('span', { text: 'Channel' }), chan),
      h('label', { class: 'field' }, h('span', { text: 'Topic (optional)' }), topicA),
      h('p', { class: 'hint', text: 'Picks a recent compilation you haven’t used, finds its best moments and renders all 3 versions without stopping. Takes about 15 to 40 minutes.' }));
    const handBox = h('div', { class: 'stack', hidden: true },
      h('label', { class: 'field' }, h('span', { text: 'Topic' }), topic),
      h('label', { class: 'field' }, h('span', { text: 'YouTube links' }), links),
      h('label', { class: 'field' }, h('span', { text: 'Or upload clips' }), files),
      h('p', { class: 'hint', text: 'You’ll check and reorder the moments before the final render.' }));
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': 'Where the moments come from' });
    const setMode = (m) => { mode = m; seg.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === m))); autoBox.hidden = m !== 'auto'; handBox.hidden = m !== 'hand'; };
    seg.append(h('button', { type: 'button', 'data-m': 'auto', onclick: () => setMode('auto') }, 'From my channels'),
      h('button', { type: 'button', 'data-m': 'hand', onclick: () => setMode('hand') }, 'Choose videos myself'));
    setMode('auto');
    box.append(h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Moments from' }), seg), autoBox, handBox,
      h('label', { class: 'field' }, h('span', { text: 'Number of entries' }), n));
    return {
      async start() {
        let r;
        if (mode === 'auto') r = await postJSON(`${R}/auto`, { channel_id: chan.value || null, topic: topicA.value.trim(), n: Number(n.value) || 5 });
        else {
          const f = new FormData();
          f.append('topic', topic.value.trim()); f.append('n', n.value || '5'); f.append('links', links.value);
          for (const file of files.files) f.append('files', file);
          r = await postForm(`${R}/jobs`, f);
        }
        return `#/making/top5/${r.job_id}`;
      },
    };
  }

  // --------------------------------------------------------------- making
  async function poll(id) {
    const j = await api(`${R}/jobs/${id}`);
    const st = j.status || {}, plan = j.plan;
    const topic = (plan && plan.topic) || st.topic || '';
    // Job ids are their start time (YYYYMMDD-HHMMSS), which gives the elapsed timer.
    const m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)/.exec(id);
    const startMs = m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6]).getTime() : null;
    const out = { title: topic && !topic.startsWith('(') ? topic : 'Top 5 video', detail: st.stage,
      elapsed: st.started ? (Date.now() / 1000 - st.started) : startMs ? (Date.now() - startMs) / 1000 : null,
      notes: [] };
    const first = plan && plan.videos && plan.videos[0];
    switch (st.state) {
      // Finding moments is ~80% of the time on past runs, rendering ~20%.
      case 'picking': return { ...out, state: 'running', step: 0, canCancel: true, fraction: 0.8 * (st.pct || 0) / 100 };
      case 'rendering': return { ...out, state: 'running', step: 2, canCancel: true, fraction: 0.8 + 0.2 * (st.pct || 0) / 100 };
      case 'picked': return { ...out, state: 'needs', step: 1 };
      case 'rendered': return first ? { ...out, state: 'done', next: `#/review/top5/${id}/${encodeURIComponent(first.file)}` } : { ...out, state: 'needs', step: 1 };
      case 'cancelled': return { ...out, state: 'cancelled', resume: plan ? `#/making/top5/${id}/edit` : null };
      default: return { ...out, state: 'failed', error: st.error || 'It stopped unexpectedly.', resume: plan ? `#/making/top5/${id}/edit` : null, retry: () => '#/generate/top5' };
    }
  }
  const cancel = (id) => postJSON(`${R}/jobs/${id}/cancel`);

  // "Check the moments": order, swap and rename, then render. Previews play
  // exactly the part the render will use.
  async function needs(box, id, onRender) {
    const j = await api(`${R}/jobs/${id}`);
    const p = j.plan;
    if (!p) throw new Error('No moments were found for this video yet.');
    const cands = {}; for (const c of p.entries.concat(p.alternates)) cands[c.id] = c;
    const draft = { entries: p.entries.map(e => e.id), labels: {} };
    const title = h('input', { type: 'text', id: 'rkTitle', value: p.title || '' });
    const caps = h('input', { type: 'checkbox', id: 'rkCaps', checked: !!p.captions });
    const tease = h('input', { type: 'text', id: 'rkTease', value: p.tease || '' });
    const list = h('div', { class: 'moments' });
    const fmt = (s) => `${Number(s).toFixed(1)}s`;
    function paint() {
      const n = draft.entries.length, previews = [];
      list.replaceChildren(...draft.entries.map((cid, i) => {
        const c = cands[cid]; if (!c) return null;
        const rank = n - i, win = { start: c.start, end: c.end };
        const vid = h('video', { src: `${R}/source/${id}/${c.source_index}#t=${c.start},${c.end}`, controls: true, preload: 'metadata' });
        vid.addEventListener('timeupdate', () => { if (vid.currentTime > win.end) { vid.pause(); vid.currentTime = win.start; } });
        const note = h('div', { class: 'hint' });
        previews.push({ cid, c, win, vid, note });
        const label = h('input', { type: 'text', value: draft.labels[cid] ?? c.label, maxlength: '40', 'aria-label': `Label for #${rank}` });
        label.addEventListener('input', () => { draft.labels[cid] = label.value; });
        const swap = h('select', { 'aria-label': `Swap #${rank}` }, h('option', { value: '', text: 'Swap for another moment…' }),
          p.alternates.filter(a => !draft.entries.includes(a.id)).map(a => h('option', { value: a.id, text: `${a.label} · ${(a.source_title || '').slice(0, 40)}` })));
        swap.addEventListener('change', () => { if (swap.value) { draft.entries[i] = swap.value; paint(); } });
        const move = (d) => { const k = i + d; if (k < 0 || k >= n) return; [draft.entries[i], draft.entries[k]] = [draft.entries[k], draft.entries[i]]; paint(); };
        return h('div', { class: 'moment panel' },
          h('div', { class: 'rank', text: `#${rank}` }), vid,
          h('div', { class: 'mv' }, label,
            h('div', { class: 'hint', text: c.summary || c.text || '' }),
            h('div', { class: 'hint', text: `${(c.source_title || 'Source').slice(0, 60)} · ${fmt(c.start)} to ${fmt(c.end)}` +
              (c.head_to_head != null ? ` · won ${Math.round(c.head_to_head * 100)}% head to head` : '') }),
            note, swap),
          h('div', { class: 'stack', style: 'gap:6px' },
            h('button', { class: 'icon-btn', title: 'Play earlier', 'aria-label': 'Play earlier', disabled: i === 0, onclick: () => move(-1) }, icon('up')),
            h('button', { class: 'icon-btn', title: 'Play later', 'aria-label': 'Play later', disabled: i === n - 1, onclick: () => move(1) }, icon('down'))));
      }));
      const order = draft.entries.slice();
      postJSON(`${R}/jobs/${id}/final_times`, { entries: order }).then(r => {
        if (draft.entries.join() !== order.join()) return;
        for (const pv of previews) {
          const t = (r.times || {})[pv.cid]; if (!t) continue;
          const [a, b] = t;
          if (Math.abs(a - pv.c.start) < 0.05 && Math.abs(b - pv.c.end) < 0.05) continue;
          pv.win.start = a; pv.win.end = b;
          pv.vid.src = `${R}/source/${id}/${pv.c.source_index}#t=${a},${b}`;
          pv.note.textContent = `The video uses ${fmt(a)} to ${fmt(b)} (${(b - a).toFixed(1)}s of ${(pv.c.end - pv.c.start).toFixed(1)}s) so it stays near a minute. The preview plays exactly that.`;
        }
      }).catch(() => {});
    }
    paint();
    const render = h('button', { class: 'primary big', onclick: (e) => busy(e.currentTarget, async () => {
      await postJSON(`${R}/jobs/${id}/plan`, { entries: draft.entries, labels: draft.labels, title: title.value, tease: tease.value, captions: caps.checked });
      await postJSON(`${R}/jobs/${id}/render`, { versions: 'ABC' });
      onRender();
    }) }, 'Render 3 versions');
    box.append(
      h('div', { class: 'step-head' }, h('h1', { text: `Check the ${draft.entries.length} moments` }),
        h('p', { text: 'They play in this order: the strongest first, the second-strongest last as #1. Swap, reorder or rename them, then render.' })),
      h('div', { class: 'form', style: 'max-width:none' },
        h('label', { class: 'field' }, h('span', { text: 'Title on the video' }), title, h('span', { class: 'hint', text: 'Put *stars* around a word to show it in yellow.' })),
        list,
        h('details', { class: 'more' }, h('summary', {}, icon('chev'), 'More options'),
          h('div', { class: 'more-body' },
            h('label', { class: 'switch' }, caps, h('span', { class: 'track' }), h('span', { text: 'Speech captions' })),
            h('label', { class: 'field' }, h('span', { text: 'Tease text (versions B and C)' }), tease))),
        h('div', { class: 'actions' }, render)));
  }

  // ----------------------------------------------------------------- home
  async function list(get) {
    const d = await get(`${R}/jobs`);
    const out = [];
    const rendered = (d.jobs || []).filter(j => j.state === 'rendered').slice(0, 10);
    const details = {};
    await Promise.all(rendered.map(j => get(`${R}/jobs/${j.id}`).then(x => { details[j.id] = x; }).catch(() => {})));
    for (const j of d.jobs || []) {
      const ms = (() => { const m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)/.exec(j.id); return m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6]).getTime() : 0; })();
      const base = { type: 'top5', id: j.id, when: ms, title: j.topic && !j.topic.startsWith('(') ? j.topic : 'Top 5 video' };
      if (j.state === 'picking' || j.state === 'rendering') out.push({ ...base, state: 'making', href: `#/making/top5/${j.id}`, sub: j.state === 'picking' ? 'Finding moments' : 'Rendering' });
      else if (j.state === 'picked') out.push({ ...base, state: hidden.has('top5', j.id) ? 'discarded' : 'needs', href: `#/making/top5/${j.id}`, sub: 'Check the moments, then render' });
      else if (j.state === 'error' || j.state === 'cancelled') out.push({ ...base, state: hidden.has('top5', j.id) ? 'discarded' : j.state === 'cancelled' ? 'cancelled' : 'failed', href: `#/making/top5/${j.id}`, sub: j.state === 'cancelled' ? 'Cancelled' : 'Stopped before it finished' });
      else if (j.state === 'rendered') {
        const p = (details[j.id] || {}).plan || {};
        const vids = p.videos || [];
        const sends = Object.values(p.sends || {}).map(sendState);
        const state = hidden.has('top5', j.id) ? 'discarded' : sends.includes('sent') ? 'sent' : sends.includes('sending') ? 'sending' : 'review';
        out.push({ ...base, state, href: vids[0] ? `#/review/top5/${j.id}/${encodeURIComponent(vids[0].file)}` : `#/making/top5/${j.id}`,
          sub: vids.length ? `${vids.length} versions` : 'Rendered', thumb: vids[0] ? { video: `${R}/media/${j.id}/${encodeURIComponent(vids[0].file)}` } : null });
      }
    }
    return out;
  }

  // --------------------------------------------------------------- review
  async function review([id, file]) {
    const j = await api(`${R}/jobs/${id}`);
    const p = j.plan;
    if (!p || !(p.videos || []).length) throw new Error('This Top 5 video hasn’t been rendered yet.');
    const v = p.videos.find(x => x.file === file) || p.videos[0];
    const send = (p.sends || {})[v.file];
    const isHidden = hidden.has('top5', id);
    const state = isHidden ? 'discarded' : sendState(send) || 'review';
    const save = (t) => postJSON(`${R}/jobs/${id}/plan`, splitTags(t));
    return {
      typeName: 'Top 5', title: p.topic || p.title, state, message: (send || {}).message || '',
      src: `${R}/media/${id}/${encodeURIComponent(v.file)}`, download: `${R}/media/${id}/${encodeURIComponent(v.file)}?dl=1`,
      siblings: p.videos.map(x => ({ label: `${x.version} · ${x.name}`, title: x.desc, href: `#/review/top5/${id}/${encodeURIComponent(x.file)}`, current: x.file === v.file,
        sent: sendState((p.sends || {})[x.file]) === 'sent' })),
      ai: false,
      facts: [['Version', `${v.version}: ${v.desc || v.name}`], ['Length', clock(v.duration)], ['Entries', String(p.n)]],
      caption: joinTags(p.caption || '', p.hashtags), saveCaption: save, accountKind: 'rankings',
      async send(account, t) { await save(t); await postJSON(`${R}/jobs/${id}/send/${encodeURIComponent(v.file)}`, { account }); },
      discard: isHidden ? null : async () => hidden.set('top5', id, true),
      restore: isHidden ? async () => hidden.set('top5', id, false) : null,
      makeAgain: () => `#/making/top5/${id}/edit`, makeAgainLabel: 'Change the moments',
    };
  }

  registerType({ id: 'top5', name: 'Top 5', blurb: 'A countdown of the wildest moments from compilation channels, in 3 hook versions.',
    art, setup, steps: STEPS, poll, cancel, needs, list, review });
})();
