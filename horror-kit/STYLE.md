# Horror-cartoon house style

> **Approved look (Dec 23): `src/quill/`.** Read `src/quill/README.md` first. Where it differs from this
> file, `src/quill/` wins. Finished example: `out/miss-quill-test.mp4`.

Written from studying the frames in `ref/` (taken from `examples/horror/example4.mp4`, the main look,
and `example3.mp4`, the story beats). Match the *style* below. Never copy the reference characters,
story, text or layouts: every video gets its own characters and script.

## Format
- 1080 x 1920, 30 fps, vertical. All art is SVG drawn in code. No image generators.
- Safe area: keep faces and captions inside x 90–990. The bottom 260 px and the right edge get
  covered by app buttons, so nothing important goes there.

## Palette
Muted, dirty, dark. Nothing saturated except one red accent per shot.

| Role | Hex | Use |
|---|---|---|
| Ink | `#1b140e` | every outline, deepest shadow |
| Shadow | `#2a2219` | top of frame, corners, under furniture |
| Wall olive | `#5d5a3c` / `#4a4830` | wallpaper, paneling |
| Wood | `#6b4a2b` / `#4d3420` | floors, doors, frames |
| Rug red | `#7a2c27` | rugs, curtains, the one accent |
| Paper | `#d9cfb2` | notes, labels, pale faces |
| Skin | `#e2b48c` / shade `#b98663` | people |
| Night blue | `#1d2a3c` | windows, moonlit sets |
| Warm light | `#f3d58a` | the single light source and its glow |

Colors never go pure black or pure white: the darkest fill is Shadow, the brightest is Paper or Warm light.

## Outlines
- Thick and dark: 7–9 px at 1080 wide for characters and props in front, 4–6 px for background sets.
- Uneven and hand-drawn: lines "boil". An SVG `feTurbulence` + `feDisplacementMap` filter on every
  outlined layer, displacement scale 4–6 px, with a new turbulence seed every 4 frames. The fills
  boil together with their lines, so nothing slides apart.
- Rounded joins and caps. No perfect geometric shapes in front: every shape gets the wobble.

## Texture and lighting
- Flat fills with a grimy paper grain on top: fine noise (`feTurbulence` fractalNoise, high
  frequency) multiplied at about 18% over the whole frame, plus a few larger blotchy stains on walls.
- One warm light source per shot (lamp, ceiling pendant, phone screen, moon through a window). A soft
  radial glow around it; everything else falls off into Shadow. Strong vignette, darkest at the top.
- Flicker: the light source dips to about 60% on single frames, a few times per shot. Never a smooth fade.
- Shapes are shaded with one flat darker tone on the side away from the light. No gradients on objects.

## Framing
- First person: the viewer is a kid. Their hands and sleeves (one fixed sleeve color per story) sit
  in the bottom quarter when they're touching, holding, hiding or reacting. A held object (phone, note,
  flashlight) is drawn big and close.
- Shot types: wide room, face close-up (fills about 70% of the width), peeking through a gap (frame
  mostly dark, one bright slit), held object, upside down (a character hanging from the top edge),
  doorway (character framed by a door at the end of a corridor with a rug leading to it).
- Low, slightly wide-angle camera: floors and rugs recede to a vanishing point near the frame center.
- Monsters are tall and thin with long necks and limbs. They break the frame: heads come in from the
  top, arms reach in from the side.

## Captions
- Bold rounded sans (Arial Rounded MT Bold, falling back to Arial Black), centered, in the lower third
  (center at about 66% of the height), 2 short lines at most, 64–72 px.
- One color per speaker: narrator white `#f4f1e8`, kid yellow `#f5d547`, monster pale mint `#bfe9c4`,
  other characters get their own light tint. Thin dark outline plus a soft shadow so they read on any set.
- The caption is the line being spoken right now; it changes on the line, never mid-word.

## Motion timing
- Hard cut every 2–5 seconds, always on a line of dialogue. No crossfades, no wipes.
- Shots mostly hold. Camera: slow push-in (about 4% scale per shot) plus a slight handheld sway
  (a few pixels, slow and irregular). No constant floaty motion.
- Monsters hold very still, then move suddenly: about 4–6 frames to get there, overshoot about 10%,
  then settle in 6–10 frames. Then hold still again.
- Small life: blinks every 2–4 seconds (2 frames closed), a slight idle breathing on people, hands
  twitch now and then.
- The jaw opens with the volume of that character's voice.
- Outline boil runs all the time, at 7.5 changes per second (every 4 frames).

## End card
Dark background, "WHAT DO YOU DO?" in big white rounded bold type, two numbered choice boxes
(one white outline, one yellow), "COMMENT 1 OR 2" under them.

## Don'ts
- No gore, no realistic textures, no photographs, no AI images.
- No characters, names, text or layouts from the reference videos.
- No smooth gradients across a whole shape, no glossy highlights, no drop-shadow "flat design" look.
