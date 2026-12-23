# SALTWIRE — shared contract
First-person shooter, Three.js r187 (vendored in vendor/, import as 'three' and 'three/addons/...'), plain ES modules, no bundler. One level: rain-soaked shipping yard at night, ~5 min. Priorities in order: 1 gun feel, 2 lighting, 3 enemies (cover / flank / react), 4 steady 60 fps on a normal gaming PC at 1080p.

## Visual target — LOOK AT reference/*.{png,jpeg} FIRST (Read them)
What to take from them (quality bar and mood, not designs):
- The rifle is a big, chunky, near-future object filling the lower-right third: layered bevelled dark polymer/metal panels, readable silhouettes, worn edges catching light, a lit ammo readout facing the player, gloved armoured hand visible.
- Strong single light idea per frame: bright warm/cool source, long shadows, rim light on objects, deep shadow side. Never flat, never crushed to black: shadow side still reads.
- Real depth: foreground / midground / hazy lit background silhouettes (cranes, ship, stacks) dissolving in atmosphere.
- Enemies are armoured, readable at 30 m by silhouette plus small glowing accents.
- Clean visor-style HUD in cyan/ice.
Per-image notes (7 references; 9078-9080 = game framing/quality, 9081-9085 = mood and materials):
- 9081 warm amber light raking across engraved, pitted, worn gunmetal in darkness: bright worn edges, micro-scratches, stippled grip, crisp speculars, deep falloff, wet mirror reflection. This is the weapon MATERIAL target.
- 9082 cold monochrome blue, glossy wrinkled black leather glove with broad speculars, brushed pale metal, curling muzzle smoke, ribbed hood. Target for GLOVES, post-shot smoke and Tidewatch hooded menace.
- 9084 wet city street at night: THE wet ground target. Long vertical streaks of coloured light (amber, white, cyan, red) stretched toward the viewer on rough wet asphalt, teal-black sky, bright hazy vanishing point, saturated signs as light sources.
- 9085 tunnel: figures in pure silhouette against a blown-out warm light, light raking along textured walls and rippled water, navy shadows. Target for the walk-through container and for backlit enemies in lanes.
The photos are darker than a playable game should be: keep their contrast, but enemies and paths must stay readable. Do not reproduce any real brand, sign or person from them.
Ours: near-future industrial dock, 2090s. Original names and shapes only. DO NOT copy Halo's weapons, armour, helmets, logos, HUD art or names. If a shape would make a fan say "that's the MA40/MA37/BR/Mark VI/Promethean", change it.
Fiction: player = Wren, salvage operative. Handler = Okonjo (radio). Enemy = "Tidewatch" contractors: sealed storm armour, hooded/plated, amber sensor slits. Weapons: **KV-40 Marrow** carbine (30 rds, full auto) and **Dockhand 12** pump shotgun (6 shells, shell-by-shell reload).
Palette: night teal/blue-green ambient, sodium amber + cold white floods, cyan player tech, amber/red enemy tech.

