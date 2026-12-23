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

There are no three.js lights. `shader.js` hooks every MeshStandard and MeshPhysical material and adds one light loop. This keeps the light count constant, so nothing recompiles at runtime.

- Anchors come from `layout.lights`. Strength, cone and range per type or id are in `lightdefs.js`. Limit 24, and all 24 are in use.
- 13 static shadow maps are drawn once at load. The first 13 lights that ask for one get it; all 13 are in use, so further lamps are unshadowed (`sh: 0`).
- The world is split into 2 m cells. Each cell lists up to 8 lights that can reach it, with visibility baked in. Mean is under 3.
- 4 pooled flash lights serve `lighting.flash()`.
- Bounce light is baked offline into `assets/textures/render_gi.bin`.

**After changing `layout.boxes`, `layout.lights` or the tables in `lightdefs.js`, run `node tools/dev/render/bake_gi.mjs`** (about 30 s). If you forget, the game still runs, logs "GI bake is stale" and falls back to flat ambient.

Characters (anything not built by the level) get a cool rim light, a darker body and less haze as distance grows from 8 to 26 m. Without it they vanished against the ship at 30 m.

Lamps that need a visible housing from the level: `gateE`, `hullW`, `hullE`.

## Notes for other modules

- Standard and Physical materials are lit and wetted automatically. `material.userData.noWet = true` opts out of wetness.
- `mesh.castShadow` decides whether a moving object is drawn into dynamic shadows.
- Anything that appears later must exist in the scene (hidden is fine) during `warmup()`, so its program is compiled there.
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

| View at high | Draw calls | Triangles | of which mirror |
|---|---|---|---|
| Canyon | 282 | 1.03 M | 0.17 M |
| Plaza | 292 | 1.05 M | 0.17 M |
| East lane (heaviest triangles) | 300 | 1.11 M | 0.20 M |
| Quay | 192 | 0.77 M | 0.12 M |
| Ship side | 153 | 0.50 M | 0.05 M |

Budget is 350 draws and 1.2 M triangles. These are fixed views with the opening enemies of each stage; a crowded fight adds roughly 10 to 40 k triangles per nearby enemy, so busy views go over: the canyon while firing, with extra enemies alive, measured 295 draws and 1.28 M triangles. The viewmodel alone is 0.13 M. Shader programs before and after play: 80 and 80, so nothing compiled after warm-up.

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

- `node tools/shot.mjs tools/dev/render/tour.mjs` screenshots from fixed spots. `ONLY=canyon,quay`, `FIRE=1`, `PRE=name_`.
- `tools/dev/render/read.mjs` enemies at 30 m in the darkest zones, and close character shadows.
- `tools/dev/render/misc.mjs` each tier (`TIERS=low,medium`), lightning.
- `tools/dev/render/budget.mjs` draws and triangles per pass, and a check that nothing compiles after warm-up.
- `tools/dev/render/dbg.mjs` intermediate buffers (`BUF=refl|soft|vol|ao`).
