# "In this town" playbook
For Claude (and people) starting on a new computer. This is the way the shower, favela and mom videos were made: our own 3D town in Blender, a free narrator voice, one-word captions, 1 to 2 minutes, vertical.

(The rest of the `town/` folder is the older way: the "In this town" tab in the app, built on a downloaded kit and set up by `town/setup.sh`. Vemana rejected how those videos looked. Use this folder for new videos.)

## 1. Set up (once)
1. Mac: install Blender 5.3 (blender.org) into Applications, then from the project folder run `zsh town/world/setup.sh`. It fetches Python parts, ffmpeg and the voice (about 120 MB) and says what is missing.
   Windows or Linux has not been tried: do the steps in `setup.sh` by hand and make sure `blender` works as a command.
2. Test it (about a minute):
   ```
   venv/bin/python town/world/voice.py example_story output/town/example
   venv/bin/python town/world/film.py example_cut output/town/example.mp4 360x640 6
   ```
   A 4-second video of a boy in a red LEO shirt with his mom, then cats and dogs falling from the sky, means everything works.

## 2. Making a video, in order
1. **Story.** The person gives it. Use their words exactly. If you suggest changes, ask first.
2. **Story file** `<name>_story.py`: copy `example_story.py`. `LINES` holds the words; `"*name"` is a silent moment with its length in `SOUND`. `SAY` corrects how a word sounds, `SLOW` slows a line.
3. **Voice:** `venv/bin/python town/world/voice.py <name>_story output/town/<name>/v1`. Makes `voice.wav` and `timing.json` (when each word is said). Let the person listen before drawing.
4. **Scenes** `<name>_town.py`: copy `example_town.py`. Each scene is one function named like the shot. Everyone and everything from the favela and mom videos is there to reuse; look in `mom_town.py` for how good scenes are built.
5. **Stills first.** Draw at least two at a time:
   `VOICE_WAV="$PWD/output/town/<name>/v1/voice.wav" DAY=1 SCRIPT=<name>_town TOWN_FONT=Montserrat-900.ttf zsh town/world/stills.sh 360x640 8 scene1 scene2`
   Pictures and `sheet.jpg` land in `output/town/look/`. Look at them, fix them, then show the person.
6. **Cut file** `<name>_cut.py`: copy `mom_cut.py`. `SHOTS` = (scene, how the line begins, seconds after the line starts, or a word in it, or `"#1"` for its second sentence). Sounds and music are made there too. Add `--list` to the film command to see how long each shot is without drawing.
7. **Draft:** `venv/bin/python town/world/film.py <name>_cut output/town/<name>/draft.mp4 720x1280 12`
8. **Notes from the person**, then fix. To redraw one shot, raise its number in `VERSION`; everything else is kept.
9. **Final:** the same command with `1080x1920 32`, only after they say yes to the draft.

Measured on Vemana's Mac (M5 Pro, 24 GB): a 70 s video took about 10 minutes for a draft and 29 for a final. Draw one video at a time; two at once doubles the time. Keep the laptop plugged in with the lid open.

## 3. What the files are
| File | What it is |
|---|---|
| `worldkit.py` | Building blocks: materials, houses, street, trees, people, sky, camera, drawing |
| `rig.py` | People with bending arms and legs, mouths that follow the voice, `keys` for poses over time |
| `favela_town.py`, `favela_more.py` | Basketball courts, school, monster, cars, `talk`, `run`, `panic`, `aura`, `quake` |
| `mom_town.py` | Newest and best to copy: Leo, mom, kitchen, diner, lab, moon, bus, army |
| `shower_town.py`, `make.py` | The first video, with its own older builder. Its water, coins and mansion are worth reusing |
| `lantern_town.py` | The night look (glowing lanterns) |
| `voice.py`, `film.py` | The voice, and shots + voice + sound into a finished video |
| `mocap.py`, `huss_dance.npz` | Copies a dance from a video; the saved trend dance |

## 4. The story
- Shape: the rule of the town in the first line, funny examples of it, "but me?" (the hero), the problem, a twist, a warm or funny last line.
- One simple idea you can SEE (showers pay money, whatever mom says happens).
- A first-time viewer must get every line. Every character needs a reason, every payoff a setup. Cut random jokes that do not serve the story, and trend words nobody explains.
- The ending must be clear on the first listen.

## 5. The picture
- Every line shows exactly what it says, and people DO things. Nobody just stands there.
- A new shot about every 2 seconds. Change the angle and the distance: wide, close face, low, high.
- Strong colours: bright day or glowing night, whichever fits the story.
- **The narrator is a character.** Show them speaking first. They mouth the narration: `talk(p)`. Everyone else moves their mouth only on their own quoted words: `talk(p, "the words")`.
- Everyone showers fully clothed. Showers are inside homes.

## 6. Voice and sound
- Adam (`am_adam`), one voice all the way through, whole paragraphs read in one go. Reading sentence by sentence or stretching the sound came out choppy and strange.
- Single words read much slower than .8 come out garbled.
- For a trend, use the real sound, never an imitation, but never show the other person's clip on screen. Credit the creator.
- Songs, clips and finished videos stay off GitHub. The mom video needs none, because its sounds and music are made by the code. The favela video cannot be rebuilt without Vemana's `output/town/favela/clips` folder and the three original videos named at the top of `favela_cut.py`, in Downloads. Ask Vemana for them.

## 7. Check before showing anyone
- Look at a sheet of frames from every shot, and at a talking face at full size: small pictures hid missing mouths once.
- Signs readable, nothing cut off, nobody's head behind the captions, no hair or props over a face.
- Play it with the sound and check that the mouths belong to whoever is speaking.
- Never show a cut-down piece as if it were the whole story.

## 8. Working together
Work on your own branch. Give each video its own `_story`, `_town` and `_cut` files so two people never clash. Shared files (`worldkit.py`, `rig.py`, `favela_town.py`, `favela_more.py`, `film.py`, `voice.py`): add to them, do not change what is there, because older videos use them. Commit or push only when the person asks.
