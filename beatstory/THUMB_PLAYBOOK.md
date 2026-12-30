# Thumb videos: "move your thumb to the beat"
For Claude (and people) making the next one with a new character. First one: Chandragupta Maurya, `life_film.py`, 45 seconds. Ask Vemana for `chandragupta_life.mp4` and watch it before starting.

**The product:** the viewer moves a thumb up and down on the phone to a phonk song. For 3 seconds the video shows how. Then they wake up as somebody famous and **live that person's whole life through their own eyes**, with hands, steps and swords moving with the thumb. Same 3D look as our other hero films.

## 1. Rules that came from real feedback
- **It is a story, not a game.** The first version said "Jump! Swing! Shield up!" and was called brainrot. No commands after the opening. The words tell the plot; the body moves on the beat.
- **Thumb up on even beats, down on odd beats**, everything: hands, steps, camera, blinks. `U(b)` in `thumb_film.py` is that curve. In `EDIT`, the scene's own beat minus the song's beat must be an even number, or that scene moves the wrong way.
- **Blinks go with the thumb:** shut on down, open on up.
- **Mix the scenes:** walking, talking, hiding, training, climbing, fighting. Not on a horse or elephant the whole time. New picture about every 2 seconds, no scene longer than about 5 beats unless the camera angle changes.
- **The plot must be clear to someone who knows nothing.** Show the cause, then say what you learn. "Eat from the edges, like the king" confused people; "This boy grabs the hot middle / His mom says 'Edges first' / You get an idea / Take the small towns first" is clear.
- Do not change the animation style.
- **Always a new person.** The ones already used are in `HEROES.md`. Pick someone hella cool with a real rise, fall and comeback. Add your row there and push it before you build.
- **Songs:** only `montagem_polychrome_super_slowed.wav` (98.25 bpm, first beat .131 s), `shivaji_film_sound.wav` (112.33, .05) and `jumpstyle_2003_ultra_slowed.wav` (101.08, .435). Never cut or change a song: the real TikTok sound is attached when posting.
- No gore, no torture, no death shown. No swastikas, even on old temples. Design your own face; never copy an actor or a photo.
- Check facts on the web first. If part of it is a legend, tell Vemana which part, and say so in the comments if asked.

## 2. The shape (song beats, polychrome song)
| Beats | What happens | In the first film |
|---|---|---|
| -1 to 5 | giant thumb over the most beautiful view, arrows, 3-2-1. The full hook is in the very first frame | Move your thumb to the beat |
| 5 to 9 | blink awake, who you are, small label with place and time | You wake up as Chandragupta |
| 9 to 13 | how low you start | A poor boy who plays king |
| 13 (first drop) to 26 | somebody changes your life, you train | A teacher buys you for 1,000 coins |
| 26 to 34 | you go for it and lose everything | You attack the king's city head on |
| 34 to 45 (quiet part) | hide, learn one simple thing | "Edges first" |
| 45 (big drop) to 57 | the comeback | Take the small towns, climb the wall |
| 57 to 65 | you see yourself in the mirror, then the crown | The poor boy is now emperor |
| 65 to 74 (quiet) | the surprising end, eyes close | You give it all away |

Another song has its drops elsewhere: find them first and move the scenes, not the song.

## 3. Setting up (once)
Do section 1 of `PLAYBOOK.md` (Blender 5.3, `zsh beatstory/setup.sh`, the `sounds` folder from Vemana). Then test, from the project folder:

`beatstory/life.sh test life /tmp/thumb_test guide:2 monk:171`

Pictures land in `/tmp/thumb_test/guide` and `/monk`: a giant thumb over an army at sunrise, and men in white walking into the sunrise.

