"""First draft of a story from your idea, written by the free local AI into the template.
It's a starting point: you rewrite the lines and add the jokes in the tab."""
from __future__ import annotations

import json
import re
import sys
import urllib.request

from town import core

sys.path.insert(0, str(core.ROOT))
MODEL = "gemma3:12b"

EXAMPLE = """Example of the style (a different idea, don't copy it):
In this town, everyone's footprints glow at night, and the color shows what you really are.
Humans leave blue footprints. Dogs and cats leave green ones.
But there's one color everyone is terrified of. Red.
For sixteen years I followed one rule: if you see red footprints, run.
But every night at midnight, my parents left the house.
Last night I followed them into the forest, and the footprints got bigger.
Then I heard my mom's voice behind me. "Sweetheart, you weren't supposed to see this."
"""


def _schema() -> dict:
    line = {"type": "object", "properties": {
        "section": {"type": "string", "enum": [s["id"] for s in core.SECTIONS]},
        "text": {"type": "string"},
        "place": {"type": "string", "enum": list(core.PLACES)},
        "who": {"type": "array", "items": {"type": "string", "enum": list(core.ROLES)}},
        "action": {"type": "string", "enum": list(core.ACTIONS)},
        "face": {"type": "string", "enum": core.FACES}},
        "required": ["section", "text", "place", "who", "action", "face"]}
    return {"type": "object", "properties": {"title": {"type": "string"},
                                             "lines": {"type": "array", "items": line}},
            "required": ["title", "lines"]}


def _prompt(idea: str, notes: str, tone: str) -> str:
    secs = "\n".join(f'- {s["id"]} ({s["lines"]} line{"s" if s["lines"] > 1 else ""}): {s["hint"]}' for s in core.SECTIONS)
    places = ", ".join(f"{k} = {v[0]}" for k, v in core.PLACES.items())
    acts = ", ".join(f"{k} = {v}" for k, v in core.ACTIONS.items())
    return (
        "Write a short narrated story for a viral TikTok in the \"In this town...\" format: blocky Roblox-style "
        "characters, a narrator kid telling it in first person, past tense.\n\n"
        f"THE IDEA: {idea}\n"
        + (f"WHAT THE CREATOR ALREADY KNOWS (use it): {notes}\n" if notes else "")
        + f"TONE: {tone}\n\n"
        f"Write it in these sections, in order, one sentence per line:\n{secs}\n\n"
        "Rules: short punchy spoken sentences; numbers as words; no stage directions; the first line starts with "
        "\"In this town\"; every line must be something blocky characters can act out; keep it kid-safe "
        "(spooky is fine, no gore); about 18 lines in total; the last line is a shock or a cliffhanger.\n"
        "For the world and problem sections, leave room for jokes: make those lines simple and concrete so the "
        "creator can swap in their own jokes.\n\n"
        f"For EVERY line also choose how it's shown:\n- place: one of {places}\n"
        f"- who: 1 to 3 people from {', '.join(core.ROLES)} (\"me\" is the narrator; the first one does the action)\n"
        f"- action: one of {acts}\n- face: the first person's face, one of {', '.join(core.FACES)}\n"
        "Night scenes should use the night places. Keep the same place for a few lines in a row when the story "
        "stays there.\n\n" + EXAMPLE + "\nAlso give a short TikTok title (with one or two emojis).")


