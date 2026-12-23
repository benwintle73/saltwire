# Rendering

All of it lives in `src/render/`. Entry point: `createLighting(G)` in `lighting.js`.

**Real GPU speed has not been measured.** This was built on a machine with only a software rasteriser (SwiftShader). Pass counts, draw calls and triangles below are measured. Every millisecond figure is a reasoned estimate and needs checking on real hardware.

## Frame

1. Dynamic shadow tiles (0 to 3, 1024 x 1024 each) for the lights nearest the player that have a moving caster in range.
2. Planar mirror of the ground at reduced resolution, then two blur passes that make the long streaks on damp asphalt.
3. World into a half-float target with MSAA.
4. Fog light: ray march at quarter resolution through the real shadow maps, two blur passes, depth-aware upsample in the grade.
5. Ambient occlusion at half resolution, two blur passes (high and ultra).
6. Viewmodel into its own target, own depth, lit from the player's position in the world.
7. Bloom (6 levels down, 5 up), horizontal glint (2 passes).
8. Grade: lens rain, chromatic aberration, exposure, filmic curve, vignette, colour grade, sRGB, grain.

## Lights

There are no three.js lights. `shader.js` hooks every MeshStandard and MeshPhysical material and adds one light loop. The light count is constant and every look is a uniform, so nothing recompiles at runtime. The hook is safe to reach twice (levels may chain hooks), and a pixel that comes out NaN is replaced, because one would spread through bloom and reflections.

- Anchors come from `layout.lights`; strength, cone and range per type or id are in `lightdefs.js`. All lights sit in one small float texture (`uTab`), not in uniform arrays. Limit 96. Level 1 uses 37, level 2 uses 65.
- Extra fields: `power` (level 1 floodlight, off until `setPower`), `eng` / `emerg` (engine lamp / only when the engines stop), `axis` and `len` (tubes), types `glow` (screens, no lamp body) and `sun`.
- Shadow atlas: 4096 on PC, 2048 on phones, 8 x 8 cells. A full tile is 2 x 2 cells, a quarter tile one. About 12 full and 7 quarter tiles per group, plus 3 tiles for moving bodies.
- The world is split into 2 m cells of up to 8 lights each, with visibility baked in (most 11 before the cut, mean 3).
- Light grid, bounce volume and rain-height map follow `layout.bounds`.
- `KEY` in `lightdefs.js` is the bright side of the sky: a soft amber (level 1) or pale (deck) directional light, scaled by how much of that part of the sky each probe sees.

**After changing `layout.boxes`, `layout.lights`, `layout.doors` or the tables in `lightdefs.js`, run `node tools/dev/render/bake_gi.mjs 1` or `2`** (30 to 60 s; no number does both). If you forget, the game still runs, logs "GI bake is stale" and falls back to flat ambient. Values in `looks.js` need no bake.

## Places

`looks.js` holds sky light, room light, haze, exposure and viewmodel fill for each place; start there to make a place brighter. `zones.js` picks the place from the camera, blends looks, and hides `zone_<id>` groups that cannot be seen.

- Zones joined by a doorway form a group: hold + engine (split z -76), crew + bridge (split z -166). Each pixel picks its own side of the split, so stepping through changes only exposure, slowly.
- Changing group happens in a lift. After `lift:move` shadow tiles are redrawn two per frame (one on phones) and looks blend over 2.4 s. A jump without `lift:move` redraws everything in one heavy frame.
- `setPower(on, instant)`: floodlights strike one after another. `setEngines(on, instant)`: amber dies, red comes on after about 3 s. `setDawn(0..1)`: bridge and sky from cold to gold.
- Reflections: one capture per place at load, blended into a single texture. Capture points must not be round numbers: a floor vertex exactly beside the camera gave NaN and turned the crew deck white.

Characters (anything not built by the level) get a rim and less haze as distance grows from 8 to 24 m. Outdoors the body is also darkened against the bright sky; indoors it is not, and the rim takes the colour of the haze. `read.mjs` measures it: contrast at 23 to 30 m is 0.06 to 0.28 with a clear line of sight. Under 0.03 is hard to see.

Bodies between a lamp and wet ground also darken the glow around them, so their long shadows stay visible. `canyonWork` (the work lamp in the west lane) is there mainly to cast them.

The viewmodel is lit by the two strongest lamps at the player, a weak fill from the shoulder and a narrow edge light on metal, both tinted by the nearest lamp. If the gun looks flat, lower the fill in `shader.js` before touching the weapon textures.

Aiming thins the fog and lifts local contrast in a circle around the screen centre (`swSight` in `post.js`).

Lamps with a housing built by the level: `gateE`, `hullW`, `hullE`. `canyonWork` is a second head on an existing crate.

## Notes for other modules

- Standard and Physical materials are lit and wetted automatically. `material.userData.noWet = true` opts out of wetness.
- `mesh.castShadow` decides whether a moving object is drawn into dynamic shadows.
- Anything that appears later must exist in the scene (hidden is fine) during `warmup()`, so its program is compiled there.
- `lod.js` culls the container stacks per container and swaps in the light model beyond 17 m.
- `warmup(progress)` calls back with 0 to 1 while it compiles and draws one hidden frame.
- Mesh names matter to the mirror: `reflect.js` leaves out small props, backdrop stacks and warehouse contents by name, and swaps in the light container model.

