#!/bin/zsh
# Gets a Mac ready to make "In this town" videos. Run from the project folder: zsh town/world/setup.sh   (safe to run again)
cd "${0:a:h}/../.." || exit 1; mkdir -p .bin/voices output/town
PY=$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3)
[ -x venv/bin/python ] || "$PY" -m venv venv || { echo "Python is missing: install it from python.org, then run this again"; exit 1; }
venv/bin/python -c "import numpy, PIL, imageio_ffmpeg, kokoro_onnx, whisper" 2>/dev/null || venv/bin/python -m pip install -q numpy pillow imageio-ffmpeg kokoro-onnx==0.6.1 openai-whisper || exit 1
[ -x .bin/ffmpeg ] || { cp "$(venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .bin/ffmpeg && chmod +x .bin/ffmpeg; }
# the free narrator voice (Kokoro, about 120 MB), checked to be the exact files our videos use
get() { [ -f ".bin/voices/$1" ] || { curl -fL --progress-bar "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$2" -o ".bin/voices/$1.part" && mv ".bin/voices/$1.part" ".bin/voices/$1"; }
  [ "$(shasum -a 256 ".bin/voices/$1" 2>/dev/null | cut -d' ' -f1)" = "$3" ] && echo "$1: ok" || echo "$1: MISSING or different, delete .bin/voices/$1 and run this again"; }
echo "--- check"
get kokoro.onnx kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb
get voices.bin voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
.bin/ffmpeg -version | head -1 | cut -c1-40
PATH="$PATH:/Applications/Blender.app/Contents/MacOS"; command -v blender >/dev/null && blender --version | head -1 || echo "Blender: MISSING, install 5.3 from blender.org into Applications"
