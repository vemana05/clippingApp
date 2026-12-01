# Clipping App: Project Summary

*Written 2026-11-30 as a handoff for planning next steps. Based on reading the
whole project folder, the uncommitted git diff, and a live end-to-end run
(the web UI ran job `b60TDR5qWt0` at about 8:14–8:22 PM that day).*

---

## 1. Purpose

A fully local pipeline that turns one long video (a YouTube URL or an uploaded
file) into several short, vertical (9:16), captioned clips for
TikTok/Reels/Shorts. It transcribes the video with Whisper and scores every
second for "highlight-worthiness" using audio, transcript, LLM, YouTube heatmap
and comment-timestamp signals. It then picks the best non-overlapping 30–45s
windows, adds an LLM-chosen opening hook, crops to vertical with
active-speaker tracking, burns in rolling captions, and drafts a posting
caption for each clip. An optional campaign-brief PDF (brand deals) adds a
required keyword, a hashtag and a tone. Nothing uses a cloud API: the LLM work
runs on a bundled Ollama.

---

## 2. File structure

Skipped: `venv/`, `downloads/` and large media.

```
Clipping App/
├── clip.py                  Whole pipeline in one file (~1,950 lines): download → transcribe → score → hooks → crop → captions → output. CLI entry point.
├── README.md                User-facing docs (features, signals, flags, setup). Has uncommitted edits describing the new hook system.
├── requirements.txt         Minimum package versions (yt-dlp, whisper, opencv, Flask, pypdf, ...). Doesn't list torch/numpy (they come in through whisper).
├── .gitignore               Excludes venvs, bundled binaries, model weights, downloads/, output/, campaigns/, .claude/.
├── PROJECT_SUMMARY.md       This file.
├── webui/
│   ├── server.py            Flask app on 127.0.0.1:5050. Starts clip.py as a subprocess, parses its stdout into a progress bar, serves clips, runs the caption-revision chatbox.
│   └── index.html           Single-page UI: URL box, video upload, campaign PDF upload, progress bar, clip gallery with <video> previews, per-clip caption chatbox.
├── asd_model/               Vendored Light-ASD (CVPR 2023, MIT), inference only
│   ├── infer.py             track_active_speaker_x(): S3FD face detection → IOU face tracks → audio-visual "who is speaking" scores → per-frame crop x-position.
│   ├── loss.py              Light-ASD's lossAV head (used at inference to turn logits into speaking scores).
│   ├── model/Model.py, Encoder.py, Classifier.py   Light-ASD network definition.
│   ├── model/faceDetector/s3fd/  S3FD face detector (nets.py, box_utils.py, sfd_face.pth weights, gitignored).
│   └── weight/pretrain_AVA_CVPR.model   Pretrained ASD weights (4 MB, gitignored).
├── .bin/
│   ├── ffmpeg               Symlink to imageio-ffmpeg's bundled binary (created automatically by clip.py on import).
│   └── deno                 Deno runtime. yt-dlp uses it to solve YouTube's "n" signature challenge for high-res downloads.
├── .ollama/                 Portable Ollama 0.34.0 binary plus models/: llama3.2:3b and gemma3:12b are both pulled.
├── .python312/              Portable CPython 3.12 that the venv was built from.
├── venv_py39_backup/        Old Python 3.9 venv, kept as a backup. Unused; safe to delete.
├── campaigns/               Uploaded campaign PDFs (cleared on each web job). Currently empty.
├── downloads/               Source videos (cleared on each web job).
├── output/                  Final clips: <id>_final_N.mp4 plus a <id>_final_N.txt caption, and <id>_campaign.json in campaign mode.
├── __pycache__/, asd_model/__pycache__/, webui/__pycache__/   Bytecode caches.
└── .claude/scheduled_tasks.lock   Claude Code tooling leftover. Not part of the app.
```

---

## 3. How to run it

All commands run from the project root:

```bash
cd "/Users/vemana/Downloads/Clipping App"
source venv/bin/activate          # optional: the commands below call ./venv/bin/python directly anyway
```

### Web UI (recommended)

```bash
./venv/bin/python webui/server.py
# open http://127.0.0.1:5050
```

The web UI always runs:
`clip.py <url | --local-video FILE> --whisper-model base --vertical --num-clips 5 [--campaign-pdf FILE]`

### CLI

```bash
./venv/bin/python clip.py "https://www.youtube.com/watch?v=VIDEO_ID" --vertical
./venv/bin/python clip.py --local-video path/to/video.mp4 --vertical --num-clips 3
./venv/bin/python clip.py "URL" --vertical --campaign-pdf brief.pdf --whisper-model small
```