## Ownership (edit ONLY your files; if you need a core change, message main with the exact patch)
- core (main): src/core/*, src/level/layout.js, index.html, style.css, tools/serve.mjs, tools/shot.mjs
- weapons: src/weapons/*, assets/models/weapons*, tools/blender/weapons*   (also owns fx: impacts, decals, tracers, shells, sparks, smoke, blood)
- lighting: src/render/*, assets/textures/render*   (pipeline, lights, shadows, fog, sky, rain, wetness, reflections, post, quality tiers)
- level: src/level/* except layout.js, assets/models/level*, assets/textures/level*, tools/blender/level*
- enemies: src/enemies/*, assets/models/enemy*, tools/blender/enemy*
- audio: src/audio/*, assets/audio/*, tools/audio/*

## Runtime (read src/core/*.js — they are short)
G = window.__G: THREE, renderer, scene, camera, viewScene, viewCamera (fov 54, at origin looking -Z; first-person gun/hands live here, drawn after the world with cleared depth), physics, input, player, combat, mission, hud, events, layout, time{t,dt}, settings{sens,fov,volume,invertY,quality:'auto|ultra|high|medium|low',showFps}, level, lighting, weapons, enemies, audio, assetBase (URL ending in assets/). Boot order: level, lighting, weapons, enemies, audio. step(dt) order: player, weapons, enemies, mission, level, audio, hud. Then lighting.render(dt).
Required exports:
- level.js `createLevel(G, progress)` -> {group, ground (Mesh flagged as the wet floor), update(dt), setCrane(t 0..1) lowers the crate along layout.crane.load, materials:{}, }. Collision is layout.js only; visuals must match those boxes (±5 cm where players touch).
- lighting.js `createLighting(G)` -> {render(dt), resize(w,h), warmup() (compile everything), flash({pos:Vector3,color,intensity,dur,view?:bool}) pooled muzzle/explosion light, stats() string, setQuality(q), ambientAt(pos)?}. Constant light count: never add/remove lights at runtime (recompiles).
- weapons.js `createWeapons(G)` -> {update(dt), hud():{name,mag,reserve,magSize,spread(rad),reloading,id}, refill(), rig, state}. Must set player.ads (0..1), player.adsFov, player.noSprint, combat.stats.shots/hits, call player.addRecoil/punch.
- enemies.js `createEnemies(G)` -> {list, spawn({pos,yaw,squad,mode:'patrol'|'guard'|'alert',path}), clear(), raycast(o,d,max)->{enemy,part:'head'|'torso'|'limb',point,normal,dist}|null, update(dt)}. enemy: {alive,pos,squad,damage(amount,{part,point,dir,force})->killed bool, alert(pos)}.
- audio.js `createAudio(G)` -> {update(dt), resume(), pause()}; purely event driven + polls player/enemies/mission.
Any new light-affecting material should be MeshStandardMaterial/MeshPhysicalMaterial so lighting can hook it. If userData.noWet is set on a material, lighting will not add rain wetness. Emissive > 1 blooms (HDR buffer, linear).
## Events (G.events.emit/on)
weapon:fire{id,pos,mag} weapon:dry{id} weapon:reload{id,step:'start'|'magout'|'magin'|'bolt'|'shell'|'pump'|'end'} weapon:switch{id} weapon:ads{on} weapon:shell{pos(world),surface,id}(casing lands) | impact{point,normal,surface:'metal'|'concrete'|'wood'|'wet',dir,source,power} tracer{from,to,source} bullet:whiz{point,dist} | enemy:hit{enemy,part,point,normal,dir,damage,killed} enemy:death{enemy,pos} enemy:fire{enemy,pos,dir} enemy:bark{enemy,type:'spot'|'flank'|'cover'|'reload'|'hurt'|'mandown'|'lost'} enemy:step{pos} | player:damage{amount,from,health} player:death player:step{surface,sprint,crouch,foot} player:land{speed,surface} player:jump | mission:stage{stage} mission:objective mission:radio{who,text,dur} mission:crane{on} mission:checkpoint mission:respawn mission:complete | thunder{delay,intensity} (lighting emits; audio plays) settings{key}
## Tools
- `node tools/shot.mjs yourscript.mjs [--w 1280 --h 720 --q high]` : boots the game headless and runs `export default async ({page,ev,shot})`. In page: `__G.test.start(stage 0..4)`, `.step(seconds)`, `.render(n)`, `.pose(x,y,z,yaw,pitch)`, drive input via `__G.input.keys.add('Mouse0'|'Mouse2'|'KeyW'|...)`. yaw 0 looks toward -Z. shots land in shots/. VIEW your screenshots with Read, critically, against reference/. Keep your scripts in tools/dev/<area>/.
- Blender 5.3 as a Python module: `/opt/bl/v/bin/python script.py` (import bpy; also numpy, scipy, pillow). Real modelling: bevels, booleans, weighted normals, subsurf, remesh, armatures, Cycles CPU baking (AO/normal), GLB export. Export with Y up. Write deterministic scripts, keep them in tools/blender.
- ffmpeg is available. No network assets: everything is made here.
## Rules
- Budgets at 'high': whole frame < 350 draw calls, < 1.2M triangles, all assets < 45 MB total (level 18, weapons 8, enemy 6, audio 9). No per-frame allocations in hot paths, no shader compiles after warmup, no object add/remove churn: pool.
- Code: readable plain modules, short comments, no minification.
- Do not git commit (main does). Other agents share this working copy and 4 CPU cores: avoid runaway jobs, kill only your own processes.
- Verify by running and by LOOKING at screenshots. Report honestly what you saw, what is weak, and your own 0-10 score against the references. Final report under 250 words.
