"""
Deterministic clip-quality rules (no LLM, no video needed):
sentence splitting, opening repair, title sanitising/validation, guest-name
extraction, dead-air trimming and caption grouping.

Run:  ./venv/bin/python tests/test_quality_rules.py
"""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

import moments  # noqa: E402
import render  # noqa: E402


def words_from(text: str, start: float = 0.0, gap_after: dict | None = None) -> list:
    out, t = [], start
    for i, w in enumerate(text.split()):
        out.append({"word": w, "start": t, "end": t + 0.3})
        t += 0.35 + (gap_after or {}).get(i, 0.0)
    return out


def test_sentences_and_openings():
    ws = words_from("My therapist said find a photo of yourself. And so, I did that and put it up. "
                    "it was amazing to see her every day.")
    sents = moments.build_sentences(ws)
    assert [s["text"].split()[0] for s in sents] == ["My", "And", "it"], [s["text"] for s in sents]
    excl = [False] * len(sents)
    # "And so, I did that" points back -> pulls in the setup sentence
    assert moments.fix_start(1, sents, excl) == 0
    # a lowercase start is a fragment of the previous sentence
    assert moments.fix_start(2, sents, excl) == 0
    # an answer pulls in the question right before it
    qa = moments.build_sentences(words_from("What helps you trust someone? So for me, I would say honesty."))
    assert moments.fix_start(1, qa, [False] * len(qa)) == 0
    assert moments.opening_broken(2, sents) and not moments.opening_broken(0, sents)
    # leading filler is trimmed off the cut
    i = moments.lead_trim_index(ws, sents[1])
    assert ws[i]["word"] == "I", ws[i]["word"]
    print("1. sentences, back-reference + fragment repair, filler trim: ok")


def test_titles():
    s = moments.sanitize_title
    assert s('"Kendall: i lost two really close people."') == "Kendall: I lost two really close people"
    assert s("**THE END IS COMING** 😱 #shorts") == "The end is coming"
    assert s("Kim: a: b") == "Kim: a - b"
    assert s("Kendall: i’m going to show up") == "Kendall: I'm going to show up"
    clip = "my therapist told me to put a photo of myself on my bathroom mirror"
    assert moments.title_ok("Kendall: the photo on my bathroom mirror", clip)
    assert not moments.title_ok("Kendall: this is insane", clip)                     # hype word
    assert not moments.title_ok("Kendall: oh shit, the mirror photo", clip)          # profanity
    assert not moments.title_ok("Kendall: her secret billion dollar empire", clip)   # not grounded in the clip
    assert not moments.title_ok("Mirror", clip)                                      # too short
    print("2. title sanitising + validation: ok")


def test_people():
    p = moments.people_in_title
    assert p("Selena Gomez: I Never Felt Safe Being Myself Until Benny") == ["Selena Gomez", "Benny"]
    assert p("Kim Kardashian on Failing the Bar Exam in Front of Her Kids") == ["Kim Kardashian"]
    assert p("Kim Kardashian's Life Fell Apart Before It Opened Up") == ["Kim Kardashian"]
    assert moments.host_name({"channel": "Jay Shetty Podcast"}) == "Jay Shetty"
    assert p("MICHELLE OBAMA: This Is What Scares Me Most") == ["Michelle Obama"]
    assert p("‘’This is How I KNEW He Was the One!’’ - Selena Gomez & Benny Blanco EXCLUSIVE") == \
        ["Selena Gomez", "Benny Blanco"]
    print("3. guest names from episode titles: ok")


def test_dead_air_and_captions():
    ws = words_from("one two three four five six", gap_after={2: 1.5})  # 1.5s pause after "three"
    iv = render.keep_intervals(ws, 0.0, ws[-1]["end"])
    assert len(iv) == 2, iv
    removed = iv[1][0] - iv[0][1]               # source seconds cut out between the two pieces
    assert 1.0 < removed < 1.6, removed         # most of the 1.5s pause goes, ~KEEP_PAUSE of it stays
    tm = render.TimeMap()
    for a, b in iv:
        tm.add(a, b, "body")
    total_src = ws[-1]["end"]
    assert tm.length < total_src - 1.0, (tm.length, total_src)
    mapped = tm.map_words(ws, "body")
    assert len(mapped) == len(ws) and all(m["start"] < n["start"] for m, n in zip(mapped, mapped[1:]))
    groups = render.caption_groups(words_from("This is a very long sentence. And another one here"))
    assert all(len(g) <= 3 for g in groups)
    assert all(not w["word"].endswith(".") for g in groups for w in g[:-1]), "groups never span a sentence end"
    assert render._clean_caption_word("my -") == "MY" and render._clean_caption_word("really?") == "REALLY?"
    print("4. dead-air trimming, time map, caption grouping/cleanup: ok")


if __name__ == "__main__":
    test_sentences_and_openings()
    test_titles()
    test_people()
    test_dead_air_and_captions()
    print("\nALL QUALITY RULE TESTS PASSED")