def write(idea: str, notes: str = "", tone: str = "creepy mystery", log=print) -> dict:
    import clip
    if not clip._ensure_ollama_ready():
        raise RuntimeError("The free local AI (Ollama) isn't running, so no draft. You can still write the lines yourself.")
    body = {"model": MODEL, "stream": False, "format": _schema(),
            "options": {"num_predict": 2500, "temperature": 0.8},
            "messages": [{"role": "user", "content": _prompt(idea, notes, tone)}]}
    log("Writing a first draft with the free local AI...")
    req = urllib.request.Request(f"{clip.OLLAMA_HOST}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(json.loads(r.read())["message"]["content"] or "{}")
    return tidy({"idea": idea, "notes": notes, "tone": tone, "title": out.get("title", ""), "lines": out.get("lines", [])})


def blank(idea: str, notes: str = "", tone: str = "") -> dict:
    """The empty template (when there's no AI, or you'd rather write it all yourself)."""
    lines = []
    for s in core.SECTIONS:
        for i in range(s["lines"]):
            lines.append({"section": s["id"], "text": "In this town, " if s["id"] == "hook" else "",
                          "place": "street", "who": ["me"], "action": "stand", "face": "neutral"})
    return tidy({"idea": idea, "notes": notes, "tone": tone, "title": "", "lines": lines})


def tidy(story: dict) -> dict:
    """Keeps only valid choices, so a bad AI answer can't break the storyboard."""
    order = {s["id"]: i for i, s in enumerate(core.SECTIONS)}
    lines = []
    for ln in story.get("lines", []):
        who = [w for w in (ln.get("who") or []) if w in core.ROLES][:3] or ["me"]
        lines.append({"section": ln.get("section") if ln.get("section") in order else "world",
                      "text": str(ln.get("text", "")).strip(),
                      "place": ln.get("place") if ln.get("place") in core.PLACES else "street",
                      "who": list(dict.fromkeys(who)),
                      "action": ln.get("action") if ln.get("action") in core.ACTIONS else "stand",
                      "face": ln.get("face") if ln.get("face") in core.FACES else "neutral"})
    lines.sort(key=lambda ln: order[ln["section"]])     # stable: keeps the order inside a section
    story["lines"] = lines
    cast = dict(story.get("cast") or {})
    for ln in lines:
        for w in ln["who"]:
            cast.setdefault(w, core.ROLES[w])
    story["cast"] = {k: (v if v in core.AVATARS else core.ROLES.get(k, "red")) for k, v in cast.items()}
    return story


def _overlap(a: str, b: str) -> float:
    wa, wb = set(re.findall(r"[a-z']+", a.lower())), set(re.findall(r"[a-z']+", b.lower()))
    return len(wa & wb) / max(1, min(len(wa), len(wb)))


def revise(story: dict, feedback: str, log=print) -> dict:
    """Applies your notes ("the mom should be angry, the fall is too early, add a joke about...") to the
    story and storyboard. Only what the notes ask for should change."""
    import clip
    if not clip._ensure_ollama_ready():
        raise RuntimeError("The free local AI (Ollama) isn't running, so it can't apply notes. Use 'Edit it myself'.")
    current = [{"n": i + 1, **{k: ln[k] for k in ("section", "text", "place", "who", "action", "face")}}
               for i, ln in enumerate(story.get("lines", []))]
    places = ", ".join(f"{k} = {v[0]}" for k, v in core.PLACES.items())
    acts = ", ".join(f"{k} = {v}" for k, v in core.ACTIONS.items())
    past = "\n".join(f"- {f['text']}" for f in story.get("feedback", [])[-5:])
    prompt = (
        "You are editing a short narrated \"In this town...\" TikTok story with blocky Roblox-style characters. "
        "Below is the current story: one line per sentence, each with how it's shown (place, who is in it - the "
        "first one acts - action, and the first person's face).\n\n"
        f"CURRENT STORY (title: {story.get('title', '')}):\n{json.dumps(current, ensure_ascii=False, indent=1)}\n\n"
        + (f"EARLIER NOTES (already applied):\n{past}\n\n" if past else "")
        + f"THE CREATOR'S NOTES NOW (do exactly this):\n{feedback}\n\n"
        "Return ONLY the changes, not the whole story. Never write a new line over an existing one: new lines go in "
        "'add'. 'changes' is only for editing a line the notes are about: for each line you change, give its number n and its full "
        "new version (text, place, who, action, face). Lines you don't list stay exactly as they are. Change only what "
        "the notes ask for. If a note is about something on screen (wrong place, wrong action, wrong face, someone "
        "missing), fix that line's place / who / action / face. If a note is about the writing, rewrite those lines in "
        "the same punchy spoken style. To add a line, put it in 'add' with after_n = the line it goes after "
        "(0 = at the very start). To delete lines, list their numbers in 'remove'.\n"
        f"Choices: place one of {places}; who from {', '.join(core.ROLES)}; action one of {acts}; "
        f"face one of {', '.join(core.FACES)}.\n"
        "Also give the title (the same one unless the notes ask to change it) and one sentence saying what you changed.")
    item = _schema()["properties"]["lines"]["items"]
    chg = {"type": "object", "properties": {"n": {"type": "integer"}, **item["properties"]},
           "required": ["n"] + item["required"]}
    add = {"type": "object", "properties": {"after_n": {"type": "integer"}, **item["properties"]},
           "required": ["after_n"] + item["required"]}
    schema = {"type": "object", "properties": {"title": {"type": "string"}, "changed": {"type": "string"},
                                               "changes": {"type": "array", "items": chg},
                                               "add": {"type": "array", "items": add},
                                               "remove": {"type": "array", "items": {"type": "integer"}}},
              "required": ["title", "changed", "changes"]}
    body = {"model": MODEL, "stream": False, "format": schema,
            "options": {"num_predict": 1500, "temperature": 0.3},
            "messages": [{"role": "user", "content": prompt}]}
    log("Applying your notes with the free local AI...")
    req = urllib.request.Request(f"{clip.OLLAMA_HOST}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        out = json.loads(json.loads(r.read())["message"]["content"] or "{}")
    lines = [dict(ln) for ln in story.get("lines", [])]
    if not (out.get("changes") or out.get("add") or out.get("remove") or out.get("title") != story.get("title")):
        raise RuntimeError("The AI didn't change anything. Try saying it another way, or use 'Edit it myself'.")
    keys = ("section", "text", "place", "who", "action", "face")
    wants_add = bool(re.search(r"\b(add|another|extra|new|more) (a |an |one |two )?(line|joke|sentence|part)", feedback.lower()))
    adds_extra = []
    for c in out.get("changes") or []:
        i = int(c.get("n", 0)) - 1
        if not 0 <= i < len(lines):
            continue
        old_t, new_t = lines[i]["text"], str(c.get("text") or lines[i]["text"])
        if wants_add and _overlap(old_t, new_t) < 0.3:
            adds_extra.append({**{k: c.get(k) for k in keys}, "after_n": i + 1, "section": lines[i]["section"]})
            continue                                   # a new line written over an old one: keep both
        lines[i].update({k: c[k] for k in keys if k in c and c[k] not in (None, "")})
    adds = sorted((out.get("add") or []) + adds_extra, key=lambda a: -int(a.get("after_n", 0)))   # from the end: numbers stay valid
    gone = {int(n) - 1 for n in out.get("remove") or []}
    lines = [ln if i not in gone else None for i, ln in enumerate(lines)]
    for a in adds:
        at = max(0, min(len(lines), int(a.get("after_n", 0))))
        prev = next((ln for ln in reversed(lines[:at]) if ln), None)
        lines.insert(at, {**{k: a.get(k) for k in keys}, "section": a.get("section") or (prev or {}).get("section", "world")})
    new = tidy({**story, "title": out.get("title") or story.get("title", ""), "lines": [ln for ln in lines if ln]})
    fb = list(story.get("feedback", []))
    if fb:
        fb[-1] = {**fb[-1], "changed": out.get("changed", "")}
    new["feedback"] = fb
    return new
