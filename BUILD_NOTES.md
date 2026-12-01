# Build notes: reliability + automation + TikTok drafts (2026-11-30)

Decisions, assumptions and findings from the autonomous build pass. Read
alongside `PROJECT_SUMMARY.md` (the "before" picture) and `README.md`.

## Git
- Work is on branch **`pipeline-automation`**, not `main`. Commit
  `00925a6` is the safety snapshot of the previously uncommitted hook
  rewrite. Merge with `git checkout main && git merge pipeline-automation`
  when happy, or roll back by checking out `00925a6`.

## Phase 1: reliability

### 1. Fail-safe batch
- `main()` catches each clip's exception separately (including a crashed
  worker process). A failed clip prints `=== Clip N/M FAILED: … ===` plus a
  machine-readable status line. The run still prints `Done!` with the
  survivors.
- Exit codes: **0** if at least one clip was made, **1** if every clip
  failed, **3** if the source isn't on the allowlist.
- Test-only switch: `CLIP_TEST_FAIL_CLIPS="2,4"` makes those clips fail on
  purpose. It's harmless when unset. It exists so the partial-failure path
  can be tested for real.
- clip.py → server communication uses `@@STATUS@@ {json}` lines on stdout
  (`emit_status`) instead of more regex scraping of human text. Kinds:
  `download_fallback`, `low_res`, `shortfall`, `clip_failed`, `summary`,
  `output_dir`, `source_not_allowed`.

### 2. The 360p fallback: root cause found and fixed
Diagnosed with `yt-dlp -v`:
1. Running yt-dlp outside clip.py showed `JS runtimes: none`, because the
   bundled Deno in `.bin/` is only on PATH inside clip.py. That's not the
   in-app bug, since clip.py sets PATH, but `watcher.py` now sets it too.
2. **The actual in-app failure**: with Deno found, yt-dlp **2026.08.19**'s
   challenge-solver script crashed on YouTube's current player
   (`TypeError: a.addOnDisposeCallback is not a function`). The "n"
   challenge went unsolved, so every high-res format was dropped and only
   format 18 (640×360) was left. **Fix:** upgraded to `yt-dlp[default]`
   **2026.11.23**, which bundles the `yt-dlp-ejs` solver as a Python package.
3. After the upgrade, forcing `player_client=mweb` (the old code) still only
   gave 360p, because YouTube's SABR-only experiment strips mweb's https
   formats. yt-dlp's **default client selection** returned real 1080p
   (`399+251`). **Fix:** the high-res attempt now uses the default clients.
   The getpot-wpc plugin still supplies a PO token when a client needs one.
4. The format string now prefers **H.264** (`vcodec^=avc1`) at the same
   resolution. OpenCV decodes it much faster than AV1 for the face-tracking
   pass.
- Verified: the e2e test video downloaded as 1920×1080 H.264.
- The fallback is now loud regardless: a boxed `!! WARNING` in the CLI, a
  `download_fallback` status, and a yellow warning on the job in the web
  UI. Separately, any source under **720p** (download fallback or a
  low-res upload) prints a warning, and smart/crop mode switches to `blur`
  automatically.
- **Expect this to break again.** YouTube changes its player every few
  weeks. The fix is almost always `./venv/bin/pip install -U "yt-dlp[default]"`.
  The warning text says so.

### 3. Tracking smoothing
- `smooth_face_track` was rewritten to work on a uniform 25 fps time grid,
  with every constant in seconds or frame-width fractions (`CROP_*` at the
  top of the section): median filter 0.5s, low-pass τ = 0.6s
  (`alpha = 1 − exp(−dt/τ)`), dead-zone 6% of frame width, max pan speed
  0.35 frame widths/s.
- **No-face handling:** both trackers now report `None` instead of 0.5
  for faceless samples. The smoother holds the last position for 3s, then
  eases to center (τ = 2.5s). The drift bypasses the dead-zone so it
  actually reaches center. A faceless start is back-filled from the first
  face. A clip with no faces at all still gets a static center crop.
- Verified numerically: an identical step input at 3 and 25 samples/s now
  produces identical output (before, it was 0.2s vs 1.7s), and the speed cap
  holds at exactly 0.35/s. Verified visually on the e2e clip: the speaker is
  centered.
- The values are reasonable defaults chosen without A/B testing on many
  videos. Tune `CROP_PAN_TAU_SECS` and `CROP_DEAD_ZONE` first if pans feel
  slow or twitchy.

### 4. Shortfall reasons
`find_top_highlights` now returns a third value, a plain-English reason
when fewer clips fit. It distinguishes three cases: the campaign keyword is
exhausted, the video is too short for N × (min length + spacing), and the
remaining gaps are shorter than the minimum length. The reason shows in the
CLI and as a web UI warning. Example from the test: *"Only 2 of 5 clips
found: the video is only 1m41s long; each clip needs at least 30s plus 9s
of spacing on each side…"*

