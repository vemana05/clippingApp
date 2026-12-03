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

---

## Clip quality v2 (2026-12-02/03)

Goal: clips on par with the big podcast clip pages. Built from
`reports/Viral short form clipping formula.md`, then **tested against real
performance data** instead of opinion.

### How it was graded
* **Ground truth = the channel's own official Shorts and their view counts.**
  For three Jay Shetty episodes (Kendall Jenner, Selena Gomez & Benny Blanco,
  Kim Kardashian) the official Shorts were located inside the full episode
  (`tools/gt_eval.py` aligns each Short's captions to the Whisper transcript):
  18 located Shorts, 22K-327K views.
* `tools/judge_lab.py` measures a judge two ways: AUC (does it score official
  Shorts above random 30-60s stretches of the same episode?) and Spearman
  (do its scores rise with real views?).
* `tools/scan_lab.py` shows where the official Shorts rank among every window
  of the episode. `tools/eval_run.py` renders + contact sheets for visual review
  against reference Shorts downloaded into `eval/reference/` (gitignored, local
  comparison only, never posted).

### What the data changed
| Judge | AUC official-vs-random | Spearman vs views |
|---|---|---|
| research rubric (hook/standalone/payoff/interest/focus) | - | **-0.49** (ranked backwards) |
| v2 rubric, qwen3:14b | 0.70 | 0.15 |
| v2 rubric, gemma3:12b (kept) | **0.81-0.90** | **+0.50** |

The v2 rubric: curiosity 25%, personal revelation 20%, concrete specifics 20%,
emotion 15%, stands alone 10%, payoff 10%. The channel's data is clear that a
guest revealing something specific about their own life beats generic advice
(e.g. "the photo on my bathroom mirror" 327K vs "don't let your happiness
depend on other people" 84K, same episode).

**Candidate generation:** an LLM "proposer" reading 6-9 minute chunks missed
different moments every run (the 327K moment was found in one run, never
proposed in the next). Replaced by an **exhaustive scan**: every ~45s window
(20s stride) gets a scores-only judge call (~3s each; ~5-6 min per 45-min
episode; cached per video). On Kendall the 327K Short's window ranked **#2 of
100**; four of the top ten windows were official Shorts.

**Recall (our top 5 vs official Shorts):** Kendall - picked the 327K and 55K
moments; Kim - our #1 clip is the 206K "I packed shoes, not photos" moment
(our title: "Packed shoes, not photos"); Selena - picked the 59K moment, missed
the 179K one (ranked 20/114 - that episode scores flat because it's all
relationship talk). Missed moments under 18s are by design (min clip length).

### Pipeline now (`moments.py`, `render.py`, `--engine v2`, default)
1. Sentences from Whisper punctuation (Whisper `small` is now the web default -
   `base` punctuates too poorly for sentence cuts).
2. Hard filters: intro montage (first 60s / intro chapter), sponsor reads
   (keyword + 2 sentences either side), outro.
3. Scan -> top non-overlapping windows (+ YouTube "most replayed" heatmap and
   comment timestamps as a bonus).
4. **Editor pass** (`refine_bounds`): LLM sees the window plus 8 sentences
   before / 5 after and picks the first and last sentence. Then a deterministic
   **`fix_start`**: an opening that's a lowercase fragment or points back
   ("I did that", "and then she...") pulls in the previous sentence. This is what
   put the Kendall clip's start on "me and my therapist were talking..." - the
   same place the official Short starts.
5. Full judge on the final range; judge may trim the end only.
6. Teaser only when the opening line scores < 7 as a hook - one whole sentence,
   never the payoff line.
7. Title: "Name: phrase" (the format of the channel's best Shorts). Name only for
   single-guest episodes and never for the host - a transcript can't say who is
   talking (a Benny Blanco clip got "Selena Gomez: ..."), so multi-guest episodes
   get phrase-only titles. Phrase must contain a concrete topic word found in
   the transcript; hype words, swearing, hashtags, emoji, quotes rejected.
8. Render: cut on sentence edges, pauses > 0.55s shortened to 0.22s, 20ms audio
   fades at joins, loudness -14 LUFS. Full-screen face crop (what the top pages
   use), crop smoothing restarts at camera cuts, **wide shots letterboxed**
   (S3FD face size per shot - Haar mistook a framed photo for a face), captions
   and the white title box placed **below the detected face**. Montserrat (OFL,
   `fonts/`), 1-3 words, active word yellow.

### Decisions
* Gemma 12B stays the judge (better AUC than qwen3:14b, faster). qwen3 needs
  `think: false` in Ollama or it returns nothing.
* Fewer, better clips: a clip needs judge >= 6/10; a run may return < 5.
* No background music baked in - add a trending sound in TikTok (drafts).
* The podcast-band layout (`--layout podcast`) is kept as an option; the
  default is `full` because that's what the best-performing pages use.
* Legacy selection is still there: `--engine legacy`.

### Limits (honest)
* We can't measure real views of our own clips until they're posted; grading
  is "does it pick what the pros picked / what performed, and does it look like
  their Shorts". Close the loop once clips are live.
* Speaker names can't be verified without diarization.
* A run takes ~15-20 min for a 45-min episode (transcribe ~7, scan ~6,
  edit/judge ~2, render ~5).

### Round 2 fixes (from grading the final renders)
* **Host-talking clips / wrong names.** The Kendall run picked Jay Shetty
  telling his own story about losing his teacher and titled it "Kendall Jenner:
  he died of stage four brain cancer". Tried three fixes:
  1. text speaker check (names + 6 lines of context) as a ranking penalty -
     wrong too often (called Kendall's therapist story and Selena/Benny's
     stories "host"), and it cost us the 327K moment;
  2. "is this the host's own story" framing - same problem;
  3. visual: cluster close-up faces into two people, host = on screen during
     questions - fails with 3 people (Selena + Benny + Jay) and when the camera
     stays on the guest during questions.
  Kept: the text check only gates the NAME in the title (a wrong "host" just
  means a title without a name). Ranking isn't touched. Grief clip now gets
  "One was my spiritual teacher" instead of a misattribution. Real fix later:
  speaker diarization (pyannote) + matching the host's voice across episodes.
* **Tried and dropped:** a judge flag for mid-thought openings. Gemma set it on
  13 of 15 candidates, and pulling in the earlier sentence moved the Kendall
  photo clip's start onto Jay's line, which cost us the 327K moment. Openings stay
  with `refine_bounds` + `fix_start`.
* **Reproducibility.** Editor and judge run at temperature 0 (the same clip
  scored 8.57 in one run and 7.92 in the next at 0.2, which flipped the #1 pick).
* Judge AUC re-checked after these changes: 0.79 (was 0.81, within noise).
