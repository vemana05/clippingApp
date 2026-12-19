## Local setup

From the repository root with the project's virtual environment active, install the neural narrator.

```sh
python -m pip install -r videotypes/reddit_story/requirements.txt
mkdir -p .bin/voices
(cd .bin/voices && python -m piper.download_voices en_US-ryan-medium)
python -m videotypes.reddit_story.dashboard
```

Open http://127.0.0.1:5050/#stories. The default Mystery style draws five kinds of night scenes using keywords from the narration. The camera moves over still illustrations. Custom video replaces these scenes. Classic keeps grouped captions and uses a gradient or a file from gameplay/ if no video is uploaded.

The script is read as written. Use English text with permission and remove private details. Whisper small provides word timing. The Mac voices Samantha and Daniel use the system say command. Ryan uses Piper. Generated MP4s stay in output/stories/ and are not automatically queued or uploaded.