| Flag | Default | Purpose |
|---|---|---|
| `url` (positional) | — | YouTube URL (or use `--local-video`) |
| `--local-video PATH` | — | Use a local file. No heatmap or comment signals in this mode |
| `--min-duration` / `--max-duration` | 30 / 45 | Total clip length bounds in seconds, hook included |
| `--num-clips` | 5 | Number of non-overlapping highlights |
| `--whisper-model` | small | tiny / base / small / medium / large |
| `--vertical` | off | Reframe to 1080×1920 |
| `--vertical-mode` | smart | `smart` (speaker tracking), `crop` (static center), `blur` (letterbox over blurred background) |
| `--subtitles / --no-subtitles` | on | Burned-in rolling captions |
| `--subtitle-group-size` | 3 | Words on screen at once |
| `--hook / --no-hook` | on | Spoken flash-forward teaser |
| `--hook-max-duration` | 7 | Longest teaser sentence (s) |
| `--hook-text / --no-hook-text` | on | On-screen title card for the first 3.5s |
| `--funniness / --no-funniness` | on | LLM funniness signal |
| `--comments / --no-comments` | on | YouTube comment-timestamp signal |
| `--curiosity-gaps / --no-curiosity-gaps` | on | LLM hook→payoff arc detection |
| `--captions / --no-captions` | on | LLM posting caption saved as .txt |
| `--campaign-pdf PATH` | — | Apply a brand brief's rules |
| `--max-height` | 1080 | Download resolution ceiling |
| `--keep-temp` | off | Keep raw/hook/body intermediates and caption PNG frames |

Ollama does not need to be started by hand: `_ensure_ollama_ready()` starts
`.ollama/ollama serve` on port 11434 and pulls `llama3.2:3b` if it's missing.
High-res YouTube downloads briefly open a Chrome window to mint a PO token.
Leave that window open.

---

## 4. Pipeline (YouTube link → finished clip)

