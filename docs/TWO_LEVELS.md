# Two levels: what changed and who builds what
Read `docs/CONTRACT.md` and `docs/RENDER.md` first, look at `reference/` (never copy, publish or commit it), then this. This file wins where they differ.

The owner's words: make the game amazing, make level 1 less dark and a bit bigger, add a second level that moves through the ship.

Boot: `/` = level 1 (`src/level/layout.js`, `YardMission` in `src/core/mission.js`), `/?level=2` = level 2 (`src/level/ship/layout.js`, `ShipMission` in `src/core/mission_ship.js`). `G.layout.id` is 1 or 2. Level code is imported dynamically: level 1 must not download level 2 assets, and the other way round. `tools/shot.mjs` takes `--level 2`. Pulling a stage up: `__G.test.start(n)`. Bot: `SKILL=.7 FROM=n node tools/shot.mjs tools/playthrough.mjs --q low [--level 2]`; both levels finish today.

## Level 1, Terminal 9: STORMY DUSK, not night
Bounds are now x -66..30, z -50..54. New: the whole rail yard west of x -30 (section E of the layout): three tracks with boxcars, flatcars, tank cars and a locomotive, a loco shed, a signal box, a fenced substation. Two gaps in the old west wall.
Stages: 0 gate, 1 stacks, 2 hut (crane is dead), 3 rail yard to the substation, 4 back to the hut, 5 hold (`mission.holding`), 6 quay.
Time of day: the last ten minutes of light under a breaking storm. Bright slate-blue sky, a wide band of amber and rose low in the west and north, lamps already on. It is still raining. Aim for roughly twice the average brightness of today, with shape and contrast kept: a player on a phone in a bright room must see every enemy and path. Not flat, not noon.

## Level 2, Halvorsen Meridian: five places, five looks
All on one walking plane, z 62 to -186. Zones (`layout.zones`, `G.zone`, event `zone{id}`):
- `deck`: open sea at first light before dawn, storm, spray over the bulwark, containers and lashing bridges, the white superstructure ahead with lit windows. Bright enough to read easily.
- `hold`: a steel cathedral, 13 m high. Cold white shafts from above, amber work lamps, stacks in cell guides, dripping water, chains.
- `engine`: heat. Orange and amber, one giant engine three storeys high with moving parts, steam, gratings, pipes. When both valves are shut it winds down and goes to red emergency light.
- `crew`: clean, bright, low ceilings, lived in: cabins, mess hall, lounge. Warm white. The brightest indoor place.
- `bridge`: blue screens, glass on three sides, sea and sky outside. During the last stage the sun comes up (`lighting.setDawn(t)`, 0..1) and ends golden.
Stages: 0 deck to lift, 1 hold to the engine room door, 2 two fuel valves, 3 crew lift, 4 crew deck, 5 take the bridge, 6 hold the bridge while the sun rises.
Lifts: the door shuts, `lift:move{dz}` teleports the player to an identical cab (so both cabs of a pair must look the same inside from the same position), the door opens. Doors: `layout.doors[id].open` 0..1; the level moves the mesh (lift doors slide apart, the water door swings or lifts). Doors are in `physics` only while shut.
The ship should feel at sea: a slow roll of hanging things, chains and liquid, the horizon moving outside. Never tilt the camera more than about half a degree.

## New calls and events (all optional calls are guarded with `?.`)
- level: `setCrane`, `setPower(on)`, `setValve(k, shut)`, `setEngines(on)`, `update(dt)`; returns `group, ground, materials`.
- lighting: `setPower(on, instant)`, `setEngines(on, instant)`, `setDawn(t)`. Lights with `power: true` are off (or a dim emergency glow) until the power is on.
- weapons: `give(id)`, `has(id)`; new gun id `marksman`.
- `spawn({..., kind: 'heavy'})`. - events: `mission:dead{p}` (crane has no power), `mission:power{on,p}`, `mission:pickup{id,p}`, `mission:engines{on,quiet}`, `mission:helm{p}`, `lift:start{down,pos}`, `lift:move{dz}`, `lift:stop`, `door:start{id,pos}` (16 s of unsealing), `door:open{id,pos}`, `valve:shut{n,p}`, `zone{id,zone}`. A checkpoint tops up reserve ammunition.

## Ownership
- **yard**: `src/level/{level,build,materials,backdrop,crane}.js`, `tools/blender/level_*`, `assets/{models,textures}/level_*`. Section E in full, the backdrop pushed back west, plus lifting the old yard where it looks thin.
- **ship**: `src/level/ship/{level,...}.js` (not layout.js), `tools/blender/ship_*`, `assets/{models,textures}/ship_*`. May import from `src/level/build.js` and `materials.js`, not edit them.
- **render**: `src/render/*`, `assets/textures/render*`, `tools/dev/render/*`, and the `lights` arrays of both layouts.
- **enemies**: `src/enemies/*`, `assets/models/enemy*`, `tools/blender/enemy*`.
- **weapons**: `src/weapons/*`, `assets/models/weapons*`, `tools/blender/weapons*`, and effects for the new events.
- **audio**: `src/audio/*`, `assets/audio/*`, `tools/audio/*`.
- core and layouts otherwise: main. Need a box moved, a crate added, a core change? Do not edit; say exactly what in your report, or message main if it blocks you.

## Rules
- Phones matter as much as PCs: assets/mobile gets half-size textures from `tools/mobile_textures.py` (run it only for your own files, or tell main). Downloads per level: under 30 MB on a PC, under 16 MB on a phone. Budget: 350 draws, 1.2 M triangles at high; 0.45 M at low on a phone.
- No git commits, no pushes, no writes outside your own files. Everything original: no real brands, no designs from other games.
- Six agents share 4 cores: one browser each at a time, 960x540 for looking, keep each command under about a minute, kill only your own processes.
- LOOK at your screenshots. Score yourself 0 to 10 against `reference/`, fix the weakest thing, look again; at least three rounds. Report under 200 words: what works, what was measured, what is weak, what main must do.
