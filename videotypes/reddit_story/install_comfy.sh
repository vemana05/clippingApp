#!/bin/bash
# Run once from the checkout of the story module, using Python 3.13.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .bin
cd .bin
if [[ ! -d ComfyUI ]]; then
    git init -q ComfyUI
    git -C ComfyUI remote add origin https://github.com/Comfy-Org/ComfyUI.git
    git -C ComfyUI fetch --depth 1 origin 3345662d7ab15b79fad722a618152b8d3d4dc7a7
    git -C ComfyUI checkout --detach FETCH_HEAD
fi
python3 -m venv comfy-env
# Only the fixed local node graph is used. The example workflow pack is optional.
grep -v '^comfyui-workflow-templates' ComfyUI/requirements.txt > local_requirements.txt
comfy-env/bin/python -m pip install -r local_requirements.txt
comfy-env/bin/python -m pip check
model=DreamShaper8_LCM.safetensors
path="ComfyUI/models/checkpoints/$model"
expected=a4f3e1526c5dc4fcbe342f5c410d83ae202c7a415fcefcbb92e0f93fcd0a87c3
if [[ ! -e "$path" ]]; then
    curl --retry 3 -fL -C - "https://huggingface.co/Lykon/DreamShaper/resolve/main/$model" -o "$path.part"
    echo "$expected  $path.part" | shasum -a 256 -c -
    mv "$path.part" "$path"
else
    echo "$expected  $path" | shasum -a 256 -c -
fi