| # | Step | Tool / library | Key functions (clip.py unless noted) |
|---|---|---|---|
| 1 | **Download** video and info (duration, title, "most replayed" heatmap, top 200 comments by likes) | yt-dlp, yt-dlp-getpot-wpc (Chrome PO token), Deno (n-sig), ffmpeg merge | `download_video` → `_try_download`. Tries the `mweb` client at ≤1080p first, then falls back to `android,web` at **360p**. Local files: `load_local_video`, `probe_duration` |
| 2 | **Transcribe** with word-level timestamps | openai-whisper (torch, CPU) | `transcribe` |
| 3a | Optional **campaign brief** → rules JSON | pypdf + Ollama llama3.2:3b | `extract_pdf_text`, `extract_campaign_rules`, `_parse_json_object_lenient`, `_close_unclosed_json` |
| 3b | **Per-second signals** | numpy, ffmpeg (audio PCM), Ollama | `audio_energy_scores`, `transcript_scores`/`score_word`, `heatmap_scores`, `comment_timestamp_scores`, `llm_funniness_scores`, `find_curiosity_gaps` (both LLM prompts use `_build_timestamped_transcript`) |
| 4 | **Pick highlights**: weighted composite, variable-length sliding window, greedy non-overlap, curiosity-arc bonus, campaign keyword hard filter, word snapping | numpy convolve | `find_top_highlights`, `_snap_to_words`, `_print_hook_strength_ranking` |
| 5 | **Hooks** (two layers, both taken from the clip's own transcript) | Ollama gemma3:12b if pulled, otherwise llama3.2:3b, with JSON-schema structured outputs | `choose_hooks` → `split_sentences`, `pick_hook_sentence` (3 votes, needs ≥2 to agree), `_judge_hook` (every score ≥7/10), `write_hook_text` |
| 6 | **Render each clip in parallel** (up to 4 processes) | `ProcessPoolExecutor` | `main` → `_process_highlight` |
| 6a | Cut and **vertical crop with tracking** | ffmpeg (`sendcmd` + `crop` + lanczos scale + unsharp), Light-ASD/S3FD (torch), OpenCV Haar fallback | `_render_segment` → `clip_video` → `_track_smart_crop_x` → `asd_model/infer.py:track_active_speaker_x` (fallback `track_face_x`), then `smooth_face_track`, `build_sendcmd_file` |
| 6b | **Burn captions** and the title card | Pillow PNGs (Arial Black), ffmpeg concat demuxer + overlay | `render_caption_overlay`, `render_subtitle_frame`, `_draw_plain_lines`, `_draw_title_card`, `burn_captions` |
| 6c | **Join** the hook teaser and body | ffmpeg concat filter (re-encode) | `concat_clips` |
| 6d | **Posting caption** | Ollama llama3.2:3b | `generate_caption` (forces required hashtags into the caption) |
| 7 | Print `Done! N clip(s):` plus paths and captions; the web server parses this | — | end of `main` |

Encoding everywhere: libx264 `veryfast` CRF 18, AAC, `+faststart`.

---

## 5. Dependencies

- **Python 3.12.14**: venv built from the portable `.python312/`. An old
  3.9 venv backup exists but is unused.
- **Installed versions** (`pip freeze`, key packages):

  | Package | Version | | Package | Version |
  |---|---|---|---|---|
  | yt-dlp | 2026.8.19 | | torch | 2.14.0 |
  | yt-dlp-getpot-wpc | 1.1.2 | | numpy | 2.5.3 |
  | openai-whisper | 20250625 | | numba | 0.67.0 |
  | opencv-python-headless | 4.10.0.84 (pinned) | | tiktoken | 0.14.0 |
  | imageio-ffmpeg | 0.6.0 | | scipy | 1.18.1 |
  | Pillow | 12.3.0 | | python_speech_features | 0.6 |
  | Flask | 3.1.3 | | pypdf | 6.19.0 |
  | gdown | 6.2.0 (not imported by the app; probably used once to fetch weights) | | | |

  `requirements.txt` only has `>=` minimums and leaves out torch and numpy.
  There's no lock file.
- **ffmpeg**: 7.1, the macOS arm64 binary bundled inside the `imageio-ffmpeg`
  wheel. At import, `clip.py` symlinks it to `.bin/ffmpeg` and puts `.bin/`
  first on `PATH`, because Whisper calls the bare name `ffmpeg`. No Homebrew or
  system ffmpeg is needed. The symlink is an absolute path into the venv, so it
  breaks if the folder moves; delete it and it gets recreated.
- **Ollama 0.34.0**: portable, in `.ollama/`, with its models in
  `.ollama/models` (`llama3.2:3b`, `gemma3:12b`).
- **Other runtimes**: Deno (`.bin/deno`) and Google Chrome, both needed for
  high-res YouTube downloads.
- **macOS-specific**: the font path `/System/Library/Fonts/Supplemental/Arial Black.ttf`.
- **Model weights** (gitignored): `asd_model/weight/pretrain_AVA_CVPR.model`
  and `asd_model/model/faceDetector/s3fd/sfd_face.pth`.

---

## 6. Current status

### Works end to end (verified 2026-11-30)
The web UI ran a 55-minute YouTube video (`b60TDR5qWt0`) with 5 clips
requested and produced **all 5 clips** in about 8 minutes:
- `final_1`–`final_5`: 34.8s, 32.8s, 32.6s, 30.8s and 38.7s. All are
  1080×1920 and within the 30–45s bounds.
- Each has a `.txt` caption with a hashtag. Hook teasers were generated (the
  `hook_N.mp4` intermediates appeared), and so did the facecmd tracking files,
  which shows the ASD tracker was producing keyframes at 25 fps.
- Temp files were cleaned up afterwards. `output/` contains only the finals
  and their captions.

### Partially built / weak
- **Resolution: the biggest quality problem.** The source for that run was
  **640×360**. The high-res `mweb` + PO-token route failed and the code fell
  back silently to 360p. A 9:16 crop of 360p is about 198×352 px, scaled up
  about 5.4× to 1080×1920, so the output is very soft. The fallback only
  prints one log line, and the UI never mentions it.
- **"Only 1 clip when 5 requested"** did **not** reproduce on today's run. The
  likely causes in the current code:
  1. `main()` calls `fut.result()` inside `as_completed` without a try/except.
     If any single clip's ffmpeg/ASD step raises (`subprocess.run(check=True)`),
     the whole run aborts before `Done!`. The web UI then shows an error, and
     any clips already finished are not listed, even though they're on disk.
  2. `find_top_highlights` stops early (`best is None`) when the video runs out
     of unsuppressed room. Each pick blocks itself plus `max_window // 4` of
     padding on each side, so short videos (under about 4 minutes) or a
     campaign keyword mentioned only once or twice can only fit 1–2 clips.
     This one is logged ("Only found room for N...") but not shown in the UI.
  3. Campaign mode: `keyword_mask` only covers ±2s around each mention, so
     every candidate window has to overlap a mention. Few mentions means few
     clips.
  4. Older behavior may have differed. There's only one commit, so the history
     can't confirm it.
- **Tracking / cropping problems** (from reading the code; not reproduced
  visually):
  - **Smoothing depends on the sample rate.** `smooth_face_track` applies
    `alpha = 0.18` *per sample*. ASD emits 25 samples/s (time constant about
    0.2s, so it snaps fast and can look jittery). The Haar fallback emits
    3 samples/s (about 1.7s, a slow glide). The median window of 5 samples is
    also 0.2s vs 1.7s. Pan behavior changes completely depending on which
    tracker ran.
  - **No-face frames snap to center** (x = 0.5) in both trackers. In a
    two-person wide shot where faces drop out briefly, the crop swings back to
    the middle, often onto empty space between the speakers.
  - **Low analysis resolution.** ASD downsizes frames to 256 px wide, runs
    S3FD every 4th frame (`_DETECT_EVERY = 4`) at `conf_th=0.9`, and drops
    faces narrower than 8% of the width. On 360p or wide shots, real speakers
    get dropped or tracked badly.
  - A 9:16 crop can only show one person in a side-by-side two-shot. There's
    no split-screen or "zoom out when both are talking" mode.
  - When ASD returns nothing, the code silently falls back to Haar cascades,
    which are much less accurate. A log line is the only sign.
- **The hook system is new and uncommitted** (see §9). It depends heavily on
  the LLM. With llama3.2:3b only, the quality is noticeably worse (the code
  comments say so). Many clips may end up with no spoken teaser by design.
- **Captions**: hashtags are invented by the LLM (for example `#TortureTea`,
  `#PortfolioFail`). There's no quality check like the one hooks get.

### Broken / bugs
- **One failing clip kills the whole batch** (point 1 above). This is the
  most likely real "only 1 clip" cause.
- **Temp file naming doubles the tag**: `_render_segment` builds
  `out_path.stem + f"_{tag}_raw"` where `tag` already includes the suffix,
  which gives `..._body_1_body_1_raw.mp4`. It's cosmetic, but confusing when
  debugging.
- **Web server `_clear_dir` wipes `output/` at the start of every job.** The
  previous run's clips are lost unless downloaded first.
- **The campaign JSON lookup** in `server.py` grabs the first
  `*_campaign.json` in `output/` without matching it to the job (harmless only
  because output is cleared per job).
- **The web server imports `clip` once at startup**, so changes to `clip.py`'s
  Ollama/caption helpers don't reach the chatbox until the server restarts.
  The pipeline itself is a subprocess and always uses the current `clip.py`.
- The `.bin/ffmpeg` symlink is absolute (see §5).

---

## 7. UI / web server

**What exists** (`webui/server.py` + `webui/index.html`, last modified Sep 25):
- `POST /api/generate`: takes a URL *or* a video upload (.mp4 .mov .mkv .webm
  .avi .m4v, up to 4 GB), plus an optional campaign PDF. Allows one job at a
  time (returns 409 if busy). Clears `downloads/`, `output/` and `campaigns/`,
  then starts `clip.py` in a thread.
- `GET /api/status/<job>`: progress %, stage text, elapsed time, files,
  hook-strength rankings, captions, campaign summary, and the error tail.
  Progress comes from regexes on clip.py's stdout (yt-dlp %, Whisper tqdm %,
  `=== Clip N/M rendered ===`). The fixed phase weights are download 0–15,
  transcribe 15–65, highlights 65–70 and render 70–100.
