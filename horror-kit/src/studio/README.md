# Studio

One engine, any story. A film is a folder in `stories/`; nothing in `engine.tsx` or `rig.tsx` knows about any story.

The frame is 1080 x 1920. Captions sit at y 1420, so keep faces above about y 1300.

## A scene
```tsx
porch: ({ c }) => {
  const t = c.on(/landed/i, 0.3);          // frame the word is spoken; 0.3 = fallback, as a share of the scene
  return <Cam c={c} keys={[{ f: 0, x: 540, y: 960, z: 1 }, { f: t, x: 700, y: 800, z: 1.8 }]} shake={c.f > t && c.f < t + 9 ? 10 : 0}>
    <Porch tod="night" f={c.g}><Person k={GIRL} x={400} y={1600} pose={POSE.stand} feel="fear" f={c.g} /></Porch>
  </Cam>;
},
```
- `c`: `f` frame in the scene, `g` frame in the film, `len` length, `u` 0 to 1, `on(word, fallback, nth)`, `talk(who?)` how open the mouth is.
- `Cam keys`: `x, y` is the point to look at, `z` the zoom, `r` tilt, `cut: true` jumps instead of gliding. It never stands still by itself.
- `Layer d`: depth. 0.05 sky, 0.3 hills, 1 the action, 1.6 close to the lens.
- `Front`: fixed to the screen, after `</Cam>` (curtain, keyhole).
- `ease(f, a, b)` smooth 0 to 1. `snap(f, at)` sudden, overshoots and settles. `wob(g)` slow drift.
- `Light` (glow, cold, red), `Tint`, `Sky`, `Stars`, `Drift` (dust, feathers), `Tuft`.
- `P` a shape with the ink line, `Tube` a limb, branch or rope.

## People
`Person k={Look} pose={POSE.x} feel="fear" turn={-1..1} dir={1|-1} jaw={c.talk()}`. Feet are at `x, y`; an adult is about 620 tall.
`blend(POSE.stand, POSE.offer, ease(...))` moves between poses, `walk(phase)` walks, `inHand` holds something.
Need a new pose, hairstyle or piece of clothing? Add it to `rig.tsx`; keep the existing ones as they are.

## Commands (from `stories-work`)
```
python -m videotypes.reddit_story.films <slug> --check
python -m videotypes.reddit_story.films <slug> --stills
python -m videotypes.reddit_story.films <slug>
```