## 4. Making a new one
1. Send a short plot first (one plain line per scene, as in the table) and wait for a yes.
2. Copy `life_film.py` to `<name>_life_film.py`. The name must end in `_life_film.py`: the words, arrows, blinks and checks then work by themselves. From here `<film>` means `<name>_life`.
3. **The hero:** at the line `NEW CHARACTER` in your copy, above the line after it, write your own `chandra()` (keep that name, every scene calls it). Copy the one in `thumb_film.py` and change cloth, metal, skin, face, seed and headgear. For the hero in plain clothes (poor, old, a monk) use `plain('Me', ...)`.
4. **The soldiers:** your own `fighter()` lower down: `foe` and `ally` need clearly different colours.
5. **The scenes:** one `if S == '...'` block each. Start from the closest one:
   - walking and seeing: `vow`, `throne`, `monk` (`walkcam` moves the eyes, `finish_me` gives you hands)
   - lying down: `wake`, `lose`; hiding and watching: `mother`; running: `run`
   - fighting: `train`, `attack`, `edges`; climbing: `siege`; mirror and crown: borrowed from `thumb_film.py`
   - holding something out: `give`; people talking to you: `buy`

   The scenes must fit the new person's own country and time: change the houses, clothes, weapons and sky, not only the names.
6. **Order and look:** `FILM` gives each scene its own beats, `EDIT` puts it on the song, `LOOK` holds drops (`big`, `one`, `flash`, `impact`), quiet parts and lightning. Keep beat 0 without any hit, so the hook is sharp. For another song change `bpm` and `lead` in `LOOK`, and `98.25` in `sets.BEAT` and in `coins`.
7. **The words:** add your film to `FILMS`, `REVEAL` (1) and `LABELS` in `captions.py`, copying the `life` lines. At most 3.5 words a second, one thought per line, `|` splits it in two, `*gold*`.
8. **Look at every scene small** before drawing: `beatstory/life.sh test <film> <folder> scene:beat,beat`. Look at an even and an odd beat of each: do the hands move, are they in view, is anyone facing the wrong way, does anything float?
9. **Rough version** (about 5 minutes on Vemana's M5 Pro): `beatstory/life.sh draw <film> <folder> .33 6`, then finish it as below and watch it for the story.
10. **Full version** (about 25 minutes there) in a NEW folder: `beatstory/life.sh draw <film> <folder>`. It carries on where it stopped, so after changing a scene, delete that scene's folder first.
11. **Finish** (about a minute): `beatstory/life.sh finish <film> <folder> output/beat_stories/sounds/<song>.wav <film>.mp4`. The video lands in `output/beat_stories/`. Good means: no "too fast" or "no words" lines, and a visible hit per beat of 0.95 or more.
12. Watch it, thumb moving. Would someone who never heard of this person get every step?

## 5. Mistakes already made
- `MISSING frames in ['guide']`: the opening starts before beat 0, so `EDIT` begins `(-1, 5, 'guide', 1.7855)`. That number is for the polychrome song: it is 2 minus `lead` x `bpm` / 60 (1.9064 for the Shivaji song, 1.2672 for Jumpstyle).
- Everyone you create needs a pose, or they stand inside the hero.
- People you look at must be turned towards you, and small things (a crown, a bowl) must be held or resting on something.
- Leave a clear gap in front of the eyes: elephants, guards and flags block the view.
- The place label sits above the words; long labels run into them.
- Do not call your own things `fr`, `OUT`, `T0` or `S`: the shared code uses those names.

## 6. Files
`life_film.py` the film · `life_over.py` arrows, 3-2-1, blinks · `thumb_film.py`, `thumb_over.py` the first, game-like version: the eyes-and-hands tools and three scenes come from here, do not copy its commands · `life_parts.py` hut, pot, crown · `kit2.py`, `war.py`, `warp2.py` shared helpers · `finish_war.py` the finishing · `life.sh` runs it all.

## 7. Handing it over
The file, a caption, a comment to pin, the song's name, and which parts are legend. Ask "Whose life should you wake up in next?" in the caption: that is where the next idea comes from.
