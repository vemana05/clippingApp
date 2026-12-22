"""
Shared hook + moment code used by every video type (streamer clips, Reddit
stories, Top 5, ...). This file is the stable interface: the functions and
fields below won't change without telling Person B. Internals may.

Interface version: 1 (2026-12-19)

FINDING MOMENTS (streamer clips, Top 5)
    find_moments(words, video_path, info=None, num=5, video_type="streamer", log=print) -> list[dict]
        words      - Whisper words [{"word", "start", "end"}] (clip.transcribe gives these)
        video_path - the source video (its audio is analysed)
        info       - yt-dlp info dict if you have one (title, duration, "heatmap" = Most Replayed)
        Returns the best non-overlapping moments, best first. Each dict:
            start, end   seconds in the source; start is always the start of a sentence
            peak         seconds: the strongest instant (scream / punchline / shocking line)
            w0, w1, peak_w   word indexes into `words`
            score        0..1 combined; scores = {"llm", "audio", "replay", rubric...}
            kind, summary, hook_text (a draft 3-7 word on-screen hook, may be None)
            first_sentence, peak_text, text, picked_by, model
        Works without Most Replayed data; needs Ollama running for the judge.

SIGNALS (if you want them directly)
    excitement_curve(video_path) -> {"hop": 0.1, "score": array 0..1, ...}   audio excitement per 0.1s
    replay_curve(info, duration) -> array 0..1 per second, or None             YouTube Most Replayed

TEXT HOOKS (any video type)
    write_text_hook(content, style="tease", context="") -> str | None
    write_text_hooks(content, style="tease", n=3, context="") -> list[str]   (for A/B/C versions)
        style: "tease" | "question" | "claim" | "countdown" | "story" (or your own description)
        3-7 words, grounded in `content`, no emoji/hashtags.

METADATA (every finished video gets one; the tracker reads these)
    write_metadata(video_path, video_type=..., hook_text=..., hook_version="A", ...) -> Path
    read_metadata(video_path) -> dict | None
    Format: see hooks/metadata.py ("clip-meta/1"), saved as <video>.meta.json next to the .mp4.
"""
from .audio import excitement_curve
from .metadata import SCHEMA as METADATA_SCHEMA, meta_path, read_metadata, write_metadata
from .picker import find_moments, replay_curve
from .text import STYLES as HOOK_STYLES, write_text_hook, write_text_hooks

INTERFACE_VERSION = 1

__all__ = ["find_moments", "excitement_curve", "replay_curve", "write_text_hook", "write_text_hooks",
           "HOOK_STYLES", "write_metadata", "read_metadata", "meta_path", "METADATA_SCHEMA", "INTERFACE_VERSION"]
