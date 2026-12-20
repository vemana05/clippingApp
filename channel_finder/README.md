# Channel finder

Checks your approved YouTube channels every day for new videos, picks the most
promising ones, and clips them one at a time. The clips land in **Review**
like any other clips. Nothing is sent to TikTok until you approve it.

It lives at the top of the **Automation** tab.

## How it decides

For every channel that's switched on, it lists the newest ~30 uploads (no
downloading) and drops anything that is:

- older than the look-back window (default **3 days**)
- already clipped or picked before
- a YouTube Short, under **8 minutes**, or over **3 hours**
- a live stream that hasn't finished

Each remaining video gets a score out of 100:

| Points | What it measures |
|---|---|
| up to 50 | Views compared with what the channel usually gets **by that age**. 1x usual = 25, 2x = 50, half = 0. "Usual" = the median views of the channel's older videos. Since a video gets most of its views in its first 2 days, a 12-hour-old video is compared with a quarter of the usual number. |
| up to 20 | How recent it is. Just posted = 20, at the edge of the window = 0. |
| up to 30 | Has a YouTube "Most Replayed" graph (15), plus up to 15 more if the graph has a clear spike: a moment people rewatch a lot. |

The best ones are picked, up to **2 videos per day** (each gives up to 5 clips;
TikTok allows about 5 drafts a day per account). That limit counts every check
on the same day, so pressing "Check now" again won't pick more.

**Note:** YouTube only shows the Most Replayed graph once a video is about 3–4
days old, so with a 3-day window it's usually not there yet. A 5-day window
lets it count more often, at the cost of picking slightly older videos.

## When it runs

- **Check now** button, any time.
- **Every day** at the set time (default 9:00) while the app is open.
- If the app was closed at that time, it checks as soon as the app is opened.
- If a daily check fails completely (say, no internet), it tries again every hour that day.

Picked videos wait in a queue and go to the normal clipper **one at a time**,
only when nothing else is clipping.

## Where things are stored

`channel_finder/data/` (not in git, it's per computer):

- `channels.json`: nickname and on/off per channel. The channel list itself is
  the app's approved list (`sources.json`, Sources tab).
- `settings.json`: the settings above.
- `state.json`: last check, and the queue of picked videos.
- `log.jsonl`: every check (what was found, picked, skipped and why) and every
  clip job (started / done / failed).

## Test

    ./venv/bin/python tests/test_channel_finder.py

Uses fake YouTube data, so it needs no internet and never touches your real files.
