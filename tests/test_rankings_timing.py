"""
Rankings: how action moments (sports fails etc.) are cut and chosen.
No video files and no AI needed.

Run:  ./venv/bin/python tests/test_rankings_timing.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rankings import picker, ranker  # noqa: E402

fails = 0


def ok(cond, what):
    global fails
    print(f"  {'ok ' if cond else 'FAIL'}  {what}")
    fails += 0 if cond else 1


print("Cuts and shots")
z = picker.merge_cuts([2.1, 2.2, 2.3, 2.5, 6.6, 6.7, 11.1])
ok(z == [(2.1, 2.5), (6.6, 6.7), (11.1, 11.1)], f"a flashing transition counts as one cut zone: {z}")
shots = picker.shots_from_zones(z, 15.0)
ok(shots[0] == (0.0, 2.05), f"first clip ends before the transition: {shots[0]}")
ok(all(not (2.1 <= a < 2.5) for a, _ in shots), "no clip starts inside the transition graphic")
ok(picker.shots_from_zones([(1.0, 1.0)], 10.0, min_len=3.0) == [(1.0, 10.0)], "clips shorter than the minimum are dropped")
ok(picker.shots_from_zones([], 20.0) == [(0.0, 20.0)], "no cuts = one long take")

print("Timing from the AI's frames")
times = [i + 0.5 for i in range(25)]          # 25 frames, 1s apart, over a 25s single take
j = {"buildup_frame": 12, "peak_frame": 15, "settled_frame": 25}
a, b, peak = picker.window_from_frames(j, times, 1.0, (0.0, 25.0))
ok(peak - a >= picker.LONG_TAKE_LEAD_S, f"long take: at least {picker.LONG_TAKE_LEAD_S}s of run-up before the fail ({a}-{b}, fail at {peak})")
ok(b - peak <= picker.AFTER_PEAK_MAX_S + 0.01, f"ends soon after the fail, not a long lie on the ground ({b})")
ok(picker.MIN_S <= b - a <= picker.MAX_S, f"length within {picker.MIN_S}-{picker.MAX_S}s ({b - a:.1f}s)")
short = [3.0 + 0.5 * i for i in range(7)]       # a 3.5s compilation clip
a, b, _ = picker.window_from_frames({"buildup_frame": 1, "peak_frame": 5, "settled_frame": 7}, short, 0.5, (3.0, 6.5))
ok(3.0 <= a and b <= 6.5, f"never runs past the clip's own cuts ({a}-{b})")
ok(picker.window_from_frames({"peak_frame": 0}, short, 0.5, (3.0, 6.5)) is None, "no fail frame = no window")

print("Choosing")
def cand(src, start, score, intensity=7):
    return {"source_index": src, "start": start, "end": start + 5, "score": score, "text": "",
            "label": f"L{src}{start}", "signals": {"intensity": intensity}}
cs = [cand(0, 0, .9), cand(0, 20, .89), cand(0, 40, .88), cand(1, 0, .5), cand(2, 0, .4), cand(3, 0, .95, intensity=2)]
best = ranker.choose(cs, 5)
ok(sum(c["source_index"] == 0 for c in best) == 2, "one source gives at most 2 entries when there are 3+ sources")
ok(all(c["source_index"] != 3 for c in best), "a moment the AI saw as nothing happening is left out even with a high score")
ok(len(best) == 4, "better a Top 4 than filler")
ok(picker.speech_fraction([{"start": 0, "end": 1}], 10) == 0.1, "speech share = talking time / length")

print("One-click: choosing a video")
from rankings import autopick  # noqa: E402
autopick.rk_channels.channels = lambda: [{"name": "Fails Co", "channel_id": "UC1", "url": "x"},
                                     {"name": "Other", "channel_id": "UC2", "url": "y"}]
autopick.used = lambda: {"usedVid0001": {}}
NOW = 2_000_000_000


def fake(ch):
    if ch["channel_id"] == "UC1":
        return [{"video_id": "usedVid0001", "title": "used", "duration": 600, "views": 10**9, "timestamp": NOW - 3600},
                {"video_id": "shortVid001", "title": "short", "duration": 40, "views": 10**8, "timestamp": NOW - 3600},
                {"video_id": "liveVid0001", "title": "live", "duration": 600, "views": 10**8, "timestamp": NOW - 3600,
                 "live_status": "is_live"},
                {"video_id": "goodVid0001", "title": "Funniest Sports Fails Compilation 2024 | Part 3", "duration": 600,
                 "views": 50_000, "timestamp": NOW - 10 * 3600, "channel_name": "Fails Co"}]
    return [{"video_id": "slowVid0001", "title": "slow", "duration": 600, "views": 1000, "timestamp": NOW - 100 * 3600,
             "channel_name": "Other"}]


quiet = lambda m: None  # noqa: E731
v = autopick.choose_video(None, log=quiet, lister=fake, now=NOW)
ok(v["video_id"] == "slowVid0001", f"a video old enough for Most Replayed beats a newer one ({v['video_id']})")
v = autopick.choose_video(None, log=quiet, lister=lambda ch: fake(ch) if ch["channel_id"] == "UC1" else [], now=NOW)
ok(v["video_id"] == "goodVid0001", f"skips used, too-short and live videos; most views per hour wins ({v['video_id']})")
ok(autopick.choose_video("UC2", log=quiet, lister=fake, now=NOW)["video_id"] == "slowVid0001",
   "a chosen channel only looks at that channel")
try:
    autopick.choose_video("UC9", log=quiet, lister=fake, now=NOW)
    ok(False, "unknown channel refused")
except autopick.NoVideo as e:
    ok("ranking channel list" in str(e), "a channel not on the ranking list is refused: " + str(e))
t = autopick.topic_from_title("Funniest Sports Fails Compilation 2024 | Part 3")
ok(t == "Top 5 Funniest Sports Fails", f"topic made from the title: {t!r}")
t = autopick.topic_from_title("Top 10 Craziest Saves (HD)")
ok(t == "Top 5 Craziest Saves", f"an existing 'Top 10' and junk dropped: {t!r}")

print("Compilations: whole clips")
import numpy as np  # noqa: E402
FPS = picker.VIS_FPS
def mix_of(r, g, b):          # a frame's color mix: one bright level per channel (R, G, B)
    v = [0.0] * 24
    v[r], v[8 + g], v[16 + b] = 1.0, 1.0, 1.0
    return v


blue, sand, red = mix_of(1, 4, 7), mix_of(6, 5, 3), mix_of(7, 1, 1)
colors = [blue] * (20 * FPS) + [sand] * (10 * FPS) + [red] * (10 * FPS)
# a water slide (0-20s) split by two shaky-camera "cuts", then a new clip on sand, then one in red
shots = [(0.0, 7.0), (7.05, 12.0), (12.05, 19.95), (20.0, 29.95), (30.0, 40.0)]
clips = picker.compilation_clips(shots, colors, [])
ok(clips[0] == (0.0, 19.95), f"same colors across cuts = one whole clip (the whole water slide): {clips[0]}")
ok(len(clips) == 3, f"a real change of picture starts a new clip: {clips}")
talk = [{"word": "then", "start": 29.7, "end": 30.3}]
ok(picker.compilation_clips(shots, colors, talk)[-1] == (20.0, 40.0), "someone talking across a cut keeps it one clip")
stretched = [{"word": "I", "start": 26.0, "end": 30.4}]
ok(picker.compilation_clips(shots, colors, stretched)[-1] == (30.0, 40.0),
   "a word the speech-to-text stretched over seconds doesn't join two clips")
ok(picker.compilation_clips([(0, 20), (20.05, 40)], [blue] * (40 * FPS), [], max_len=30) == [(0, 20), (20.05, 40)],
   "a clip never grows past 30s")
beige1, beige2 = mix_of(5, 5, 4), mix_of(5, 5, 4)
beige2[5], beige2[6] = 0.5, 0.5            # nearly the same colors (two beige living rooms)
two_rooms = [beige1] * (10 * FPS) + [beige2] * (10 * FPS)
sim = picker.color_similarity(two_rooms, 9.9, 10.2)
ok(picker.SAME_CLIP_COLOR <= sim < picker.SURE_SAME_COLOR, f"test setup: colors only somewhat alike ({sim:.2f})")
ok(picker.compilation_clips([(0, 9.95), (10.0, 20.0)], two_rooms, [], looks_same=lambda a, b: False)
   == [(0, 9.95), (10.0, 20.0)], "similar colors but a different picture = two different clips")
ok(picker.compilation_clips([(0, 9.95), (10.0, 20.0)], two_rooms, [], looks_same=lambda a, b: True)
   == [(0, 20.0)], "similar colors and the same picture = one clip")
a = {"source_index": 0, "start": 10, "end": 20, "action": True, "text": "", "label": "x"}
b = {"source_index": 0, "start": 20.1, "end": 30, "action": True, "text": "", "label": "y"}
ok(not ranker.near_duplicate(a, b), "two clips back to back in a compilation are different moments")

print("Video length")
from rankings import builder, pipeline  # noqa: E402
ok(pipeline.trim_window(100, 140, 0, 11, moment=135) == (129.0, 140.0),
   "a long setup is cut from the start; the ending (payoff + reaction) is kept")
ok(pipeline.trim_window(100, 123, 0, 11, moment=110) == (107.0, 123.0),
   "it may run past its share rather than start after it goes wrong, and keeps the ending")
ok(pipeline.trim_window(100, 140, 0, 11, moment=105) == (102.0, 118.5),
   "only a clip far past its share loses its end")
ok(pipeline.trim_window(100, 123, 0, 11, moment=122) == (112.0, 123.0), "a moment near the end keeps the end")
ok(pipeline.trim_window(100, 108, 0, 11, moment=104) == (100, 108), "a short clip is never trimmed")
ok(pipeline.trim_window(100, 123, 115, 11) == (109.0, 123.0), "without the AI: from before the loudest second to the end")
said = [{"word": w, "start": t, "end": t + 0.4} for w, t in
        [("who", 126.0), ("did", 126.5), ("this?", 127.0), ("Pluto,", 128.2), ("was", 128.7), ("it", 129.2), ("you?", 129.6)]]
ok(pipeline.trim_window(100, 140, 0, 11, moment=135, words=said) == (128.1, 140.0),
   "a cut-in point moves back to the start of the sentence, not mid-sentence")
ents = [{"rank": 5 - i, "start": 0, "end": 25, "peak": 10, "action": True} for i in range(5)]
fit = pipeline.fit_length(ents, 60, log=lambda *a: None)
total = sum(e["end"] - e["start"] for e in fit)
ok(total <= 60.5, f"five 25s clips fit in about a minute: {total:.1f}s")
ok(fit[-1]["end"] - fit[-1]["start"] >= fit[0]["end"] - fit[0]["start"], "#1 gets at least as long as #5")
talk = [{"rank": 1, "start": 0, "end": 40, "peak": 10, "action": False}]
ok(pipeline.fit_length(talk, 30, log=lambda *a: None)[0]["end"] == 40, "talking clips keep their sentences whole")
cols = [0.0] * 100
cols[85:95] = [5.0] * 10
ok(builder.action_center(cols, 0.75) > 0.55, "a wide clip's zoom follows where things move")
ok(builder.action_center([0.0] * 100, 0.75) == 0.5, "nothing moving: zoom in the middle")

print("Viewers and head to head")
from rankings import crowd, headtohead  # noqa: E402
coms = crowd.slim_comments([{"text": "2:31 💀", "like_count": 900}, {"text": "the guy on the slide had me crying",
                            "like_count": 50}, {"text": "First!", "like_count": 3}, {"text": " ", "like_count": 1}])
ok(coms[0]["likes"] == 900 and len(coms) == 3, "comments saved most-liked first, empty ones dropped")
ok([c["text"] for c in crowd.usable(coms)] == ["the guy on the slide had me crying"],
   "only comments that can describe a clip are matched (no bare timestamps, no 'First!')")
ok(crowd.comment_votes([], {0: coms}, None) == {}, "no AI: no comment votes, nothing breaks")
rng = np.random.default_rng(1)
fa = rng.normal(size=(10, 576))
fb = fa[[1, 3, 5, 7, 9, 0, 2]] + rng.normal(scale=0.3, size=(7, 576))
fc = rng.normal(size=(10, 576))
for f in (fa, fb, fc):
    f -= f.mean(axis=1, keepdims=True)
    f /= f.std(axis=1, keepdims=True)
ok(headtohead.visual_match(fa, fb) > 0.8, "the same footage (re-uploaded, a bit noisier) is caught as a repeat")
ok(headtohead.visual_match(fa, fc) < 0.3, "different footage is not a repeat")


def cand(i, src, score, aud=None):
    return {"id": f"c{i}", "source_index": src, "score": score, "signals": {"audience": aud}, "label": f"x{i}"}


sl = [cand(0, 0, 0.90), cand(1, 1, 0.85), cand(2, 2, 0.80), cand(3, 0, 0.78), cand(4, 1, 0.70, aud=0.9)]
order = ranker.final_order(sl, {"c0": 0.2, "c1": 0.5, "c2": 0.9, "c3": 0.6, "c4": 0.6}, {}, [("c1", "c2")], 4)
ids = [c["id"] for c in order]
ok(ids[0] == "c2", f"the clip that wins head to head leads, not the one the AI scored highest: {ids}")
ok("c1" not in ids, "a repeat of a clip already in keeps only the stronger copy")
ok(ids.index("c4") < ids.index("c3"), "viewers (Most Replayed) lift a clip with equal wins")
ok(len(ranker.final_order(sl, {}, {}, [], 5)) == 5, "no AI: falls back to the scores")

mot = [5.0] * 300 + [0.1] * 50 + [5.0] * 100
ok(picker.still_fraction(mot, 30, 35) == 1.0 and picker.still_fraction(mot, 0, 10) == 0.0,
   "a title card (picture standing still) is told apart from footage")
ok(not picker.is_graphic(Path("missing.mp4"), 0, 10, mot), "moving footage is never treated as a title card")

print("Blurred side filler")
from rankings import builder  # noqa: E402
filler = [0.1] * 100 + [6.0] * 120 + [0.1] * 100        # sharp phone clip in the middle, blur on both sides
e = builder.filler_edges(filler)
ok(e is not None and abs(e[0] - 100 / 320) < 0.03 and abs(e[1] - 220 / 320) < 0.03, f"finds the real picture's edges: {e}")
normal = [5 + (i % 7) for i in range(320)]                  # an ordinary full-frame video
ok(builder.filler_edges(normal) is None, "a normal video is never cropped")
one_side = [0.1] * 100 + [6.0] * 220
ok(builder.filler_edges(one_side) is None, "blur on only one side isn't filler")

print("One-click: several channels")
def fake3(ch):
    base = {"duration": 600, "timestamp": NOW - 3600, "channel_name": ch["name"]}
    return [{**base, "video_id": ch["channel_id"] + "_a", "title": "a", "views": 9000},
            {**base, "video_id": ch["channel_id"] + "_b", "title": "b", "views": 100}]
vs = autopick.choose_videos(None, log=quiet, lister=fake3, now=NOW)
ok({v["channel_name"] for v in vs} == {"Fails Co", "Other"}, "any channel: one video from each channel")
vs = autopick.choose_videos("UC1", log=quiet, lister=fake3, now=NOW)
ok([v["video_id"] for v in vs] == ["UC1_a", "UC1_b"], "one chosen channel: its best 2 videos")

print(f"\n{'All checks passed.' if not fails else f'{fails} check(s) FAILED.'}")
sys.exit(1 if fails else 0)