### 5. Per-job output folders
- clip.py `--output-dir`. CLI default: `output/<video-id>_<YYYYmmdd-HHMMSS>/`.
  Web UI: `output/job_<job-id>/`.
- The web server **no longer wipes `output/`**. It still clears
  `downloads/` before each job: source videos are large and only needed
  during the job. Uploaded campaign PDFs are kept, named per job.
- Old clips from before this change are still loose in `output/`. I left
  them alone.

### 6. Temp filenames
`_render_segment` now names temp files after the output path only
(`<id>_body_1_raw.mp4`, `<id>_body_1_frames/`). The `tag` parameter was
removed.

## Phase 2: automation

### 7. Allowlist (`sources.json`, `sources.py`)
- Shape: `{"_example": {...}, "channels": [...]}`. "Start it empty with an
  example entry" is satisfied by an empty `channels` list plus an
  `_example` key that is documentation only and never matched.
- Matching is by **channel ID** (UC…), resolved with yt-dlp when a channel
  is added. Handles and custom URLs can change; IDs can't.
- **Enforced inside clip.py**, so it covers the CLI, the web UI and the
  scheduler. The video's metadata is fetched first (`download=False`), the
  check runs, and only then are bytes downloaded. A corrupt or unreadable
  `sources.json` allows nothing.
- **Uploaded files** (and `--local-video`) are not checked. There's no
  channel to check against, and they're your own files. This was a
  judgment call: "Never clip anything that isn't from this list" is read
  as applying to YouTube sources.
