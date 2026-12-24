"""First draft of a story from your idea, written by the free local AI into the template.
It's a starting point: you rewrite the lines and add the jokes in the tab."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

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
        "face": {"type": "string", "enum": core.FACES},
        "mood": {"type": "string", "enum": list(core.MOODS)}},
        "required": ["section", "text", "place", "who", "action", "face", "mood"]}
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
        "The text of each line is ONLY the words the narrator says out loud: never put the place, action or any "
        "label in it.\n"
        "Rules: short punchy spoken sentences; numbers as words; no stage directions; the first line starts with "
        "\"In this town\"; every line must be something blocky characters can act out; keep it kid-safe "
        "(spooky is fine, no gore); about 55 lines in total (about three minutes); the last line is a shock or a cliffhanger.\n"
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
            "options": {"num_predict": 8000, "temperature": 0.8},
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


def _clean_text(t: str) -> str:
    """The AI sometimes pastes the scene name onto the spoken line ("..., street_night"). Strip it."""
    t = str(t or "").strip()
    names = sorted({*core.PLACES, *(v[0] for v in core.PLACES.values()),
                    *(k.replace("_", " ") for k in core.PLACES)}, key=len, reverse=True)
    pat = "|".join(re.escape(n) for n in names)
    for _ in range(2):
        t = re.sub(r"[,;:\-–—(\[]\s*(" + pat + r")\s*[)\]]?\s*([.!?…]*)\s*$", r"\2", t, flags=re.I).strip()
    t = re.sub(r"\b(" + "|".join(re.escape(k) for k in core.PLACES if "_" in k) + r")\b", "", t).strip()
    if t and t[-1] not in ".!?…\"'":
        t += "."
    return t


def tidy(story: dict) -> dict:
    """Keeps only valid choices, so a bad AI answer can't break the storyboard."""
    order = {s["id"]: i for i, s in enumerate(core.SECTIONS)}
    lines = []
    for ln in story.get("lines", []):
        who = [w for w in (ln.get("who") or []) if w in core.ROLES][:3] or ["me"]
        lines.append({"section": ln.get("section") if ln.get("section") in order else "world",
                      "text": _clean_text(ln.get("text", "")),
                      "place": ln.get("place") if ln.get("place") in core.PLACES else "street",
                      "who": list(dict.fromkeys(who)),
                      "action": ln.get("action") if ln.get("action") in core.ACTIONS else "stand",
                      "face": ln.get("face") if ln.get("face") in core.FACES else "neutral",
                      "mood": ln.get("mood") if ln.get("mood") in core.MOODS else "normal"})
    lines.sort(key=lambda ln: order[ln["section"]])     # stable: keeps the order inside a section
    story["lines"] = lines
    cast = dict(story.get("cast") or {})
    for ln in lines:
        for w in ln["who"]:
            if w not in core.CREATURES:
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
        "The text of a line is ONLY the words the narrator says out loud: never put the place, action or any label "
        "in it. If the notes ask for a new idea (a twist, a better ending), really write it: specific, surprising, "
        "set up by earlier lines.\n"
        "Return ONLY the changes, not the whole story. Never write a new line over an existing one: new lines go in "
        "'add'. 'changes' is only for editing a line the notes are about: for each line you change, give its number n and its full "
        "new version (text, place, who, action, face). Lines you don't list stay exactly as they are. Change only what "
        "the notes ask for. If a note is about something on screen (wrong place, wrong action, wrong face, someone "
        "missing), fix that line's place / who / action / face. If a note is about the writing, rewrite those lines in "
        "the same punchy spoken style. To add a line, put it in 'add' with after_n = the line it goes after "
        "(0 = at the very start). To delete lines, list their numbers in 'remove'.\n"
        f"Voice mood per line, one of {', '.join(core.MOODS)}; Choices: place one of {places}; who from {', '.join(core.ROLES)}; action one of {acts}; "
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
    before = {(ln["text"], ln["place"], tuple(ln["who"]), ln["action"], ln["face"]) for ln in story.get("lines", [])}
    new = tidy({**story, "title": out.get("title") or story.get("title", ""), "lines": [ln for ln in lines if ln]})
    new["changed_lines"] = [i for i, ln in enumerate(new["lines"])
                            if (ln["text"], ln["place"], tuple(ln["who"]), ln["action"], ln["face"]) not in before]
    fb = list(story.get("feedback", []))
    if fb:
        fb[-1] = {**fb[-1], "changed": out.get("changed", "")}
    new["feedback"] = fb
    return new


