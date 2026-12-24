#!/bin/bash
# Sets up the "In this town" video maker on this computer (one time).
# It downloads the free open-source kit (MIT licence), pins it to the version we tested,
# adds our changes (four-legged people, glass walls, night lighting), and installs its Python packages.
# Blender (free 3D program) must be installed first:  brew install --cask blender
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIT="$ROOT/.bin/town_kit"
PIN=c87e62d1e405a2eef611b1a08c2ab8e3d4a56548
if [ ! -d "$KIT" ]; then
  git clone -q https://github.com/clipsxclipsz2-cmd/in-this-town-studio.git "$KIT"
  git -C "$KIT" checkout -q "$PIN"
  git -C "$KIT" apply "$ROOT/town/kit_changes.patch"
  cp "$ROOT/town/legtest.py" "$KIT/bounce/scenes/legtest.py"
  cp "$ROOT/town/fliptest.py" "$KIT/bounce/scenes/fliptest.py"
fi
PY="$("$ROOT/venv/bin/python" -c 'import sys;print(sys._base_executable)')"
[ -d "$KIT/.venv" ] || "$PY" -m venv "$KIT/.venv"
"$KIT/.venv/bin/pip" -q install numpy scipy pillow opencv-python-headless soundfile pocketsphinx edge-tts requests python-dotenv kokoro-onnx
cd "$KIT"
[ -f settings.json ] || cp settings.example.json settings.json
# On a Mac the kit must draw with Blender (its other drawing engine needs Windows)
"$KIT/.venv/bin/python" - <<'E'
import json; d=json.load(open('settings.json')); d['renderer']='blender'; d.setdefault('team',{})['renderer']='blender'; d.setdefault('voice',{})['max_pause']=1.0
json.dump(d,open('settings.json','w'),indent=2)
E
echo "In this town kit ready at $KIT"
"$KIT/.venv/bin/python" "$ROOT/town/kit_assets/make_sfx.py"
