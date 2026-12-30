# Beat story playbook
For Claude (and people) starting on a new computer. It holds what was learned making eight films. `README.md` lists the films and files; this says how to make a good one. First-person "move your thumb to the beat" videos have their own: `THUMB_PLAYBOOK.md`.

**The product:** 50-60 second vertical TikToks. A true story of a hero, in smooth 3D, no narrator, phonk music, every beat hitting. The feeling to aim for, in Vemana's words: "auraful", bright, beautiful, goosebumps.

## 1. Set up (once)
1. Mac: install Blender 5.3 (blender.org) into Applications, then run `zsh beatstory/setup.sh` from the project folder. It fetches the rest and says what is missing.
   Windows or Linux: `render.sh` and `setup.sh` are Mac scripts. Do the same steps by hand (Python with numpy, opencv-python-headless, pillow; ffmpeg; the mpfb2 clone at the version named in `setup.sh`), set `BLENDER`, `MH_DATA` and `FFMPEG`, and rewrite `render.sh` as one line for that system. This has not been tried yet.
2. Songs are not on GitHub (the rights are not ours). Get the `sounds` folder from Vemana by AirDrop or Drive and put it at `output/beat_stories/sounds/`.
3. Test: `beatstory/render.sh azad_film hook /tmp/bs_test 0.5 12 f=10 f=40` then look at the two pictures in `/tmp/bs_test/hook/`. A moustached man with a pistol in front of a big tree means it works.

## 2. Working together
- Put the hero in `HEROES.md` and push it first.
- Work on your own branch. Each film has its own files, so two films never clash. Shared files (`sets.py`, `people.py`, `modern.py`, `beast.py`, `wild.py`, `pratap_film.py`, `finish_pratap.py`, `captions.py`): add to them, do not change what is there, because every older film uses them.
- Commit or push only when the person asks.

## 3. The story comes first
1. Research it on the web from good sources. Realistic only: no magic, no myths, no "legend says". If a detail is doubtful, leave it out.
2. Send the person a short plot pitch and wait for a yes before building.
3. **The hook is one wild moment, shown at once, in plain words**, usually from the middle of the action. Good: "She fought an empire with her son tied to her back." "He waited 21 years to face one man." Rejected: "They took her kingdom because her son was adopted" (needs explaining). A man standing around is not a hook.
4. After the hook: who, where and why in the first 13 beats or so. Assume the viewer knows no history.
5. ONE goal or relationship, two or three names at most. Say why each turn happens, or cut it. Say who a person is again when they come back.
6. The ending pays off the hook and hurts a little, so people comment.
7. No gore. Never show the death: cut to a bow falling, birds flying up, an empty wedding.

## 4. What makes it hit hard
- **Somewhere new every few seconds:** 25 to 30 clear scene changes a minute. The first Tanaji had 14 and was called weak: same courtyard, same wedding set. Never use one set for more than about 10 beats; in a long duel change the camera angle on every hit.
- **The song must start quiet, drop, go quiet, then hit once more.** Put the hook and the setup in the quiet part, the first big action on the drop, the sad part in the second quiet part, the last image on the final hit.
- **On every beat, something in the scene lands exactly on the beat** (blade, hoof, shot, explosion), then a slow wind-up to the next one. That is `warp_*.py`. Slow motion ON the beat feels like a missed beat. The camera jolts with it, big and small in turn (`HITS`).
- Big fire, smoke, sparks, lightning and flying debris close behind the hero, not small and far away.
- Every film needs two or three "aura" shots: alone on a tower with smoke behind, walking away from an explosion, cape in the wind.
- Do not repeat poses or framing. Standing and swinging at nothing is boring.

## 5. Captions
All in `captions.py`; run it to check reading speed (3.5 words a second at most; people said faster was unreadable). Every line must make sense to someone who knows nothing: "He sent the police the day and the time" confused people, "He sent a letter saying when he'd attack" did not. Leave out side details. One normal sentence at a time, one size, two lines at most, one gold phrase, no red, no full stops, no tag lines like "INDIA, 1921. UNDER BRITISH RULE". No shot without words. The older films still use an older, more confusing style: do not copy it.

## 6. Making a film
The newest and best to copy are `tanaji_film.py` (battle), `azad_film.py` (guns, forest, train) and `raju_film.py` (forest, bows).
1. **People:** `<hero>.py`, built from `people.py` (robes, armour, turbans) or `modern.py` (shirts, coats, uniforms). Design your own face; do not copy an actor or a photo.
2. **Song:** find the speed (bpm) and the second of the first beat, and write down where it is quiet and loud.
3. **Shots:** `<hero>_film.py`. `SHOTS` gives each shot its beats; one `if S == '...'` block builds each. `kit.load(globals())` brings the helpers: `act` (poses on beats), `cine` and `path` (camera), `blast`, `junk`, `burst`, `fires`, `smoke`, `lightning`, `spin` (throw a man), `mavs` / `foes` / `fighter` (soldiers), `place` (copies that cost no memory).
4. **Beat movement:** `warp_<x>.py`. **Finishing:** `finish_<hero>.py`, which patches `finish_pratap.py` with this film's order, hits, quiet parts and effects.
5. **Test every shot small first**, three frames each: `beatstory/render.sh <film> <shot> /tmp/t .33 8 f=100 f=120`, then `venv/bin/python beatstory/sheet.py out.jpg 8 440 /tmp/t/*/*.png` and really look at it.
6. **Full size:** `beatstory/render.sh <film> <shot> <frames folder>` for every shot, three running at a time (24 GB Mac). About 40 pictures a minute on an M5 Pro, so 40 to 60 minutes a film; forests are slower. Do not run tests meanwhile. Laptop plugged in, lid open; the screen may turn off.
7. **Finish:** `FFMPEG=.bin/ffmpeg venv/bin/python beatstory/finish_<hero>.py <frames folder> <song.wav> 0.05 output/beat_stories/<hero>_full.mp4`. Write the second as `0.05`, not `.05`. Frame numbers after `-` instead of the mp4 name finish only those frames.
8. **Check before showing anyone:** `check_beats.py` (0.99 or 1.00), `energy.py`, `captions.py`, and look at finished frames from every shot.

## 7. Mistakes already made
- Clothes poking through each other: look for a leg through a robe or coat, a hand through a knee. `trim` in `tanaji_film.py`, `drop` and `darken` in `azad_film.py` fix it.
- Riders' legs go over the saddle: use `mount` and `RIDE` from `rani.py`, not `pratap.py`.
- Bright cloth under strong light turns white: use a darker colour and no glow.
- Area lights in haze show as glowing squares: set `volume_factor = 0`.
- `kit.py` has a `strike` for riders that hides the sword duel one: `strike = sets.strike`.
- Mixing hand poses that start with 'm' and plain ones crashes: wrap `act` with `safe_act` from `wild.py`.
- Guards in the path of a circling camera give black frames.
- Flying hoops and planks can cover the hero's face: keep `junk` away from him.
- A character must look the right age for the scene.
- 28 samples look the same as 48 and draw almost twice as fast (already the default).

## 8. Handing it over
Give the file, a post caption, the song name, and a reminder that the song's rights are unknown, so add the sound from TikTok's own library when posting. Talk in plain words. Give honest times: a film is two to three hours from approved plot to finished video.
