"""Runs one step of an 'In this town' job in its own process (the tab starts it; progress goes to status.json).

    python -m town.pipeline draft <job id>      free local AI fills in the template
    python -m town.pipeline preview <job id>    quick small video
    python -m town.pipeline final <job id>      full 1080x1920 video
"""
from __future__ import annotations

import sys
import traceback

from town import core, draft, stage


def main(cmd: str, job_id: str):
    d = core.job_dir(job_id)
    story = core.read_json(d / "story.json", {})

    def log(msg):
        print(msg, flush=True)
        core.set_status(d, stage=msg)
    try:
        if cmd == "draft":
            core.set_status(d, state="drafting", stage="Writing a first draft...")
            try:
                args = (story.get("idea", ""), story.get("notes", ""), story.get("tone", "creepy mystery"))
                try:
                    new = draft.claude_write(*args, log=log)
                except Exception as e:
                    log(f"Claude couldn't write it ({e}). Using the free local AI instead.")
                    new = draft.write(*args, log)
            except Exception as e:
                log(f"No AI draft ({e}). Starting from the empty template.")
                new = draft.blank(story.get("idea", ""), story.get("notes", ""), story.get("tone", ""))
            core.write_json(d / "story.json", new)
            core.set_status(d, state="story", stage="Edit the story, then make a preview")
        elif cmd in ("revise", "revise_preview"):
            core.set_status(d, state="drafting", stage="Applying your notes...", error=None)
            fb = (story.get("feedback") or [{}])[-1].get("text", "")
            try:
                story = draft.claude_revise(story, fb, log)
            except Exception as e:
                log(f"Claude couldn't apply the notes ({e}). Using the free local AI instead.")
                story = draft.revise(story, fb, log)
            core.write_json(d / "story.json", story)
            if cmd == "revise_preview":
                core.set_status(d, state="rendering", quality="preview", stage="Drawing a new preview...")
                stage.build(job_id, story, "preview", log)
                core.set_status(d, state="previewed", stage="Ready")
            else:
                core.set_status(d, state="previewed" if (d / "preview.mp4").exists() else "story",
                                stage="Notes applied", story_newer=True)
        elif cmd in ("preview", "final"):
            core.set_status(d, state="rendering", quality=cmd, stage="Starting...", error=None, story_newer=False)
            stage.build(job_id, story, cmd, log)
            core.set_status(d, state="previewed" if cmd == "preview" else "done", stage="Ready")
    except Exception as e:
        traceback.print_exc()
        core.set_status(d, state="error", error=str(e)[:600])
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
