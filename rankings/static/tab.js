// Rankings tab (Top 5 / ranking videos). Builds its own UI inside
// <section id="tab-rankings"> and reuses index.html's helpers ($, el, api,
// postJSON, flash). Server endpoints: rankings/web.py.
// All server/LLM/YouTube text goes in via textContent (el's `text`), never innerHTML.
(function () {
  const root = document.getElementById('tab-rankings');
  if (!root) return;
  let current = null;      // job id being viewed
  let job = null;          // last fetched job
  let pollTimer = null;
  let draft = null;        // local edits: {entries: [ids], labels: {}}

  const fmtS = (s) => `${Number(s).toFixed(1)}s`;
  const srcLabel = (c) => `${(c.source_title || 'source').slice(0, 48)} · ${fmtS(c.start)}–${fmtS(c.end)}`;
  function sigText(s) {
    if (!s) return '';
    const parts = [];
    if (s.intensity != null) parts.push(`intensity ${s.intensity}/10`);
    if (s.topic_fit != null) parts.push(`fits topic ${s.topic_fit}/10`);
    if (s.standalone != null) parts.push(`makes sense alone ${s.standalone}/10`);
    if (s.spike != null) parts.push(`loudness spike ${Math.round(s.spike * 100)}%`);
    if (s.audience != null) parts.push(`viewers (Most Replayed + comments) ${Math.round(s.audience * 100)}%`);
    return parts.join(' · ');
  }

  // ------------------------------------------------------------ layout
  root.appendChild(el('p', { class: 'sub', text: 'Make a Top 5 countdown video: give a topic and some YouTube links or clips. The app finds the strongest moments, you check and edit them, then it renders 3 hook versions (A, B, C).' }));
  const quick = el('div', { class: 'card' }, [
    el('h2', { text: 'Make one from my channels' }),
    el('p', { class: 'sub', text: 'One click: the app picks a recent video from your ranking channels (the list below - separate from the Sources tab, which the other clip types use) that it hasn\'t used yet, (one from each of up to 3 channels, so clips come from different channels), rates every clip on how funny or wild it is, keeps the best ones whole and makes all 3 versions. Takes about 15-40 minutes.' }),
    el('div', { class: 'row' }, [
      el('select', { id: 'rkAutoChannel', style: 'background:#0c0e12;color:var(--text);border:1px solid var(--border);border-radius:8px;padding:10px;flex:1' },
        [el('option', { value: '', text: 'Any ranking channel' })]),
      el('input', { id: 'rkAutoTopic', type: 'text', placeholder: 'Topic (optional - made from the video title)', style: 'flex:2' }),
      el('button', { id: 'rkAuto', text: 'Generate video' }),
    ]),
    el('div', { class: 'meta', style: 'margin-top:14px', text: 'Ranking channels (compilation channels work best):' }),
    el('div', { id: 'rkChanList', style: 'display:flex;flex-wrap:wrap;gap:8px;margin-top:6px' }),
    el('div', { class: 'row', style: 'margin-top:8px' }, [
      el('input', { id: 'rkChanAdd', type: 'text', placeholder: 'Add a channel: link or @handle', style: 'flex:2' }),
      el('input', { id: 'rkChanNotes', type: 'text', placeholder: 'Note (optional, e.g. why you may use it)', style: 'flex:2' }),
      el('button', { id: 'rkChanAddBtn', class: 'secondary', text: 'Add channel' }),
    ]),
  ]);
  const form = el('div', { class: 'card' }, [
    el('h2', { text: 'New ranking video (choose the videos yourself)' }),
    el('div', { class: 'row' }, [
      el('input', { id: 'rkTopic', type: 'text', placeholder: 'Topic, e.g. Top 5 craziest Speed moments' }),
      el('input', { id: 'rkN', type: 'number', min: '3', max: '10', value: '5', style: 'flex:0 0 80px', title: 'How many entries' }),
    ]),
    el('textarea', { id: 'rkLinks', rows: '3', placeholder: 'YouTube links, one per line', style: 'margin-top:10px' }),
    el('div', { class: 'file-row' }, [
      el('span', { style: 'font-size:12px;color:var(--muted);white-space:nowrap;', text: 'or upload clips:' }),
      el('input', { id: 'rkFiles', type: 'file', accept: 'video/*', multiple: 'multiple' }),
    ]),
    el('div', { class: 'row', style: 'margin-top:12px' }, [el('button', { id: 'rkStart', text: 'Find moments' })]),
  ]);
  const progress = el('div', { class: 'card', id: 'rkProgress', hidden: '' }, [
    el('div', { class: 'progress-stage' }, [el('span', { id: 'rkStage', text: 'Starting...' }), el('span', { id: 'rkPct' })]),
    el('div', { class: 'bar-track' }, [el('div', { class: 'bar-fill', id: 'rkBar' })]),
    el('div', { class: 'meta', id: 'rkLog', style: 'margin-top:8px;white-space:pre-wrap' }),
    el('div', { class: 'error', id: 'rkError', hidden: '' }),
  ]);
  const editor = el('div', { class: 'card', id: 'rkEditor', hidden: '' });
  const results = el('div', { class: 'card', id: 'rkResults', hidden: '' });
  const history = el('div', { class: 'card' }, [
    el('h2', { text: 'Past ranking videos' }),
    el('div', { class: 'table-scroll' }, [el('table', { id: 'rkJobs' }, [
      el('thead', {}, [el('tr', {}, [el('th', { text: 'Made' }), el('th', { text: 'Topic' }), el('th', { text: 'Status' }), el('th', { text: 'Videos' })])]),
      el('tbody')])]),
    el('div', { class: 'empty', id: 'rkJobsEmpty', text: 'None yet.' }),
  ]);
  [quick, form, progress, editor, results, history].forEach(n => root.appendChild(n));

  // ------------------------------------------------------------ one click
  async function loadChannels() {
    let r;
    try { r = await api('/api/rankings/channels'); } catch (e) { return; }
    const sel = $('rkAutoChannel'), list = $('rkChanList');
    sel.querySelectorAll('option[data-ch]').forEach(o => o.remove());
    list.innerHTML = '';
    for (const c of r.channels) {
      sel.appendChild(el('option', { value: c.channel_id || '', text: c.name || c.channel_id, 'data-ch': '1' }));
      const rm = el('button', { class: 'secondary', text: '×', title: `Remove ${c.name}`, style: 'padding:0 8px;margin-left:6px' });
      rm.addEventListener('click', async () => {
        if (!confirm(`Remove ${c.name} from the ranking channels?`)) return;
        try { await api(`/api/rankings/channels/${encodeURIComponent(c.channel_id)}`, { method: 'DELETE' }); loadChannels(); }
        catch (e) { flash('err', e.message); }
      });
      list.appendChild(el('span', { class: 'meta', title: c.notes || '', style: 'border:1px solid var(--border);border-radius:999px;padding:4px 6px 4px 12px;display:inline-flex;align-items:center' },
        [el('span', { text: c.name || c.channel_id }), rm]));
    }
    if (!r.channels.length) list.appendChild(el('span', { class: 'empty', text: 'None yet - add a compilation channel below.' }));
    $('rkAuto').disabled = !r.channels.length;
  }
  loadChannels();
  $('rkChanAddBtn').addEventListener('click', async () => {
    const b = $('rkChanAddBtn'); b.disabled = true; b.textContent = 'Looking it up...';
    try {
      const r = await postJSON('/api/rankings/channels', { channel: $('rkChanAdd').value, notes: $('rkChanNotes').value });
      flash('ok', `Added ${r.channel.name}`);
      $('rkChanAdd').value = ''; $('rkChanNotes').value = '';
      loadChannels();
    } catch (e) { flash('err', e.message); }
    finally { b.disabled = false; b.textContent = 'Add channel'; }
  });
  $('rkAuto').addEventListener('click', async () => {
    $('rkAuto').disabled = true;
    try {
      const r = await postJSON('/api/rankings/auto', { channel_id: $('rkAutoChannel').value, topic: $('rkAutoTopic').value, n: 5 });
      open(r.job_id);
      loadJobs();
    } catch (e) { flash('err', e.message); }
    finally { $('rkAuto').disabled = false; }
  });

  // ------------------------------------------------------------ start
  $('rkStart').addEventListener('click', async () => {
    const fd = new FormData();
    fd.append('topic', $('rkTopic').value);
    fd.append('n', $('rkN').value || '5');
    fd.append('links', $('rkLinks').value);
    for (const f of $('rkFiles').files) fd.append('files', f);
    $('rkStart').disabled = true;
    try {
      const r = await api('/api/rankings/jobs', { method: 'POST', body: fd });
      open(r.job_id);
      loadJobs();
    } catch (e) { flash('err', e.message); }
    finally { $('rkStart').disabled = false; }
  });

  // ------------------------------------------------------------ job view
  async function open(id) {
    current = id; draft = null;
    clearTimeout(pollTimer);
    await refresh();
  }

  async function refresh() {
    if (!current) return;
    try { job = await api(`/api/rankings/jobs/${current}`); } catch (e) { flash('err', e.message); return; }
    const st = job.status || {};
    const busy = st.state === 'picking' || st.state === 'rendering';
    progress.hidden = !(busy || st.state === 'error');
    $('rkStage').textContent = st.stage || '';
    $('rkPct').textContent = busy && st.pct != null ? `${Math.round(st.pct)}%` : '';
    $('rkBar').style.width = `${st.pct || 0}%`;
    $('rkLog').textContent = busy ? (st.log || []).slice(-3).join('\n') : '';
    $('rkError').hidden = !st.error; $('rkError').textContent = st.error || '';
    if (job.plan) {
      if (!draft) draft = { entries: job.plan.entries.map(e => e.id), labels: {} };
      renderEditor(busy);
      renderResults();
    } else { editor.hidden = true; results.hidden = true; }
    if (busy) pollTimer = setTimeout(refresh, 2000);
    else if (Object.values(job.plan?.sends || {}).some(s => ['uploading', 'processing'].includes(s.state))) pollTimer = setTimeout(refresh, 4000);
  }

  function allCands() {
    const m = {};
    for (const c of job.plan.entries.concat(job.plan.alternates)) m[c.id] = c;
    return m;
  }

  function renderEditor(busy) {
    const p = job.plan, cands = allCands();
    editor.hidden = false; editor.innerHTML = '';
    editor.appendChild(el('h2', { text: `Check the ${draft.entries.length} moments` }));
    editor.appendChild(el('p', { class: 'sub', text: 'Shown in play order. The first one plays first (strongest clip), #1 plays last (second-strongest). Swap, reorder, or rename them, then render.' }));
    const titleRow = el('div', { class: 'row' }, [
      el('input', { id: 'rkTitle', type: 'text', value: p.title, title: 'Put *stars* around the word to highlight in yellow' }),
    ]);
    editor.appendChild(el('div', { class: 'meta', text: 'Video title (put *stars* around the word to show in yellow):' }));
    editor.appendChild(titleRow);

    const list = el('div', { style: 'display:flex;flex-direction:column;gap:10px;margin-top:14px' });
    const n = draft.entries.length;
    const previews = [];
    draft.entries.forEach((id, i) => {
      const c = cands[id]; if (!c) return;
      const rank = n - i;
      const label = draft.labels[id] ?? c.label;
      // Plays exactly the part the final video will use (long clips get their setup trimmed).
      const win = { start: c.start, end: c.end };
      const vid = el('video', { src: `/api/rankings/source/${current}/${c.source_index}#t=${c.start},${c.end}`, controls: '', preload: 'metadata', style: 'width:220px;aspect-ratio:16/9;border-radius:8px;background:#000;flex:0 0 auto' });
      vid.addEventListener('timeupdate', () => { if (vid.currentTime > win.end) { vid.pause(); vid.currentTime = win.start; } });
      const trimNote = el('div', { class: 'meta', style: 'color:var(--warn)' });
      previews.push({ id, c, win, vid, trimNote });
      const labelIn = el('input', { type: 'text', value: label, maxlength: '40', style: 'padding:8px 10px;font-size:14px' });
      labelIn.addEventListener('input', () => { draft.labels[id] = labelIn.value; });
      const swap = el('select', { style: 'background:#0c0e12;color:var(--text);border:1px solid var(--border);border-radius:8px;padding:6px;max-width:100%' });
      swap.appendChild(el('option', { value: '', text: 'Swap for another moment…' }));
      for (const a of p.alternates) if (!draft.entries.includes(a.id)) swap.appendChild(el('option', { value: a.id, text: `${a.score?.toFixed(2)} · ${a.label} · ${srcLabel(a)}` }));
      swap.addEventListener('change', () => { if (swap.value) { draft.entries[i] = swap.value; renderEditor(busy); } });
      const up = el('button', { class: 'secondary', text: '↑', title: 'Play earlier', onclick: () => { if (i > 0) { [draft.entries[i - 1], draft.entries[i]] = [draft.entries[i], draft.entries[i - 1]]; renderEditor(busy); } } });
      const down = el('button', { class: 'secondary', text: '↓', title: 'Play later', onclick: () => { if (i < n - 1) { [draft.entries[i + 1], draft.entries[i]] = [draft.entries[i], draft.entries[i + 1]]; renderEditor(busy); } } });
      const badge = el('div', { text: `#${rank}`, style: `font-size:26px;font-weight:800;min-width:48px;color:${rank === 1 ? '#ffc400' : rank === 2 ? '#cdd4e0' : rank === 3 ? '#de853c' : 'var(--text)'}` });
      list.appendChild(el('div', { class: 'clip-card', style: 'flex-direction:row;align-items:flex-start;gap:12px;flex-wrap:wrap' }, [
        badge, vid,
        el('div', { style: 'flex:1;min-width:220px;display:flex;flex-direction:column;gap:6px' }, [
          labelIn,
          el('div', { class: 'meta', text: `Score ${c.score?.toFixed(2)} — ${sigText(c.signals)}` +
            (c.head_to_head != null ? ` · won ${Math.round(c.head_to_head * 100)}% head to head` : '') +
            (c.comment_votes ? ` · viewers mention it in comments` : '') }),
          el('div', { class: 'meta', text: c.summary || c.text || '' }),
          el('div', { class: 'meta', text: srcLabel(c) }),
          trimNote,
          el('div', { class: 'actions' }, [up, down, swap]),
        ]),
      ]));
    });
    editor.appendChild(list);
    // Ask the server how the render will trim each clip in this order, then
    // point each preview at those exact times.
    const order = draft.entries.slice();
    postJSON(`/api/rankings/jobs/${current}/final_times`, { entries: order }).then(r => {
      if (draft.entries.join() !== order.join()) return;           // order changed meanwhile
      for (const pv of previews) {
        const t = (r.times || {})[pv.id]; if (!t) continue;
        const [a, b] = t;
        if (Math.abs(a - pv.c.start) < 0.05 && Math.abs(b - pv.c.end) < 0.05) continue;
        pv.win.start = a; pv.win.end = b;
        pv.vid.src = `/api/rankings/source/${current}/${pv.c.source_index}#t=${a},${b}`;
        pv.trimNote.textContent = `Final video uses ${fmtS(a)}–${fmtS(b)} (${(b - a).toFixed(1)}s of ${(pv.c.end - pv.c.start).toFixed(1)}s): the setup is trimmed to keep the whole video near a minute. The preview plays exactly this part.`;
      }
    }).catch(() => {});

    const capSwitch = el('label', { class: 'switch', style: 'margin-top:14px' }, [
      el('input', { type: 'checkbox', id: 'rkCaps' }), el('span', { class: 'track' }), el('span', { text: 'Speech captions (the examples mostly skip them)' })]);
    editor.appendChild(capSwitch);
    $('rkCaps').checked = !!p.captions;
    editor.appendChild(el('div', { class: 'meta', style: 'margin-top:12px', text: 'Tease text (versions B and C):' }));
    editor.appendChild(el('input', { id: 'rkTease', type: 'text', value: p.tease || '', style: 'width:100%' }));
    editor.appendChild(el('div', { class: 'meta', style: 'margin-top:12px', text: 'Post caption and hashtags (TikTok drafts can\'t carry these - you paste them when posting):' }));
    editor.appendChild(el('div', { class: 'row' }, [
      el('input', { id: 'rkCaption', type: 'text', value: p.caption || '' }),
      el('input', { id: 'rkTags', type: 'text', value: (p.hashtags || []).map(t => '#' + t).join(' '), style: 'flex:0 0 260px' }),
    ]));
    const renderBtn = el('button', { text: busy ? 'Working…' : 'Save & render 3 versions', style: 'margin-top:14px' });
    renderBtn.disabled = busy;
    renderBtn.addEventListener('click', async () => {
      renderBtn.disabled = true;
      try {
        await postJSON(`/api/rankings/jobs/${current}/plan`, {
          entries: draft.entries, labels: draft.labels, title: $('rkTitle').value, captions: $('rkCaps').checked,
          tease: $('rkTease').value, caption: $('rkCaption').value,
          hashtags: $('rkTags').value.split(/[\s,]+/).map(t => t.replace(/^#/, '')).filter(Boolean),
        });
        await postJSON(`/api/rankings/jobs/${current}/render`, { versions: 'ABC' });
        draft = null;
        refresh();
      } catch (e) { flash('err', e.message); renderBtn.disabled = false; }
    });
    editor.appendChild(renderBtn);
  }

  // "Post to" dropdown: which connected TikTok account Send to drafts uses.
  // Kept across re-renders so a pick isn't lost when the page refreshes.
  const rkAccount = el('select');
  function loadAccounts() {
    api('/api/tiktok/status').then(s => window.fillAccountSelect && window.fillAccountSelect(rkAccount, 'rankings', s)).catch(() => {});
  }
  window.addEventListener('tiktok-status', (e) => window.fillAccountSelect(rkAccount, 'rankings', e.detail));

  function renderResults() {
    const vids = job.plan.videos || [];
    results.hidden = !vids.length; results.innerHTML = '';
    if (!vids.length) return;
    results.appendChild(el('h2', { text: 'Finished videos' }));
    if (!rkAccount.options.length) loadAccounts();
    results.appendChild(el('div', { class: 'row', style: 'align-items:center;gap:8px;margin-bottom:10px;' }, [
      el('b', { text: 'Post to:' }), rkAccount,
      el('span', { class: 'meta', text: 'Connect more TikTok accounts on the Review tab.' }),
    ]));
    const gal = el('div', { class: 'gallery' });
    for (const v of vids) {
      const send = (job.plan.sends || {})[v.file];
      const btn = el('button', { class: 'good', text: 'Send to drafts' });
      if (send && ['uploading', 'processing', 'in_inbox', 'posted'].includes(send.state)) btn.disabled = true;
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try { await postJSON(`/api/rankings/jobs/${current}/send/${encodeURIComponent(v.file)}`, { account: rkAccount.value || null }); refresh(); loadAccounts(); }
        catch (e) { flash('err', e.message); btn.disabled = false; }
      });
      gal.appendChild(el('div', { class: 'clip-card' }, [
        el('video', { src: `/api/rankings/media/${current}/${encodeURIComponent(v.file)}`, controls: '', preload: 'metadata' }),
        el('div', { class: 'clip-card-footer' }, [
          el('span', { class: 'hook-badge', text: `Version ${v.version}: ${v.name}`, title: v.desc || '' }),
          el('span', { class: 'clip-name', text: `${Math.round(v.duration)}s` }),
        ]),
        el('div', { class: 'meta', text: v.desc || '' }),
        el('div', { class: 'actions' }, [
          el('a', { class: 'dl', href: `/api/rankings/media/${current}/${encodeURIComponent(v.file)}?dl=1` }, [el('button', { class: 'secondary', text: 'Download' })]),
          btn,
        ]),
        send ? el('div', { class: 'meta', text: `${send.state}${send.account ? ` (${send.account})` : ''}: ${send.message || ''}` }) : null,
      ]));
    }
    results.appendChild(gal);
  }

  // ------------------------------------------------------------ history
  async function loadJobs() {
    let d; try { d = await api('/api/rankings/jobs'); } catch (e) { return; }
    const tb = $('rkJobs').querySelector('tbody'); tb.innerHTML = '';
    $('rkJobsEmpty').hidden = d.jobs.length > 0;
    for (const j of d.jobs) {
      const a = el('a', { href: '#rankings', text: j.topic || j.id });
      a.addEventListener('click', (ev) => { ev.preventDefault(); open(j.id); window.scrollTo({ top: 0, behavior: 'smooth' }); });
      tb.appendChild(el('tr', {}, [el('td', { text: j.id }), el('td', {}, [a]),
        el('td', {}, [el('span', { class: `status-tag ${j.state === 'rendered' || j.state === 'picked' ? 'done' : j.state === 'error' ? 'error' : 'running'}`, text: j.state || '-' })]),
        el('td', { text: String(j.videos || 0) })]));
    }
    if (!current && d.running) open(d.running);
  }

  window.loadRankings = () => { loadJobs(); if (current) refresh(); };
})();
// the page may have opened straight on #rankings before this script loaded
if (!document.getElementById('tab-rankings').hidden && window.loadRankings) window.loadRankings();
