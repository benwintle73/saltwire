import * as THREE from 'three';
import { NL, NTILE, NSTATIC, GI, GRID, buildLights, atten, lightHash } from './lightdefs.js';
import { NF } from './shader.js';
const V = () => new THREE.Vector3();
// Owns every light: static definitions, baked light lists + GI volume, one shared shadow atlas, pooled flashes, viewmodel light rig.
export async function createLightSet(G, U) {
  const TILE = G.mobile ? 512 : 1024; // 4x4 shadow atlas, so 2048 px on phones
  const R = G.renderer, L = buildLights(G.layout), n = L.length, dynMax = NTILE - NSTATIC;
  const { uLP: { value: LP }, uLD: { value: LD }, uLC: { value: LC }, uLS: { value: LS }, uSM: { value: SM }, uFP: { value: FP }, uFC: { value: FC }, uVD: { value: VD }, uVC: { value: VC } } = U;
  LS.fill(-1); const cams = [];
  L.forEach((l, i) => {
    LP.set([...l.p, l.range], i * 4); LD.set([...l.dir, l.cosO], i * 4); LC.set([0, 0, 0, l.cosI], i * 4); LS[i * 4] = l.tile; LS[i * 4 + 2] = l.vol; LS[i * 4 + 3] = 2 * Math.tan(l.half) / TILE; l.pos = V().fromArray(l.p); l.k = 1; l.vis = 0;
    if (l.tile >= 0) { const c = new THREE.PerspectiveCamera(Math.min(158, l.half * 2 / Math.PI * 180 + 1), 1, l.type === 'flood' ? .6 : .2, l.range); c.position.copy(l.pos); c.up.set(0, Math.abs(l.dir[1]) > .95 ? 0 : 1, Math.abs(l.dir[1]) > .95 ? 1 : 0); c.lookAt(l.p[0] + l.dir[0], l.p[1] + l.dir[1], l.p[2] + l.dir[2]); c.updateMatrixWorld(); cams[i] = c; }
  });
  const bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), m4 = new THREE.Matrix4();
  const setMat = (tile, c) => { m4.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).premultiply(bias).toArray(SM, tile * 16); };
  cams.forEach((c, i) => setMat(L[i].tile, c));
  // ---- baked data ----
  let tex = null, list = null; try { const b = await (await fetch(G.assetBase + 'textures/render_gi.bin')).arrayBuffer(), h = new Uint32Array(b, 0, 4); if (h[0] === lightHash(G.layout)) { tex = new Uint16Array(b, 16, h[1] / 2); list = new Uint8Array(b, 16 + h[1], h[2]); } else console.log('render: GI bake is stale, run tools/dev/render/bake_gi.mjs'); } catch (e) { console.log('render: no GI bake'); }
  const [nx, ny, nz] = GI.n;
  if (!tex) { tex = new Uint16Array(nx * ny * nz * 8); for (let i = 0; i < tex.length / 2; i += 4) { tex[i] = tex[i + 1] = tex[i + 2] = 0x3000; tex[i + 3] = 0x3800; } }
  if (!list) { list = new Uint8Array(GRID.w * GRID.h * GRID.k * 4).fill(255); for (let k = 0; k < GRID.h; k++) for (let i = 0; i < GRID.w; i++) { const x = GRID.o[0] + (i + .5) * GRID.cell, z = GRID.o[1] + (k + .5) * GRID.cell; L.map((l, q) => [Math.max(atten(l, x, 1, z), atten(l, x, 4, z)), q]).filter(a => a[0] > .03).sort((a, b) => b[0] - a[0]).slice(0, 8).forEach(([, q], s) => list[(k * GRID.w * 2 + i * 2 + (s >> 2)) * 4 + (s & 3)] = q); } }
  const gi = new THREE.Data3DTexture(tex, nx, nz, ny * 2); gi.format = THREE.RGBAFormat; gi.type = THREE.HalfFloatType; gi.minFilter = gi.magFilter = THREE.LinearFilter; gi.needsUpdate = true; U.uGI.value = gi;
  const grid = new THREE.DataTexture(list, GRID.w * GRID.k, GRID.h); grid.needsUpdate = true; U.uGrid.value = grid;
  // ---- shadow atlas ----
  const depth = new THREE.DepthTexture(TILE * 4, TILE * 4, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter;
  const atlas = new THREE.WebGLRenderTarget(TILE * 4, TILE * 4, { format: THREE.RedFormat, type: THREE.UnsignedByteType, depthTexture: depth, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); atlas.scissorTest = true; U.uShadow.value = depth;
  const dm = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, fog: false }), cut = new Map();
  const cutMat = m => { if (!m || (!m.alphaTest && !m.alphaMap)) return dm; if (!cut.has(m)) cut.set(m, new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, map: m.map, alphaMap: m.alphaMap, alphaTest: m.alphaTest || .5, fog: false })); return cut.get(m); };
  const tileRender = (t, cam) => { atlas.viewport.set((t & 3) * TILE, (t >> 2) * TILE, TILE, TILE); atlas.scissor.copy(atlas.viewport); R.setRenderTarget(atlas); R.render(G.scene, cam); };
  // hide everything that must not cast, run fn, restore
  const withCasters = (pick, swap, fn) => { const undo = []; G.scene.traverseVisible(o => { if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite)) return; const ms = Array.isArray(o.material) ? o.material : [o.material]; if (o.castShadow && pick(o) && !ms.every(m => m.transparent)) { if (swap) { const old = o.material; undo.push(() => o.material = old); o.material = Array.isArray(old) ? old.map(cutMat) : cutMat(old); } } else { const l = o.layers.mask; undo.push(() => o.layers.mask = l); o.layers.mask = 0; } }); try { fn(); } finally { for (const u of undo) u(); } };
  let isDyn = () => false;
  function bakeStatic(dynSet) { isDyn = o => { for (let p = o; p; p = p.parent) { if (dynSet.has(p)) return true; if (p === G.level.group) return false; } return true; }; withCasters(o => !isDyn(o), true, () => cams.forEach((c, i) => tileRender(L[i].tile, c))); }
  // dynamic tiles: only moving casters, only the 1-3 lights that matter most here
  const slots = Array.from({ length: dynMax }, () => ({ i: -1, w: 0 })), W = U.uDynW.value; let nDyn = 2; const casters = []; let scanT = 0;
  function scan() { casters.length = 0; const walk = (o, d) => { if (!o.visible) return; if (dynRoots.has(o)) d = true; if (d && o.castShadow && o.isMesh) casters.push(o); for (const c of o.children) walk(c, d); }; for (const c of G.scene.children) if (c !== G.camera) walk(c, c !== G.level.group); }
  let dynRoots = new Set(); const p = V(), q = V();
  function dynamicShadows(dt) {
    p.copy(G.player.forward).setY(0).normalize().multiplyScalar(6).add(G.player.pos); p.y = 1.1;
    const score = i => { const l = L[i]; if (l.tile < 0) return 0; return (atten(l, p.x, p.y, p.z) + .5 * atten(l, G.player.pos.x, 1.2, G.player.pos.z)) * l.k; };
    for (let s = 0; s < dynMax; s++) {
      const S = slots[s]; let best = -1, bs = .02; if (s < nDyn) for (let i = 0; i < n; i++) { if (slots.some((o, k) => k < s && o.i === i)) continue; const v = score(i) * (S.i === i ? 1.5 : 1); if (v > bs) { bs = v; best = i; } }
      if (slots.some((o, k) => k < s && o.i === S.i)) { if (S.i >= 0) S.i = -1; }
      if (snap) { if (best !== S.i && best >= 0) setMat(NSTATIC + s, cams[best]); S.i = best; S.w = 1; scanT = 0; } else if (best !== S.i) { S.w -= dt * 5; if (S.w <= 0 || S.i < 0) { S.i = best; S.w = 0; if (best >= 0) setMat(NSTATIC + s, cams[best]); } } else S.w = Math.min(1, S.w + dt * 5);
    }
    for (let i = 0; i < n; i++) LS[i * 4 + 1] = -1; slots.forEach((S, s) => { if (S.i >= 0) LS[S.i * 4 + 1] = NSTATIC + s; }); W.set(slots[0].w, slots[1].w, slots[2].w);
    if ((scanT -= dt) <= 0) { scanT = .25; scan(); }
    const cast = casters; for (const a of actors) a[0].geometry = a[2]; if (!cast.length && !dirty) { restore(); return; } dirty = cast.length > 0;
    const lv = G.level.group, vis = lv.visible, keep = dynRoots.size > 0; if (!keep) lv.visible = false; for (const o of cast) o.layers.enable(9);
    G.scene.overrideMaterial = dm; for (const S of slots) { if (S.i < 0) continue; const c = cams[S.i]; c.layers.set(9); tileRender(NSTATIC + slots.indexOf(S), c); c.layers.set(0); } G.scene.overrideMaterial = null; lv.visible = vis; restore();
  }
  let dirty = true; const actors = [], restore = () => { for (const a of actors) a[0].geometry = a[1]; }; // [mesh, full, light]: bodies cast with their light model
  // ---- flashes ----
  const fl = Array.from({ length: NF }, () => ({ t: 0, d: 1, I: 0, c: new THREE.Color(), pos: V() })); let fi = 0;
  function flash({ pos, color = '#ffb066', intensity = 30, dur = .06 }) { let f = fl[fi++ % NF]; for (const o of fl) if (o.t <= 0) { f = o; break; } f.pos.copy(pos); f.c.set(color); f.I = intensity; f.t = f.d = Math.max(dur, .02); }
  // ---- viewmodel rig: strongest visible lights at the eye, occlusion tested on the CPU and smoothed so the gun never strobes ----
  const rig = [0, 1, 2].map(() => ({ d: V().set(0, 1, 0), c: new THREE.Color(0, 0, 0) })), E = L.map(() => 0); let rr = 0; const tc = new THREE.Color(), td = V(), order = [];
  const lastEye = V(); let snap = true;
  function viewRig(dt, first) {
    if (lastEye.distanceToSquared(G.camera.position) > 9) first = true; snap = first; lastEye.copy(G.camera.position); // respawn / teleport: no fade
    const e = G.player.eyePos.lengthSq() ? G.camera.position : G.player.eyePos; for (let k = 0; k < (first ? n : 3); k++) { const l = L[rr++ % n]; l.seen = atten(l, e.x, e.y - .2, e.z) > .02 && G.physics.clear(e, q.copy(l.pos).addScaledVector(td.fromArray(l.dir), .5)) ? 1 : 0; }
    order.length = 0; for (let i = 0; i < n; i++) { const l = L[i]; l.vis += ((l.seen || 0) - l.vis) * (first ? 1 : 1 - Math.exp(-7 * dt)); E[i] = l.vis * atten(l, e.x, e.y - .2, e.z) * l.k; if (E[i] > .01) order.push(i); } order.sort((a, b) => E[b] - E[a]);
    const f = G.player.forward, k = first ? 1 : 1 - Math.exp(-7 * dt);
    rig.forEach((s, j) => { const i = order[j]; if (i !== undefined && j < 2) { const l = L[i], g = Math.min(E[i] * 1.3 + .5, 7); td.copy(l.pos).sub(e).normalize(); tc.setRGB(l.color[0] * g, l.color[1] * g, l.color[2] * g); }
      else if (j === 2) { td.set(-f.z * .8 + f.x * .45, .75, f.x * .8 + f.z * .45).normalize(); tc.setRGB(.20, .38, .46); } // sky rim from ahead-right: keeps the top edges of the gun readable in the dark
      else { td.set(f.z * .7 - f.x * .3, .7, -f.x * .7 - f.z * .3).normalize(); tc.setRGB(j ? .3 : 1.1, j ? .4 : .62, j ? .45 : .3); }
      s.d.lerp(td, k).normalize(); s.c.lerp(tc, k); VD.set([s.d.x, s.d.y, s.d.z, 0], j * 4); VC[j * 4] = s.c.r; VC[j * 4 + 1] = s.c.g; VC[j * 4 + 2] = s.c.b; });
  }
  function update(dt, t) {
    for (let i = 0; i < n; i++) { const l = L[i]; let k = 1; if (l.flicker) { const a = Math.sin(t * 13.7) * Math.sin(t * 7.13 + 1) * Math.sin(t * 2.3); k = a > .28 ? .12 : 1 - .12 * Math.max(0, Math.sin(t * 61)); } else if (l.id === 'signLane') k = Math.sin(t * 1.7) * Math.sin(t * 23) > .85 ? .45 : 1;
      if (l.type === 'beacon') { const a = t * 3.6; LD[i * 4] = Math.cos(a) * .985; LD[i * 4 + 1] = -.17; LD[i * 4 + 2] = Math.sin(a) * .985; }
      l.k = k; const I = l.I * k; LC[i * 4] = l.color[0] * I; LC[i * 4 + 1] = l.color[1] * I; LC[i * 4 + 2] = l.color[2] * I; }
    fl.forEach((f, i) => { const k = f.t > 0 ? (f.t / f.d) : 0; f.t -= dt; const I = f.I * k; FP[i * 4] = f.pos.x; FP[i * 4 + 1] = f.pos.y; FP[i * 4 + 2] = f.pos.z; FP[i * 4 + 3] = 22; FC[i * 4] = f.c.r * I; FC[i * 4 + 1] = f.c.g * I; FC[i * 4 + 2] = f.c.b * I; FC[i * 4 + 3] = k > 0 ? 1 : 0; });
  }
  const ambientAt = pos => { let s = .06; for (const l of L) { const a = atten(l, pos.x, pos.y + 1, pos.z); if (a > .05) { p.set(pos.x, pos.y + 1.2, pos.z); q.copy(l.pos).addScaledVector(td.fromArray(l.dir), .5); if (G.physics.clear(p, q)) s += a * .25; } } return Math.min(1, s); };
  return { L, actors, update, flash, viewRig, dynamicShadows, bakeStatic: d => { dynRoots = d; bakeStatic(d); }, ambientAt, setDyn: v => nDyn = v, atlas, withCasters, casterMat: dm, slots };
}
