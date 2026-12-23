"""Voice server for drawn shorts, run with the separate TTS environment (.bin/tts-venv).

Loads the Qwen3-TTS VoiceDesign model once, then reads one JSON request per line on stdin:
    {"text": ..., "instruct": ..., "seed": ..., "out": "/path/to.wav"}
and answers one JSON line on stdout: {"ok": true} or {"error": "..."}.
Exits after IDLE seconds without a request, so the model doesn't hold memory between renders.
Standalone on purpose: it must not import the app package (different Python environment).
"""
import json
import os
import select
import sys

MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16"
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

    model = load_model(MODEL)
    answer({"ready": True, "rate": model.sample_rate})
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
            parts = list(model.generate_voice_design(
                text=job["text"], instruct=job["instruct"], language="English",
                temperature=job.get("temperature"),
            ))
            audio = np.concatenate([np.array(p.audio, dtype="float32") for p in parts])
            sf.write(job["out"], audio, model.sample_rate)
            answer({"ok": True})
        except Exception as exc:  # report and keep serving
            answer({"error": f"{type(exc).__name__}: {exc}"})


if __name__ == "__main__":
    main()
