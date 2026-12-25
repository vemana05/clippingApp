#!/bin/zsh
# Gets a Mac ready to make beat stories. Run from the project folder: zsh beatstory/setup.sh   (safe to run again)
cd "${0:a:h}/.." || exit 1; mkdir -p .bin output/beat_stories/sounds
PY=$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3)
[ -x venv/bin/python ] || "$PY" -m venv venv || { echo "Python is missing: install it from python.org, then run this again"; exit 1; }
venv/bin/python -c "import cv2, numpy, PIL, imageio_ffmpeg" 2>/dev/null || venv/bin/python -m pip install -q numpy opencv-python-headless pillow imageio-ffmpeg || exit 1
[ -x .bin/ffmpeg ] || { cp "$(venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .bin/ffmpeg && chmod +x .bin/ffmpeg; }
# free body models (CC0), the exact version the films were made with
[ -f .bin/mh_data/src/mpfb/data/3dobjs/base.obj ] || { git clone -q https://github.com/makehumancommunity/mpfb2.git .bin/mh_data && git -C .bin/mh_data checkout -q 30c159e4632ce72a6c0c6ec9650987cf432608cc; }
echo "--- check"
.bin/ffmpeg -version | head -1 | cut -c1-40
[ -f .bin/mh_data/src/mpfb/data/3dobjs/base.obj ] && echo "body models: ok" || echo "body models: MISSING"
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"; [ -x "$B" ] && "$B" --version | head -1 || echo "Blender: MISSING, install 5.3 from blender.org into Applications"
n=$(ls output/beat_stories/sounds 2>/dev/null | grep -c wav); echo "songs: $n (ask Vemana for the sounds folder, it goes in output/beat_stories/sounds)"
