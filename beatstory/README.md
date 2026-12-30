# Beat stories
True stories in 3D, cut to the beat of a phonk song. **New here? Start with `PLAYBOOK.md`.** For "move your thumb to the beat" videos, `THUMB_PLAYBOOK.md`. Finished videos are in `output/beat_stories/`.

| Film | Shots | Finishing (captions, glow, beat hits, music) | Song, speed |
|---|---|---|---|
| Shivaji | `film.py` | `finish_film.py` | `shivaji_film_sound.wav`, 112.3 bpm |
| Tanaji (version 2) | `tanaji_film.py` (people `tanaji.py`) | `finish_tanaji.py` | `shivaji_film_sound.wav`, 112.33 bpm, first beat 0.05 s |
| Azad | `azad_film.py` (people `azad.py`, trees/train/cars `wild.py`) | `finish_azad.py` | `montagem_polychrome_super_slowed.wav`, 98.25 bpm, first beat 0.131 s |
| Raju | `raju_film.py` (people `raju.py`, trees `wild.py`) | `finish_raju.py` | `shivaji_film_sound.wav`, 112.33 bpm, first beat 0.05 s |
| KGF | `kgf.py` | `finish_kgf.py` | `sample_98bpm_sound.wav`, 98.25 bpm |
| Maharana Pratap | `pratap_film.py` | `finish_pratap.py` | `montagem_polychrome_super_slowed.wav`, 98.25 bpm |
| Rani Lakshmibai | `rani_film.py` | `finish_rani.py` | `rani_film_sound.wav` (made by `song_rani.py`), 118.84 bpm |
| Udham Singh | `udham_film.py` | `finish_udham.py` | `phonk_instinct.wav`, 100 bpm |

Songs are in `output/beat_stories/sounds/`, not in git.

Shared parts:
- `mh.py` loads the free MakeHuman body (CC0). Clone github.com/makehumancommunity/mpfb2 into `.bin/mh_data`, or set `MH_DATA`.
- `people.py`, `modern.py`, `pratap.py`, `rani.py`, `udham.py`: people and clothes. `beast.py`: horse, elephant, chariot.
- `sets.py`: places, props, lights, camera. `look.py`: render settings. `kit.py`: reuses helpers from `pratap_film.py`.
- `captions.py`: the words for the newer films. `wild.py`: trees, train, cars, bows, pistols.
- `warp*.py`: the beat movement (burst exactly on the beat, then a slow wind-up).

Making a film:
1. `beatstory/render.sh <film script> <shot> <frames folder>` for every shot named in the finisher's `EDIT` list (about 35 min per film, three at a time).
2. `FFMPEG=.bin/ffmpeg venv/bin/python beatstory/finish_<film>.py <frames folder> <song.wav> <second of the first beat> <out.mp4>`
3. `check_beats.py`, `check_captions.py` and `energy.py`, then watch it. `sheet.py` puts many frames in one picture.
