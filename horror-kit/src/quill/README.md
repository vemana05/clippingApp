# Approved look: Miss Quill

Guy approved this animation. All new horror shorts use it. Where this differs from `STYLE.md`, this folder wins.

**Preview:** `npx remotion studio`. `MissQuill` is the first test; `QuillStory` is what the app renders.

## Style (this folder)
- `kit.tsx`: wobbly outlines (`Boil`), arms and fingers (`Limb`), outlined shapes (`P`), kid's hands, grain and vignette (`Finish`)
- `Quill.tsx`, `Shots.tsx`, `index.tsx`: the Miss Quill test. The quality bar, not a character to reuse.

## Stories (`story/`)
- `people.tsx`: mom, dad, grandpa, grandma. Skin, hair and clothes change with the story title. Eyes, mood and jaw are props.
- `creatures.tsx`: the monsters. `stranger` builds a new design from the story title. `CreatureHead` for close-ups, `Creature` for whole bodies.
- `sets.tsx`, `places.tsx`: rooms and props
- `Story.tsx`: `shotFor()` draws the older sixteen-beat stories; `taleShot()` draws free-form tales, any shot in any order

`videotypes/reddit_story/tales.py` writes and checks the stories. Its `SHOTS` list must match `taleShot()`; `test_tales.py` checks that.

## Keep the animation level
Every shot has a slow camera push with sway, something alive while it holds, and one sudden move that overshoots and settles. Long lines cut to a second angle. Render stills of any new shot and look at them before a full video.

Stories with a `close_shot` still use the older `Story` composition in `src/story`.
