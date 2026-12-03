"""Judge experiments against real Shorts views (uses eval/gt_<episode>.json
from tools/gt_eval.py). Prints Spearman(score, views) per judge variant."""
from __future__ import annotations
import json, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import clip as core, moments
from gt_eval import spearman

VARIANTS = {}

def variant(f):
    VARIANTS[f.__name__] = f
    return f

SCHEMA_V2 = {"type": "object", "properties": {
    "summary": {"type": "string"}, "curiosity": {"type": "integer"}, "personal": {"type": "integer"},
    "specific": {"type": "integer"}, "emotion": {"type": "integer"}, "standalone": {"type": "integer"},
    "payoff": {"type": "integer"}}, "required": ["summary", "curiosity", "personal", "specific", "emotion",
                                                  "standalone", "payoff"]}
W2 = {"curiosity": .25, "personal": .2, "specific": .2, "emotion": .15, "standalone": .1, "payoff": .1}

def v2_prompt(text, title):
    return (
        "You predict how many views a TikTok clip from a celebrity interview podcast will get. Viewers know "
        f'nothing about the episode ("{title}").\n\nCLIP TRANSCRIPT:\n{text}\n\n'
        "Rate 1-10 using the FULL range (1 = nobody watches, 5 = typical clip, 10 = millions of views):\n"
        "- curiosity: after the first two sentences, does a stranger NEED to know what comes next?\n"
        "- personal: does a famous person reveal something private and specific about THEIR OWN life "
        "(relationship, family, a confession, an insecurity, a behind-the-scenes story)? Generic advice or "
        "philosophy anyone could say = 1-3.\n"
        "- specific: concrete details (a named person, an object, a place, a number, a vivid scene) vs "
        "abstract talk.\n"
        "- emotion: funny, moving, surprising or relatable enough to share or comment on.\n"
        "- standalone: understandable with zero context.\n"
        "- payoff: ends on a strong line, reveal or punchline.\n"
        'Reply JSON: {"summary": "...", "curiosity": n, "personal": n, "specific": n, "emotion": n, '
        '"standalone": n, "payoff": n}')

def _v2(text, title, model):
    r = moments._llm_json(v2_prompt(text, title), SCHEMA_V2, model, max_tokens=300, temperature=0.2)
    return sum(W2[k] * int(r[k]) for k in W2) if r else None

@variant
def v1_current_gemma(text, title):
    return None  # filled from gt json

@variant
def v2_gemma(text, title):
    return _v2(text, title, "gemma3:12b")

@variant
def v2_qwen(text, title):
    return _v2(text, title, "qwen3:14b")

@variant
def moments_judge(text, title):
    lines = text.split("\n")
    fake = [{"text": t} for t in lines]
    j = moments.judge_moment(fake, 0, len(fake) - 1, title, "gemma3:12b")
    return j["score"] if j else None


def load(stem):
    d = json.loads((ROOT / "eval" / f"gt_{stem}.json").read_text())
    words = core.transcribe(ROOT / "downloads" / f"{stem}.mp4", "small")
    sents = moments.build_sentences(words)
    return d, sents

if __name__ == "__main__" and sys.argv[1:2] != ["auc"]:
    stems = sys.argv[1].split(",")
    names = sys.argv[2].split(",")
    allres = {n: ([], []) for n in names}
    for stem in stems:
        d, sents = load(stem)
        for n in names:
            xs, ys = [], []
            for r in d["shorts"]:
                a, b = r["sent_range"]
                text = "\n".join(s["text"] for s in sents[a:b + 1])
                sc = r.get("judge") if n == "v1_current_gemma" else VARIANTS[n](text, d["episode"])
                if sc is not None:
                    xs.append(sc); ys.append(r["views"])
            allres[n][0].extend(xs); allres[n][1].extend(ys)
            print(f"{stem} {n}: spearman {spearman(xs, ys):.3f}  scores {[round(x,1) for x in xs]}")
    for n, (xs, ys) in allres.items():
        print(f"ALL {n}: spearman {spearman(xs, ys):.3f} (n={len(xs)})")


def random_windows(sents, info_dur, gt_rows, n=15, seed=7):
    import random
    rnd = random.Random(seed)
    excl = moments.excluded_mask(sents, {}, info_dur)
    out, tries = [], 0
    while len(out) < n and tries < 5000:
        tries += 1
        a = rnd.randrange(len(sents))
        if excl[a]:
            continue
        b = a
        while b + 1 < len(sents) and sents[b]["end"] - sents[a]["start"] < rnd.uniform(30, 60):
            b += 1
        if any(excl[a:b + 1]):
            continue
        s0, e0 = sents[a]["start"], sents[b]["end"]
        if any(min(e0, r["end"]) - max(s0, r["start"]) > 0 for r in gt_rows):
            continue
        out.append((a, b))
    return out


def auc(pos, neg):
    if not pos or not neg:
        return float("nan")
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def run_auc(stems, names):
    for n in names:
        P, N = [], []
        for stem in stems:
            d, sents = load(stem)
            dur = sents[-1]["end"]
            for r in d["shorts"]:
                a, b = r["sent_range"]
                sc = VARIANTS[n]("\n".join(s["text"] for s in sents[a:b + 1]), d["episode"])
                if sc is not None:
                    P.append(sc)
            for a, b in random_windows(sents, dur, d["shorts"]):
                sc = VARIANTS[n]("\n".join(s["text"] for s in sents[a:b + 1]), d["episode"])
                if sc is not None:
                    N.append(sc)
        print(f"AUC {n}: {auc(P, N):.3f}  official mean {sum(P)/max(1,len(P)):.2f} (n={len(P)})  "
              f"random mean {sum(N)/max(1,len(N)):.2f} (n={len(N)})")

if __name__ == "__main__" and sys.argv[1:2] == ["auc"]:
    run_auc(sys.argv[2].split(","), sys.argv[3].split(","))