## Tiers

| | low | medium | high | ultra |
|---|---|---|---|---|
| Pixels at 1080p display | 0.59 M | 2.07 M | 2.07 M | 2.07 M (up to 8.3 M at 4K) |
| MSAA | none | 2x | 4x | 4x |
| Lights per pixel, cap | 3 | 4 | 6 | 8 |
| Shadow taps per light | 1 | 3 | 4 | 7 |
| Dynamic shadow lights | 1 | 1 | 2 | 3 |
| Mirror scale | off, analytic streaks | 0.35 | 0.5 | 0.6 |
| AO samples | off | off | 8 | 13 |
| Fog steps, resolution | 7, 0.2 | 10, 0.25 | 13, 0.25 | 20, 0.33 |
| Rain streaks / splashes | 1600 / 220 | 3200 / 550 | 5200 / 900 | 7000 / 1100 |

`auto` starts at high. It drops resolution first (100, 90, 80, 70 %), then the tier, and climbs back only after a long quiet spell. A setting that failed twice is not tried again. It uses GPU timer queries where the browser offers them, otherwise frame intervals. Simulated loads from 6 to 70 ms settled without endless switching; it has not run on a real GPU.

## Cost

Worst case, independent of machine, from `tools/dev/render/budget.mjs`:

| Place | high: draws | high: triangles | low, phone: draws | low, phone: triangles |
|---|---|---|---|---|
| Gate | 333 | 0.87 M | 212 | 0.42 M |
| West lane | 331 | 0.94 M | 211 | 0.47 M |
| East lane | 328 | 0.91 M | 210 | 0.48 M |
| Rail yard | **379** | 1.01 M | 258 | 0.45 M |
| Plaza | 295 | 0.79 M | 195 | 0.40 M |
| Quay | 205 | 0.53 M | 149 | 0.32 M |
| West lane, 7 enemies, firing | **363** | 1.16 M | 228 | **0.52 M** |
| Ship: deck | 153 | 0.54 M | 100 | 0.39 M |
| Ship: hold | 151 | 0.47 M | 92 | 0.30 M |
| Ship: engine room | 262 | 1.05 M | 161 | **0.55 M** |
| Ship: engine room, looking back | 270 | 0.80 M | 192 | **0.65 M** |
| Ship: crew deck | 163 | 0.65 M | 103 | 0.41 M |
| Ship: bridge | 180 | 0.56 M | 128 | 0.35 M |
| Ship: engine room, 7 enemies, firing | 204 | 0.75 M | 143 | **0.59 M** |

Budget: 350 draws and 1.2 M triangles at high, 0.45 M triangles at low on a phone. Bold is over budget. Level 1 at high was measured before the last phone-only cuts of the yard.

Programs before and after play: level 1 69 and 69, level 2 78 and 78, with every switch thrown, so nothing compiled after warm-up. Most textures in one program: 16 (the ground), which is exactly what phones guarantee. **Ground materials have no room for another texture.**

Average brightness of six fixed level 1 views, HUD included: display 0.276 before, 0.419 now; linear light 0.091 before, 0.184 now (2.0 times).

Worst-case texture reads per lit pixel at high: 6 lights x 4 shadow taps = 24, plus about 12 for material, bounce light, light grid, rain map and environment; ground adds 5 for puddles and mirror. The typical pixel sees 2 to 3 lights, so about half of that. Fog: 13 steps x (1 noise, 1 grid, up to 4 shadow) at 1/16 of the pixels. AO: 13 depth reads at 1/4 of the pixels, plus blurs. Post: roughly 25 reads per full-resolution pixel in total.

Estimated GPU time at 1080p on a GTX 1660 / RTX 3050 class card, deliberately pessimistic:

| Pass | medium | high | ultra |
|---|---|---|---|
| Dynamic shadows | 0.3 | 0.6 | 0.9 |
| Mirror and blur | 0.8 | 1.6 | 2.2 |
| World, sky, rain | 4.0 | 6.0 | 8.0 |
| Fog light | 0.4 | 0.6 | 1.5 |
| AO | 0 | 0.7 | 1.0 |
| Viewmodel | 0.6 | 1.0 | 1.2 |
| Bloom and grade | 1.0 | 1.1 | 1.1 |
| **Total, ms** | **7** | **12** | **16** |

60 fps allows 16.7 ms, so high should fit with a small margin and ultra is meant for faster cards. Low on integrated graphics is estimated at 10 to 16 ms at 1024 x 576. Overdraw from rain in front of bright lamps and the 4x MSAA resolve are the least certain numbers.

## Tools

Run with `node tools/shot.mjs <file> [--level 2] [--q low]`; `TOUCH=1` for phone mode, `ONLY=a,b`, `PRE=name_`.

- `tools/dev/render/look.mjs` fixed views of both levels and their brightness. `HUD=1`, `NOGUN=1`, `DAWN=1`, `RED=1`.
- `tools/dev/render/read.mjs` enemies at 23 to 30 m: line of sight and contrast.
- `tools/dev/render/budget.mjs` cost of every place, textures per program, compile check. Ends in PASS or FAIL.
- `tools/dev/render/bake_gi.mjs` runs in plain node, see Lights.
- `tour`, `quick`, `misc`, `shadow` and `dbg` were written for the first version of level 1 and have not been updated to its new stages.
