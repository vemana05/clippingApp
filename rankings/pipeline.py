"""
Ranking video pipeline, in two stages so the user can edit in between:

  1. pick(...)   sources -> download/transcribe -> candidates -> top N in
                 slot order. Saves plan.json in the job folder.
  2. render(...) plan (possibly edited: swapped / reordered / relabeled)
                 -> hook versions A, B, C, each with a .meta.json.

Sources are dicts: {"url": "https://..."} or {"file": "/path/to/clip.mp4"}.
Room for later: {"channel_search": ...} (search an approved-channels list);
not built yet, see ingest().

CLI (for testing):
  ./venv/bin/python -m rankings.pipeline --topic "Top 5 craziest Speed moments" \
      --url https://youtu.be/... --url ... [--file clip.mp4] [--n 5] [--versions ABC]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import clip as core  # noqa: E402
import moments  # noqa: E402

from rankings import builder, crowd, headtohead, picker, ranker  # noqa: E402

OUTPUT_ROOT = ROOT / "output" / "rankings"
WHISPER_MODEL = "small"


def default_title(topic: str, n: int) -> str:
    t = re.sub(r"\s+", " ", topic or "").strip()
    if not t:
        return f"Top {n} moments"
    if re.match(r"(?i)^(top\s+\d+|ranking)\b", t):
        return re.sub(r"(?i)^top\s+\d+", f"Top {n}", t)
    return f"Top {n} {t}"


def default_caption(topic: str, n: int) -> tuple:
    title = re.sub(r"\*", "", default_title(topic, n))
    words = [w for w in re.findall(r"[A-Za-z0-9]+", topic.lower()) if w not in
             {"top", "the", "of", "and", "most", "moments", "moment", "ranking", "best", "craziest",
              "funniest", "a", "in", "on", str(n)}]
    tags = [f"top{n}", "ranking", "fyp"] + ([words[0]] if words else [])
    return f"{title} 😭", tags


def ingest(sources: list, job_dir: Path, log=print, progress=None) -> list:
    """Downloads / loads and transcribes every source. Returns
    [{url, file, title, duration, words_file, info_file}]."""
    out = []
    for i, s in enumerate(sources):
        if progress:
            progress(f"Getting source {i + 1}/{len(sources)}", 5 + 40 * i / max(1, len(sources)))
        if s.get("channel_search"):
            raise NotImplementedError("Searching approved channels isn't built yet")
        if s.get("url"):
            log(f"Downloading {s['url']}")
            path, info = core.download_video(s["url"], get_comments=True)   # top comments: what viewers loved
            core.save_info_cache(path, info)
        else:
            path, info = core.load_local_video(Path(s["file"]))
        if progress:
            progress(f"Transcribing source {i + 1}/{len(sources)}", 5 + 40 * (i + 0.4) / max(1, len(sources)))
        try:
            words = core.transcribe(path, WHISPER_MODEL)
        except Exception as e:  # no speech at all is fine for a ranking clip
            log(f"  (no transcript for {path.name}: {e})")
            words = []
        wf = job_dir / f"source{i}.words.json"
        wf.write_text(json.dumps(words), encoding="utf-8")
        inf = job_dir / f"source{i}.info.json"
        slim = {k: info.get(k) for k in ("title", "duration", "heatmap", "channel", "uploader", "webpage_url")}
        slim["comments"] = crowd.slim_comments(info.get("comments"))
        log(f"  viewers: {'Most Replayed graph' if slim.get('heatmap') else 'no Most Replayed graph yet'}, "
            f"{len(slim['comments'])} top comments")
        inf.write_text(json.dumps(slim), encoding="utf-8")
        out.append({"url": s.get("url"), "file": str(path), "title": info.get("title") or path.stem,
                    "duration": info.get("duration"), "words_file": str(wf), "info_file": str(inf)})
    return out


SHORTLIST_EXTRA = 3        # this many more than n go head to head, so a strong late find can still get in


def pick(topic: str, sources: list, n: int = 5, job_dir: Path | None = None, log=print, progress=None) -> dict:
    job_dir = job_dir or OUTPUT_ROOT / time.strftime("%Y%m%d-%H%M%S")
    job_dir.mkdir(parents=True, exist_ok=True)
    srcs = ingest(sources, job_dir, log, progress)
    model = moments._pick_model(picker.JUDGE_MODELS)
    if not model:
        log("Local AI (Ollama) isn't available - ranking on loudness / Most Replayed only")
    # judge the whole job one way: if most sources are action (little talking), look at all of them
    fracs = [picker.speech_fraction(json.loads(Path(s["words_file"]).read_text()), float(s.get("duration") or 0))
             for s in srcs]
    action = sum(f < picker.ACTION_SPEECH_FRAC for f in fracs) * 2 > len(fracs)
    cands = []
    for i, s in enumerate(srcs):
        if progress:
            progress(f"Finding moments in source {i + 1}/{len(srcs)}", 45 + 25 * i / max(1, len(srcs)))
        log(f"Finding moments in: {s['title']}")
        words = json.loads(Path(s["words_file"]).read_text())
        info = json.loads(Path(s["info_file"]).read_text())
        # with few sources, look deeper in each so there are enough to choose from
        per = max(6, min(12, (n * 4) // max(1, len(srcs)) + 2))
        cands += picker.find_candidates(Path(s["file"]), info, words, topic, i, max_candidates=per,
                                        log=log, model=model, action=action,
                                        judge_cap=max(30, 90 // max(1, len(srcs))))
    for k, c in enumerate(cands):
        c["id"] = f"c{k}"
    shortlist = ranker.choose(cands, n + SHORTLIST_EXTRA)
    if progress:
        progress("Comparing the best clips head to head", 70)
    comments = {}
    for i, s in enumerate(srcs):
        coms = json.loads(Path(s["info_file"]).read_text()).get("comments") or []
        if coms:
            comments[i] = coms
    votes = crowd.comment_votes(shortlist, comments, model, log) if comments else {}
    rates, same = headtohead.run(
        shortlist, srcs, topic, model, log,
        on_look=(lambda k, t: progress(f"Comparing the best clips head to head ({k} of {t})", 70 + 29 * k / t))
        if progress else None)
    best = ranker.final_order(shortlist, rates, votes, same, n)
    for c in cands:                      # keep what decided the order, for the editor and for checking later
        hit = next((b for b in best if b["id"] == c["id"]), None)
        if c["id"] in votes:
            c["comment_votes"] = votes[c["id"]]
        if c["id"] in rates:
            c["head_to_head"] = rates[c["id"]]
        if hit:
            c["final"] = hit["final"]
    if len(best) < n:
        log(f"Only found {len(best)} distinct moments (asked for {n}) - add more sources for a full list")
    play = ranker.assign_slots(best)
    caption, tags = default_caption(topic, len(play))
    # talk-driven moments (interviews, podcasts) need captions; reaction/action ones don't
    wps = [len(c.get("text", "").split()) / max(1.0, c["end"] - c["start"]) for c in play]
    talky = bool(wps) and sum(wps) / len(wps) >= 1.6
    plan = {"topic": topic, "title": default_title(topic, len(play)), "n": len(play), "sources": srcs,
            "candidates": cands, "entries": [e["id"] for e in play],
            "labels": {e["id"]: e["label"] for e in play},
            "captions": talky, "tease": builder.DEFAULT_TEASES[0], "caption": caption, "hashtags": tags,
            "model": model, "job_dir": str(job_dir), "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    save_plan(plan)
    if progress:
        progress("Moments picked - check them below", 100)
    return plan


def save_plan(plan: dict):
    Path(plan["job_dir"], "plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")


def load_plan(job_dir: Path) -> dict:
    return json.loads((job_dir / "plan.json").read_text(encoding="utf-8"))


def play_entries(plan: dict) -> list:
    """plan['entries'] is a list of candidate ids in PLAY order (#N first).
    Returns full entry dicts with rank, label, source path and words."""
    by_id = {c["id"]: c for c in plan["candidates"]}
    ids = plan["entries"]
    n = len(ids)
    words_cache = {}
    out = []
    for i, cid in enumerate(ids):
        c = dict(by_id[cid])
        src = plan["sources"][c["source_index"]]
        if c["source_index"] not in words_cache:
            words_cache[c["source_index"]] = json.loads(Path(src["words_file"]).read_text())
        c.update(rank=n - i, label=plan.get("labels", {}).get(cid) or c["label"], source=src["file"],
                 words=words_cache[c["source_index"]])
        out.append(c)
    return out


MAX_TOTAL_S = 60.0                     # a Top 5 TikTok that runs past a minute loses people
RANK_CAP_S = {1: 16.0, 2: 13.0}        # #1 gets the most time; the rest get OTHER_CAP_S
OTHER_CAP_S = 11.0
MIN_CAP_S = 7.0
LEAD_S = 3.0                           # keep this much before the moment starts going wrong
NO_AI_LEAD_S = 6.0                     # without the AI's moment: this much before the loudest second
STRETCH = 1.5                          # a clip may run this much past its share rather than lose its start


def _snap_start(t: float, a: float, words: list | None) -> float:
    """Moves a cut-in point back so it doesn't land mid-word, and back to
    the start of the sentence if that's under 2s earlier."""
    if not words:
        return t
    ws = sorted(words, key=lambda w: w["start"])
    for w in ws:
        if w["start"] < t < w["end"]:
            t = w["start"]
            break
    for i, w in enumerate(ws):
        if t - 2.0 <= w["start"] <= t:
            prev = ws[i - 1] if i else None
            if prev is None or prev["word"].rstrip().endswith((".", "?", "!")) or w["start"] - prev["end"] >= 0.5:
                t = w["start"]
                break
    return max(a, round(t - 0.1, 2))


def _snap_end(t: float, b: float, words: list | None) -> float:
    """Moves a cut-out point forward so it doesn't stop mid-word."""
    for w in words or []:
        if w["start"] < t < w["end"]:
            return min(b, w["end"] + 0.1)
    return t


def trim_window(a: float, b: float, peak: float, cap: float, moment: float | None = None,
                words: list | None = None) -> tuple:
    """The part of [a, b] to show when the clip is longer than `cap`.
    The ending is the payoff and the reaction, so it is kept: what goes is
    setup at the start, down to a few seconds before the moment it starts
    going wrong (the AI's `moment`, else a bit before the loudest second).
    If that still runs past `cap` the clip may stretch up to STRETCH x cap
    before anything is cut from the end."""
    if b - a <= cap:
        return a, b
    keep_from = max(a, (moment - LEAD_S) if moment is not None else (peak - NO_AI_LEAD_S))
    start = min(b - cap, keep_from)
    end = min(b, start + cap * STRETCH)
    start = _snap_start(start, a, words)
    end = _snap_end(end, b, words)
    return round(start, 2), round(end, 2)


def fit_length(entries: list, max_total: float = MAX_TOTAL_S, log=print) -> list:
    """Trims entries so the whole video stays around max_total. Only clips
    timed from the picture (fails, stunts) are trimmed; talking clips keep
    their sentences whole. The Rankings tab shows these same trimmed times
    in its previews, so what you check is what gets rendered."""
    caps = {id(e): RANK_CAP_S.get(e["rank"], OTHER_CAP_S) for e in entries}
    fixed = sum(e["end"] - e["start"] for e in entries if not e.get("action"))
    act = [e for e in entries if e.get("action")]
    room = max_total - fixed

    def trimmed(e):
        if not e.get("action"):
            return float(e["start"]), float(e["end"])
        return trim_window(float(e["start"]), float(e["end"]), float(e.get("peak", e["end"] - 2)), caps[id(e)],
                           e.get("moment"), e.get("words"))

    for _ in range(12):           # shrink everyone's share until the whole video fits (or can't shrink more)
        total = sum(b - a for a, b in map(trimmed, act))
        if not act or room <= 0 or total <= room + 1 or all(caps[id(e)] <= MIN_CAP_S for e in act):
            break
        for e in act:
            caps[id(e)] = max(MIN_CAP_S, caps[id(e)] * max(0.6, room / total))
    out = []
    for orig in entries:
        e = dict(orig)
        a, b = trimmed(orig)
        if b - a < e["end"] - e["start"] - 0.2:
            log(f"  #{e['rank']}: trimmed {e['end'] - e['start']:.1f}s to {b - a:.1f}s (cut setup, kept the ending)")
            e["start"], e["end"] = a, b
        out.append(e)
    return out


def final_times(plan: dict, ids: list | None = None) -> dict:
    """{candidate id: (start, end)} as the render will cut them, for the
    entries in `ids` (play order; default the saved order)."""
    p = dict(plan, entries=list(ids or plan["entries"]))
    p["entries"] = [i for i in p["entries"] if i in {c["id"] for c in plan["candidates"]}]
    entries = fit_length(play_entries(p), float(plan.get("max_total") or MAX_TOTAL_S), log=lambda *a: None)
    return {e["id"]: (e["start"], e["end"]) for e in entries}


def render(plan: dict, versions: str = "ABC", log=print, progress=None) -> list:
    job_dir = Path(plan["job_dir"])
    entries = fit_length(play_entries(plan), float(plan.get("max_total") or MAX_TOTAL_S), log)
    spec = {"title": plan["title"], "n": len(entries), "entries": entries, "captions": plan.get("captions"),
            "tease": plan.get("tease"), "topic": plan.get("topic"), "caption": plan.get("caption"),
            "hashtags": plan.get("hashtags")}
    slug = re.sub(r"[^a-z0-9]+", "_", re.sub(r"\*", "", plan["title"]).lower()).strip("_")[:40] or "ranking"
    stamp = time.strftime("%H%M%S")
    results = []
    for k, v in enumerate(versions):
        if progress:
            progress(f"Rendering version {v} ({k + 1}/{len(versions)})", 100 * k / len(versions))
        out = job_dir / f"{slug}_{stamp}_{v}.mp4"
        info = builder.build(spec, v, out, log)
        spec_for_meta = dict(spec, entries=[{kk: vv for kk, vv in e.items() if kk != "words"} for e in entries])
        meta = builder.write_meta(out, spec_for_meta, v, plan["sources"])
        results.append({**info, "version": v, "meta": meta.name, "name": builder.VERSIONS[v]["name"]})
    plan.setdefault("renders", []).append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": results})
    save_plan(plan)
    if progress:
        progress("Done", 100)
    return results


def _web_status(job_dir: Path):
    """Status-file reporting for runs started from the Rankings tab (they
    run as their own process - see web.py)."""
    path = job_dir / "status.json"

    def read():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {"log": []}

    def write(**changes):
        st = read()
        st.update(changes, updated=time.time())
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def log(msg):
        print(msg, flush=True)
        st = read()
        write(log=(st.get("log", []) + [str(msg)])[-40:])

    return write, log, (lambda stage, pct: write(stage=stage, pct=round(pct, 1)))


def web_run(job_dir: Path, kind: str, versions: str = "ABC"):
    write, log, prog = _web_status(job_dir)
    try:
        if kind == "pick":
            req = json.loads((job_dir / "request.json").read_text(encoding="utf-8"))
            auto = req.get("auto")
            if auto:      # one-click: find the video on the approved channels first
                from rankings import autopick
                prog("Looking for a video on your channels", 2)
                vids = autopick.choose_videos(auto.get("channel_id"), log)
                req["sources"] = [{"url": v["url"]} for v in vids]
                req["topic"] = req.get("topic") or autopick.topic_for(
                    " / ".join(v["title"] for v in vids), ", ".join(sorted({v.get("channel_name") or "" for v in vids})),
                    req.get("n", 5))
                auto["videos"] = [{k: v.get(k) for k in ("video_id", "title", "url", "channel_name")} for v in vids]
                (job_dir / "request.json").write_text(json.dumps(req), encoding="utf-8")
                write(topic=req["topic"])
            pick(req["topic"], req["sources"], req.get("n", 5), job_dir, log, prog)
            if auto:
                for v in auto["videos"]:
                    autopick.mark_used(v["video_id"], job_dir.name)
                write(state="rendering", stage="Making the video", pct=0)
                render(load_plan(job_dir), versions, log, prog)
                write(state="rendered", error=None, pid=None)
            else:
                write(state="picked", error=None, pid=None)
        else:
            render(load_plan(job_dir), versions, log, prog)
            write(state="rendered", error=None, pid=None)
    except Exception as e:
        import traceback
        traceback.print_exc()
        s = str(e)
        if "Private video" in s or "unavailable" in s.lower():
            msg = f"One of the YouTube links can't be downloaded (private or removed): {s[:200]}"
        elif isinstance(e, NotImplementedError) or type(e).__name__ == "NoVideo":
            msg = s
        else:
            msg = f"{type(e).__name__}: {s[:300]}"
        write(state="error", error=msg, pid=None)
        sys.exit(1)


def main():
    if len(sys.argv) >= 3 and sys.argv[1] in ("--web-pick", "--web-render"):
        web_run(Path(sys.argv[2]), "pick" if sys.argv[1] == "--web-pick" else "render",
                sys.argv[3] if len(sys.argv) > 3 else "ABC")
        return
    ap = argparse.ArgumentParser(description="Make a Top N ranking video")
    ap.add_argument("--topic", required=True)
    ap.add_argument("--url", action="append", default=[])
    ap.add_argument("--file", action="append", default=[])
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--versions", default="ABC")
    ap.add_argument("--out", help="job folder (default output/rankings/<time>)")
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--render-only", help="job folder with an existing plan.json")
    ap.add_argument("--captions", action="store_true")
    a = ap.parse_args()
    if a.render_only:
        plan = load_plan(Path(a.render_only))
    else:
        sources = [{"url": u} for u in a.url] + [{"file": f} for f in a.file]
        plan = pick(a.topic, sources, a.n, Path(a.out) if a.out else None)
        by_id = {c["id"]: c for c in plan["candidates"]}
        print("\nChosen (play order):")
        for i, cid in enumerate(plan["entries"]):
            c = by_id[cid]
            print(f"  #{plan['n'] - i}  {c['score']:.2f}  src{c['source_index']} {c['start']:.1f}-{c['end']:.1f}s"
                  f"  [{plan['labels'][cid]}]  {c['summary'][:70]}")
        if a.plan_only:
            print(f"\nPlan saved: {plan['job_dir']}/plan.json")
            return
    if a.captions:
        plan["captions"] = True
    for r in render(plan, a.versions):
        print(f"  {r['version']}: {Path(plan['job_dir']) / r['file']}  ({r['duration']}s)")


if __name__ == "__main__":
    main()
