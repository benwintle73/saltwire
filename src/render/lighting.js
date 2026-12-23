import * as THREE from 'three';
import { createYardLod } from './lod.js';
import { createUniforms, installHook } from './shader.js';
import { gridsOf, keyDir } from './lightdefs.js';
import { createLightSet } from './lightset.js';
import { createEnvironments } from './environments.js';
import { createSky, makeNoise } from './sky.js';
import { createRain, bakeRainHeight } from './rain.js';
import { createFixtures } from './fixtures.js';
import { createReflection } from './reflect.js';
import { createPost } from './post.js';
import { createZones } from './zones.js';
import { Governor, TIERS } from './quality.js';
// Frame: zone looks -> dynamic shadow tiles -> planar mirror -> world (HDR, MSAA) -> fog light + AO -> viewmodel -> bloom -> grade. See docs/RENDER.md.
export async function createLighting(G) {
  const { renderer: R, scene, viewScene, layout } = G, ship = layout.id === 2, grids = gridsOf(layout), B = layout.bounds; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = false; R.info.autoReset = false; R.setPixelRatio(1); R.setClearColor(0x000000, 0);
  const U = createUniforms(), adopt = installHook(U, grids); U.uNoise.value = makeNoise(); scene.fog = new THREE.FogExp2(0x5c7488, .006); scene.background = null; viewScene.background = null; U.uKeyD.value.fromArray(keyDir(layout.id)); { const k = keyDir(layout.id), h = Math.hypot(k[0], k[2]); U.uHzK.value.x = k[0] / h; U.uHzK.value.y = k[2] / h; }
  // everything the level built is static world: enables drips/ripples and the static shadow bake
  const lvl = G.level.group; lvl.traverse(o => { for (const m of [].concat(o.material || [])) m.userData.swStatic = true; });
  const grounds = []; for (const g of [].concat(G.level.ground || [])) g.traverse(o => { if (o.isMesh) grounds.push(o); }); // one mesh, several, or a group
  for (const g of grounds) g.material.userData.swKind = 'ground'; { const pm = G.level.puddleMap; if (pm) { U.uPud.value = pm.texture; const [a, b, c, d] = pm.worldRect; U.uPudR.value.set(a, b, c - a, d - b); } else { U.uPudR.value.set(B.x0, B.z0, B.x1 - B.x0, B.z1 - B.z0); U.uPud.value = fallbackPuddles((B.x1 - B.x0) / 28, (B.z1 - B.z0) / 28); } }
  const set = await createLightSet(G, U, grids), sky = createSky(G, U), rain = createRain(G, U, grids), fix = createFixtures(G, U, set.L), refl = createReflection(G, U), post = createPost(G, U, grids);
  refl.uMir = fix.uMir;
  // sea
  let water = null; lvl.traverse(o => { if (o.isMesh && (o.material === G.level.materials?.water || o.name === 'water')) water = o; });
  if (!water) { water = new THREE.Mesh(new THREE.PlaneGeometry(ship ? 1400 : 700, ship ? 1400 : 320).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x04090b, roughness: .1 })); water.name = 'water'; water.position.set(0, layout.waterY, ship ? -60 : -210.3); scene.add(water); } water.material.userData.swKind = ship ? 'sea' : 'water'; water.castShadow = false; water.frustumCulled = false;
  adopt(scene); adopt(viewScene);
  refl.hide.push(water, ...rain.meshes, ...grounds); refl.slim(lvl); const yard = createYardLod(lvl), zones = createZones(G, U, { set, sky, rain, post, water });
  // what does the crane move? diff transforms between both ends of its travel
  const dyn = new Set(); if (G.level.setCrane) { const snap = new Map(); G.level.setCrane(0); lvl.updateMatrixWorld(true); lvl.traverse(o => snap.set(o, o.matrixWorld.clone())); G.level.setCrane(1); lvl.updateMatrixWorld(true); lvl.traverse(o => { if (o.isMesh && snap.has(o) && !snap.get(o).equals(o.matrixWorld)) dyn.add(o); }); G.level.setCrane(0); lvl.updateMatrixWorld(true); }
  const isStatic = o => { for (let p = o; p; p = p.parent) { if (dyn.has(p)) return false; if (p === lvl) return true; } return false; };
  set.setDynRoots(dyn); set.setWrap((g, fn) => { const undo = zones.showGroup(g); yard.full(); try { fn(); } finally { undo(); yard.update(G.camera); } }); G.camera.updateMatrixWorld();
  zones.update(0, true); set.update(0, 0); fix.update(); R.setRenderTarget(null); const rainMap = () => { const undo = zones.showGroup(-1); bakeRainHeight(G, U, set, isStatic, grids); undo(); }; rainMap(); // with every roof in place, or it rains indoors
  // reflections for metal: every place is captured once (twice where its light changes), prefiltered, and cross-faded at run time
  const env = createEnvironments(G, U, { hide: [...rain.meshes, fix.halo], zones, set, refresh() { set.update(0, 0); fix.update(); }, full: yard.full });
  let Wd = innerWidth, Hd = innerHeight, tier = 'high', scale = 1, first = true, calls = 0, tris = 0;
  function apply(t, s) { tier = t; scale = s; const q = TIERS[t]; U.uTier.value.set(q.lights, q.sh, q.wet, q.refl ? 1 : 0); set.setDyn(q.dyn); post.cfg.ao = q.ao; post.cfg.vol = q.vol; post.cfg.volRes = q.volRes; rain.setCount(q.rain, q.splash); refl.setOn(!!q.refl); sized(); }
  function sized() { const q = TIERS[tier], cap = Math.min(1, Math.sqrt(q.maxPx / (Wd * Hd))); const k = scale * q.scale * cap; post.resize(Wd, Hd, k, q.samples); const [w, h] = post.size; refl.resize(w, h, q.refl || .25); }
  const gov = new Governor(R.getContext(), apply, G.mobile), inv = new THREE.Matrix4(); G.events.on('settings', e => { if (e.key === 'quality') gov.set(G.settings.quality); });
  function lens() { const p = G.camera.position; return inRain(p) && rain.amt.value > .01 ? TIERS[tier].lens * (.5 + .5 * Math.max(0, G.player.forward.y * 2 + .4)) : 0; }
  let wetEye = 1, exp = 1.42; const roofs = layout.boxes.filter(b => /[rR]oof/.test(b.kind + (b.part || ''))); const inRain = p => { const under = roofs.some(b => Math.abs(p.x - b.x) < b.hx && Math.abs(p.z - b.z) < b.hz && p.y < b.y); wetEye += ((under ? 0 : 1) - wetEye) * .04; return wetEye > .02; };
  function render(dt) {
    U.uTime.value = (U.uTime.value + dt) % 3600; const t = U.uTime.value, C = G.camera; calls = tris = 0; R.info.reset(); gov.begin();
    C.updateMatrixWorld(); const cut = zones.update(dt, first); set.update(dt, t); set.work(); sky.update(dt); fix.update(); rain.update(); set.viewRig(dt || .016, first || cut, zones.eye); env.update(dt, first || cut);
    exp += (zones.eye.exp - exp) * (first || cut ? 1 : 1 - Math.exp(-2.5 * dt)); post.fin.uniforms.uExp.value = exp;
    yard.update(C); U.uVM.value = 0; set.dynamicShadows(dt || .016); refl.render();
    U.uToWorld.value.copy(C.matrixWorld); R.setRenderTarget(post.world); R.render(scene, C); post.effects();
    // the viewmodel lives in its own space: place it in the world so fog, GI, flashes and lights agree
    U.uVM.value = 1; const V = G.viewCamera; V.updateMatrixWorld(); U.uToWorld.value.multiplyMatrices(C.matrixWorld, inv.copy(V.matrixWorldInverse)).multiply(V.matrixWorld); R.setRenderTarget(post.view); R.render(viewScene, V); U.uVM.value = 0;
    post.finish(dt || .016, lens()); gov.end(); gov.frame(G.time.raw); first = false; calls = R.info.render.calls; tris = R.info.render.triangles;
  }
  // Compiles every program the game can reach, one material at a time so the loading bar moves, then draws one tiny hidden frame.
  // Tiers only change uniforms and target sizes, so there are no per-tier variants to compile, now or later.
  async function warmup(progress = () => {}) {
    const T0 = performance.now(), tick = () => new Promise(r => setTimeout(r, 0)), log = {}; let t0 = T0; const mark = k => { const t = performance.now(); log[k] = Math.round(t - t0); t0 = t; };
    let spawned = false; try { if (!G.enemies.list.length) { G.enemies.spawn({ pos: [layout.start.p[0], 0, layout.start.p[2] - 2], yaw: 0, squad: 'warm', mode: 'guard' }); spawned = true; } } catch (e) { console.log('warmup: enemy spawn skipped', e.message); }
    if (!set.actors.length) for (const e of G.enemies.pool || []) { const [a, b] = e.body?.lods || []; if (a && b) a.forEach((m, i) => { set.actors.push([m, m.geometry, b[i].geometry]); refl.lod.push([m, m.geometry, b[i].geometry]); }); }
    adopt(scene); adopt(viewScene); const undo = [], force = () => { for (const s of [scene, viewScene]) s.traverse(o => { const v = o.visible, f = o.frustumCulled; undo.push(() => { o.visible = v; o.frustumCulled = f; }); o.visible = true; o.frustumCulled = false; }); };
    const seen = new Set(), jobs = []; for (const [s, c] of [[scene, G.camera], [viewScene, G.viewCamera]]) s.traverse(o => { if (!o.material) return; const k = [].concat(o.material).map(m => m.uuid).join() + (o.isInstancedMesh ? 'i' : '') + (o.isSkinnedMesh ? 's' : '') + (o.instanceColor ? 'c' : ''); if (!seen.has(k)) { seen.add(k); jobs.push([o, c, s]); } });
    force(); R.setRenderTarget(post.world); let n = 0, wait = []; 
    try { for (const [o, c, s] of jobs) { const kids = o.children; o.children = []; try { wait.push(R.compileAsync(o, c, s)); } finally { o.children = kids; } if (++n % 4 === 0) { progress(.2 * n / jobs.length); await tick(); } } await Promise.race([Promise.all(wait), new Promise(r => setTimeout(r, 20000))]); } catch (e) { console.log('warmup compile', e.message); }
    for (const u of undo.splice(0)) u(); mark('compile');
    // drivers finish linking on first use: do that here, a few at a time, instead of in one frozen frame
    const ps = R.info.programs.slice(); for (let i = 0; i < ps.length; i++) { ps[i].getUniforms(); if (i % 2) { progress(.2 + .5 * i / ps.length); await tick(); } } mark('link'); progress(.7); await tick();
    await env.capture(tick); mark('env'); progress(.85); await tick();
    // one tiny real frame with everything visible: uploads textures and buffers, links the depth variants
    force(); zones.lock = true; const w = Wd, h = Hd; Wd = 64; Hd = 36; sized(); set.flash({ pos: G.camera.position, intensity: .01, dur: .02 }); render(.016); for (const u of undo) u(); zones.lock = false; Wd = w; Hd = h; sized(); if (spawned) G.enemies.clear(); first = true; mark('frame'); progress(1);
    log.total = Math.round(performance.now() - T0); log.materials = jobs.length; log.programs = R.info.programs.length; api.warm = log;
  }
  gov.set(G.settings.quality); first = true;
  const api = { render, warmup, resize(w, h) { Wd = w; Hd = h; R.setSize(w, h, false); sized(); }, flash: set.flash, setQuality: q => gov.set(q), ambientAt: set.ambientAt, strike: sky.strike, stats: () => `${post.size[0]}x${post.size[1]} ${Math.round(scale * TIERS[tier].scale * 100)}% ${gov.auto ? 'auto:' : ''}${tier}  ${calls} draws  ${(tris / 1e6).toFixed(2)}M tris${gov.gpu ? '  gpu ' + gov.gpu.toFixed(1) + ' ms' : ''}`, U, set, post, gov, refl, sky, zones, env, setPower: set.setPower, setEngines: set.setEngines, setDawn: set.setDawn, async rebake() { rainMap(); set.rebake(); await env.capture(); } };
  return api;
}
// used only while the level has no puddle map of its own
function fallbackPuddles(kx, kz) { const w = 256, h = Math.min(1024, 256 * Math.round(kz / kx)), d = new Uint8Array(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const X = x / w * kx * 256, Y = y / h * kz * 256, a = Math.sin(X * .061 + Math.sin(Y * .043) * 2.1) * Math.sin(Y * .037 + Math.sin(X * .051) * 1.7) + .4 * Math.sin(X * .17 + Y * .13); const i = (y * w + x) * 4; d[i] = Math.max(0, Math.min(1, .12 + a * .5)) * 255; d[i + 1] = 255; d[i + 2] = 128; d[i + 3] = 255; } const t = new THREE.DataTexture(d, w, h); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
