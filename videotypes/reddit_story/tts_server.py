"""Voice server for drawn shorts, run with the separate TTS environment (.bin/tts-venv).

Every character has one fixed reference recording (voices/<name>.wav). Each line is spoken by
copying that recording's voice, so a character sounds the same in every line and every video.
Reads one JSON request per line on stdin:
    {"text": ..., "ref_audio": "/path/ref.wav", "ref_text": ..., "seed": ..., "out": "/path/to.wav"}
    {"design": true, "text": ..., "instruct": ..., "seed": ..., "out": ...}   (makes a reference once)
and answers one JSON line on stdout: {"ok": true} or {"error": "..."}.
Exits after IDLE seconds without a request, so the models don't hold memory between renders.
Standalone on purpose: it must not import the app package (different Python environment).
"""
import json
import os
import select
import sys

CLONE = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"
DESIGN = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16"
IDLE = 600


def main():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    # Replies go on a private copy of stdout; anything the libraries print goes to stderr.
    reply = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)
    sys.stdout = sys.stderr

    def answer(obj):
        reply.write(json.dumps(obj) + "\n")
        reply.flush()

    import mlx.core as mx
    import numpy as np
    import soundfile as sf
    from mlx_audio.tts.utils import load_model

    models = {}

    def model(name):
        if name not in models:
            models.clear()  # one model in memory at a time
            models[name] = load_model(name)
        return models[name]

    model(CLONE)
    answer({"ready": True})
    while True:
        ready, _, _ = select.select([sys.stdin], [], [], IDLE)
        if not ready:
            return
        line = sys.stdin.readline()
        if not line:
            return
        try:
            job = json.loads(line)
            mx.random.seed(int(job.get("seed", 0)))
            if job.get("design"):
                m = model(DESIGN)
                parts = m.generate_voice_design(text=job["text"], instruct=job["instruct"], language="English")
            else:
                m = model(CLONE)
                parts = m.generate(text=job["text"], ref_audio=job["ref_audio"], ref_text=job["ref_text"],
                                   lang_code="english")
            audio = np.concatenate([np.array(p.audio, dtype="float32") for p in parts])
            sf.write(job["out"], audio, m.sample_rate)
            answer({"ok": True})
        except Exception as exc:  # report and keep serving
            answer({"error": f"{type(exc).__name__}: {exc}"})


if __name__ == "__main__":
    main()
