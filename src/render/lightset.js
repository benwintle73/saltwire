import * as THREE from 'three';
import { NTAB, NDYN, buildLights, packTiles, groupsOf, atten, lightHash, giFile } from './lightdefs.js';
import { NF } from './shader.js';
const V = () => new THREE.Vector3(), ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
// Owns every light: definitions, the light table texture, baked light lists + GI volume, one shared shadow atlas, power / engine / dawn states, pooled flashes, viewmodel light rig.
// All lights of a level stay in the table. Only shadow tiles are scarce: they belong to one group of zones at a time and are redrawn when the group changes.
export async function createLightSet(G, U, grids) {
  const UNIT = G.mobile ? 256 : 512, SIZE = UNIT * 8; // atlas of 8 x 8 cells: 2048 px on phones, 4096 elsewhere
  const R = G.renderer, L = buildLights(G.layout), n = L.length, { GI, GRID } = grids, groups = groupsOf(G.layout), zoneLights = L.filter(l => l.type !== 'glow');
  const tab = new Float32Array(NTAB * 9 * 4), table = new THREE.DataTexture(tab, NTAB, 9, THREE.RGBAFormat, THREE.FloatType); table.minFilter = table.magFilter = THREE.NearestFilter; table.needsUpdate = true; U.uTab.value = table;
  const { uFP: { value: FP }, uFC: { value: FC }, uVD: { value: VD }, uVC: { value: VC } } = U, row = (r, i) => (r * NTAB + i) * 4;
  const cams = []; let tiles = [], group = -1;
  L.forEach((l, i) => {
    tab.set([...l.p, l.range], row(0, i)); tab.set([...l.dir, l.cosO], row(1, i)); tab.set([0, 0, 0, l.cosI], row(2, i)); tab.set([-1, -1, l.vol, 0], row(3, i)); l.pos = V().fromArray(l.p); l.k = 1; l.vis = 0; l.cur = [...l.color]; l.ready = !l.sh; l.seen = 0;
    if (l.sh) { const near = l.type === 'sun' ? 40 : l.type === 'flood' ? .6 : .2, c = new THREE.PerspectiveCamera(Math.min(158, l.half * 2 / Math.PI * 180 + 1), 1, near, l.range); c.position.copy(l.pos); c.up.set(0, Math.abs(l.dir[1]) > .95 ? 0 : 1, Math.abs(l.dir[1]) > .95 ? 1 : 0); c.lookAt(l.p[0] + l.dir[0], l.p[1] + l.dir[1], l.p[2] + l.dir[2]); c.updateMatrixWorld(); cams[i] = c; }
  });
  const bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), m4 = new THREE.Matrix4();
  const setMat = (t, c) => { const e = m4.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).premultiply(bias).elements; for (let k = 0; k < 4; k++) for (let j = 0; j < 4; j++) tab[row(4 + k, t) + j] = e[k * 4 + j]; };
  // ---- baked data ----
  let tex = null, list = null; try { const b = await (await fetch(G.assetBase + giFile(G.layout))).arrayBuffer(), h = new Uint32Array(b, 0, 4); if (h[0] === lightHash(G.layout)) { tex = new Uint16Array(b, 16, h[1] / 2); list = new Uint8Array(b, 16 + h[1], h[2]); } else console.log('render: GI bake is stale, run tools/dev/render/bake_gi.mjs ' + G.layout.id); } catch (e) { console.log('render: no GI bake'); }
  const [nx, ny, nz] = GI.n, stale = !tex;
  if (!tex) { tex = new Uint16Array(nx * ny * nz * 8); for (let i = 0; i < tex.length / 2; i += 4) { tex[i] = tex[i + 1] = tex[i + 2] = 0x3000; tex[i + 3] = 0x3800; } for (let i = tex.length / 2 + 3; i < tex.length; i += 4) tex[i] = 0x3400; }
  if (!list) { const gOf = z => { const q = G.layout.zones.find(o => z >= o.z0 && z < o.z1); return q ? groups.findIndex(g => g.zones.includes(q.id)) : -1; }; list = new Uint8Array(GRID.w * GRID.h * GRID.k * 4).fill(255); for (let k = 0; k < GRID.h; k++) for (let i = 0; i < GRID.w; i++) { const x = GRID.o[0] + (i + .5) * GRID.cell, z = GRID.o[1] + (k + .5) * GRID.cell, g = gOf(z); L.map((l, q) => [g >= 0 && l.group !== g ? 0 : Math.max(atten(l, x, 1, z), atten(l, x, 4, z)), q]).filter(a => a[0] > .03).sort((a, b) => b[0] - a[0]).slice(0, 8).forEach(([, q], s) => list[(k * GRID.w * 2 + i * 2 + (s >> 2)) * 4 + (s & 3)] = q); } }
  const gi = new THREE.Data3DTexture(tex, nx, nz, ny * 2); gi.format = THREE.RGBAFormat; gi.type = THREE.HalfFloatType; gi.minFilter = gi.magFilter = THREE.LinearFilter; gi.needsUpdate = true; U.uGI.value = gi;
  const grid = new THREE.DataTexture(list, GRID.w * GRID.k, GRID.h); grid.needsUpdate = true; U.uGrid.value = grid;
  // ---- shadow atlas ----
  const depth = new THREE.DepthTexture(SIZE, SIZE, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter;
  const atlas = new THREE.WebGLRenderTarget(SIZE, SIZE, { format: THREE.RedFormat, type: THREE.UnsignedByteType, depthTexture: depth, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); atlas.scissorTest = true; U.uShadow.value = depth;
  const dm = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, fog: false }), cut = new Map();
  const cutMat = m => { if (!m || (!m.alphaTest && !m.alphaMap)) return dm; if (!cut.has(m)) cut.set(m, new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, map: m.map, alphaMap: m.alphaMap, alphaTest: m.alphaTest || .5, fog: false })); return cut.get(m); };
  const tileRender = (t, cam) => { const q = tiles[t]; atlas.viewport.set(q.x * SIZE, q.y * SIZE, q.s * SIZE, q.s * SIZE); atlas.scissor.copy(atlas.viewport); R.setRenderTarget(atlas); R.render(G.scene, cam); };
  // hide everything that must not cast, run fn, restore
  const withCasters = (pick, swap, fn) => { const undo = []; G.scene.traverseVisible(o => { if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite)) return; const ms = Array.isArray(o.material) ? o.material : [o.material]; if (o.castShadow && pick(o) && !ms.every(m => m.transparent)) { if (swap) { const old = o.material; undo.push(() => o.material = old); o.material = Array.isArray(old) ? old.map(cutMat) : cutMat(old); } } else { const l = o.layers.mask; undo.push(() => o.layers.mask = l); o.layers.mask = 0; } }); try { fn(); } finally { for (const u of undo) u(); } };
  let dynRoots = new Set(), wrap = (g, fn) => fn(); // wrap: lighting.js shows all zones of the group while it is baked
  const isDyn = o => { for (let p = o; p; p = p.parent) { if (dynRoots.has(p)) return true; if (p === G.level.group) return false; } return true; };
  const queue = [], bakeList = ls => { if (ls.length) wrap(group, () => withCasters(o => !isDyn(o), true, () => { for (const i of ls) { tileRender(L[i].tile, cams[i]); L[i].ready = true; } })); };
  // give the atlas to another group. now: draw everything at once (respawn, menu); otherwise a tile per frame, nearest lamp first, each lamp dark until its shadows are there
  function setGroup(g, now, eye) {
    if (g !== group) { group = g; tiles = packTiles(L, g); tiles.forEach((q, t) => tab.set([q.x, q.y, q.s, 0], row(8, t))); }
    queue.length = 0; L.forEach((l, i) => { const a = row(3, i); tab[a] = l.tile; if (l.sh) l.ready = false; if (l.tile < 0) return; setMat(l.tile, cams[i]); tab[a + 3] = 2 * Math.tan(l.half) / (tiles[l.tile].s * SIZE); queue.push(i); });
    if (eye) queue.sort((a, b) => L[a].pos.distanceToSquared(eye) - L[b].pos.distanceToSquared(eye)); for (const s of slots) { s.i = -1; s.w = 0; } snap = true;
    if (now) bakeList(queue.splice(0)); else bakeList(queue.splice(0, 2));
  }
  // doors are part of the static maps: lamps near a moving door are redrawn while it moves
  const doors = Object.values(G.layout.doors || {}).map(d => ({ d, o: d.open ?? 0, p: V().set(d.x, d.y, d.z) }));
  function work() { for (const q of doors) { const o = q.d.open ?? 0; if (Math.abs(o - q.o) < .02 && !(o !== q.o && (o === 0 || o === 1))) continue; q.o = o; L.forEach((l, i) => { if (l.tile >= 0 && l.ready && l.pos.distanceTo(q.p) < Math.min(l.range, 18) && !queue.includes(i)) queue.push(i); }); } if (queue.length) bakeList(queue.splice(0, G.mobile ? 1 : 2)); }
  // dynamic tiles: only moving casters, only the 1-3 lights that matter most here
  const slots = Array.from({ length: NDYN }, () => ({ i: -1, w: 0 })), W = U.uDynW.value; let nDyn = 2; const casters = []; let scanT = 0;
  function scan() { casters.length = 0; const walk = (o, d) => { if (!o.visible) return; if (dynRoots.has(o)) d = true; if (d && o.castShadow && o.isMesh) casters.push(o); for (const c of o.children) walk(c, d); }; for (const c of G.scene.children) if (c !== G.camera) walk(c, c !== G.level.group); }
  const p = V(), q = V();
  function dynamicShadows(dt) {
    p.copy(G.player.forward).setY(0).normalize().multiplyScalar(6).add(G.player.pos); p.y = 1.1;
    const score = i => { const l = L[i]; if (l.tile < 0 || !l.ready) return 0; return (atten(l, p.x, p.y, p.z) + .5 * atten(l, G.player.pos.x, 1.2, G.player.pos.z)) * l.k; };
    for (let s = 0; s < NDYN; s++) {
      const S = slots[s]; let best = -1, bs = .02; if (s < nDyn) for (let i = 0; i < n; i++) { if (L[i].tile < 0 || slots.some((o, k) => k < s && o.i === i)) continue; const v = score(i) * (S.i === i ? 1.5 : 1); if (v > bs) { bs = v; best = i; } }
      if (slots.some((o, k) => k < s && o.i === S.i)) { if (S.i >= 0) S.i = -1; }
      if (snap) { if (best !== S.i && best >= 0) setMat(s, cams[best]); S.i = best; S.w = 1; scanT = 0; } else if (best !== S.i) { S.w -= dt * 5; if (S.w <= 0 || S.i < 0) { S.i = best; S.w = 0; if (best >= 0) setMat(s, cams[best]); } } else S.w = Math.min(1, S.w + dt * 5);
    }
    for (let i = 0; i < n; i++) tab[row(3, i) + 1] = -1; slots.forEach((S, s) => { if (S.i >= 0) tab[row(3, S.i) + 1] = s; }); W.set(slots[0].w, slots[1].w, slots[2].w); snap = false; table.needsUpdate = true;
    if ((scanT -= dt) <= 0) { scanT = .25; scan(); }
    const cast = casters; for (const a of actors) a[0].geometry = a[2]; if (!cast.length && !dirty) { restore(); return; } dirty = cast.length > 0;
    const lv = G.level.group, vis = lv.visible, keep = dynRoots.size > 0; if (!keep) lv.visible = false; for (const o of cast) o.layers.enable(9);
    G.scene.overrideMaterial = dm; slots.forEach((S, s) => { if (S.i < 0) return; const c = cams[S.i]; c.layers.set(9); tileRender(s, c); c.layers.set(0); }); G.scene.overrideMaterial = null; lv.visible = vis; restore();
  }
  let dirty = true; const actors = [], restore = () => { for (const a of actors) a[0].geometry = a[1]; }; // [mesh, full, light]: bodies cast with their light model
  // ---- flashes ----
  const fl = Array.from({ length: NF }, () => ({ t: 0, d: 1, I: 0, c: new THREE.Color(), pos: V() })); let fi = 0;
  function flash({ pos, color = '#ffb066', intensity = 30, dur = .06 }) { let f = fl[fi++ % NF]; for (const o of fl) if (o.t <= 0) { f = o; break; } f.pos.copy(pos); f.c.set(color); f.I = intensity; f.t = f.d = Math.max(dur, .02); }
  // ---- viewmodel rig: strongest visible lights at the eye, occlusion tested on the CPU and smoothed so the gun never strobes ----
  const rig = [0, 1, 2].map(() => ({ d: V().set(0, 1, 0), c: new THREE.Color(0, 0, 0) })), E = L.map(() => 0); let rr = 0; const tc = new THREE.Color(), td = V(), order = [];
  const lastEye = V(); let snap = true;
  function viewRig(dt, first, look) {
    if (lastEye.distanceToSquared(G.camera.position) > 9) first = true; snap = snap || first; lastEye.copy(G.camera.position); // respawn / teleport: no fade
    const e = G.camera.position; for (let k = 0, rays = 0; k < n && (first || rays < 3); k++) { const l = L[rr++ % n]; l.seen = 0; if ((l.sh && l.tile < 0) || atten(l, e.x, e.y - .2, e.z) <= .02) continue; rays++; l.seen = G.physics.clear(e, q.copy(l.pos).addScaledVector(td.fromArray(l.dir), l.type === 'sun' ? 45 : .5)) ? 1 : 0; }
    order.length = 0; for (let i = 0; i < n; i++) { const l = L[i]; l.vis += (l.seen - l.vis) * (first ? 1 : 1 - Math.exp(-7 * dt)); E[i] = l.vis * atten(l, e.x, e.y - .2, e.z) * l.k; if (E[i] > .01) order.push(i); } order.sort((a, b) => E[b] - E[a]);
    const f = G.player.forward, k = first ? 1 : 1 - Math.exp(-7 * dt), rim = look.rim;
    rig.forEach((s, j) => { const i = order[j]; if (i !== undefined && j < 2) { const l = L[i], g = Math.min(E[i] * 1.3 + .5, 7); td.copy(l.pos).sub(e).normalize(); tc.setRGB(l.cur[0] * g, l.cur[1] * g, l.cur[2] * g); }
      else if (j === 2) { td.set(-f.z * .8 + f.x * .45, .75, f.x * .8 + f.z * .45).normalize(); tc.setRGB(rim[0], rim[1], rim[2]); } // light from ahead-right: keeps the top edges of the gun readable
      else { td.set(f.z * .7 - f.x * .3, .7, -f.x * .7 - f.z * .3).normalize(); tc.setRGB(rim[0] * .8, rim[1] * .8, rim[2] * .8); }
      s.d.lerp(td, k).normalize(); s.c.lerp(tc, k); VD.set([s.d.x, s.d.y, s.d.z, 0], j * 4); VC[j * 4] = s.c.r; VC[j * 4 + 1] = s.c.g; VC[j * 4 + 2] = s.c.b; });
    VC[12] = look.fill[0]; VC[13] = look.fill[1]; VC[14] = look.fill[2];
  }
  // ---- states ----
  // power: floodlights strike one after another, nearest to the switch first: a few false starts, then warm up over three seconds
  const st = { power: 1, engines: 1, dawn: 0, amber: 1, red: 0 }, pow = L.filter(l => l.power), hub = G.layout.objectives.power?.p; let pt = 99, et = 99; if (hub) pow.sort((a, b) => Math.hypot(a.p[0] - hub[0], a.p[2] - hub[2]) - Math.hypot(b.p[0] - hub[0], b.p[2] - hub[2])); pow.forEach((l, i) => l.delay = .25 + i * .7);
  const setPower = (on, instant) => { st.power = on ? 1 : 0; pt = instant ? 99 : 0; }, setEngines = (on, instant) => { st.engines = on ? 1 : 0; et = instant ? 99 : 0; }, setDawn = t => { st.dawn = Math.min(1, Math.max(0, t)); };
  const strike = (t, i) => t < 0 ? 0 : t < .7 ? (Math.sin(t * 47 + i * 5) * Math.sin(t * 19 + i) > .15 ? .5 : .04) : .22 + .78 * ss(.7, 3.6, t);
  function update(dt, t) {
    pt += dt; et += dt; const run = st.engines ? ss(0, 2.5, et) : Math.max(0, 1 - ss(.2, 3, et)) * (Math.sin(et * 31) * Math.sin(et * 11.3) > .45 ? .55 : 1), red = st.engines ? 1 - ss(0, .5, et) : ss(3.1, 3.7, et), sun = ss(.16, .8, st.dawn); st.amber = run; st.red = red;
    for (let i = 0; i < n; i++) {
      const l = L[i], c = l.cur, a = row(2, i); let k = 1; if (l.flicker) { const s = Math.sin(t * 13.7) * Math.sin(t * 7.13 + 1) * Math.sin(t * 2.3); k = s > .28 ? .12 : 1 - .12 * Math.max(0, Math.sin(t * 61)); } else if (l.id === 'signLane') k = Math.sin(t * 1.7) * Math.sin(t * 23) > .85 ? .45 : 1;
      if (l.type === 'beacon') { const w = t * 3.6 + i; tab[row(1, i)] = Math.cos(w) * .985; tab[row(1, i) + 1] = -.17; tab[row(1, i) + 2] = Math.sin(w) * .985; }
      if (l.power) k *= st.power ? Math.max(l.dim, strike(pt - l.delay, i)) : l.dim;
      if (l.emerg) k *= red; else if (l.eng) { const r = Math.max(0, red * .42 * (l.type === 'fire' ? .3 : 1)), s = run + r || 1; k *= run + r; c[0] = (l.color[0] * run + r) / s; c[1] = (l.color[1] * run + .05 * r) / s; c[2] = (l.color[2] * run + .03 * r) / s; }
      if (l.zone === 'bridge' && l.type !== 'sun') k *= 1 - .95 * ss(.3, .95, st.dawn); // cold tubes and screens give way to the sun, or the ceiling stays navy
      if (l.type === 'sun') { k *= sun; const w = ss(.3, 1, st.dawn); c[0] = 1; c[1] = .34 + .26 * w; c[2] = .12 + .18 * w; }
      if (!l.ready) k = 0; l.k = k; const I = l.I * k; tab[a] = c[0] * I; tab[a + 1] = c[1] * I; tab[a + 2] = c[2] * I;
    }
    table.needsUpdate = true;
    fl.forEach((f, i) => { const k = f.t > 0 ? (f.t / f.d) : 0; f.t -= dt; const I = f.I * k; FP[i * 4] = f.pos.x; FP[i * 4 + 1] = f.pos.y; FP[i * 4 + 2] = f.pos.z; FP[i * 4 + 3] = 22; FC[i * 4] = f.c.r * I; FC[i * 4 + 1] = f.c.g * I; FC[i * 4 + 2] = f.c.b * I; FC[i * 4 + 3] = k > 0 ? 1 : 0; });
  }
  let base = .06; const ambientAt = pos => { let s = base; for (const l of zoneLights) { if (l.sh && l.tile < 0) continue; const a = atten(l, pos.x, pos.y + 1, pos.z) * l.k; if (a > .05) { p.set(pos.x, pos.y + 1.2, pos.z); q.copy(l.pos).addScaledVector(td.fromArray(l.dir), l.type === 'sun' ? 45 : .5); if (G.physics.clear(p, q)) s += a * .25; } } return Math.min(1, s); };
  return { L, st, groups, actors, stale, update, flash, viewRig, dynamicShadows, setGroup, work, setPower, setEngines, setDawn, setDynRoots: d => { dynRoots = d; }, setWrap: f => { wrap = f; }, setBase: v => { base = v; }, rebake: () => setGroup(group, true), get group() { return group; }, get queue() { return queue; }, ambientAt, setDyn: v => nDyn = v, atlas, withCasters, casterMat: dm, slots };
}