- There's no override flag on purpose.
- `sources.json` is committed (it's config). Add your real channels on the
  Sources page.

### 8. Watcher (`watcher.py`)
- Uses yt-dlp's flat listing of `<channel>/videos` (the newest 15) with
  `youtubetab:approximate_date`, about 1s per channel. Upload time is
  **approximate**: YouTube only shows "3 hours ago" / "2 days ago" text, so
  older videos are coarse. That's fine for ranking. Getting exact
  timestamps would mean a full metadata fetch per video, which is slower
  and triggers PO-token and bot checks.
- Score = views ÷ max(1h, hours since upload).
- Skipped: already processed, live/upcoming, shorter than 2 min, longer
  than 3 h, older than 14 days, missing data. Constants are at the top of
  `watcher.py`.
- "Processed" (`state/processed.json`): a video is marked when a job
  **starts**, for manual YouTube jobs as well as scheduled ones. A failed
  or crashed job is therefore never retried automatically (no infinite
  loop on a bad video). Re-run it by hand from Generate if you want. A job
  refused by the allowlist is un-marked, since nothing was clipped.
- `./venv/bin/python watcher.py` prints the ranking from the terminal.

### 9. Scheduler
- A thread inside the web server checks every 30s. State is in
  `state/scheduler.json`: **OFF by default**, 4 h interval, clamped to
  0.25–168 h.
- When due: it schedules the next run first (so a long job can't stack
  runs), then takes the top candidate, clips it, and the clips go to Review.
  If a manual job is running, the run is skipped and retried on the next
  tick.
- "Run now" ignores the timer but still refuses if a job is running.
- **Assumption:** each run clips **one** video (the "top candidate"),
  which is 5 clips with the same settings as the web UI.
- The scheduler only runs while the web server is running. It doesn't
  start at login and doesn't wake a sleeping Mac.

### 10. Review page
- Every successful job (manual or scheduled) adds its clips to
  `state/review.json` as **pending**.
- Each card has: a preview, an editable caption (saved on blur, and written
  back to the clip's `.txt`), the existing LLM "make it funnier" chat,
  Approve, Reject, Copy caption, and Download. Rejected clips can still be
  approved later. Files are never deleted.

## Phase 3: TikTok

### 11. Uploader (`tiktok.py`)
- **Upload/inbox mode only** (`video.upload`). No direct-post code exists.
- **OAuth uses TikTok's Desktop Login Kit flow.** The Web flow requires
  an `https` redirect, but the Desktop flow explicitly allows
  `http://localhost` / `http://127.0.0.1` with a port. Desktop requires
  PKCE, and TikTok's desktop docs specify the challenge as the **hex**
  SHA-256 of the verifier, not RFC 7636 base64url. Implemented as
  documented.
- **Redirect URI: `http://127.0.0.1:5050/tiktok/callback/`**. You asked for
  "redirect to localhost". I used the loopback IP rather than the word
  `localhost` because Flask binds to 127.0.0.1 only, and on macOS
  `localhost` can resolve to IPv6 `::1` first. You can override it with
  `TIKTOK_REDIRECT_URI` in `.env`.
- Upload flow (verified against the docs): `POST
  /v2/post/publish/inbox/video/init/` → chunked `PUT upload_url` with
  `Content-Range` (206 means continue, 201 means done) → poll `POST
  /v2/post/publish/status/fetch/` every 10s, for up to 15 min, until
  `SEND_TO_USER_INBOX` (shown as "In TikTok inbox"), `PUBLISH_COMPLETE` or
  `FAILED`.
- Chunking: 10,000,000-byte chunks. The docs say 5–64 MB but don't say
  whether MB means 10^6 or 2^20; 10M is valid either way. Files under 20 MB
  go as one chunk (valid: under 5 MB is the whole-file case, and 5–20 MB is
  within the 64 MB maximum). The remainder rides on the last chunk, per the
  docs.
- **Caption:** TikTok's inbox endpoint has no caption field (confirmed in
  the docs). The Review page has **Copy caption** so you paste it in
  TikTok.
- **Tokens:** `state/tiktok_tokens.json` (gitignored). The access token
  (~2 h) refreshes automatically 5 min before expiry. TikTok rotates the
  refresh token (~180 days) on every refresh, and the code always stores
  the new one.
- **Unverified:** TikTok's token-endpoint docs page returned HTTP 403 to
  the fetcher. The endpoint `https://open.tiktokapis.com/v2/oauth/token/`
  (form-encoded `client_key`, `client_secret`, `code`, `grant_type`,
  `redirect_uri`, `code_verifier`) is TikTok's standard v2 endpoint and
  matches its other v2 docs, but I couldn't read the page itself. The
  sandbox and review portal steps in SETUP_TIKTOK.md come from general
  knowledge of the portal for the same reason. If connecting fails at the
  token step, that's the first thing to check.
- Approving while TikTok isn't connected still approves. The upload state
  becomes "TikTok not connected", and there's an **Upload to TikTok**
  button for later.

### 12. Credentials
`.env` (gitignored) holds `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, and
an optional `TIKTOK_REDIRECT_URI`, read by a tiny built-in parser (no new
dependency). Real environment variables override `.env`. If they're
missing, everything else works and the header says "TikTok not connected".

## Phase 4: testing (all run 2026-11-30, Whisper `tiny`)
| Test | Result |
|---|---|
| Allowlist: CLI on an unlisted channel's video | Refused before download, exit 3 |
| Web Generate with an empty allowlist | Refused with an "add it on Sources" message |
| Sources API: add `@TED`, duplicate, nonexistent channel | Resolved to UC… ID / "already in the list" / clear error |
| Web Generate, TED talk `tu6tF-lVDJI` (3:53) | Downloaded at **1920×1080** H.264, **5/5 clips** (35–37s, 1080×1920), no warnings, about 9 min, temp files cleaned, 5 items in Review. Frame check: speaker centered and sharp |
| Web upload of a 100s **360p** file with `CLIP_TEST_FAIL_CLIPS=2` | Low-res warning + auto **blur**. Shortfall "only 2 of 5… video is only 1m41s long…". "**1 of 2 clips failed**", surviving clip kept and shown |
| CLI with every clip failing | "All 2 clip(s) failed", exit **1** |
| Scheduler API | Defaults OFF / 4h. Enabling sets next_run. Interval clamped to ≥ 0.25h |
| Watcher on @TED (live) | 9 candidates ranked by views/h. Old videos and live stream skipped |
| **Run now** | Took the top candidate (Hinton talk, 25 min) → **5 clips** in about 7.7 min → Review. Second click refused while running. Video marked processed and skipped on the next ranking |
| Review API | Caption edit saved (and written to `.txt`), approve without TikTok → "not connected", reject, video range requests (206) |
| `tests/test_tiktok_mock.py` | **8/8 pass**: connect redirect + PKCE, forged-state rejection, token storage, 2-chunk + 1-chunk uploads byte-exact, status → in inbox, auto-refresh with rotation, TikTok error surfacing, missing-credentials path |
| UI JavaScript | Parses (Deno); every referenced element ID exists. **Not clicked through in a real browser.** All behavior was exercised through the same HTTP endpoints the page calls |

Bugs found and fixed during testing: the upload poll interval was frozen
as a default argument (polling ignored the setting), and manual YouTube
jobs weren't recorded as processed (the scheduler could re-clip them).

- `tests/test_tiktok_mock.py`: 8 scenarios against a mocked TikTok API
  through the real Flask routes.
- The server's Whisper model can be overridden for quick tests:
  `CLIP_WHISPER_MODEL=tiny ./venv/bin/python webui/server.py`.
- The `@TED` channel was added to `sources.json` **only for testing** and
  removed afterwards. Test clips are in `output/job_*` and in the review
  queue, and can be deleted.

## Other changes / notes
- `requirements.txt`: yt-dlp is now `yt-dlp[default]>=2026.11.23` (pulls in
  the `yt-dlp-ejs` solver), and torch and numpy are listed explicitly.
  `requirements.lock` is the full `pip freeze`.
- The web server marks jobs that were "running" when it last stopped as
  errors on startup, so the UI doesn't spin forever.
- Not done (out of scope / suggested next): a launch-at-login service for
  the scheduler, deleting old clips from the UI, a real `pytest` suite.
