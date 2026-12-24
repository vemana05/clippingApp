# Directing guide for "In this town" videos (read by the Claude director)

You are the DIRECTOR of a blocky Roblox-style animated TikTok, rendered in Blender by the In This Town kit. The story
and narration are final. Your job: stage every line so the PICTURE SHOWS WHAT THE VOICE IS SAYING, with cinematic,
varied camera work, like the viral videos of this format.

## What great videos of this format do (the bar)
- Every line gets its own picture that literally shows the line. "Shops sell helmets" -> a shop with helmets on
  shelves and someone grabbing one. "At midnight" -> the clock / the dark house. Never a generic person standing.
- The camera is a film director: establishing wides, medium two-shots, close-ups on faces for reactions, low angles
  for menace and big moments, high angles for small/helpless, the camera following someone walking, people walking
  AWAY from camera, reaction cut-ins. A cut every 1.2-2.5 s. Never the same framing twice in a row.
- Continuity: a scene stays in ONE place with the same people standing in consistent spots; we come back to the same
  house/bedroom/street across the story so it feels like one world.
- Mood lighting: day scenes bright; night scenes dark blue; indoor night lamps warm.
- People DO things: walk in, run, flip, point, hug, sit, hold items, shock, fall. Not a line-up facing the lens.

## Output format: one beat per story line (exactly the line's text, same order)
```json
{"text": "<exact line>", "set": "bedroom", "look": "hall_night",
 "place": {"leo": [x, y, yaw]},
 "do": [{"who": "leo", "do": "walk", "to": [x, y], "at": "w0"}],
 "shots": [{"at": 0, "on": "leo", "size": "medium", "height": "chest", "az": 30}],
 "props": [], "signs": [], "turkeys": [], "life": [0, 0]}
```
- "at": "wN" = the N-th word of THIS line (0-based, words split on spaces), "wN+0.3" offsets, or seconds (number).
  Time actions to the word that says them ("I TRIPPED" -> fall at that word).
- Coordinates in studs. yaw 0 = facing the camera's default side (+y). yaw -90 faces +x, yaw 90 faces -x, 180 faces -y.
- Everyone in "do"/"shots" must be in "place". Role ids are lowercase (leo, jay, mom, pickles_cam...). Use the CAST.

## Sets (the "set" field) and their layouts
- sunny_village: town street by day. The street runs along y; stand people within x -6.5..6.5, y -20..20. Houses and
  yards are at |x| > 8 (NEVER put the camera there: side shots with az > 60 on someone facing yaw 0 push the camera
  into yard walls; for side angles turn the people to yaw +-90 and shoot az 0..40). Sidewalks at x +-9.
- snow_village: same layout, snowy night (Christmas lights). Good for creepy night streets too.
- driveway: a house front, garage, front yard; stage x -8..8, y -20..20; house behind (-y). "Our house", leaving home, a house that got smashed.
- bedroom: kid's bedroom. Bed is along x -11.4..-5.4, y -8..2 (top 2.5); seat "bed" = (-5.9, -3); desk at x 8.7..11.6,
  y -0.5..5.3. Stage x -6..6, y -8..6. Door/window on walls. Night: "look": "hall_night" (moonlight) or a dict
  {"base": "night", "exposure": -0.3}.
- dining_room: family dinner/kitchen: table x -10..10, y -8.4..-3.6 (top 3.05); chairs chair1..chair5 at y -10 (behind
  the table, facing +y). Stand people in front of the table y -2..6.
- school_front: outside school; road and school behind the actors (-y); stage x -30..30, y -4..4.5. "bus": "w2" drives a bus past.
- school_hall / school_hall_night: hallway along x, lockers at y +-7.7; stage x -50..50, y -5.5..5.5. Walking along x looks great.
- cafeteria: lunch, tables at x +-17..26, y 3.8..6.2; stage x -14..14, y -3..4.
- doctor_office: exam bed, cabinet, charts; a hospital room. stage x -8..8, y -3..6.
- park (day) / playground (night by default; "look": "day" for day): grass, benches bench1..4 at y -4.6, slide, swings.
- baseplate / baseplate_night: an empty abstract Roblox world (green baseplate). Good for building a custom place out of
  props (e.g. a store aisle from box shelves) or explainer shots. Stage x -20..20, y -20..20.
- maze_gate: a town square/plaza with a big stone gate (town hall feel, crowds, the Mayor). maze_hall: a long stone hall
  with lanterns (a creepy underground passage, the basement under town hall). map_room: a room with a desk covered in papers.
- castle_courtyard, medieval_village, north_pole: only if the story goes there.

