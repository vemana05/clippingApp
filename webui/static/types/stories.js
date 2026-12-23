// Horror stories: Guy's videotypes/reddit_story, served under /stories
// (generate, status, recent, board, illustrations, find, sample). Captions and
// sending to TikTok go through webui/server.py (/api/stories).
'use strict';
(function () {
  const STEPS = ['Writing and recording the story', 'Planning the scenes', 'Making the pictures', 'Rendering'];
  // Stage messages come from videotypes/reddit_story (log(...) calls).
  const phase = (s) => /Rendering|Checking audio/.test(s) ? 3 : /Drawing|ComfyUI|Redrawing|Animating/.test(s) ? 2
    : /Finding story beats|Section|storyboard|Planning/i.test(s) ? 1 : 0;
  const VOICES = ['Onyx', 'Michael', 'Blend', 'George', 'Lewis', 'Fable', 'DanielUK', 'Fenrir', 'Ryan', 'Samantha', 'Daniel'];
  const voiceName = (n) => n === 'Michael' ? 'Michael (smooth US English)' : n === 'Blend' ? 'Blend (George + Onyx)' : n === 'DanielUK' ? 'Daniel (UK)' : n;
  const SUBS = ['nosleep', 'LetsNotMeet', 'Glitch_in_the_Matrix', 'creepyencounters'];
  const XS = { 'X-Story': '1' };
  const defaults = () => local.get('clipping-voice-default', { voice: 'Onyx', level: '2' });

  function art() {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', '0 0 320 150'); s.setAttribute('aria-hidden', 'true');
    s.innerHTML = `<rect width="320" height="150" fill="#0b0a0c"/>
      <path d="M0 118h320v32H0z" fill="#19181b"/>
      <rect x="128" y="40" width="64" height="88" fill="#19181b" stroke="#45414a"/>
      <rect x="136" y="48" width="48" height="80" fill="#0b0a0c"/>
      <path d="M150 128V66q10-12 20 0v62" fill="#ece6da" opacity=".08"/>
      <circle cx="166" cy="98" r="2.2" fill="#ece6da"/><circle cx="174" cy="98" r="2.2" fill="#ece6da"/>
      <path d="M184 48l-3 80" stroke="#2b292e" stroke-width="2"/>
      <circle cx="262" cy="34" r="14" fill="#ece6da" opacity=".85"/><circle cx="268" cy="30" r="13" fill="#0b0a0c"/>
      <path d="M40 118l14-40 12 40M78 118l10-26 10 26" fill="#141316"/>`;
    return s;
  }

  // ---------------------------------------------------------------- setup
  function setup(box) {
    let source = 'original', redditId = '';
    const d = defaults();
    const story = h('textarea', { id: 'storyText', rows: '9', maxlength: '12000', placeholder: 'Paste a story you have permission to use. It is read exactly as written.' });
    const sub = h('input', { type: 'text', id: 'storySub', value: 'nosleep', list: 'storySubs', 'aria-label': 'Subreddit' });
    const found = h('div', { class: 'found' });
    const findBtn = h('button', { type: 'button', onclick: (e) => busy(e.currentTarget, async () => {
      found.replaceChildren(h('p', { class: 'hint', text: 'Checking Reddit…' }));
      const f = new FormData(); f.append('sub', sub.value.trim().replace(/^r\//, ''));
      const r = await postForm('/stories/find', f, XS).catch(e => { found.replaceChildren(); throw e; });
      found.replaceChildren(...(r.items || []).map(it => h('button', { type: 'button', 'aria-pressed': 'false', onclick: (ev) => {
        found.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', 'false'));
        ev.currentTarget.setAttribute('aria-pressed', 'true');
        story.value = it.story; redditId = it.id;
      } }, it.title)));
      if (!(r.items || []).length) found.append(h('p', { class: 'hint', text: 'No usable stories there today. Try another subreddit, or paste one.' }));
    }) }, 'Find stories');
    const style = h('div', { class: 'seg', role: 'group', 'aria-label': 'Style' });
    let styleVal = 'mystery';
    const setStyle = (v) => { styleVal = v; style.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v))); };
    style.append(h('button', { type: 'button', 'data-v': 'mystery', onclick: () => setStyle('mystery') }, 'Illustrated'),
      h('button', { type: 'button', 'data-v': 'classic', onclick: () => setStyle('classic') }, 'Gameplay'));
    setStyle('mystery');
    const voice = h('select', { id: 'storyVoice' }, VOICES.map(n => h('option', { value: n, text: voiceName(n) })));
    voice.value = d.voice;
    const level = h('select', { id: 'storyLevel' }, h('option', { value: '0', text: 'Natural' }), h('option', { value: '1', text: 'Subtle suspense' }), h('option', { value: '2', text: 'Deep horror' }));
    level.value = d.level;
    const bg = h('input', { type: 'file', id: 'storyBg', accept: 'video/*' });

    const redditBox = h('div', { class: 'stack' },
      h('label', { class: 'field' }, h('span', { text: 'Subreddit' }), h('div', { class: 'row' }, h('div', { class: 'grow' }, sub), findBtn),
        h('datalist', { id: 'storySubs' }, SUBS.map(s => h('option', { value: s }))),
        h('span', { class: 'hint', text: 'Up to three checks a day. Only use stories you have permission to adapt.' })),
      found);
    const textBox = h('label', { class: 'field' }, h('span', { text: 'Story' }), story);
    const styleBox = h('div', { class: 'stack' },
      h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Style' }), style,
        h('span', { class: 'hint', text: 'Illustrated draws one picture per scene. Gameplay puts the captions over a background video.' })),
      h('label', { class: 'field' }, h('span', { text: 'Voice' }), voice),
      h('details', { class: 'more' }, h('summary', {}, icon('chev'), 'More options'),
        h('div', { class: 'more-body' },
          h('label', { class: 'field' }, h('span', { text: 'Voice effect' }), level),
          h('label', { class: 'field' }, h('span', { text: 'Background video (optional)' }), bg,
            h('span', { class: 'hint', text: 'Replaces the pictures. Leave empty to draw them.' })),
          h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Compare voices' }), samples(() => level.value, voice)))));
    const origNote = h('p', { class: 'hint', text: 'A new story the app writes itself, with cartoon pictures and the Onyx voice. No settings needed.' });
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': 'Story source' });
    const setSource = (s) => {
      source = s;
      seg.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.s === s)));
      origNote.hidden = s !== 'original'; redditBox.hidden = s !== 'reddit'; textBox.hidden = s === 'original'; styleBox.hidden = s === 'original';
      textBox.querySelector('span').textContent = s === 'reddit' ? 'Story (pick one above, then edit if you like)' : 'Story';
    };
    seg.append(h('button', { type: 'button', 'data-s': 'original', onclick: () => setSource('original') }, 'Original'),
      h('button', { type: 'button', 'data-s': 'reddit', onclick: () => setSource('reddit') }, 'From Reddit'),
      h('button', { type: 'button', 'data-s': 'text', onclick: () => setSource('text') }, 'My own text'));
    setSource('original');
    const status = h('div');
    api('/api/stories').then(s => { if (!s.available) status.replaceChildren(h('div', { class: 'notice err', text: s.error || "Horror stories aren't available in this copy of the app." })); }).catch(() => {});

    box.append(status, h('div', { class: 'field' }, h('span', { class: 'field-label', text: 'Story' }), seg), origNote, redditBox, textBox, styleBox);
    return {
      async start() {
        const f = new FormData();
        if (source === 'original') f.append('original', '1');
        else {
          if (!story.value.trim()) throw new Error(source === 'reddit' ? 'Find a story and pick one first.' : 'Paste a story first.');
          f.append('story', story.value); f.append('style', styleVal); f.append('voice', voice.value); f.append('level', level.value);
          if (source === 'reddit' && redditId) f.append('source', redditId);
          if (bg.files[0]) f.append('video', bg.files[0]);
        }
        let r;
        try { r = await postForm('/stories/generate', f, XS); }
        catch (e) { throw new Error(e.status === 409 ? 'Another story is being made. Wait for it to finish.' : e.status === 413 ? 'Choose a background video smaller than 2 GB.' : e.message); }
        try { sessionStorage.setItem('story-start-' + r.id, String(Date.now())); } catch (e) {}
        return `#/making/stories/${r.id}`;
      },
    };
  }

  // Voice samples: the same lines in every voice.
  function samples(level, voiceSel) {
    const box = h('div', { class: 'stack', style: 'gap:6px' });
    const paint = () => box.replaceChildren(...VOICES.map(n => h('div', { class: 'row', style: 'flex-wrap:nowrap' },
      h('button', { type: 'button', style: 'min-width:120px', onclick: () => { if (voiceSel) { voiceSel.value = n; voiceSel.dispatchEvent(new Event('change')); } } }, n === 'DanielUK' ? 'Daniel UK' : voiceName(n).split(' (')[0]),
      h('audio', { controls: true, preload: 'none', src: `/stories/sample/${n}/${level() === '2' ? 2 : 0}`, style: 'height:34px;flex:1' }))));
    paint();
    box.addEventListener('play', (e) => box.querySelectorAll('audio').forEach(a => { if (a !== e.target) a.pause(); }), true);
    return box;
  }

  // --------------------------------------------------------------- making
  async function poll(id) {
    let started = Number(sessionStorage.getItem('story-start-' + id) || 0);
    if (!started) { started = Date.now(); try { sessionStorage.setItem('story-start-' + id, String(started)); } catch (e) {} }
    const out = { title: 'Horror story', elapsed: (Date.now() - started) / 1000 };
    let s;
    try { s = await api(`/stories/status/${id}`); }
    catch (e) {
      if (e.status === 404) return { ...out, state: 'failed', error: 'This render was interrupted (the app may have restarted). Check Home for the video, or make it again.', retry: () => '#/generate/stories' };
      throw e;
    }
    if (s.error) return { ...out, state: 'failed', error: s.error, retry: () => '#/generate/stories' };
    if (s.video) return { ...out, state: 'done', next: `#/review/stories/${id}` };
    const ph = phase(s.stage || ''), of = /(\d+) of (\d+)/.exec(s.stage || '');
    return { ...out, state: 'running', step: ph, detail: s.stage, canCancel: false,
      fraction: (ph + (of ? (+of[1] - 1) / +of[2] : 0.3)) / 4,
      cancelNote: 'Stories can’t be stopped once started yet.' };
  }

  // ----------------------------------------------------------------- home
  async function list(get) {
    let rec, meta;
    try { [rec, meta] = await Promise.all([get('/stories/recent'), get('/api/stories')]); }
    catch (e) { return []; }
    const out = [];
    if (rec.active) out.push({ type: 'stories', id: rec.active, state: 'making', when: Date.now(), href: `#/making/stories/${rec.active}`, title: 'Horror story', sub: 'Being made' });
    for (const v of rec.videos || []) {
      const m = (meta.stories || {})[v.key] || {};
      const state = hidden.has('stories', v.key) ? 'discarded' : sendState(m.send) || 'review';
      out.push({ type: 'stories', id: v.key, state, when: toMs(v.time), href: `#/review/stories/${v.key}`, title: v.title,
        sub: [clock(v.seconds), v.scenes ? `${v.scenes} scenes` : ''].filter(Boolean).join(' · '),
        thumb: v.scenes ? { img: `/stories/illustrations/${v.key}/0` } : { video: `/stories/video/${v.key}` },
        note: state === 'failed' ? m.send.message : null });
    }
    return out;
  }

  // --------------------------------------------------------------- review
  async function review([key]) {
    const [rec, meta] = await Promise.all([api('/stories/recent'), api('/api/stories')]);
    const v = (rec.videos || []).find(x => x.key === key) || { key, title: 'Horror story', scenes: 0 };
    const m = (meta.stories || {})[key] || {};
    const isHidden = hidden.has('stories', key);
    const state = isHidden ? 'discarded' : sendState(m.send) || 'review';
    // New stories have no caption yet: start from the title and horror tags.
    const text = m.caption || (m.hashtags || []).length ? joinTags(m.caption || '', m.hashtags) : joinTags(v.title || '', ['horror', 'scarystories', 'creepy', 'fyp']);
    const save = (t) => { const s = splitTags(t); return postJSON(`/api/stories/${key}/caption`, s); };
    return {
      typeName: 'Horror story', title: v.title, state, message: (m.send || {}).message || '',
      src: `/stories/video/${key}`, download: `/stories/video/${key}`, downloadName: 'horror-story.mp4',
      ai: true,
      facts: [v.seconds ? ['Length', clock(v.seconds)] : null, v.scenes ? ['Scenes', String(v.scenes)] : null, v.time ? ['Made', when(v.time)] : null].filter(Boolean),
      caption: text, saveCaption: save, accountKind: 'stories',
      async send(account, t) { const s = splitTags(t); await postJSON(`/api/stories/${key}/send`, { account, ...s }); },
      discard: isHidden ? null : async () => hidden.set('stories', key, true),
      restore: isHidden ? async () => hidden.set('stories', key, false) : null,
      makeAgain: () => '#/generate/stories',
      extra: v.scenes ? (box) => fixScenes(box, key) : null,
    };
  }

  // "Fix scenes": change a picture's description and redraw just those scenes.
  function fixScenes(box, key) {
    const body = h('div', { class: 'more-body' }, h('p', { class: 'hint', text: 'Loading scenes…' }));
    box.append(h('details', { class: 'more' }, h('summary', {}, icon('chev'), 'Fix scenes'), body));
    api(`/stories/board/${key}`).then(board => {
      const rows = (board.shots || []).map((shot, i) => {
        const area = h('textarea', { rows: '2', maxlength: '600', 'aria-label': `Scene ${i + 1} picture description` });
        area.value = area.defaultValue = shot.picture || '';
        return { i, area, el: h('div', { class: 'scene' },
          h('a', { href: `/stories/illustrations/${key}/${i}`, target: '_blank', rel: 'noopener' }, h('img', { src: `/stories/illustrations/${key}/${i}`, alt: `Scene ${i + 1}`, loading: 'lazy' })),
          h('div', { class: 'stack', style: 'gap:6px' }, h('div', { class: 'small' }, h('b', { text: `Scene ${i + 1}` }), h('span', { class: 'mut', text: ` · ${clock(shot.start_frame / board.fps)}` })),
            h('p', { class: 'small mut', text: shot.narration || '' }), area)) };
      });
      const redo = h('button', { type: 'button', onclick: (e) => busy(e.currentTarget, async () => {
        const changed = rows.filter(r => r.area.value.trim() && r.area.value !== r.area.defaultValue);
        if (!changed.length) throw new Error('Change the description of at least one scene first.');
        const f = new FormData(); f.append('revise', key);
        changed.forEach(r => f.append(`shot_${r.i}`, r.area.value.trim()));
        const r = await postForm('/stories/generate', f, XS);
        try { sessionStorage.setItem('story-start-' + r.id, String(Date.now())); } catch (e2) {}
        go(`#/making/stories/${r.id}`);
      }) }, icon('redo'), 'Redraw changed scenes');
      body.replaceChildren(h('p', { class: 'hint', text: 'Compare each picture with the words spoken over it. Rewrite the description of any you want redrawn. The original video is kept.' }),
        h('div', { class: 'scenes' }, rows.map(r => r.el)), h('div', {}, redo));
    }).catch(e => body.replaceChildren(h('p', { class: 'hint', text: `Couldn't load the scenes: ${e.message}` })));
  }

  registerType({ id: 'stories', name: 'Horror story', blurb: 'A narrated scary story with illustrated scenes or gameplay, and captions.',
    art, setup, steps: STEPS, poll, list, review, samples, VOICES, voiceName });
})();
