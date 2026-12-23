"""Local status and on-demand startup for the dashboard's story writer."""

import json
import os
import shutil
import subprocess
import threading
import time
from urllib import request
from . import ROOT, voices
from .storyboard import SceneError

startup = threading.Lock()


def writer_status():
    try:
        with request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
            tags = json.load(response)["models"]
        return (
            "ready"
            if any(t["name"] == "llama3.2:3b" for t in tags)
            else "model missing"
        )
    except (OSError, KeyError, ValueError, TypeError):
        return "offline"


def ensure_writer():
    with startup:
        state = writer_status()
        if state == "offline":
            home = ROOT.parent / ".ollama"
            binary = home / "ollama"
            if binary.is_file() and (home / "models").is_dir():
                env = dict(
                    os.environ,
                    OLLAMA_MODELS=str(home / "models"),
                    OLLAMA_HOST="127.0.0.1:11434",
                )
                with (home / "story-writer.log").open("ab") as log:
                    proc = subprocess.Popen(
                        [str(binary), "serve"],
                        cwd=home,
                        env=env,
                        stdin=subprocess.DEVNULL,
                        stdout=log,
                        stderr=log,
                        start_new_session=True,
                    )
                for _ in range(40):
                    time.sleep(0.35)
                    state = writer_status()
                    if state != "offline" or proc.poll() is not None:
                        break
        if state != "ready":
            raise SceneError(
                f"Local writer {state}. Check Ollama and the llama3.2:3b model."
            )


def health():
    import imageio_ffmpeg
    from . import comfy

    return dict(
        writer=writer_status(),
        narration=all(
            (voices.DIR / f).is_file() for f in ["kokoro.onnx", "voices.bin"]
        ),
        captions=(ROOT / "fonts/Montserrat-Black.ttf").is_file(),
        encoder=bool(shutil.which(imageio_ffmpeg.get_ffmpeg_exe())),
        optional_comfy=comfy.ready(),
    )


def encode(*args, cwd, duration, log):
    import imageio_ffmpeg

    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-progress",
        "pipe:1",
        "-nostats",
        *map(str, args),
    ]
    with subprocess.Popen(
        command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True
    ) as proc:
        previous = -1
        for line in proc.stdout:
            field, _, raw = line.strip().partition("=")
            if field == "out_time_us" and raw.isdigit():
                percent = min(99, int(int(raw) / 10000 / duration))
                if percent > previous:
                    log(f"Rendering vertical video · {percent}%")
                    previous = percent
        if proc.wait():
            raise SceneError("Video export failed. Check the disk space and try again.")
