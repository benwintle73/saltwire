import * as THREE from 'three';
import { createYardLod } from './lod.js';
import { createUniforms, installHook } from './shader.js';
import { createLightSet } from './lightset.js';
import { createSky, makeNoise } from './sky.js';
import { createRain, bakeRainHeight } from './rain.js';
import { createFixtures } from './fixtures.js';
import { createReflection } from './reflect.js';
import { createPost } from './post.js';
import { Governor, TIERS } from './quality.js';
// Frame: dynamic shadow tiles -> planar mirror -> world (HDR, MSAA) -> fog light + AO -> viewmodel -> bloom -> grade. See docs/RENDER.md.
export async function createLighting(G) {
  const { renderer: R, scene, viewScene, layout } = G; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = false; R.info.autoReset = false; R.setPixelRatio(1); R.setClearColor(0x000000, 0);
  const U = createUniforms(), adopt = installHook(U); U.uNoise.value = makeNoise(); scene.fog = new THREE.FogExp2(0x0d1f26, .011); scene.background = null; viewScene.background = null;
  // everything the level built is static world: enables drips/ripples and the static shadow bake
  const lvl = G.level.group; lvl.traverse(o => { for (const m of [].concat(o.material || [])) m.userData.swStatic = true; });
  const ground = G.level.ground; if (ground) { const gm = ground.material; gm.userData.swKind = 'ground'; const pm = G.level.puddleMap; if (pm) { U.uPud.value = pm.texture; const [a, b, c, d] = pm.worldRect; U.uPudR.value.set(a, b, c - a, d - b); } else U.uPud.value = fallbackPuddles(U.uPudR.value); }
  const set = await createLightSet(G, U), sky = createSky(G, U), rain = createRain(G, U), fix = createFixtures(G, U, set.L), refl = createReflection(G, U), post = createPost(G, U);
  refl.uMir = fix.uMir;
  // sea
  let water = null; lvl.traverse(o => { if (o.isMesh && (o.material === G.level.materials?.water || o.name === 'water')) water = o; });
  if (!water) { water = new THREE.Mesh(new THREE.PlaneGeometry(700, 320).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x04090b, roughness: .1 })); water.position.set(0, layout.waterY, -210.3); scene.add(water); } water.material.userData.swKind = 'water'; water.castShadow = false;
  adopt(scene); adopt(viewScene);
  refl.hide.push(water, ...rain.meshes); if (ground) refl.hide.push(ground); refl.slim(lvl); const yard = createYardLod(lvl);
  // what does the crane move? diff transforms between both ends of its travel
  const dyn = new Set(); if (G.level.setCrane) { const snap = new Map(); G.level.setCrane(0); lvl.updateMatrixWorld(true); lvl.traverse(o => snap.set(o, o.matrixWorld.clone())); G.level.setCrane(1); lvl.updateMatrixWorld(true); lvl.traverse(o => { if (o.isMesh && snap.has(o) && !snap.get(o).equals(o.matrixWorld)) dyn.add(o); }); G.level.setCrane(0); lvl.updateMatrixWorld(true); }
  const isStatic = o => { for (let p = o; p; p = p.parent) { if (dyn.has(p)) return false; if (p === lvl) return true; } return false; };
  set.update(0, 0); fix.update(); R.setRenderTarget(null); set.bakeStatic(dyn); bakeRainHeight(G, U, set, isStatic);
  // reflections for metal: capture the lit yard once from the plaza, prefilter it
  const pm = new THREE.PMREMGenerator(R), cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: false }), cube = new THREE.CubeCamera(.1, 300, cubeRT); let env = null;
  function captureEnv() { yard.full();
    cube.position.set(-9.2, 2.6, 5.5); const hid = [...rain.meshes, fix.halo]; hid.forEach(m => m.visible = false); const rw = U.uTier.value.w; U.uCheap.value = 1; U.uTier.value.w = 0; U.uVM.value = 0;
    // CubeCamera renders six times with different cameras; keep view->world in sync through a hook on each face camera
    scene.add(cube); cube.updateMatrixWorld(true); cube.coordinateSystem ?? 0; const old = scene.onBeforeRender; scene.onBeforeRender = (r, s, c) => { U.uToWorld.value.copy(c.matrixWorld); }; cube.update(R, scene); scene.onBeforeRender = old; scene.remove(cube);
    hid.forEach(m => m.visible = true); U.uCheap.value = 0; U.uTier.value.w = rw; env?.dispose(); env = pm.fromCubemap(cubeRT.texture); scene.environment = env.texture; viewScene.environment = env.texture; scene.environmentIntensity = viewScene.environmentIntensity = 1;
  }
  let Wd = innerWidth, Hd = innerHeight, tier = 'high', scale = 1, first = true, calls = 0, tris = 0;
  function apply(t, s) { tier = t; scale = s; const q = TIERS[t]; U.uTier.value.set(q.lights, q.sh, q.wet, q.refl ? 1 : 0); set.setDyn(q.dyn); post.cfg.ao = q.ao; post.cfg.vol = q.vol; post.cfg.volRes = q.volRes; rain.setCount(q.rain, q.splash); refl.setOn(!!q.refl); sized(); }
  function sized() { const q = TIERS[tier], cap = Math.min(1, Math.sqrt(q.maxPx / (Wd * Hd))); const k = scale * q.scale * cap; post.resize(Wd, Hd, k, q.samples); const [w, h] = post.size; refl.resize(w, h, q.refl || .25); }
  const gov = new Governor(R.getContext(), apply, G.mobile), inv = new THREE.Matrix4(); G.events.on('settings', e => { if (e.key === 'quality') gov.set(G.settings.quality); });
  function lens() { const p = G.camera.position; return U.uWet.value && inRain(p) ? TIERS[tier].lens * (.5 + .5 * Math.max(0, G.player.forward.y * 2 + .4)) : 0; }
  let wetEye = 1; const roofs = layout.boxes.filter(b => /[rR]oof/.test(b.kind + (b.part || ''))); const inRain = p => { const under = roofs.some(b => Math.abs(p.x - b.x) < b.hx && Math.abs(p.z - b.z) < b.hz && p.y < b.y); wetEye += ((under ? 0 : 1) - wetEye) * .04; return wetEye > .02; };
  function render(dt) {
    U.uTime.value = (U.uTime.value + dt) % 3600; const t = U.uTime.value, C = G.camera; calls = tris = 0; R.info.reset(); gov.begin();
    C.updateMatrixWorld(); set.update(dt, t); sky.update(dt); fix.update(); rain.update(); set.viewRig(dt || .016, first);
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
    let spawned = false; try { if (!G.enemies.list.length) { G.enemies.spawn({ pos: [0, 0, 49], yaw: 0, squad: 'warm', mode: 'guard' }); spawned = true; } } catch (e) { console.log('warmup: enemy spawn skipped', e.message); }
    if (!set.actors.length) for (const e of G.enemies.pool || []) { const [a, b] = e.body?.lods || []; if (a && b) a.forEach((m, i) => { set.actors.push([m, m.geometry, b[i].geometry]); refl.lod.push([m, m.geometry, b[i].geometry]); }); }
    adopt(scene); adopt(viewScene); const undo = [], force = () => { for (const s of [scene, viewScene]) s.traverse(o => { const v = o.visible, f = o.frustumCulled; undo.push(() => { o.visible = v; o.frustumCulled = f; }); o.visible = true; o.frustumCulled = false; }); };
    const seen = new Set(), jobs = []; for (const [s, c] of [[scene, G.camera], [viewScene, G.viewCamera]]) s.traverse(o => { if (!o.material) return; const k = [].concat(o.material).map(m => m.uuid).join() + (o.isInstancedMesh ? 'i' : '') + (o.isSkinnedMesh ? 's' : '') + (o.instanceColor ? 'c' : ''); if (!seen.has(k)) { seen.add(k); jobs.push([o, c, s]); } });
    force(); R.setRenderTarget(post.world); let n = 0, wait = []; 
    try { for (const [o, c, s] of jobs) { const kids = o.children; o.children = []; try { wait.push(R.compileAsync(o, c, s)); } finally { o.children = kids; } if (++n % 4 === 0) { progress(.2 * n / jobs.length); await tick(); } } await Promise.race([Promise.all(wait), new Promise(r => setTimeout(r, 20000))]); } catch (e) { console.log('warmup compile', e.message); }
    for (const u of undo.splice(0)) u(); mark('compile');
    // drivers finish linking on first use: do that here, a few at a time, instead of in one frozen frame
    const ps = R.info.programs.slice(); for (let i = 0; i < ps.length; i++) { ps[i].getUniforms(); if (i % 2) { progress(.2 + .5 * i / ps.length); await tick(); } } mark('link'); progress(.7); await tick();
    captureEnv(); mark('env'); progress(.85); await tick();
    // one tiny real frame with everything visible: uploads textures and buffers, links the depth variants
    force(); const w = Wd, h = Hd; Wd = 64; Hd = 36; sized(); set.flash({ pos: G.camera.position, intensity: .01, dur: .02 }); render(.016); for (const u of undo) u(); Wd = w; Hd = h; sized(); if (spawned) G.enemies.clear(); first = true; mark('frame'); progress(1);
    log.total = Math.round(performance.now() - T0); log.materials = jobs.length; log.programs = R.info.programs.length; api.warm = log;
  }
  // blank environment of the final size: programs depend on having one, so without it everything would compile twice
  for (let i = 0; i < 6; i++) { R.setRenderTarget(cubeRT, i); R.clear(); } R.setRenderTarget(null); env = pm.fromCubemap(cubeRT.texture); scene.environment = viewScene.environment = env.texture;
  gov.set(G.settings.quality); first = true;
  const api = { render, warmup, resize(w, h) { Wd = w; Hd = h; R.setSize(w, h, false); sized(); }, flash: set.flash, setQuality: q => gov.set(q), ambientAt: set.ambientAt, strike: sky.strike, stats: () => `${post.size[0]}x${post.size[1]} ${Math.round(scale * TIERS[tier].scale * 100)}% ${gov.auto ? 'auto:' : ''}${tier}  ${calls} draws  ${(tris / 1e6).toFixed(2)}M tris${gov.gpu ? '  gpu ' + gov.gpu.toFixed(1) + ' ms' : ''}`, U, set, post, gov, refl, sky, rebake() { yard.full(); set.bakeStatic(dyn); bakeRainHeight(G, U, set, isStatic); captureEnv(); } };
  return api;
}
// used only while the level has no puddle map of its own
function fallbackPuddles(rect) { const n = 256, d = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = Math.sin(x * .061 + Math.sin(y * .043) * 2.1) * Math.sin(y * .037 + Math.sin(x * .051) * 1.7) + .4 * Math.sin(x * .17 + y * .13); const i = (y * n + x) * 4; d[i] = Math.max(0, Math.min(1, .12 + a * .5)) * 255; d[i + 1] = 255; d[i + 2] = 128; d[i + 3] = 255; } const t = new THREE.DataTexture(d, n, n); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; void rect; return t; }
