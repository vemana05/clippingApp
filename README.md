# Clipping App

A local pipeline that turns a long-form video into a batch of short, vertical,
captioned TikTok/Reels/Shorts clips — with a local web UI, brand-campaign
compliance support, and no cloud services or API keys required. Everything
(transcription, content scoring, caption writing) runs on-device.

It can also run on autopilot: it watches an **allowlist of channels you have
permission to clip**, picks their fastest-rising uploads, clips them on a
schedule, and queues the results for your **review**. Approved clips can be
sent to your **TikTok drafts** through TikTok's official API. Nothing is
posted publicly without you finishing the post in TikTok.

## What it does

Given a YouTube URL (or an uploaded video file), the pipeline:

1. Downloads the video (or uses the uploaded file directly).
2. Transcribes it with Whisper (word-level timestamps).
3. Scores the whole video for "highlight-worthiness" using several signals
   at once, and picks the best non-overlapping windows.
4. Builds a two-layer opening hook for each pick, both from the clip's own
   transcript (see [Hooks](#hooks)): a spoken flash-forward teaser (the
   clip's best question / emotional line / bold claim / stakes line, only
   if one is genuinely good) and a short on-screen text hook.
5. Reframes each clip to vertical 9:16 with face/speaker-tracking (crops and
   pans to follow whoever's talking).
6. Burns in plain, TikTok-style rolling word-by-word captions.
7. Drafts a posting caption per clip with a local LLM.
8. Optionally applies a brand/campaign brief's rules (from an uploaded PDF)
   to both clip selection and captions.

Output: N short (30–45s) vertical `.mp4` clips per run, each with a caption
`.txt` sidecar, in a new folder per run (`output/<video>_<timestamp>/` from
the CLI, `output/job_<id>/` from the web UI). Earlier runs are never
overwritten.

**Reliability:** if one clip fails to render, the others are still kept.
The run reports "N of M clips failed" and exits 0 as long as at least one
clip was made. If fewer clips than requested fit, it says why (video too
short, campaign keyword too rare, ...). If the source is under 720p (e.g.
YouTube only served 360p), it warns loudly and switches to the `blur`
vertical mode instead of a blurry upscaled crop.

## Why it's built this way

- **Fully local.** Whisper for transcription, a local Ollama model
  (`llama3.2:3b`) for all "understanding" tasks (funniness scoring, caption
  writing, campaign-rule extraction), OpenCV/S3FD + a vendored Light-ASD
  model for face/speaker tracking. No API keys, no per-call cost.
- **Portable.** ffmpeg, Deno, and Ollama binaries are bundled under `.bin/`
  and `.ollama/` rather than relying on a system-wide install.
- **Honest about its limits.** Where a signal is a heuristic rather than a
  guarantee (e.g. "did the required product actually appear on screen,"
  or "will this clip go viral"), the tool says so explicitly instead of
  presenting a guess as certainty.

## Clip quality engine (v2, default)

`--engine v2` (default) picks and renders clips with `moments.py` +
`render.py`, built from `reports/Viral short form clipping formula.md` and
tested against a channel's real official Shorts and their view counts (see
BUILD_NOTES "Clip quality v2"):

* every ~45s window of the episode is scored by a rubric validated on real
  views (curiosity, personal revelation, concrete specifics, emotion,
  stands alone, payoff); intro, sponsor reads and outro are excluded;
* an editor pass picks whole-sentence start/end, and openings that point
  back ("I did that", "and then she...") or answer an unseen question pull in
  the setup;
* title in the "Name: phrase" style of the best-performing Shorts (name only
  when the guest is speaking), no hype words, grounded in the transcript;
* full-screen face crop, wide shots letterboxed, captions + title box placed
  below the face, dead air shortened, -14 LUFS.

`--engine legacy` runs the older signals below. `--layout full|podcast|letterbox`.

## Highlight-selection signals (legacy engine)

Each candidate window is scored by a weighted blend of whichever of these
are available for a given video:

| Signal | What it captures |
|---|---|
| **Comment timestamps** *(dominant, 45%)* | Real viewers pointing at a timestamp in the video's own YouTube comments (e.g. "2:15 lol") — the most direct "this part is good" signal available. |
| **YouTube "most replayed" heatmap** | The official audience-engagement graph under the seek bar, when YouTube has generated one. |
| **LLM funniness** | The local LLM reads the actual transcript and flags funny/weird/surprising moments — catches jokes and twists that aren't simply loud. |
| **Audio energy** | Loudness envelope — reactions, shouting, music stings. |
| **Transcript keywords / speech density** | Excitement words, exclamations, talking pace. |
| **Curiosity gaps (hook/story/payoff)** | The LLM finds a question/tense moment and a *later* moment where it's resolved, and clips are preferred that span that whole arc — with the opening teaser using the real hook line, not just whatever's loudest. |

Each clip's own **length** (30–45s, configurable) is chosen per-clip, not
fixed — the picker tries several candidate lengths and keeps whichever one
is most tightly concentrated on the actual engaging moment, so clips aren't
padded out to a maximum just because they can be.

A **relative "hook strength" ranking** is printed per batch (e.g. `#1 Clip 2:
100%`) — explicitly a comparison of a video's own clips against each other
using the signals above, not a virality prediction (there's no legitimate
way to know that without access to TikTok's own algorithm).

## Campaign-brief mode (monetized "clip farm" style deals)

Upload a campaign brief PDF alongside the video and the local LLM extracts
the rules it can actually act on:

- a required hashtag
- a required on-screen segment/keyword every clip must contain
- the caption tone
- what gets a clip rejected

Highlight-picking then **hard-requires** the transcript to mention the
required keyword (a transcript proxy for an on-screen visual requirement —
if the video never says it out loud, this prints a clear warning and falls
back to unconstrained selection rather than silently failing). Every
caption gets the required hashtag enforced. No PDF uploaded → runs exactly
as normal, with captions as a bonus.

## Hooks

Short-form hook guidance consistently points to the same openers: an open
question, an emotional statement, a bold claim, or clear stakes. A loud
fragment cut out of context is none of those, so the app never uses one.

- **Spoken teaser (flash-forward).** The clip's transcript is split into
  whole sentences, and the LLM picks one by number. Three votes must agree,
  then a separate strict check confirms the line makes sense to a stranger
  and makes them want to keep watching. The line always comes from inside
  the clip, so the viewer hears it again in context. If no line passes,
  the clip simply has no teaser.
- **On-screen text hook.** A 3–8 word title card at the top of the frame
  for the first 3.5 seconds, written from the clip's own transcript.
  This works even for clips with nothing quotable (e.g. gameplay callouts).

Hooks use `gemma3:12b` when it's pulled (`ollama pull gemma3:12b`, ~8GB),
because the 3B model's taste for hooks was measurably poor; otherwise they
fall back to `llama3.2:3b`.

## Face/speaker tracking

The vertical-crop pan follows whoever's actually speaking, using a vendored
copy of **Light-ASD** (CVPR 2023): an S3FD face detector plus an
audio-visual active-speaker-detection model, with a debounce/smoothing pass
so the crop glides between speakers instead of jumping. Falls back to a
plain Haar-cascade face tracker if the ASD model can't be used. A detection
smaller than ~8% of the frame width is treated as a facecam-overlay-sized
face (e.g. gameplay commentary) and ignored, so the crop centers on the
actual game footage instead of chasing a tiny webcam box.

Crop motion is smoothed on a fixed 25 fps grid with time-based settings
(the `CROP_*` constants in `clip.py`): a 0.5s median filter, a 0.6s pan
time constant, a 6% dead-zone so small head movements don't cause drift,
and a 0.35 frame-widths/second pan speed cap. When no face is visible the
crop holds its position for 3s, then eases to center.

## Source allowlist

`sources.json` lists the YouTube channels you have permission to clip.
**YouTube videos from any other channel are refused** before anything is
downloaded, whether they come from the CLI, the web UI or the scheduler.
Manage the list on the web UI's **Sources** tab (paste a channel URL,
`@handle` or `UC...` ID). Channels are matched by their permanent channel
ID. Uploaded/local video files aren't affected.

## Automation: watcher, scheduler, review

- **Watcher** (`watcher.py`): checks each source channel's newest uploads
  with yt-dlp (no API key) and ranks them by **views per hour since
  upload**. It skips live streams, videos under 2 min or over 3 h, and
  anything older than 14 days. Every video that has been clipped (manually
  or automatically) is recorded in `state/processed.json` and never offered
  again. Run `./venv/bin/python watcher.py` to see the ranking in the
  terminal.
- **Scheduler** (Automation tab): an on/off switch (**off by default**)
  and an interval (default every 4 hours). Each run clips the top
  candidate and sends the clips to Review. **Run now** does it
  immediately. It runs inside the web server, so it only works while the
  server is running.
- **Review** tab: every new clip (manual or scheduled) gets a video
  preview, an editable caption, the "make it funnier" caption chat, and
  **Approve** / **Reject**.

## TikTok drafts

Approving a clip uploads it to your **TikTok inbox/drafts** using the
official Content Posting API in upload mode (`video.upload` scope; never
direct post). The Review card shows the progress: *Uploading → Processing
→ In TikTok inbox*. Then you open TikTok and finish the post there. TikTok
doesn't let apps set the caption in this mode, so use the **Copy caption**
button.

**Sending from any video type** (`publisher.py`, shared by all sections):

```python
import publisher
rec = publisher.send_to_drafts(path, caption="...", hashtags=["#story"], ai_generated=True,
                               video_type="reddit_story", source="https://...")
rec["state"], rec["message"], rec["post_text"]   # in_inbox / failed / blocked ..., plain English, paste text
publisher.quota()                                  # draft slots left (5 unposted per 24h)
```

It never raises; it checks the 5-drafts-a-day limit before uploading, refreshes
the login, retries TikTok hiccups, explains TikTok's error codes in plain
English, and logs every attempt to `state/tiktok_sends.jsonl` (shown under
**Send log** on the Review tab). TikTok's draft mode can't carry a caption,
hashtags or the AI-generated label, so `post_text` is what you paste in TikTok,
and `ai_generated=True` shows an "AI label needed" reminder. CLI:
`./venv/bin/python publisher.py VIDEO --caption "..." --hashtags "a b" [--ai]`,
or with no arguments to print the quota and recent sends.

Connecting takes a one-time setup on developers.tiktok.com: see
**[SETUP_TIKTOK.md](SETUP_TIKTOK.md)**. Without it, everything else works
and the header shows "TikTok not connected".

## Project structure

```
clip.py                  Main pipeline (download, transcribe, run v2 or legacy engine, render)
moments.py               v2 moment picker: window scan, editor, judge, opening repair, titles
render.py                v2 renderer: dead-air trim, face-aware 9:16 layout, captions, title box
fonts/                   Montserrat (OFL) for captions and titles
tools/                   Dev evaluation: gt_eval.py (vs official Shorts), judge_lab.py, scan_lab.py, eval_run.py
tests/test_quality_rules.py  Deterministic clip-quality rules (openings, titles, captions, dead air)
sources.py / sources.json  Channel allowlist (only these channels can be clipped)
watcher.py               Ranks source channels' recent uploads by views/hour; tracks processed videos
tiktok.py                TikTok OAuth (desktop/PKCE) + inbox upload + status polling
store.py                 Small JSON state store for state/ (review queue, scheduler, jobs, tokens)
webui/
  server.py              Flask app: jobs, review queue, sources, scheduler, TikTok routes
  index.html             Single-page UI: Generate / Review / Sources / Automation tabs
tests/test_tiktok_mock.py  TikTok uploader test against a mocked API
state/                   Runtime state + TikTok tokens (gitignored)
.env / .env.example      TikTok credentials (.env is gitignored)
asd_model/
  infer.py               Light-ASD inference entry point (face tracking)
  model/, weight/        Vendored Light-ASD model code + pretrained weights
  loss.py
downloads/                Downloaded/uploaded source videos (cleared per job by the web UI)
output/                   One folder per run: clips + caption .txt + campaign .json sidecars
campaigns/                Uploaded campaign-brief PDFs (one per job)
.bin/, .ollama/, .python312/   Bundled portable binaries (ffmpeg, Ollama, Python)
requirements.txt, requirements.lock   Dependencies (lock = exact pip freeze)
BUILD_NOTES.md, PROJECT_SUMMARY.md, SETUP_TIKTOK.md   Docs
```

## Running it

### Web UI (recommended)

```
./venv/bin/python webui/server.py
```

Open **http://127.0.0.1:5050**. The tabs:

- **Generate**: paste a YouTube URL from a source channel *or* upload a
  video file, optionally attach a campaign brief PDF, and click Generate.
  Warnings (low-res source, fewer clips than requested, failed clips) show
  on the job. Click a row in **Recent jobs** to reopen it.
- **Review**: preview, edit captions (or ask the chat to "make it
  funnier"), Approve / Reject, Connect TikTok.
- **Sources**: add or remove allowed channels.
- **Automation**: scheduler switch, interval, Run now, and the current
  candidate ranking.

For quick tests, `CLIP_WHISPER_MODEL=tiny ./venv/bin/python webui/server.py`
uses the fastest Whisper model (the default is `base`).

### CLI

```
./venv/bin/python clip.py "https://youtube.com/watch?v=..." --vertical
```

Key flags:

| Flag | Default | Purpose |
|---|---|---|
| `--local-video PATH` | — | Use a local file instead of a YouTube URL |
| `--engine` | `v2` | `v2` (validated picker + face-aware renderer) or `legacy` |
| `--layout` | `full` | v2 layout: `full` face crop, `podcast` band, `letterbox` |
| `--min-duration` / `--max-duration` | `30` / `45` | Total clip length bounds (hook included) |
| `--num-clips` | `5` | How many highlights to cut |
| `--whisper-model` | `small` | `tiny`/`base`/`small`/`medium`/`large` |
| `--vertical` / `--vertical-mode` | off / `smart` | 9:16 reframe; `smart`/`crop`/`blur` |
| `--hook` / `--hook-max-duration` | on / `7` | Spoken flash-forward teaser toggle + longest allowed line |
| `--hook-text` | on | On-screen text hook over the first 3.5s |
| `--funniness` | on | LLM funniness signal |
| `--comments` | on | YouTube comment-timestamp signal |
| `--curiosity-gaps` | on | Hook/story/payoff arc detection |
| `--captions` | on | Auto-drafted posting caption per clip |
| `--campaign-pdf PATH` | — | Apply a campaign brief's rules |
| `--subtitles` / `--subtitle-group-size` | on / `3` | Burned-in caption toggle + words-on-screen |
| `--max-height` | `1080` | Download resolution ceiling |
| `--keep-temp` | off | Keep intermediate render files |
| `--output-dir PATH` | new folder per run | Where this run's clips go |

Exit codes: `0` at least one clip was made, `1` every clip failed, `3` the
video's channel isn't in `sources.json`.

Everything (comments, funniness, curiosity-gaps, captions) degrades
gracefully to "off"/unconstrained if the local LLM or YouTube data isn't
available — nothing hard-fails the run.

## Setup

This repo ships source only — the bundled runtimes and vendored model
weights are excluded from git (see `.gitignore`) because they're large,
platform-specific, or easy to re-fetch:

- `venv/` — create with `python3 -m venv venv && ./venv/bin/pip install -r requirements.txt`
  (`requirements.lock` has the exact tested versions)
- **Keep yt-dlp current.** YouTube changes its player every few weeks. When
  downloads suddenly fall back to 360p, run
  `./venv/bin/pip install -U "yt-dlp[default]"`. The app's warning says so too.
- TikTok (optional): copy `.env.example` to `.env` and follow
  [SETUP_TIKTOK.md](SETUP_TIKTOK.md)
- `.bin/`, `.ollama/` — portable ffmpeg/Deno/Ollama binaries; install Ollama
  normally and pull the model with `ollama pull llama3.2:3b`, or point
  `clip.py` at a system ffmpeg instead
- `asd_model/weight/pretrain_AVA_CVPR.model` and
  `asd_model/model/faceDetector/s3fd/sfd_face.pth` — pretrained Light-ASD /
  S3FD weights, available from the
  [Light-ASD repo](https://github.com/Junhua-Liao/Light-ASD); the app falls
  back to a plain Haar-cascade face tracker if these aren't present

## Performance notes

Clips render **in parallel** (up to 4 at a time) rather than one at a time,
since each involves its own face-tracking pass — the single most CPU-heavy
step. A full 5-clip run typically finishes in a few minutes on this
machine.
