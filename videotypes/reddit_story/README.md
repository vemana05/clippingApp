## Local setup

From the repository root with the project's virtual environment active, install the neural narrator.

```sh
python -m pip install -r videotypes/reddit_story/requirements.txt
mkdir -p .bin/voices
(cd .bin/voices && python -m piper.download_voices en_US-ryan-medium)
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
curl -fL "$base/kokoro-v1.0.int8.onnx" -o .bin/voices/kokoro.onnx
curl -fL "$base/voices-v1.0.bin" -o .bin/voices/voices.bin
python -m videotypes.reddit_story.voices
bash videotypes/reddit_story/install_comfy.sh
python -m videotypes.reddit_story.dashboard
```

Open http://127.0.0.1:5050/#stories and use Mystery with no uploaded background. Deep Onyx is the dashboard default. Leave the local Ollama server running on port 11434 with llama3.2:3b available. The script is narrated as supplied. The entire recording sets the length of the video. No rewriting service is invoked.

### Illustration pipeline

Whisper aligns the supplied words with the audio. Ollama picks cuts close to natural boundaries and describes the setting, cast, subject and intensity of each shot. The saved timing values are frame counts at 30 fps. The app starts ComfyUI on loopback port 8188 on demand. The fixed local graph uses the [DreamShaper 8 LCM checkpoint](https://huggingface.co/Lykon/DreamShaper), 432 × 768, and one image per scene. No remote inference key is needed. The installer verifies the checkpoint digest and omits the optional ComfyUI workflow gallery. An existing local ComfyUI server must expose that checkpoint name. Review the model terms for your use.

FFmpeg applies slow pushes and pullbacks, intensity-based shake, a vignette, film grain, mild flicker and a brief colour shift at a scary beat. Captions are overlaid last, so they remain steady. The pictures are still illustrations. Character continuity and scene accuracy can vary. Inspect the finished MP4 before posting.

Each job saves story.mp4 and story.json under output/stories/<id>/. An AI scene job also saves storyboard.json and illustrations/sceneNNNN.png. Click the newest story's thumbnails for full-size art. Uploaded video overrides automatic illustration. Classic uses gameplay or a gradient and grouped captions. Nothing is automatically sent to TikTok.

If generation fails, check .bin/comfy.log. Missing or invalid images stop the job instead of replacing them with stock pictures. The optional Reddit finder checks up to three subreddit feeds per local day. If Reddit denies feed access, paste a story you have permission to use.

### Original cartoon horror

Use **Generate video** without entering text. The local renderer
uses Deep Onyx, word timing, a library of vector illustrations and horror
camera effects. It selects an unused scripted episode first. After those
episodes, local Ollama (llama3.2:3b) writes new scripts and chooses from
the same drawings. The artwork can recur. Completed episodes hidden in
the browser still count as used. Use **Generate from text** for your own
script and the existing visual options.

The cartoon renderer chooses a new cast from stored storyboard IDs and times
cuts from the recorded clips. It generates its own sound effects, adds a
closing hold and fade, and checks audio and video length before publishing
the local file. Saved videos are still local. The dashboard's /stories/health
endpoint checks the writer, voice files, subtitle font, encoder and optional
ComfyUI service. Ollama starts on demand when the bundled installation and
models are present. ComfyUI is only needed for custom AI stills and redraws.

### Painted episodes

The Photo Booth uses original illustrations in art/ with a fixed panel order.
After the authored episodes, Generate video uses Ollama to plan a location,
cast and shot descriptions, then renders new artwork with local ComfyUI.
These generated shots take longer than the vector renderer and character
details can vary. Review the scene strip and redraw misses before sharing.
No external API key is needed for those local renders.