- `GET /api/media/...` (inline, for `<video>`) and `GET /api/download/...`
  (as an attachment).
- `GET`/`POST /api/caption/<job>/<file>`: a per-clip chatbox ("make it
  funnier") that revises the caption with llama3.2:3b and keeps required
  hashtags.
- The UI has the URL box, file pickers, a campaign summary card, a progress
  bar, and a gallery with video previews, rankings, captions and chat.

**How to start it**: `./venv/bin/python webui/server.py`, then open
http://127.0.0.1:5050. It's a Flask dev server bound to localhost only.

**What's missing**:
- No controls for the CLI options: clip count, length, Whisper model, vertical
  mode, hooks and subtitles are all hardcoded (`NUM_CLIPS = 5`,
  `--whisper-model base`). The button always says "Generate 5 clips".
- No cancel or stop button. No job history; jobs live in memory and are lost
  on restart. Previous outputs get deleted on the next run.
- No partial results: if one clip fails, the UI shows an error and none of the
  clips that did finish.
- No warning when the download fell back to 360p, or when fewer clips than
  requested were found.
- No way to re-render or trim a single clip, change its hook text, or nudge
  the crop.
- Revised captions aren't written back to the `.txt` files.
- No `.mp4` download of everything as a zip.

---

## 8. Config and tunables

### Highlight scoring (`find_top_highlights`)
Weights are renormalized over whichever signals are available:

| Signal | Weight | Source |
|---|---|---|
| Comment timestamps | **0.45** | `comment_timestamp_scores`: ±3s around each mention, weight `1 + log1p(likes)` |
| YouTube heatmap | 0.20 | `heatmap_scores` |
| Audio RMS energy | 0.15 | `audio_energy_scores`: 4 kHz mono, normalized to the 99th percentile |
| LLM funniness | 0.12 | `llm_funniness_scores`: up to 15 moments, ±3s, score/10 |
| Excitement keywords | 0.05 | `EXCITEMENT_WORDS` set; +3 per word, +1.5 for "!", +1 for ALL CAPS |
| Speech density | 0.03 | words/sec |

- Window lengths run from min to max in **5s steps**. Score = mean density ×
  a length bonus of up to **+8%** for longer windows.
- Curiosity-gap candidates (hook→payoff ≤ max window, +3s of padding) get a
  **×1.25** bonus (`_CURIOSITY_BONUS`).
- Non-overlap padding: `max_window // 4` on each side of every pick.
- Campaign `required_keywords`: a hard filter. Each window must overlap ±2s
  around a mention; with no mentions it falls back to unconstrained.

### Clip length
- `--min-duration 30`, `--max-duration 45` cover the total including the hook.
- Body max = `max_duration − (hook_max_duration + 0.5)` = **37.5s** with the
  defaults. Body min = 30s. So the final length is roughly 30–45s.
- After snapping to word boundaries (±0.3s pad), the length is re-clamped to
  [min, max].

### Hooks
- `HOOK_MODEL = "gemma3:12b"` (installed). Falls back to `OLLAMA_MODEL = "llama3.2:3b"`.
- Spoken teaser: the sentence has to start ≥3s into the clip, last 1–7s, and
  pass `_is_low_substance` (≥4 tokens, ≤30% filler, ≥65% unique words). It
  needs ≥2 of 3 votes (temperature 0.4) with score ≥7, and the judge's scores
  must all be ≥ `HOOK_MIN_SCORE = 7`.
- Text hook: 3 options at temperature 0.9 with up to 2 rounds, 2–10 words, and
  the same judge.
- Title card shows for `HOOK_TEXT_SECONDS = 3.5`: black Arial Black on a white
  rounded box at 13% from the top, font size `height // 22`.

### Caption style (burned-in)
- White Arial Black with a black stroke (`max(2, size // 14)`) and no box.
  Font size is `height // 20` (96 px at 1920).
- Bottom-anchored 8% from the bottom edge, wrapped at 90% of the width,
  `--subtitle-group-size 3` words per group, with no per-word highlight.

### Crop / tracking
- Crop is the full height rounded down to a multiple of 32, with width
  `h × 9/16`, scaled to 1080×1920 with lanczos plus unsharp `5:5:0.8`.
- **ASD** (`asd_model/infer.py`): `_ANALYSIS_FPS = 25`, `_WORK_WIDTH = 256`,
  `_DETECT_EVERY = 4`, S3FD `conf_th = 0.9`, `_MIN_FACE_FRAC = 0.08`,
  `_CROP_SCALE = 0.40`. Tracks: IOU 0.5, max gap 10 frames, min 13 frames.
  Speaker debounce: a 13-frame (about 0.5s) majority vote.
- **Haar fallback** (`track_face_x`): 3 samples/s, works at 480 px wide,
  frontal + profile (and mirrored profile) cascades, sticks to the nearest
  face, and the same 8% minimum face size.
- **Smoothing** (`smooth_face_track`): a 5-sample median, then an EMA with
  `alpha = 0.18` per sample (see the sample-rate problem in §6).
- Parallelism: `min(num_clips, 4)` worker processes. Torch/OpenCV threads are
  set to `cpu_count // workers`.

### Other
- Ollama `num_ctx` is sized automatically from the prompt (4k–32k). Whole
  transcripts are capped at 60k characters.
- Comments: top 200 sorted by "top". Download format prefers mp4+m4a ≤ `--max-height`.

---

## 9. Recent changes

There's one commit (`0d6b35d`, 2026-10-14, "Initial commit: AI clipping app").
The working-tree diff is uncommitted (README +31 lines, clip.py about
+414/−335). From the diff and code comments:

1. **The hook system was rewritten** (the main change):
   - *Removed*: `find_quote_span`, `find_hook_lines`, and the old
     `choose_hooks(composite, ...)`, which took the loudest, funniest or
     highest-scoring 2-second moment from anywhere in the video (`--hook-duration 2.0`).
   - *Why* (from the comments): these produced "random 2-second bursts of
     noise", half-sentences glued together from different moments, and teasers
     that cut to unrelated content.
   - *Added*: `split_sentences` and `pick_hook_sentence`, which choose a hook
     by sentence number (with voting) from inside the clip, so it pays off
     later. Also added: `_judge_hook` (a strict 1–10 scoring rubric with
     calibration examples, the candidate fenced in `<<< >>>`), `write_hook_text`
     (the on-screen title card) and `_draw_title_card`. The title card is
     threaded through `render_caption_overlay` and `_process_highlight`.
   - New flags: `--hook-max-duration 7` and `--hook-text`. `--hook-duration` was removed.
   - `main()` now reserves the worst-case hook length out of `max_duration`.
2. **A bigger hook model**: `HOOK_MODEL = gemma3:12b` plus
   `_ollama_has_model`, because "the 3B model's taste for hooks was measurably
   poor" (it passed "For the new drop." as a hook).
3. **Ollama structured outputs**: `_ollama_chat` gained `temperature`,
   `json_schema` and `model` parameters. It also sets `num_ctx` explicitly
   (the earlier silent 4k truncation meant the model couldn't see most of the
   transcript).
4. **README** updated to describe the two-layer hook system and the new flags.

Earlier work, visible in comments but not in git history: speeding up ASD
(seek once and decode sequentially; about 25× faster on AV1), parallel clip
rendering, ignoring facecam-sized faces in gameplay, the PO-token/Deno
high-res download path, campaign-brief mode, and the caption chatbox.

---

## 10. Open TODOs and suggested next steps

**High priority**
1. **Make the batch fail-safe.** Wrap each `fut.result()` in try/except, log
   the failed clip, still print `Done!` with the clips that succeeded, and
   exit 0 if at least one clip was made. In the web UI, show partial results
   plus an "N of 5 failed" message. This is the most likely fix for the
   "only one clip" complaint.
2. **Fix the 360p fallback.** Show it clearly in the CLI output and in the UI.
   Find out why the `mweb` + PO-token path failed (run with yt-dlp verbose
   output, and check the yt-dlp-getpot-wpc plugin, Chrome and Deno). Consider
   cookies-from-browser as another route. Consider refusing a smart crop under
   720p, or switching to `blur` mode for low-res sources.
3. **Commit the current work.** The hook rewrite is uncommitted, so there's
   no history to roll back to. Pin versions (`pip freeze > requirements.lock`).
4. **Make tracking smoothing independent of the sample rate.** Express the
   EMA and median window in seconds (`alpha = 1 − exp(−dt/τ)`). Add a
   dead-zone (don't pan for small offsets) and a maximum pan speed.
5. **Stop snapping to center when there's no face.** Hold the last position
   and decay slowly. Use center only for long faceless stretches (gameplay).

**Medium**
6. Report why there are fewer clips than requested (padding, video length,
   campaign keyword) in the UI. Consider smaller padding or a minimum gap in
   seconds.
7. Expose the clip count, length range, Whisper model and vertical mode in the web UI.
8. Keep previous outputs: a folder per job instead of clearing `output/`.
   Add a job history list and a cancel button.
9. Tracking accuracy: run S3FD more often or at a larger working width for
   low-res sources. Add a two-shot mode (split-screen or a wider crop) when
   both people talk.
10. Write revised chatbox captions back to the `.txt` files. Add download-all as a zip.

**Low / cleanup**
11. Fix the doubled temp filenames in `_render_segment`.
12. Delete `venv_py39_backup/`. Make the `.bin/ffmpeg` symlink relative, or
    recreate it if broken.
13. Add a quality check for posting-caption hashtags, like the hooks have.
14. Add a small test video plus a smoke test (`--no-funniness --no-hook
    --whisper-model tiny`) so changes can be checked quickly.
15. Split `clip.py` (1,950 lines) into modules: download, signals, hooks, render, cli.
