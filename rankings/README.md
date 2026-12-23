# Rankings (Top 5 videos)

Makes countdown videos like the examples in `examples/rankings/`. The look
follows `STYLE_GUIDE.md`.

## How it works

1. **Topic + sources** (YouTube links and/or uploaded clips) go in through the
   Rankings tab, or on the command line (see `pipeline.py`).
2. **Find moments** (`picker.py`): each source is downloaded and transcribed
   with the app's existing code. Then:
   - Loud reaction spikes (`clip.audio_energy_scores`) and YouTube "Most
     Replayed" peaks (`moments.audience_curve`) mark where to look.
   - Each moment is kept inside one clip of a compilation (the cut finder is
     `render.scene_cuts`) and snapped to whole sentences.
   - The local AI (gemma3 through Ollama) looks at 3 frames plus the
     transcript. It scores intensity, topic fit and "makes sense alone", and
     writes the 2-4 word label.
3. **Rank** (`ranker.py`): repeated moments are dropped (same time, same words
   or same picture, e.g. one clip in two compilations). The best 8 then go
   head to head (`headtohead.py`): the AI sees two clips at a time, both ways
   round, and picks the one more people would stop scrolling for. That
   win rate leads the final order, with what viewers did (Most Replayed,
   timestamp comments, and comments the AI matches to a clip, `crowd.py`)
   and the AI's own score backing it up. The same look catches a clip
   re-uploaded by two channels. The strongest moment goes first (#5) and the
   second-strongest goes last (#1).
   One-click prefers source videos at least 4 days old, because YouTube only
   shows Most Replayed by then. Clips that are several incidents edited
   together are skipped.
4. **Check and edit** in the tab: swap, reorder, rename, change the title,
   turn captions on or off.
5. **Render** (`builder.py`) makes versions A, B and C, each with a
   `.meta.json` next to it.

Output lives in `output/rankings/<job>/`.

## Metadata file (for the tracker)

Next to every video `X.mp4` sits `X.meta.json`:

| field | meaning |
|---|---|
| `schema` | format version (1) |
| `video_type` | always `"ranking"` |
| `file`, `created`, `duration` | the video file, when it was made, length in seconds |
| `topic`, `title` | what was typed, and the on-screen title |
| `hook_version` | `"A"`, `"B"` or `"C"` |
| `hook_name`, `hook_description` | what that version does |
| `hook_text` | the tease text shown (null for A) |
| `how_picked` | one line on how the moments were chosen |
| `entries[]` | per entry: `rank`, `label`, `source_url`, `source_title`, `start`, `end` (seconds in the source), `score`, `signals`, `summary` |
| `sources[]` | `url`, `title`, `file` for every source used |
| `caption`, `hashtags` | text to paste when posting |
| `ai_generated` | false (real footage) |

## Changes to shared files

- `webui/server.py`, 2 lines after `app = Flask(__name__)`: these import and
  register the Rankings blueprint (`rankings/web.py`).
- `webui/index.html`, 5 small edits:
  1. A "Rankings" nav button.
  2. An empty `<section id="tab-rankings">`.
  3. `'rankings'` added to the `tabs` list.
  4. One line in `showTab` that calls `loadRankings()`.
  5. A `<script src="/rankings/tab.js">` tag.

  All the tab's UI lives in `rankings/static/tab.js`.

## Needed from the hooks work (Task 2)

Nothing blocks this yet. The tease text for versions B and C is simple
templates for now (`builder.DEFAULT_TEASES`). When the `hooks/` module has a
"write a tease for this moment" function, `builder.py` should call it
instead.

## Not built yet

- Searching an approved-channels list for sources (`ingest()` has a
  placeholder for a `{"channel_search": ...}` source).