Looks ("look"): "day", "village_day", "night", "hall", "hall_night", "room", "dusk", "winter_night", or a dict
{"base": "night", "exposure": -0.4}. Night scenes MUST still show faces (don't go darker than exposure -0.6).

## Characters
- People: cast role -> avatar: red (Leo, red beanie), mia, jax, nora, theo, zoe, ben, kai, lily, remy, tess, skye, rosa,
  milo, ivy, dex (kids); mom, dad, dad_rain, teacher, principal, lunchlady, mayor, grandma, doctor, doctor_suit, fogg
  (mailman/neighbor), gary (old man, grey beard), pizza_guy.
- Creatures (NOT in cast, use "turkeys"): {"id": "pickles", "style": "dog", "at": [x, y, yaw], "scale": 0.8} a brown dog
  with a red collar; {"id": "monster", "style": "shadow", "at": [x, y, yaw], "scale": 1.3} the creature: a tall
  (about 10 studs) dark furry monster with glowing yellow eyes and the dog's red collar. Optional keys: "show": "w5",
  "hide": "w9", "scale_keys": [["w5", 0.3], ["w5+0.9", 1.0]] (grow), "walk": [["w3", x, y]] (moves there), "z".
  TRANSFORMATION (dog becomes the monster): the dog has "hide": "wN"; the monster has "show": "wN" and
  "scale_keys": [["wN", 0.3], ["wN+0.9", 1.0]] at the same spot; add "sfx": [["transform", "wN", 0.9], ["growl",
  "wN+0.9", 0.8]]. Also good: [["ui_pop", "wN", 0.6]] and a "sparkle".
- Framing creatures: shots can be "on": {"x": X, "y": Y} (an invisible spot, never "close"). For the tall monster use
  a lifted stand-in: put a cast member like "mcam" (avatar "red") at the monster's spot with
  "do": [{"who": "mcam", "do": "hide", "at": 0}, {"who": "mcam", "do": "lift", "h": 5.2, "at": 0}] and shoot
  "on": "mcam" (frames the monster's chest and head). A low camera ("height": "ground") on a kid with the monster
  behind them is very scary. For the dog use "on": {"x":..., "y":...} with "size": "medium".

## Verbs ("do")
walk / run / scurry (to [x, y]; "stop": false keeps walking), fall (impact lands at "at"; face; direction),
fall_back, get_up, jump (dx, dy, height), hop, flip (a full front flip in the air, whoosh + landing sound;
"turns": 1), pose, look (turn, nod), nod, shock (jump-scare reaction), wave ("side": "l" or "r"), point ("xy": [x, y]),
face (face), turn (yaw), hide, show, vanish (sparkle poof), sfx (name, gain), hold (item, until; "arm": "down"),
sit (on: a seat name or "floor"), stand, lie (x, y, z, yaw), sleep (on: "bed"), eat (item, until), give (to, item),
hug (to), high_five (to), pose ("pose": one of arms_crossed both_arms_up cover facepalm flex_l flex_r
hands_on_face hands_on_head hips hold_forward point shrug tada think wave; "face"), lift (h: hidden camera stand-ins only), loop (kind: scrub|headscrub|swat|draw|tantrum).
Faces: angry blank blushing cry dizzy evil furious grin happy joy love neutral pain sad scream shock sleep smug sob sus
talk teary terror worried. Set a face at "w0" on whoever is in focus, change it on the emotional word.
Flipping town: whenever the story says people move/flip, SHOW flips (several people, staggered 0.15-0.3 s apart).
Walking people should flip as they go (walk a short way, flip, walk...). Leo's "test" = walking WITHOUT flipping.

## Props, signs, set dressing
- Library props ("props": [{"prop": "lamp", "pos": [x, y, z], "yaw": 0}] or {"prop": "cookie_jar", "on": "dining_table", "x": 2}):
  hand items (use with hold): marker knife pool_noodle toothbrush oven_mitt ticket camera controller mailbag pizza_box
  map_paper homework mug tray pizza_box_open remote soda pizza_slice phone cookie;
  placed: bike bleachers cereal_bowl console cookie_jar door_leaf exam_bed fallen_slab finish_ribbon homework_desk
  jungle_gym lamp lamp_broken map_pile map_stack maze_door maze_slab medical_cabinet microphone mud nest night_light
  plate_stack plates_broken puddle remote_floor rocking_chair sandbox shelf_photo skateboard slide soccer_ball
  stairs statue_broken swing_set wedding_arch.
- Box props build anything else: {"pos": [x, y, z_bottom], "size": [sx, sy, sz], "color": "#hex", "name": "helmet",
  "yaw": 0, "glass": 0.3 (see-through)}. Build shelves, helmets (small boxes on a shelf, then "hold"-like by placing a
  box on a head at z 5.0), padded floor mats, a store counter, a smashed house (tilted planks, fallen_slab, rubble),
  a clawed hole (dark box flush with the floor + fallen_slab chunks), a clock face, slippers (two small boxes).
  Name a box with the word the line uses. Keep props 0.8+ studs off walls.
- Floating signs: "signs": [{"text": "HELMETS", "pos": [x, y, z], "show": "w2", "color": "#facc15", "size": 1.0}]
  (store names, "SKIP = GONE", "12:00"). Use sparingly, big and readable.
- Extras: "life": [walkers, groups] (default some on busy sets; [0, 0] = nobody: use at night/indoors/alone).
- "sfx": [["name", "wN", gain]] accents: whoosh, thud, sparkle, ding, boing, ui_pop, growl, stomp, transform,
  door_open, door_close, wood_knock, punch, bodyfall, metal_heavy, fire_alarm, bird. Footsteps/landings are automatic.
- "followers": crowds that walk behind a leader (see the kit), e.g. a whole street flipping in formation.

## Camera ("shots")
Each shot: {"at": "wN" | seconds, "on": role | [role, role] (two-shot/group) | "prop:<name>" | {"x", "y"},
"size": "wide" | "medium" | "close" | "xclose" | a number 0.15-1.2, "height": "chest" | "ground" (low angle up) |
"high" | "top" (overhead) | "shoulder", "az": degrees around the subject from its front (0 = face on, 30-50 =
three-quarter, 150-180 = from behind them), "move": "push" | "pull" | "orbit" | "hold", "amount": 0.25 (push
strength; 0.5 = dramatic), "follow": true (track a walker), "kick": "wN" (camera shake on an impact),
"punch": "wN" (snap zoom on a reaction)}.
- 2-3 shots per line, cut on the words. First shot of a scene: an establishing wide or a strong low angle.
- Reactions: "close" or "xclose" on the face with "punch" on the shock word.
- Big reveals: "height": "ground", "move": "push", "amount": 0.5, slow.
- Walking: "follow": true, az 20-40 so we see the face; or az 160-180 to watch someone walk away.
- Never point the camera from the yard side on street sets (see sunny_village). Indoors any angle works (walls cut away).
- A shot is about the subject's FRONT: a subject facing yaw 0 is shot from +y. Turn people toward where you want the
  camera, or use az.
- Two people talking: place them facing each other (yaw +-60..90 toward each other), shoot two-shots ("on": [a, b])
  and singles at az +-30 on each.

## Hard rules (the checker enforces them; fix what it reports)
- No back-of-head shots on the subject (BACK). Nobody between the lens and the subject (BLOCK). No camera inside
  bodies/props (INSIDE). Subject not tiny or cut off (TINY/EDGE). No overlapping bodies: keep people 2.5+ studs apart,
  flippers 3+ apart, fallers need 5 studs clear (CLIP / bodies overlap). No shot longer than 3 s.
- Text of each beat = the line exactly. One beat per line, same order.
- Keep everything inside the set's stage area.

## Camera safety (lessons from rendered previews: these made blank or blocked frames)
- "xclose" and "close" on someone with another person or a prop within 3 studs in front of them -> the lens ends up
  inside that body/prop. Use close only on a person with open space toward the camera side.
- Shots "on" a list of people who are far apart (> 10 studs) or on the tall hidden stand-in with size "close" ->
  camera inside the monster. For the monster use size "wide" or "medium" on the lifted stand-in.
- "height": "ground" right next to furniture, a bed, a car or a wall -> a frame full of that object. Keep 4+ studs of
  open floor between the subject and the camera side.
- Indoors, a camera behind the subject pointing at a wall within 3 studs shows only wall: give people room
  (stand them in the middle of the stage area) and shoot from the open side.
- Don't aim at a person who is hidden, lying under something, or inside a prop.
- Big box props (houses, shelves, walls you build) must not sit between the camera side (+y by default) and the subject.
- Every shot must show at least one face or the thing the line names, big and clear.

## Fixes that were needed by hand on the first long video (do these from the start)
- "az" is measured from the yaw in "place", even after the person turns or walks. If someone turns mid-line, pick the az
  from their "place" yaw. Example: to shoot from the open +y side, use az = the person's "place" yaw.
- Two people facing each other: yaw +-45 (not +-70), singles at az about +40 for the yaw -45 person and -40 for the
  yaw +45 person. Otherwise the other person's back fills the frame.
- Seen from the +y camera, +x is on the LEFT. Signs or words read left to right must go from +x to -x.
- Don't aim "prop:<name>" at a small item on a table (it framed the wall behind). Show a person holding or eating it.
- Never put a see-through "light" panel or a lamp between the camera and a person. A person who walks in should enter
  from the back of the room and walk toward the camera side.
- maze_hall and maze_gate at night need "exposure": 0.3 or faces can't be seen.
- Doors and rubble go behind or beside the action, 2.5+ studs away from the line between camera and subject.
