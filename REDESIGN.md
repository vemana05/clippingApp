# UI redesign: what changed (for Guy)

Branch: `redesign`. The page is new; almost nothing behind it changed.

## The new page
- One page with three places: **Home** (what's waiting for review, recent videos, sources), **Generate video** (4 steps: pick type → set up → make it → review and send) and **Settings** (TikTok accounts, daily check, voices, system check, activity).
- The old page still works at `http://127.0.0.1:5050/classic` for now.
- Files: `webui/index.html` (shell), `webui/static/app.css`, `webui/static/app.js` (helpers, routing), `webui/static/views.js` (screens), and one file per video type in `webui/static/types/` (`clips.js`, `top5.js`, `stories.js`).
- **Adding a new video type** (gym, love stories…) = one new `types/<name>.js` that calls `registerType({...})` + one `<script>` line in `index.html`. Copy `stories.js` as the template.

## Horror stories (your part)
- Your code is untouched. `webui/server.py` now mounts `videotypes/reddit_story/studio.py` at `/stories` itself, so the stories work however the app is started.
- `dashboard.py` still runs fine. Its three page patches no longer find their targets in the new `index.html`, so they do nothing (harmless). You can delete the patch part whenever you like.
- The new Horror story screens call your existing endpoints (`/stories/generate`, `status`, `recent`, `video`, `board`, `illustrations`, `find`, `sample`, `health`). Discarded stories use your same `reddit-removed-videos-v1` browser key.
- New: horror stories can be sent to TikTok drafts (`POST /api/stories/<key>/send`), with caption + hashtags saved per story (`/api/stories`). It goes through `publisher.py` like the others, labeled AI-generated.
- The progress steps on screen are matched from your `log(...)` messages (`Recording…`, `Finding story beats`, `Animating…`, `Drawing scene…`, `Rendering…`). If you rename those, update `phase()` at the top of `webui/static/types/stories.js`.
- Waiting on you: a way to **cancel** a story that's being made, and the horror format / animation on-off options.

## Back-end changes (small)
- Cancel a running clip job (`POST /api/jobs/<id>/cancel`) or Top 5 job (`POST /api/rankings/jobs/<id>/cancel`).
- Choose how many streamer clips to make (`num_clips`, 1-10).
- `clip.py`: fixed every streamer clip failing with `PicklingError ... getpot_wpc` (the full yt-dlp info was being sent to worker processes).

## Setup on a new Mac
Horror stories need your `videotypes/reddit_story/README.md` setup steps (requirements + the voice files in `.bin/voices`).
