---
name: horror-film
description: Make an animated horror video for any story, with its own characters, places and creature drawn from scratch. Use when Guy types /horror-film, pastes a story to animate, or asks for a video like his reference videos.
---

# Horror film

Input: a story (his words, or an idea to write from). Output: a finished vertical video in the dashboard. Run everything from `stories-work`.

The engine stays the same for every film: `horror-kit/src/studio/engine.tsx` (camera, depth, light, captions, end card) and `rig.tsx` (people that breathe, walk, blink and talk). **Everything the viewer looks at is new for each story.** Never reuse another film's people, places or creature. Read `horror-kit/src/studio/README.md` first, then `stories/seven-knots/` as the example of the quality to match.

1. **Words.** If he gave a script, keep his words exactly. Otherwise write 18 to 26 lines, 80 to 120 seconds:
   - First line is a hook under 16 words. Something small early on that the ending turns around. End on a short line from the creature.
   - One line is one picture, 22 words at most. Real speech, no gore.
   - Don't call a story true unless it is. A folk legend is a legend.
2. **Plan the pictures** before drawing. For each line: where, who, what moves, which word it moves on, how close the camera is. Never the same framing twice in a row. Mix wide, medium, close, hands, feet, objects. Show him this list with the words and wait for his OK, unless he said to just make it.
3. **Start the folder.** Copy `stories/_blank` to `stories/<slug>` and add the slug to `stories/index.ts`.
4. **Cast** (`cast.tsx`). A `Look` for each person: different hair, clothes, size and colours, so each is recognisable as a black shape. Draw the creature by hand; don't put a mask on a person. If it hides as someone, give both the same marks.
5. **Places** (`sets.tsx`). Four to six, each with four depths: sky or wall, far, middle, something close to the lens. Fill them with things from this story's time and place. One light source you can point to in each.
6. **Scenes** (`index.tsx`). One per line, named like its `shot` in `story.json`. Each one needs:
   - a camera move, and something alive while it holds;
   - one clear action, timed to its word with `c.on(/word/i)`;
   - nothing given away before the line says it.
   A scare can be a scene with no words: `"parts": []`, with `pause` as its length. Put the face in the middle of the frame, give it its own loud sound in `sounds/` (gain 2 to 3), then cut to black.
7. **Voices and sounds** (`story.json`). One fixed voice per speaker, described in words, with its own `ref` sentence and a new `voice` name. A sound for each action. Missing sound: put a wav in the story's `sounds/` folder.
8. **Check:** `python -m videotypes.reddit_story.films <slug> --check`. Fix all of it. Don't loosen the check.
9. **Look:** the same command with `--stills` draws every scene at its start, middle and end. Open all three sheets and look at every picture for:
   - faces, hands or the creature behind the captions, or cut off by the edge
   - things the same colour as what's behind them (give them an outline)
   - floating feet, arms through bodies, objects not in the hand
   - the picture not matching the words, or showing the twist early
   - night scenes too dark to read on a phone
   Fix and look again. Expect two or three rounds. Do not render the video until the sheets are clean.
10. **Render:** the same command with nothing after the slug. Then watch it: pull a frame every two seconds and look at those too.