# ------------------------------------------------------------------ Claude (the writer the user prefers)
# Runs the Claude Code that's already on this Mac (the user's own Claude plan). No tools, no files: text in, story out.
CLAUDE_MODEL = "opus"

WRITER = """You write viral "In this town..." TikTok stories: blocky Roblox-style animation, a kid narrator telling it
in first person, past tense, read out by an AI voice at a normal talking pace. The creator brings an absurd idea; you
make it a story people watch to the very end and argue about in the comments.

LENGTH: about THREE MINUTES of story: 55 to 70 lines, 430 to 520 words. That length must be earned: real plot
development all the way through, never filler, never repeating a beat.

THE SHAPE:
1. The hook (first 2 lines): "In this town, ..." state the rule plainly. Creative and clear in five seconds.
2. The world: the rule taken DEAD literally into everyday life. Specific, visual gags that escalate (babies, shops,
   school, sports, pets, weddings, the hospital, the mayor). Concrete nouns. These are the jokes.
3. "But me? ..." the narrator is the exception and has to hide it. Personal, a bit funny, a bit sad.
4. THE CLUE: early on, plant a small detail that seems like throwaway world-building or a joke (a sound, an object,
   a habit, something a character always says). The audience must not notice it matters.
5. The secret and the stakes: who hides it, how, one rule to follow. Show what happens to someone who got caught.
6. Something changes: a trigger that starts the clock.
7. Digging deeper: clues that keep pointing somewhere NEW. Misdirect: make the obvious suspect look guilty, give the
   viewer a theory, then break it. The viewer must not be able to tell how it ends.
8. The night it goes wrong: short, tense lines.
9. THE FIRST TWIST pays off the clue from the start: "that's why..." A fair surprise.
10. After the twist: it gets worse, a choice, a chase, a betrayal, someone it changes.
11. THE CALLBACK + BIGGER TWIST: return to an image or line from the very beginning (the hook or the clue) and flip
    its meaning, revealing something even bigger than the first twist. The last line is a cliffhanger, often a line
    of dialogue from a character using the narrator's name.

CLARITY (most important): every twist must make sense the FIRST time someone hears it, with no pausing or
rewinding. Right after each reveal, the narrator says what it means in one plain line ("I wasn't hiding from the
creature. I was the creature."). No contradictions with the rules you set. Surprising, but never confusing.

STYLE: short spoken sentences, 4 to 14 words. Numbers as words. Quotes for dialogue are fine. Kid-safe: spooky, not
gory. No vague lines ("something bad happens", "everyone loved it"). Every line must be something blocky characters
can SHOW on screen.

Example of the voice and quality (a SHORT 45-second one with a different idea, never copy it; yours is 3 minutes with the full shape above):
In this town, everyone is born with four feet. Two in front... two in back. Babies learn to walk before they can
crawl. Shoe stores only sell shoes in packs of four. And every spring, the whole town marches in the Four Foot Parade.
But me? I was born with only two. The day I was born, my mom made the doctor promise never to tell anyone. She sewed a
fake pair of legs into all my pants. For eleven years, nobody noticed. Mom had one rule. Never take off your shoes in
front of anyone. Not even your friends. Then last night, I heard her on the phone. "They're counting again. If they
find out... they'll take him." At midnight, I followed her to the town hall. The doors were open. Inside, the Mayor
stood in front of a giant glass wall. And behind it were hundreds of kids... every single one of them... with two feet.
Then the Mayor turned around, looked straight at me, and smiled. "Hello, Leo. We've been waiting for you."

How each line is shown (you pick for every line, from fixed lists):
- text: ONLY the words the narrator says. Never put the place, action or any label in it.
- place: where it happens. Night lines use the night places. A continuous scene stays in ONE place for every line,
  including the narrator's thoughts and realizations ("That's why..."), so the video never cuts to a daytime place in
  the middle of a night scene. "void" is only for a cold open or an aside outside any scene.
- who: 1 to 3 people; "me" is the narrator. The first one does the action. Use the person the line is about.
- action: what the first person does, timed to the matching word ("I tripped" -> fall). Use flip, jump, fall, point,
  wave, shock etc. when the line says so; "stand" when nothing happens. Don't make people jump for no reason.
- face: the first person's expression for that line.
- Special characters: "dog" is a blocky pet dog; "creature" is a tall, dark, furry monster with glowing eyes and a red
  dog collar. Action "transform" (who: dog, plus anyone watching) shows the dog turning into the creature on screen,
  timed to a word like "stood", "grew" or "turned". Action "growl" makes the creature growl. Use these for the big
  monster moments; the creature must actually be SEEN in its scenes.
- mood: the PACING of the line (the voice itself never changes). normal for most lines; excited (a bit quicker) for
  the funny world gags; scared and whisper for tension (slower, more pauses); sad when something sad happens (slower,
  long pause after); dramatic ONLY for the few big reveal lines (slow, long pause after); angry for shouting.
  Write for the ear: storytelling rhythm, short sentences, "..." where the narrator should hold a beat."""


