// Streamer clips: the best moments of a YouTube video (or an upload), cut to
// vertical clips with captions. Back end: webui/server.py (/api/generate,
// /api/status, /api/review, /api/caption) and the channel finder (/api/finder).
'use strict';
(function () {
  const STEPS = ['Downloading the video', 'Listening to the audio', 'Finding the best moments', 'Cutting the clips'];
  const stepOf = (stage) => /Transcrib/i.test(stage) ? 1 : /highlight/i.test(stage) ? 2 : /Rendering|clips \(/i.test(stage) ? 3 : 0;
  const itemHref = (id) => `#/review/clips/${encodeURIComponent(id)}`;
  const jobTitle = (j) => j.title || (/^https?:/.test(j.label || '') ? 'YouTube video' : j.label) || 'Streamer clips';
  const itemTitle = (it) => it.video_title || (/^https?:/.test(it.source_label || '') ? 'YouTube video' : it.source_label) || it.filename;
  const firstClipHref = (job) => job.files && job.files.length ? itemHref(`${job.id}:${job.files[0]}`) : null;

  function art() {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 320 150'); s.setAttribute('aria-hidden', 'true');
    s.innerHTML = `<rect x="18" y="34" width="168" height="94" rx="6" fill="#2b292e"/>
      <rect x="18" y="34" width="168" height="94" rx="6" fill="none" stroke="#45414a"/>
      <circle cx="102" cy="81" r="16" fill="#3b3840"/><path d="M97 73l13 8-13 8z" fill="#9c968c"/>
      <rect x="18" y="118" width="168" height="4" fill="#3b3840"/><rect x="18" y="118" width="70" height="4" fill="#ece6da"/>
      <g transform="translate(206 18)"><rect width="36" height="62" rx="4" fill="#ece6da"/><rect x="44" y="20" width="36" height="62" rx="4" fill="#c9c2b5"/>
      <rect x="22" y="58" width="36" height="62" rx="4" fill="#9c968c"/>
      <rect x="6" y="46" width="24" height="5" rx="1" fill="#151316"/><rect x="50" y="66" width="22" height="5" rx="1" fill="#151316"/></g>
      <path d="M186 60c10 0 12-20 20-24M186 96c14 0 16 18 22 20" stroke="#5d574f" stroke-width="1.5" fill="none" stroke-dasharray="3 4"/>`;
    return s;
  }

  // ---------------------------------------------------------------- setup
  function setup(box) {
    const pre = prefill.take('clips');
    let mode = 'link';
    const url = h('input', { type: 'url', id: 'clipUrl', placeholder: 'https://www.youtube.com/watch?v=…', value: pre.url || '' });
    const recent = h('select', { id: 'clipRecent' }, h('option', { value: '', text: 'Loading recent videos…' }));
    const file = h('input', { type: 'file', id: 'clipFile', accept: 'video/*' });
    const count = h('input', { type: 'number', id: 'clipCount', class: 'num-input', min: '1', max: '10', value: String(pre.num_clips || 5) });
    const linkBox = h('div', { class: 'stack' },
      h('label', { class: 'field' }, h('span', { text: 'YouTube link' }), url,
        h('span', { class: 'hint', text: 'It must be from one of your Sources.' })),
      h('label', { class: 'field' }, h('span', { text: 'Or pick a recent video from your channels' }), recent));
    const fileBox = h('label', { class: 'field', hidden: true }, h('span', { text: 'Video file' }), file);
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': 'Where the video comes from' });
    const setMode = (m) => {
      mode = m;
      seg.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === m)));
      linkBox.hidden = m !== 'link'; fileBox.hidden = m !== 'file';
    };
    seg.append(h('button', { type: 'button', 'data-m': 'link', onclick: () => setMode('link') }, 'YouTube link'),
      h('button', { type: 'button', 'data-m': 'file', onclick: () => setMode('file') }, 'Upload a video'));
    setMode('link');
    recent.addEventListener('change', () => { if (recent.value) url.value = recent.value; });
    api('/api/finder').then(d => {
      const found = ((d.last_check || {}).found || []).filter(v => v.url);
      recent.replaceChildren(h('option', { value: '', text: found.length ? 'Choose a video…' : 'No recent videos. Press Check now on Home.' }),
        ...found.map(v => h('option', { value: v.url, text: `${v.title} · ${v.nickname || v.channel_name}` })));
    }).catch(() => recent.replaceChildren(h('option', { value: '', text: "Couldn't load recent videos" })));

    box.append(
      h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Video' }), seg),
      linkBox, fileBox,
      h('label', { class: 'field' }, h('span', { text: 'Number of clips' }), count,
        h('span', { class: 'hint', text: 'Each clip goes to review. TikTok allows about 5 drafts a day per account.' })));

    return {
      async start() {
        const form = new FormData();
        if (mode === 'link') {
          if (!url.value.trim()) throw new Error('Paste a YouTube link, or pick a recent video.');
          form.append('url', url.value.trim());
        } else {
          if (!file.files[0]) throw new Error('Choose a video file to upload.');
          form.append('video_file', file.files[0]);
        }
        form.append('num_clips', count.value || '5');
        const r = await postForm('/api/generate', form);
        return `#/making/clips/${r.job_id}`;
      },
    };
  }

  // --------------------------------------------------------------- making
  async function poll(id) {
    const j = await api(`/api/status/${id}`);
    const out = { title: j.title || j.label || 'Streamer clips', elapsed: j.elapsed, fraction: (j.progress || 0) / 100, detail: j.stage, step: stepOf(j.stage || '') };
    const notes = (j.warnings || []).map(w => w.text).filter(Boolean);
    if ((j.failures || []).length) notes.push(`${j.failures.length} clip(s) failed: ` + j.failures.map(f => `clip ${f.clip}: ${f.error}`).join('; '));
    out.notes = notes;
    if (j.status === 'running') return { ...out, state: 'running', canCancel: true };
    if (j.status === 'cancelled') return { ...out, state: 'cancelled' };
    if (j.status === 'done' && firstClipHref(j)) return { ...out, state: 'done', next: firstClipHref(j) };
    let err = (j.error || 'It stopped without making any clips.').replace(/@@STATUS@@\s*\{[^}]*\}/g, ' ').replace(/===[^=]*===/g, ' ').trim();
    const all = /All \d+ clip\(s\) failed.*?(?=Clip \d+:|$)/.exec(err);
    const firstWhy = /Clip \d+: ([^\n]*?)(?= Clip \d+:|$)/.exec(err);
    if (all) err = all[0].trim() + (firstWhy ? ` Reason: ${firstWhy[1].trim()}` : '');
    if (/not in sources\.json/.test(err)) err = "That video's channel isn't in your Sources. Add the channel on Home, then try again.";
    else if (/Couldn't find any clip-worthy moments/.test(err)) err = "The app couldn't find a moment worth clipping in this video. Try a different video.";
    else {
      const raised = err.match(/\b\w*(?:Error|Exception): ([^\n]+?)\s*$/);
      if (raised) err = raised[1];
      if (err.length > 300) err = 'It stopped while making the clips: …' + err.slice(-240);
    }
    return { ...out, state: 'failed', error: err, retry: () => { prefill.set('clips', { url: j.url, num_clips: j.num_clips }); return '#/generate/clips'; } };
  }
  const cancel = (id) => postJSON(`/api/jobs/${id}/cancel`);

  // ----------------------------------------------------------------- home
  async function list(get) {
    const [rv, jobs, finder] = await Promise.all([get('/api/review'), get('/api/jobs'), get('/api/finder').catch(() => null)]);
    const out = [];
    for (const it of rv.items || []) {
      const up = it.upload || {};
      let state = it.status === 'rejected' ? 'discarded' : it.status === 'pending' ? 'review' : sendState(up) || 'review';
      out.push({ type: 'clips', id: it.id, state, when: toMs(it.created), href: itemHref(it.id),
        title: itemTitle(it), sub: it.caption || '',
        thumb: { video: `/api/media/${it.job_id}/${encodeURIComponent(it.filename)}` },
        note: state === 'failed' ? up.message : null });
    }
    const weekAgo = Date.now() - 7 * 86400e3;
    // A failed try doesn't need attention once a later try of the same video ran.
    const laterTry = (j) => (jobs.jobs || []).some(o => o.url && o.url === j.url && o.id > j.id && o.status !== 'error');
    for (const j of jobs.jobs || []) {
      if (j.status === 'running') out.push({ type: 'clips', id: j.id, state: 'making', when: toMs(j.created), href: `#/making/clips/${j.id}`,
        title: jobTitle(j), sub: j.stage });
      else if ((j.status === 'error' || j.status === 'cancelled') && j.origin !== 'channel_finder' && toMs(j.created) > weekAgo && !laterTry(j))
        out.push({ type: 'clips', id: j.id, state: j.status === 'cancelled' ? 'cancelled' : 'failed', when: toMs(j.created), href: `#/making/clips/${j.id}`,
          title: jobTitle(j), sub: j.status === 'cancelled' ? 'Cancelled' : 'Stopped before the clips were made' });
    }
    for (const q of (finder && finder.queue) || []) {
      const base = { type: 'clips', id: 'q-' + q.video_id, when: toMs(q.picked_at), title: q.title, sub: `${q.nickname || q.channel_name} · picked by the daily check` };
      if (q.status === 'queued') out.push({ ...base, state: 'queued', actions: [{ label: 'Remove', run: () => postJSON(`/api/finder/queue/${q.video_id}/remove`) }] });
      if (q.status === 'failed' && toMs(q.picked_at) > weekAgo) out.push({ ...base, state: 'failed', note: (q.error || '').slice(-160),
        href: q.job_id ? `#/making/clips/${q.job_id}` : null, actions: [{ label: 'Retry', run: () => postJSON(`/api/finder/queue/${q.video_id}/retry`) }] });
    }
    return out;
  }

  // --------------------------------------------------------------- review
  async function review([id]) {
    const rv = await api('/api/review');
    const it = (rv.items || []).find(i => i.id === id);
    if (!it) throw new Error('That clip is no longer in the review list.');
    const sibs = rv.items.filter(i => i.job_id === it.job_id).sort((a, b) => a.filename.localeCompare(b.filename, undefined, { numeric: true }));
    const up = it.upload || {};
    const state = it.status === 'rejected' ? 'discarded' : it.status === 'pending' ? 'review' : sendState(up) || 'review';
    const save = (text) => postJSON(`/api/review/${encodeURIComponent(id)}/caption`, { caption: text });
    return {
      typeName: 'Streamer clips', title: itemTitle(it), state,
      message: state === 'review' && it.status === 'approved' ? up.message : up.message || '',
      src: `/api/media/${it.job_id}/${encodeURIComponent(it.filename)}`,
      download: `/api/download/${it.job_id}/${encodeURIComponent(it.filename)}`,
      siblings: sibs.length > 1 ? sibs.map((s, i) => ({ label: `Clip ${i + 1}`, href: itemHref(s.id), current: s.id === id })) : null,
      ai: !!it.ai_generated,
      facts: [['From', it.source_url ? h('a', { href: it.source_url, target: '_blank', rel: 'noopener', text: it.source_label || 'YouTube' }) : it.source_label],
        it.ranking != null ? ['Hook strength', `${it.ranking}% of the best clip from this video`] : null, ['Made', when(it.created)]].filter(Boolean),
      caption: it.caption || '',
      saveCaption: save,
      revise: async (request) => (await postJSON(`/api/caption/${it.job_id}/${encodeURIComponent(it.filename)}`, { message: request })).caption,
      accountKind: 'review',
      async send(account, text) {
        await save(text);
        const path = it.status === 'pending' || it.status === 'rejected' ? 'approve' : 'upload';
        const r = await postJSON(`/api/review/${encodeURIComponent(id)}/${path}`, { account });
        if (!r.upload_started && (r.upload || {}).state === 'not_connected') throw new Error('No TikTok account is connected. Connect one in Settings, then send again.');
      },
      discard: it.status === 'pending' ? () => postJSON(`/api/review/${encodeURIComponent(id)}/reject`) : null,
      makeAgain() { prefill.set('clips', { url: it.source_url }); return '#/generate/clips'; },
    };
  }

  registerType({ id: 'clips', name: 'Streamer clips', blurb: 'The best moments from a YouTube video, cut into vertical clips with captions.',
    art, setup, steps: STEPS, poll, cancel, list, review });
})();
