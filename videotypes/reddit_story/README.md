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
python -m videotypes.reddit_story.dashboard
```

Open http://127.0.0.1:5050/#stories. The default Mystery style draws five kinds of night scenes using keywords from the narration. The camera moves over still illustrations. Custom video replaces these scenes. Classic keeps grouped captions and uses a gradient or a file from gameplay/ if no video is uploaded.

The maximum export is 45 seconds. Long scripts and selected Reddit posts are condensed with a local Ollama instance running llama3.2:3b. Use Preview short rewrite to check the script first. Verify facts, anonymity and permissions. If the spoken version runs too long the app requests a shorter version. Very long or unsuitable scripts may fail after four attempts. Failed renders do not publish partial MP4s.

The optional story finder checks up to three subreddit feeds per local day, caches eligible posts in state/stories/ and skips previously rendered IDs. If Reddit denies access paste a story instead. Compare voices plays local MP3s. Natural and Deep horror each have their own samples. Subtle suspense previews the natural voice. The Blend combines George and Onyx.

Each generated video includes a local story.json with the script, word timings, voice and hook. This is a provisional format until shared hooks are available. Use English text with permission and remove private details. Whisper small provides word timing. The Mac voices Samantha and Daniel use the system say command. Ryan uses Piper. Generated MP4s stay in output/stories/ and are not automatically queued or uploaded.