def _choices_text() -> str:
    places = ", ".join(f"{k} ({v[0]})" for k, v in core.PLACES.items())
    acts = ", ".join(f"{k} ({v})" for k, v in core.ACTIONS.items())
    return (f"Moods: {', '.join(core.MOODS)}\nPlaces: {places}\nPeople: {', '.join(core.ROLES)}\nActions: {acts}\nFaces: {', '.join(core.FACES)}\n"
            f"Sections in order: " + "; ".join(f"{s['id']} = {s['name']}" for s in core.SECTIONS))


def claude_ready() -> bool:
    return bool(shutil.which("claude") or Path.home().joinpath(".local/bin/claude").exists())


def _claude(prompt: str, schema: dict, log=print) -> dict:
    exe = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    cmd = [exe, "-p", "--output-format", "json", "--json-schema", json.dumps(schema), "--model", CLAUDE_MODEL,
           "--tools", "", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "",
           "--system-prompt", WRITER]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=600, cwd=str(core.JOBS))
    try:
        d = json.loads(r.stdout)
    except Exception:
        raise RuntimeError(f"Claude didn't answer ({(r.stderr or r.stdout or '').strip()[:300]})")
    if d.get("is_error") or not isinstance(d.get("structured_output"), dict):
        raise RuntimeError(f"Claude couldn't write it: {str(d.get('result'))[:300]}")
    return d["structured_output"]


def claude_write(idea: str, notes: str, tone: str, log=print) -> dict:
    log("Claude is writing the story...")
    prompt = (f"THE IDEA: {idea}\n" + (f"WHAT THE CREATOR ALREADY WANTS (use all of it): {notes}\n" if notes else "")
              + f"FEEL: {tone}\n\nWrite the story, line by line, in the sections, with how each line is shown.\n"
              + _choices_text() + "\nAlso a short TikTok title (one or two emojis) and a caption (a hook question "
              "for the comments, no hashtags).")
    sch = _schema()
    sch["properties"]["caption"] = {"type": "string"}
    out = _claude(prompt, sch, log)
    return tidy({"idea": idea, "notes": notes, "tone": tone, "title": out.get("title", ""),
                 "caption": out.get("caption", ""), "lines": out.get("lines", []), "writer": "claude"})


def claude_revise(story: dict, feedback: str, log=print) -> dict:
    log("Claude is rewriting the story with your notes...")
    cur = [{k: ln.get(k, "normal") for k in ("section", "text", "place", "who", "action", "face", "mood")} for ln in story.get("lines", [])]
    past = "\n".join(f"- {f['text']}" for f in story.get("feedback", [])[:-1][-5:])
    prompt = (f"THE IDEA: {story.get('idea', '')}\nCURRENT STORY (title: {story.get('title', '')}):\n"
              f"{json.dumps(cur, ensure_ascii=False, indent=1)}\n\n"
              + (f"EARLIER NOTES (already applied, keep them true):\n{past}\n\n" if past else "")
              + f"THE CREATOR'S NOTES NOW:\n{feedback}\n\n"
              "Give back the whole story with the notes applied. Do what the notes ask, fully and well (if they ask "
              "for a twist or a better ending, write a genuinely good one and plant it earlier if it needs a setup). "
              "Keep the lines the notes don't touch word for word, with the same choices.\n"
              + _choices_text() + "\n'changed': one or two plain sentences telling the creator what you changed.")
    sch = _schema()
    sch["properties"].update(caption={"type": "string"}, changed={"type": "string"})
    sch["required"] = ["title", "lines", "changed"]
    out = _claude(prompt, sch, log)
    before = {(ln["text"], ln["place"], tuple(ln["who"]), ln["action"], ln["face"]) for ln in story.get("lines", [])}
    new = tidy({**story, "title": out.get("title") or story.get("title", ""), "lines": out.get("lines") or cur,
                "caption": out.get("caption") or story.get("caption", ""), "writer": "claude"})
    new["changed_lines"] = [i for i, ln in enumerate(new["lines"])
                            if (ln["text"], ln["place"], tuple(ln["who"]), ln["action"], ln["face"]) not in before]
    fb = list(story.get("feedback", []))
    if fb:
        fb[-1] = {**fb[-1], "changed": out.get("changed", "")}
    new["feedback"] = fb
    return new
