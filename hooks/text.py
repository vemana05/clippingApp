"""On-screen text hooks: 3-7 bold words shown for the first 2-3 seconds."""
from __future__ import annotations

import re

from .picker import _clean_hook, _llm_json, _pick_model

STYLES = {
    "tease": "tease what happens without giving it away (e.g. 'He did NOT expect this')",
    "question": "ask the question the viewer will need answered (e.g. 'Would you have stayed?')",
    "claim": "a bold, specific claim about what happens (e.g. 'Worst hotel guest ever')",
    "countdown": "tease the #1 moment of a countdown (e.g. 'Wait for number 1')",
    "story": "the most gripping first line of a story, as a short hook (e.g. 'My sister stole my wedding')",
}
_SCHEMA = {"type": "object", "properties": {"hooks": {"type": "array", "items": {"type": "string"}}},
           "required": ["hooks"]}
_STOP = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "is", "was", "it", "i", "you", "he", "she", "they",
         "this", "that", "what", "for", "with", "my", "his", "her", "be", "at", "not", "do", "did", "just", "so"}


def write_text_hooks(content: str, style: str = "tease", n: int = 3, context: str = "",
                     model: str | None = None) -> list:
    """Up to n different hook lines for `content` (a transcript or story),
    best first. Each is 3-7 words, true to the content, no emoji/hashtags."""
    model = model or _pick_model()
    if not model:
        return []
    guide = STYLES.get(style, style)
    prompt = (f"Write {n + 2} different on-screen text hooks for a TikTok video. A hook is 3-7 words in big text "
              f"over the first 2 seconds that makes a scrolling viewer NEED to keep watching. Style: {guide}.\n"
              "Rules: must be true to what actually happens in the content below - never invent events; "
              "no emoji, no hashtags, no quotation marks, no clickbait words like 'insane' unless it truly is; "
              "plain words a 15-year-old uses. Best first.\n"
              + (f"Context: {context}\n" if context else "") + f"\nCONTENT:\n{content[:6000]}")
    j = _llm_json(prompt, _SCHEMA, model, max_tokens=300) or {}
    content_tokens = set(re.findall(r"[a-z']+", content.lower()))
    out = []
    for h in j.get("hooks") or []:
        h = _clean_hook(h)
        if not h or h.lower() in {o.lower() for o in out}:
            continue
        toks = [t for t in re.findall(r"[a-z']+", h.lower()) if t not in _STOP]
        # grounded: at least one content word must appear in the source (blocks made-up events)
        if toks and not any(t in content_tokens or t.rstrip("s") in content_tokens for t in toks) \
                and style not in ("countdown",):
            continue
        out.append(h)
        if len(out) >= n:
            break
    return out


def write_text_hook(content: str, style: str = "tease", context: str = "", model: str | None = None) -> str | None:
    hooks = write_text_hooks(content, style=style, n=1, context=context, model=model)
    return hooks[0] if hooks else None
