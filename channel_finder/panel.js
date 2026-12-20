// Channel finder panel, shown at the top of the Automation tab.
// Loaded by webui/index.html with one <script> tag; it fills <div id="channelFinder">.
// Text from YouTube (titles, channel names) is always inserted with textContent.
(function () {
  const root = document.getElementById('channelFinder');
  if (!root) return;

  const h = (tag, props = {}, kids = []) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (v == null || v === false) continue;
      if (k === 'class') n.className = v; else if (k === 'text') n.textContent = v;
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
      else if (k === 'checked' || k === 'value' || k === 'disabled') n[k] = v; else n.setAttribute(k, v);
    }
    for (const c of [].concat(kids)) if (c != null && c !== false) n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    return n;
  };
  async function call(path, body) {
    const opts = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
    const res = await fetch(path, opts);
    let data = {}; try { data = await res.json(); } catch (e) {}
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    return data;
  }
  const when = (iso) => { if (!iso) return '-'; const d = new Date(iso); return isNaN(d) ? iso : d.toLocaleString([], { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); };
  const num = (n) => n == null ? '-' : Number(n).toLocaleString(undefined, { maximumFractionDigits: 0 });
  const mins = (s) => s ? `${Math.round(s / 60)} min` : '-';
  const age = (hrs) => hrs == null ? '-' : hrs < 48 ? `${Math.round(hrs)}h ago` : `${Math.round(hrs / 24)}d ago`;
  const say = (kind, text) => { msg.innerHTML = ''; if (text) msg.appendChild(h('div', { class: `notice ${kind}`, text })); };
  const TRIGGERS = { manual: 'Check now button', scheduled: 'daily check', 'catch-up': 'catch-up check (the app was closed at check time)', retry: 'retry after a failed check' };

  // ------------------------------------------------------------ skeleton
  root.innerHTML = `
    <div class="card">
      <div class="row" style="align-items:center;justify-content:space-between;margin-bottom:6px;">
        <h2 style="margin:0;">Channel finder</h2>
        <button id="cfCheckBtn">Check now</button>
      </div>
      <div class="meta">Checks your channels for new videos, picks the most promising, and clips them one at a time. Clips go to Review; nothing is sent to TikTok until you approve it.</div>
      <div id="cfMsg" style="margin-top:10px;"></div>
      <dl class="kv">
        <dt>Last check</dt><dd id="cfLast">-</dd>
        <dt>Result</dt><dd id="cfResult">-</dd>
        <dt>Next check</dt><dd id="cfNext">-</dd>
        <dt>Picked today</dt><dd id="cfToday">-</dd>
      </dl>
      <div id="cfErrors" style="margin-top:10px;"></div>
      <details style="margin-top:14px;"><summary class="meta" style="cursor:pointer;">Settings</summary>
        <div class="row" style="align-items:center;gap:18px;margin-top:12px;flex-wrap:wrap;font-size:14px;">
          <label class="switch"><input type="checkbox" id="cfDailyOn"><span class="track"></span><span>Check every day at</span></label>
          <input type="time" id="cfTime" style="width:120px;flex:none;padding:8px 10px;">
        </div>
        <div class="row" style="align-items:center;gap:18px;margin-top:12px;flex-wrap:wrap;font-size:14px;">
          <label>Look back <input type="number" id="cfLookback" min="1" max="14" style="width:64px;flex:none;padding:7px 8px;"> days</label>
          <label>Skip videos under <input type="number" id="cfMin" min="1" max="120" style="width:64px;flex:none;padding:7px 8px;"> min</label>
          <label>or over <input type="number" id="cfMax" min="0.5" max="12" step="0.5" style="width:64px;flex:none;padding:7px 8px;"> hours</label>
          <label>Pick <input type="number" id="cfPerDay" min="0" max="10" style="width:64px;flex:none;padding:7px 8px;"> videos per day</label>
          <button class="secondary" id="cfSaveBtn">Save settings</button>
        </div>
        <div class="meta" style="margin-top:8px;">Each picked video gives up to 5 clips. TikTok allows about 5 drafts a day per account, so 1-2 videos a day per account is plenty.</div>
      </details>
    </div>

    <div class="card">
      <h2>Channels to check</h2>
      <div class="table-scroll"><table id="cfChannels"><thead><tr><th>On</th><th>Nickname</th><th>Channel</th></tr></thead><tbody></tbody></table></div>
      <div class="empty" id="cfChannelsEmpty">No channels yet. Add one below.</div>
      <div class="row" style="margin-top:12px;">
        <input id="cfAddLink" type="text" placeholder="Channel link, e.g. https://www.youtube.com/@channel">
        <input id="cfAddNick" type="text" placeholder="Nickname (optional)" style="max-width:200px;">
        <button id="cfAddBtn">Add channel</button>
      </div>
      <div class="meta" style="margin-top:8px;">Adding a channel here also adds it to your approved list on the Sources tab. Only add channels you have permission to clip. Switching a channel off only stops the daily check; you can still clip it by hand.</div>
    </div>

    <div class="card">
      <h2>Picked videos</h2>
      <div class="table-scroll"><table id="cfQueue"><thead><tr><th>Video</th><th class="num">Score</th><th>Why it was picked</th><th>Status</th></tr></thead><tbody></tbody></table></div>
      <div class="empty" id="cfQueueEmpty">Nothing picked yet. Click "Check now".</div>
    </div>

    <div class="card">
      <details id="cfFoundBox"><summary style="cursor:pointer;"><h2 style="display:inline;">Everything the last check found</h2> <span class="meta" id="cfFoundCount"></span></summary>
        <div class="table-scroll" style="margin-top:12px;"><table id="cfFound"><thead><tr><th>Video</th><th class="num">Views</th><th class="num">Usual</th><th class="num">Length</th><th class="num">Posted</th><th class="num">Score</th><th>Result</th></tr></thead><tbody></tbody></table></div>
      </details>
      <details id="cfLogBox" style="margin-top:12px;"><summary style="cursor:pointer;"><h2 style="display:inline;">Log</h2> <span class="meta">every check and clip, newest first</span></summary>
        <div id="cfLog" class="meta" style="margin-top:10px;line-height:1.7;"></div>
      </details>
    </div>`;
  const $ = (id) => document.getElementById(id);
  const msg = $('cfMsg');
  let editingNick = false;

  // ------------------------------------------------------------- render
  function render(d) {
    const lc = d.last_check;
    $('cfCheckBtn').disabled = d.checking;
    $('cfCheckBtn').textContent = d.checking ? 'Checking...' : 'Check now';
    $('cfLast').textContent = d.checking ? 'Checking now...' : lc ? `${when(lc.at)} (${TRIGGERS[lc.trigger] || lc.trigger})` : 'Never';
    const res = $('cfResult'); res.innerHTML = '';
    if (lc) {
      if (lc.error) res.appendChild(h('span', { style: 'color:var(--err)', text: lc.error }));
      else {
        const found = (lc.found || []).length, picked = (lc.picked || []).length;
        res.textContent = `${lc.channels_checked} channel(s) checked, ${found} new video(s) found, ${lc.candidates || 0} worth clipping, ${picked} picked` +
          (picked === 0 && lc.candidates && !lc.room_before ? ' (today\'s limit already reached)' : '');
      }
    } else res.textContent = '-';
    $('cfNext').textContent = d.settings.daily_check_on ? when(d.next_check) : 'Daily check is off';
    $('cfToday').textContent = `${d.picked_today} of ${d.settings.videos_per_day} video(s)` + (d.busy ? ' · a clip job is running now' : '');
    const errs = $('cfErrors'); errs.innerHTML = '';
    ((lc && lc.errors) || []).forEach(e => errs.appendChild(h('div', { class: 'notice warn', text: `Couldn't check ${e.channel}: ${e.error}` })));

    const s = d.settings, focus = document.activeElement;
    if (!$('cfSaveBtn').closest('details').contains(focus)) {
      $('cfDailyOn').checked = s.daily_check_on; $('cfTime').value = s.daily_time;
      $('cfLookback').value = s.lookback_days; $('cfMin').value = s.min_minutes;
      $('cfMax').value = s.max_hours; $('cfPerDay').value = s.videos_per_day;
    }
    if (!editingNick) renderChannels(d.channels);
    renderQueue(d.queue);
    renderFound(lc);
  }

  function renderChannels(list) {
    const tb = $('cfChannels').querySelector('tbody'); tb.innerHTML = '';
    list.forEach(c => {
      const nick = h('input', { type: 'text', value: c.nickname, style: 'padding:6px 8px;font-size:13px;max-width:220px;',
        onfocus: () => { editingNick = true; },
        onblur: async () => { editingNick = false; if (nick.value.trim() === c.nickname) return;
          try { await call(`/api/finder/channels/${encodeURIComponent(c.channel_id)}`, { nickname: nick.value }); load(); } catch (e) { say('err', e.message); } },
        onkeydown: (ev) => { if (ev.key === 'Enter') nick.blur(); } });
      const sw = h('input', { type: 'checkbox', checked: c.enabled, onchange: async () => {
        try { await call(`/api/finder/channels/${encodeURIComponent(c.channel_id)}`, { enabled: sw.checked }); load(); } catch (e) { say('err', e.message); }
      } });
      tb.appendChild(h('tr', {}, [
        h('td', {}, [h('label', { class: 'switch' }, [sw, h('span', { class: 'track' })])]),
        h('td', {}, [nick]),
        h('td', {}, [h('a', { href: c.url, target: '_blank', rel: 'noopener', text: c.name }), h('div', { class: 'meta', text: c.handle })]),
      ]));
    });
    $('cfChannelsEmpty').hidden = list.length > 0;
  }

  function statusCell(q) {
    if (q.status === 'queued') return [h('span', { text: 'Waiting to clip' }), h('div', {}, [h('button', { class: 'secondary', text: 'Remove', style: 'margin-top:6px;padding:5px 10px;font-size:12px;',
      onclick: async () => { try { await call(`/api/finder/queue/${encodeURIComponent(q.video_id)}/remove`, {}); load(); } catch (e) { say('err', e.message); } } })])];
    if (q.status === 'clipping') return [h('b', { text: 'Clipping now...' }), h('div', { class: 'meta' }, ['Progress is on the ', h('a', { href: '#generate', text: 'Generate' }), ' tab'])];
    if (q.status === 'done') return [h('span', { style: 'color:var(--accent2)', text: `Done: ${q.clips} clip(s)` }), h('div', {}, [h('a', { href: '#review', text: 'Open Review' })])];
    if (q.status === 'failed') return [h('span', { style: 'color:var(--err)', text: 'Failed' }), h('div', { class: 'meta', text: (q.error || '').slice(-200) }),
      h('button', { class: 'secondary', text: 'Retry', style: 'margin-top:6px;padding:5px 10px;font-size:12px;',
        onclick: async () => { try { await call(`/api/finder/queue/${encodeURIComponent(q.video_id)}/retry`, {}); load(); } catch (e) { say('err', e.message); } } })];
    if (q.status === 'removed') return [h('span', { class: 'meta', text: 'Removed by you' })];
    return [h('span', { class: 'meta', text: `Skipped: ${q.error || ''}` })];
  }

  function renderQueue(list) {
    const tb = $('cfQueue').querySelector('tbody'); tb.innerHTML = '';
    list.forEach(q => tb.appendChild(h('tr', {}, [
      h('td', {}, [h('a', { href: q.url, target: '_blank', rel: 'noopener', text: q.title }),
        h('div', { class: 'meta', text: `${q.nickname || q.channel_name} · ${mins(q.duration)} · picked ${when(q.picked_at)}` })]),
      h('td', { class: 'num', text: String(Math.round(q.score)) }),
      h('td', { class: 'meta' }, (q.reasons || []).map(r => h('div', { text: r }))),
      h('td', {}, statusCell(q)),
    ])));
    $('cfQueueEmpty').hidden = list.length > 0;
  }

  function renderFound(lc) {
    const found = (lc && lc.found) || [];
    $('cfFoundCount').textContent = lc ? `${found.length} video(s)` + (lc.older_ignored ? `, plus ${lc.older_ignored} older ones ignored` : '') : '';
    const tb = $('cfFound').querySelector('tbody'); tb.innerHTML = '';
    found.forEach(f => {
      const color = f.result === 'picked' ? 'var(--accent2)' : f.result === 'not picked' ? 'var(--warn)' : 'var(--muted)';
      const label = f.result === 'picked' ? 'Picked' : f.result === 'not picked' ? `Not picked: ${f.reason}` : `Skipped: ${f.reason}`;
      tb.appendChild(h('tr', {}, [
        h('td', {}, [h('a', { href: f.url, target: '_blank', rel: 'noopener', text: f.title }), h('div', { class: 'meta', text: f.nickname || '' }),
          f.reasons ? h('div', { class: 'meta', style: 'margin-top:4px;' }, f.reasons.map(r => h('div', { text: '· ' + r }))) : null]),
        h('td', { class: 'num', text: num(f.views) }),
        h('td', { class: 'num', text: num(f.usual_views) }),
        h('td', { class: 'num', text: mins(f.duration) }),
        h('td', { class: 'num', text: age(f.age_hours) }),
        h('td', { class: 'num', text: f.score == null ? '-' : String(Math.round(f.score)) }),
        h('td', { style: `color:${color};font-size:13px;`, text: label }),
      ]));
    });
  }

  async function loadLog() {
    let d; try { d = await call('/api/finder/log'); } catch (e) { return; }
    const box = $('cfLog'); box.innerHTML = '';
    const line = (e) => {
      const t = when(e.at);
      if (e.event === 'check') return `${t} · Check (${TRIGGERS[e.trigger] || e.trigger}): ${e.ok ? '' : 'FAILED ' + (e.error || '') + ' '}${(e.found || []).length} found, ${(e.picked || []).length} picked` +
        ((e.picked || []).length ? `: ${e.picked.map(p => `"${p.title}" (${Math.round(p.score)})`).join(', ')}` : '') +
        ((e.errors || []).length ? ` · ${e.errors.length} channel error(s)` : '');
      if (e.event === 'clip_started') return `${t} · Started clipping "${e.title}"`;
      if (e.event === 'clip_done') return `${t} · Clipped "${e.title}": ${e.clips} clip(s) added to Review`;
      if (e.event === 'clip_failed') return `${t} · Clipping "${e.title}" failed: ${(e.error || '').slice(-160)}`;
      if (e.event === 'clip_skipped') return `${t} · Skipped "${e.title}": ${e.reason}`;
      if (e.event === 'removed') return `${t} · You removed "${e.title}" from the queue`;
      if (e.event === 'channel_added') return `${t} · Added channel ${e.nickname || e.name}`;
      return `${t} · ${e.event}`;
    };
    d.events.forEach(e => box.appendChild(h('div', { text: line(e) })));
    if (!d.events.length) box.textContent = 'Nothing yet.';
  }

  async function load() {
    try { render(await call('/api/finder')); } catch (e) { say('err', `Channel finder: ${e.message}`); }
    if ($('cfLogBox').open) loadLog();
  }

  // ------------------------------------------------------------ actions
  $('cfCheckBtn').addEventListener('click', async () => {
    say('', '');
    try { await call('/api/finder/check', {}); } catch (e) { say('err', e.message); }
    load();
  });
  $('cfSaveBtn').addEventListener('click', async () => {
    try {
      await call('/api/finder/settings', { daily_check_on: $('cfDailyOn').checked, daily_time: $('cfTime').value,
        lookback_days: $('cfLookback').value, min_minutes: $('cfMin').value, max_hours: $('cfMax').value, videos_per_day: $('cfPerDay').value });
      say('ok', 'Settings saved'); $('cfSaveBtn').blur(); load();
    } catch (e) { say('err', e.message); }
  });
  $('cfDailyOn').addEventListener('change', () => $('cfSaveBtn').click());
  $('cfAddBtn').addEventListener('click', async () => {
    const link = $('cfAddLink').value.trim(); if (!link) return;
    const b = $('cfAddBtn'); b.disabled = true; b.textContent = 'Looking up...';
    try {
      const c = await call('/api/finder/channels', { link, nickname: $('cfAddNick').value.trim() });
      say('ok', `Added ${c.name}`); $('cfAddLink').value = ''; $('cfAddNick').value = ''; load();
    } catch (e) { say('err', e.message); }
    finally { b.disabled = false; b.textContent = 'Add channel'; }
  });
  $('cfLogBox').addEventListener('toggle', () => { if ($('cfLogBox').open) loadLog(); });

  // Refresh while the Automation tab is open.
  const visible = () => { const tab = document.getElementById('tab-automation'); return tab && !tab.hidden; };
  window.addEventListener('hashchange', () => { if (visible()) load(); });
  document.querySelectorAll('nav button').forEach(b => b.addEventListener('click', () => setTimeout(() => { if (visible()) load(); }, 0)));
  setInterval(() => { if (visible() && !document.hidden) load(); }, 4000);
  load();
})();
