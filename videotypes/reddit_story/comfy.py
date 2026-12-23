"""Local ComfyUI process, fixed node graph and validated scene output."""

import io
import json
import os
import subprocess
import time
from urllib import request, parse, error
from PIL import Image, ImageStat

from . import ROOT
from .storyboard import NEGATIVE, SceneError

BIN = ROOT / ".bin"
HOME = BIN / "ComfyUI"
CHECKPOINT = "DreamShaper8_LCM.safetensors"
URL = "http://127.0.0.1:8188"


def api(path, data=None, timeout=10, binary=False):
    req = request.Request(
        URL + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with request.urlopen(req, timeout=timeout) as r:
        return r.read() if binary else json.load(r)


def ready():
    try:
        return "system" in api("/system_stats", timeout=2)
    except (OSError, ValueError):
        return False


def ensure():
    if ready():
        return
    python = BIN / "comfy-env/bin/python"
    if not python.exists() or not (HOME / "models/checkpoints" / CHECKPOINT).is_file():
        raise SceneError(
            "The local ComfyUI installation or DreamShaper checkpoint is missing."
        )
    with (BIN / "comfy.log").open("ab") as log:
        proc = subprocess.Popen(
            [
                str(python),
                "-u",
                "main.py",
                "--listen",
                "127.0.0.1",
                "--port",
                "8188",
                "--offline",
                "--disable-auto-launch",
                "--disable-all-custom-nodes",
            ],
            cwd=HOME,
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env={**os.environ, "PYTHONPATH": "", "PYTORCH_ENABLE_MPS_FALLBACK": "1"},
        )
    for _ in range(150):
        if ready():
            return
        if proc.poll() is not None:
            break
        time.sleep(1)
    raise SceneError("ComfyUI did not start. Check .bin/comfy.log and retry.")


def workflow(prompt, seed):
    def node(name, **inputs):
        return {"class_type": name, "inputs": inputs}

    return {
        "1": node("CheckpointLoaderSimple", ckpt_name=CHECKPOINT),
        "2": node("ModelSamplingDiscrete", model=["1", 0], sampling="lcm", zsnr=False),
        "3": node("CLIPTextEncode", clip=["1", 1], text=prompt),
        "4": node("CLIPTextEncode", clip=["1", 1], text=NEGATIVE),
        "5": node("EmptyLatentImage", width=432, height=768, batch_size=1),
        "6": node(
            "KSampler",
            model=["2", 0],
            seed=seed,
            steps=8,
            cfg=1.55,
            sampler_name="lcm",
            scheduler="sgm_uniform",
            positive=["3", 0],
            negative=["4", 0],
            latent_image=["5", 0],
            denoise=1.0,
        ),
        "7": node("VAEDecode", samples=["6", 0], vae=["1", 2]),
        "8": node("PreviewImage", images=["7", 0]),
    }


def draw(prompt, seed, path, *, painted=False):
    try:
        graph = workflow(prompt, seed)
        if painted:
            graph["4"]["inputs"][
                "text"
            ] = "photography, photo, photorealism, 3D render, live action, blurry, words, text, watermark, bright cheerful colors, cute, sunny, gore, blood"
            graph["6"]["inputs"].update(steps=8, cfg=1.75)
        job = api("/prompt", {"prompt": graph}, timeout=60)["prompt_id"]
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            time.sleep(1)
            item = api("/history/" + job, timeout=40).get(job)
            if not item:
                continue
            if item.get("status", {}).get("status_str") == "error":
                raise SceneError(
                    "ComfyUI failed to draw a scene. See .bin/comfy.log for the model error."
                )
            desc = item["outputs"]["8"]["images"][0]
            query = parse.urlencode(
                {k: desc[k] for k in ("filename", "type", "subfolder")}
            )
            raw = api("/view?" + query, binary=True, timeout=60)
            with Image.open(io.BytesIO(raw)) as image:
                if (
                    image.size != (432, 768)
                    or ImageStat.Stat(image.convert("L")).stddev[0] < 3
                ):
                    raise SceneError(
                        "ComfyUI returned a blank or invalid picture. Retry the render."
                    )
                image.convert("RGB").save(path)
            return
        raise SceneError(
            "ComfyUI took over ten minutes for one picture. Check its queue before retrying."
        )
    except error.HTTPError as exc:
        raise SceneError(
            f"ComfyUI rejected the illustration request ({exc.code}). Check that DreamShaper 8 LCM is installed."
        ) from exc
    except (OSError, ValueError, KeyError, IndexError) as exc:
        raise SceneError(
            "Lost the local ComfyUI connection. Check .bin/comfy.log and try again."
        ) from exc
