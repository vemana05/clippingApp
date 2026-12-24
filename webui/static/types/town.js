// "In this town" story videos (town/). Back end: town/web.py (/api/town/...).
// Your idea -> a free local-AI first draft in the story template -> you edit the lines and
// pick the storyboard from dropdowns (place, who, action, face) -> hear it -> quick preview ->
// full video -> send to drafts. Nothing slow starts until you press a button.
'use strict';
(function () {
  const T = '/api/town';
  const STEPS = ['Writing the story', 'Applying your notes', 'Drawing a preview', 'Drawing the full video'];
  let C = null;                                   // choices from the server (sections, places, actions...)
  const choices = async () => C || (C = await api(`${T}/choices`));
  HIDE_KEYS.town = 'clipping-discarded-town-v1';
  document.head.append(h('style', {}, `
    .tw-sec h3 { margin: 0 0 2px; }
    .tw-line { display: grid; gap: 8px; padding: 12px; border: 1px solid var(--seam); border-radius: 8px; background: var(--bg); }
    .tw-line textarea { width: 100%; font-size: 15px; }
    .tw-board { display: grid; grid-template-columns: minmax(150px,1.1fr) minmax(260px,2.2fr) minmax(150px,1.1fr) minmax(100px,.7fr) minmax(130px,.9fr) auto; gap: 10px; align-items: end; }
    @media (max-width: 900px) { .tw-board { grid-template-columns: 1fr 1fr; } }
    .tw-board label { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
    .tw-board select { width: 100%; min-width: 0; }
    .tw-who { display: flex; gap: 4px; flex-wrap: nowrap; }
    .tw-who select { flex: 1; }
    .tw-cast { display: flex; flex-wrap: wrap; gap: 10px 18px; }
    .tw-castrow { flex-direction: row; align-items: center; gap: 8px; }
    .tw-say { font-size: 16px; line-height: 1.45; }
    .tw-new { border-left: 3px solid #e7c76a; padding-left: 10px; }
    .tw-tag { font-size: 10px; font-weight: 700; letter-spacing: .08em; color: #e7c76a; }`));

  function art() {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 320 150'); s.setAttribute('aria-hidden', 'true');
    s.innerHTML = `<rect width="320" height="150" fill="#0b0a0c"/>
      <path d="M0 120h320v30H0z" fill="#19181b"/>
      <path d="M40 120V80l25-20 25 20v40zM210 120V70l30-24 30 24v50z" fill="#19181b" stroke="#45414a"/>
      <rect x="140" y="64" width="22" height="22" fill="#ece6da"/><rect x="138" y="86" width="26" height="22" fill="#6b665f"/>
      <rect x="140" y="108" width="9" height="12" fill="#2b292e"/><rect x="153" y="108" width="9" height="12" fill="#2b292e"/>
      <circle cx="270" cy="30" r="12" fill="#ece6da" opacity=".85"/><circle cx="276" cy="26" r="11" fill="#0b0a0c"/>`;
    return s;
  }

  // ---------------------------------------------------------------- setup
  function setup(box) {
    const idea = h('textarea', { id: 'twIdea', rows: '3', placeholder: 'e.g. In this town, everyone has four feet' });
    const notes = h('textarea', { id: 'twNotes', rows: '4', placeholder: 'Optional: anything you already know. Who tells it, the twist, the ending, jokes you want in it…' });
    let tone = 'creepy mystery';
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': 'Feel' });
    const setTone = (v) => { tone = v; seg.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); };
    for (const [v, l] of [['creepy mystery', 'Creepy mystery'], ['heartfelt twist', 'Heartfelt twist'], ['funny', 'Funny']])
      seg.append(h('button', { type: 'button', 'data-v': v, onclick: () => setTone(v) }, l));
    setTone(tone);
    const blank = h('input', { type: 'checkbox', id: 'twBlank' });
    box.append(
      h('label', { class: 'field' }, h('span', { text: 'Your idea' }), idea),
      h('label', { class: 'field' }, h('span', { text: 'What you already know (optional)' }), notes),
      h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Feel' }), seg),
      h('label', { class: 'switch' }, blank, h('span', { class: 'track' }), h('span', { text: 'Skip the AI draft, I’ll write it myself' })),
      h('p', { class: 'hint', text: 'You get a story template to edit (a free AI fills in a first draft in about a minute). You check every line and how it’s shown before anything is drawn.' }));
    return {
      async start() {
        if (!idea.value.trim()) throw new Error('Type your idea first');
        const r = await postJSON(`${T}/jobs`, { idea: idea.value.trim(), notes: notes.value.trim(), tone, blank: blank.checked });
        return `#/making/town/${r.job_id}`;
      },
    };
  }

  // --------------------------------------------------------------- making
  async function poll(id) {
    const j = await api(`${T}/jobs/${id}`);
    const st = j.status || {}, s = j.story || {};
    const out = { title: s.title || s.idea || 'In this town', detail: st.stage, notes: [],
      elapsed: st.started ? Date.now() / 1000 - st.started : null };
    switch (st.state) {
      case 'drafting': return { ...out, state: 'running', step: /^Applying/.test(st.stage || '') ? 1 : 0, canCancel: true };
      case 'rendering': return { ...out, state: 'running', step: st.quality === 'final' ? 3 : 2, canCancel: true };
      case 'story': case 'previewed': return { ...out, state: 'needs', step: 2 };
      case 'done': return { ...out, state: 'done', next: `#/review/town/${id}` };
      case 'cancelled': return { ...out, state: 'cancelled', resume: `#/making/town/${id}/edit` };
      default: return { ...out, state: 'failed', error: st.error || 'It stopped unexpectedly.', resume: `#/making/town/${id}/edit`, retry: () => '#/generate/town' };
    }
  }
  const cancel = (id) => postJSON(`${T}/jobs/${id}/cancel`);

  // The story editor: template sections with editable lines, each with its storyboard dropdowns.
  async function needs(box, id, onRender) {
    const [c, j] = await Promise.all([choices(), api(`${T}/jobs/${id}`)]);
    const st = j.status || {};
    const story = j.story || {};
    const lines = (story.lines || []).map(l => ({ ...l, who: [...(l.who || ['me'])] }));
    const cast = { ...(story.cast || {}) };
    const title = h('input', { type: 'text', id: 'twTitle', value: story.title || '', maxlength: '90' });
    const caption = h('input', { type: 'text', id: 'twCaption', value: story.caption || '', maxlength: '150', placeholder: 'TikTok caption (the title is used if empty)' });
    const castBox = h('div', { class: 'tw-cast' });
    const secBox = h('div', { class: 'stack', style: 'gap:22px' });
    const sel = (opts, val, label, onch) => {
      const s = h('select', { 'aria-label': label }, opts.map(([v, t]) => h('option', { value: v, text: t })));
      s.value = val; s.addEventListener('change', () => onch(s.value)); return s;
    };
    const roleOpts = Object.keys(c.roles).map(r => [r, r]);
    function paintCast() {
      const used = [...new Set(lines.flatMap(l => l.who))];
      for (const r of used) if (!cast[r]) cast[r] = c.roles[r] || 'red';
      castBox.replaceChildren(...used.map(r => h('label', { class: 'field tw-castrow' }, h('span', { text: r === 'me' ? 'me (narrator)' : r }),
        sel(c.avatars.map(a => [a, a]), cast[r], `Character for ${r}`, v => { cast[r] = v; }))));
    }
    function paint() {
      secBox.replaceChildren(...c.sections.map(sec => {
        const mine = lines.map((l, i) => [l, i]).filter(([l]) => l.section === sec.id);
        return h('div', { class: 'panel panel-pad stack tw-sec' },
          h('div', {}, h('h3', { text: sec.name }), h('p', { class: 'hint', text: sec.hint + (sec.joke ? ' 😂 Joke spot.' : '') })),
          ...mine.map(([l, i], k) => {
            const text = h('textarea', { rows: '2', 'aria-label': `${sec.name} line ${k + 1}`, value: l.text });
            text.value = l.text;
            text.addEventListener('input', () => { l.text = text.value; });
            const who = [0, 1, 2].map(n => sel([['', n === 0 ? 'me' : '-'], ...roleOpts].filter(([v]) => n > 0 || v !== ''), l.who[n] || (n === 0 ? 'me' : ''),
              `Person ${n + 1}`, v => { l.who[n] = v; l.who = l.who.filter(Boolean); paintCast(); }));
            const mv = (d) => { const a = lines.indexOf(l), b = a + d; if (b < 0 || b >= lines.length || lines[b].section !== l.section) return; [lines[a], lines[b]] = [lines[b], lines[a]]; paint(); };
            return h('div', { class: 'tw-line' }, text,
              h('div', { class: 'tw-board' },
                h('label', {}, h('span', { class: 'hint', text: 'Where' }), sel(Object.entries(c.places), l.place, 'Where', v => { l.place = v; })),
                h('label', {}, h('span', { class: 'hint', text: 'Who (first one acts)' }), h('div', { class: 'tw-who' }, ...who)),
                h('label', {}, h('span', { class: 'hint', text: 'Does' }), sel(Object.entries(c.actions), l.action, 'Action', v => { l.action = v; })),
                h('label', {}, h('span', { class: 'hint', text: 'Face' }), sel(c.faces.map(f => [f, f]), l.face, 'Face', v => { l.face = v; })),
                h('label', {}, h('span', { class: 'hint', text: 'Pacing' }), sel(Object.entries(c.moods || { normal: 'Normal' }), l.mood || 'normal', 'Pacing', v => { l.mood = v; })),
                h('div', { class: 'row', style: 'gap:4px;align-self:end' },
                  h('button', { class: 'icon-btn', title: 'Up', 'aria-label': 'Move up', onclick: () => mv(-1) }, icon('up')),
                  h('button', { class: 'icon-btn', title: 'Down', 'aria-label': 'Move down', onclick: () => mv(1) }, icon('down')),
                  h('button', { class: 'icon-btn', title: 'Remove line', 'aria-label': 'Remove line', onclick: () => { lines.splice(lines.indexOf(l), 1); paint(); } }, '✕'))));
          }),
          h('div', {}, h('button', { type: 'button', class: 'quiet', onclick: () => {
            const last = mine.length ? mine[mine.length - 1][0] : null;
            const at = last ? lines.indexOf(last) + 1 : lines.length;
            lines.splice(at, 0, { section: sec.id, text: '', place: last ? last.place : 'street', who: last ? [...last.who] : ['me'], action: 'stand', face: 'neutral' });
            paint();
          } }, '+ Add a line')));
      }));
      paintCast();
    }
    paint();
    const body = () => ({ title: title.value, caption: caption.value, lines: lines.filter(l => l.text.trim()), cast });
    const save = () => postJSON(`${T}/jobs/${id}/story`, body());
    const player = h('audio', { controls: true, hidden: true, style: 'width:100%' });
    const listen = h('button', { onclick: (e) => busy(e.currentTarget, async () => {
      await save();
      const r = await postJSON(`${T}/jobs/${id}/listen`, { lines: body().lines });
      player.src = r.url; player.hidden = false; player.play().catch(() => {});
    }) }, '▶ Read it to me');
    const secs = lines.reduce((n, l) => n + (l.text.trim() ? l.text.trim().split(/\s+/).length : 0), 0) / 2.6;
    const full = Math.ceil(secs * 27 / 600) * 10;      // measured on this Mac: preview ~5.5x, full ~27x the story
    const est = { prev: Math.max(3, Math.ceil(secs * 5.5 / 60)),
                  full: full >= 60 ? `${Math.floor(full / 60)} hr${full % 60 ? ' ' + (full % 60) + ' min' : ''}` : `${Math.max(20, full)} min` };
    const preview = h('button', { class: j.preview ? '' : 'primary big', onclick: (e) => busy(e.currentTarget, async () => {
      await save(); await postJSON(`${T}/jobs/${id}/render`, { quality: 'preview' }); onRender();
    }) }, j.preview ? 'Make a new preview' : `Make a preview (about ${est.prev} min)`);
    // Main view: the video (if any), the story as plain text, and a box for your notes in your own words.
    // The detailed editor only opens with "Edit it myself".
    const vid = j.video ? 'video.mp4' : j.preview ? 'preview.mp4' : null;
    const stale = !!st.story_newer;            // notes were applied after this preview was drawn
    const changed = new Set(stale ? (story.changed_lines || []) : []);
    const probs = (st.problems || []);
    const c2 = c;
    const board = (l) => `📍 ${c2.places[l.place] || l.place} · ${l.who.join(', ')} · ${c2.actions[l.action] || l.action} · ${l.face}`
      + (l.mood && l.mood !== 'normal' ? ` · 🎙 ${(c2.moods || {})[l.mood] || l.mood}` : '');
    const readout = h('div', { class: 'panel panel-pad stack tw-read' },
      h('h3', { text: story.title || 'Your story' }),
      ...c.sections.map(sec => {
        const ls = lines.filter(l => l.section === sec.id && l.text.trim());
        if (!ls.length) return null;
        return h('div', { class: 'stack', style: 'gap:6px' }, h('div', { class: 'hint', text: sec.name.toUpperCase() }),
          ...ls.map(l => h('div', { class: changed.has(lines.indexOf(l)) ? 'tw-new' : '' },
            changed.has(lines.indexOf(l)) ? h('span', { class: 'tw-tag', text: 'NEW' }) : null,
            h('div', { class: 'tw-say', text: l.text }), h('div', { class: 'hint', text: board(l) }))));
      }),
      h('div', { class: 'row' }, listen), player);
    const note = h('textarea', { id: 'twNote', rows: '4', placeholder: vid
      ? 'Tell me what\'s wrong or what you want different, in your own words. E.g. "the mom should look angry when she says the rule", "the fall happens too early", "add a joke about…", "at 0:12 the screen is all purple".'
      : 'Tell me what to change, in your own words. E.g. "make the twist scarier", "add a joke about…", "the sister should be in the kitchen scene".' });
    const past = (story.feedback || []).slice().reverse().map(f => h('li', {},
      h('div', { text: f.text }), f.changed ? h('div', { class: 'hint', text: `Changed: ${f.changed}` }) : null));
    const fix = h('button', { class: 'primary', onclick: (e) => busy(e.currentTarget, async () => {
      if (!note.value.trim()) throw new Error('Type what you\'d like changed first');
      await postJSON(`${T}/jobs/${id}/feedback`, { text: note.value.trim(), preview: false }); onRender();
    }) }, 'Rewrite the story with my notes');
    const feedback = h('div', { class: 'panel panel-pad stack' },
      h('h3', { text: vid ? 'Not what you wanted?' : 'Want anything changed first?' }),
      h('p', { class: 'hint', text: 'Say how you feel about it and point out anything wrong. The free AI rewrites the story and scenes to match (about a minute). You read the new version first: nothing is drawn until you say so.' }),
      note, h('div', { class: 'row' }, fix),
      past.length ? h('details', { class: 'more' }, h('summary', {}, icon('chev'), `Your earlier notes (${past.length})`),
        h('div', { class: 'more-body' }, h('ul', { class: 'stack', style: 'gap:10px' }, past))) : null);
    const editor = h('div', { class: 'stack', hidden: true, style: 'gap:22px' },
      h('div', { class: 'step-head' }, h('h2', { text: 'Edit it myself' }),
        h('p', { class: 'hint', text: 'Change any line, add jokes, and pick how each line is shown. Then make a new preview.' })),
      h('label', { class: 'field' }, h('span', { text: 'Title' }), title),
      h('label', { class: 'field' }, h('span', { text: 'Caption' }), caption),
      h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Characters' }), castBox),
      secBox,
      h('div', { class: 'actions row' },
        h('button', { onclick: (e) => busy(e.currentTarget, async () => { await save(); toast('ok', 'Saved.'); }) }, 'Save'), preview));
    const editBtn = h('button', { class: 'quiet', onclick: () => { editor.hidden = !editor.hidden; editBtn.textContent = editor.hidden ? '✎ Edit it myself' : 'Hide the editor'; if (!editor.hidden) editor.scrollIntoView({ behavior: 'smooth' }); } }, '✎ Edit it myself');
    const main = [];
    if (vid) {
      main.push(h('div', { class: 'panel panel-pad stack' },
        h('h3', { text: j.video ? 'Your video' : 'Preview' }),
        h('video', { src: `${T}/media/${id}/${vid}?t=${Date.now()}`, controls: true, style: 'max-height:560px;align-self:flex-start;border-radius:8px;background:#000' }),
        probs.length && !j.video ? h('details', { class: 'more' }, h('summary', {}, icon('chev'), `The checker noticed ${probs.length} small thing${probs.length > 1 ? 's' : ''}`),
          h('div', { class: 'more-body' }, h('ul', {}, probs.map(p => h('li', { class: 'hint', text: p }))))) : null,
        j.video ? h('div', { class: 'row' }, h('a', { class: 'btn primary', href: `#/review/town/${id}` }, 'Go to send to drafts'))
          : stale ? h('p', { class: 'hint', text: 'This preview is the old version. Draw a new preview below to see your changes.' })
          : h('div', { class: 'actions row' },
            h('button', { class: 'primary big', onclick: (e) => busy(e.currentTarget, async () => {
              await postJSON(`${T}/jobs/${id}/render`, { quality: 'final' }); onRender();
            }) }, `Looks good: make the full video (about ${est.full})`))));
    }
    const makePrev = (vid && !stale) ? null : h('div', { class: 'stack' },
      stale ? h('p', { class: 'hint', text: 'Your notes were applied: the new lines are marked NEW. Read it (or "Read it to me"). If you like it, draw it. If not, add another note.' }) : null,
      h('div', { class: 'actions row' }, h('button', { class: 'primary big', onclick: (e) => busy(e.currentTarget, async () => {
        await postJSON(`${T}/jobs/${id}/render`, { quality: 'preview' }); onRender();
      }) }, stale ? `Looks good: draw a new preview (about ${est.prev} min)` : `Looks good: make a preview (about ${est.prev} min)`)));
    box.append(
      h('div', { class: 'step-head' }, h('h1', { text: stale ? 'Your new story' : j.video ? 'Your video' : vid ? 'Check the preview' : 'Your story' }),
        h('p', { text: vid ? 'Watch it. If it’s not right, tell me what to change below.' : 'Read or listen to it first. Change anything with a note, then make a preview.' })),
      h('div', { class: 'form', style: 'max-width:none' }, ...(stale ? [readout, makePrev, feedback, ...main] : [...main, readout, makePrev, feedback]),
        h('div', {}, editBtn), editor));
  }

  // ----------------------------------------------------------------- home
  async function list(get) {
    const d = await get(`${T}/jobs`);
    return (d.jobs || []).map(j => {
      const m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)/.exec(j.id);
      const base = { type: 'town', id: j.id, title: j.title || 'In this town', when: m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6]).getTime() : 0 };
      const gone = hidden.has('town', j.id);
      if (j.state === 'drafting' || j.state === 'rendering') return { ...base, state: 'making', href: `#/making/town/${j.id}`, sub: j.state === 'drafting' ? 'Writing a draft' : 'Drawing' };
      if (j.state === 'done') {
        const s = sendState({ state: j.sent });
        return { ...base, state: gone ? 'discarded' : s === 'sent' ? 'sent' : s === 'sending' ? 'sending' : 'review', href: `#/review/town/${j.id}`,
          sub: 'Ready', thumb: { video: `${T}/media/${j.id}/video.mp4` } };
      }
      if (j.state === 'story' || j.state === 'previewed') return { ...base, state: gone ? 'discarded' : 'needs', href: `#/making/town/${j.id}`, sub: j.state === 'story' ? 'Edit the story' : 'Check the preview' };
      return { ...base, state: gone ? 'discarded' : j.state === 'cancelled' ? 'cancelled' : 'failed', href: `#/making/town/${j.id}`, sub: 'Stopped before it finished' };
    });
  }

  // --------------------------------------------------------------- review
  async function review([id]) {
    const j = await api(`${T}/jobs/${id}`);
    if (!j.video) throw new Error('This video hasn’t been drawn yet.');
    const s = j.story || {};
    const isHidden = hidden.has('town', id);
    const state = isHidden ? 'discarded' : sendState(s.send) || 'review';
    const save = (t) => postJSON(`${T}/jobs/${id}/story`, { caption: t });
    return {
      typeName: 'In this town', title: s.title || s.idea, state, message: (s.send || {}).message || '',
      src: `${T}/media/${id}/video.mp4`, download: `${T}/media/${id}/video.mp4?dl=1`,
      ai: true, facts: [['Lines', String((s.lines || []).length)], ['Idea', s.idea || '']],
      caption: s.caption || s.title || '', saveCaption: save, accountKind: 'town',
      async send(account, t) { await save(t); await postJSON(`${T}/jobs/${id}/send`, { account }); },
      discard: isHidden ? null : async () => hidden.set('town', id, true),
      restore: isHidden ? async () => hidden.set('town', id, false) : null,
      makeAgain: () => `#/making/town/${id}/edit`, makeAgainLabel: 'Change the story',
    };
  }

  registerType({ id: 'town', name: 'In this town', blurb: 'Roblox-style story videos: your idea, a story template you edit, a storyboard you pick.',
    art, setup, steps: STEPS, poll, cancel, needs, list, review });
})();
