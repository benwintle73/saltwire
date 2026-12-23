// Halvorsen Meridian: dresses the collision boxes of ship/layout.js. Models and textures come from tools/blender/ship_*.py; a few common props are level 1's.
// One group per zone (zone_deck, zone_hold, zone_engine, zone_crew, zone_bridge), so the renderer can switch off what cannot be seen, plus the open sea.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Merger, finish, mat4 } from '../build.js';
import { createShipMaterials, LIVERY, GROUND } from './materials.js';
import { createStacks } from './stacks.js';
import { createLife } from './life.js';
import { createRifleProp } from '../../weapons/pickup.js';
const HP = Math.PI / 2, CASE = -2.2, ZONES = ['deck', 'hold', 'engine', 'crew', 'bridge'], CEIL = { hold: 12.2, engine: 10, crew: 2.7, bridge: 3.4 };
const rnd = s => { let a = s | 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const inflate = b => { const h = new Uint8Array(b, 0, 2); return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b; };
// layout kind -> prop [name, extra yaw]. a list means variants in turn
const KIND = { vent: 'vent', lashbin: ['lashbin', 'long'], barrier: 'ballast', genset: 'gensetE', pumpset: [['pumpset', 'pumpsetB'], 'long'], bunk: ['bunk0', 'bunk1', 'bunk2'], helm: 'helm', charttable: 'charttable', rackIT: 'rackIT', captchair: 'captchair' };
const SHARED = new Set(['winch', 'bollard', 'crate', 'spool', 'drums', 'pallets', 'forklift', 'generator']);

export async function createLevel(G, progress = () => { }) {
  const { layout } = G, lo = G.mobile ? '_lo' : '', group = new THREE.Group(); group.name = 'level'; let done = 0; // phones load the light model set (LO=1 in tools/blender/ship_*.py)
  const tick = () => progress(Math.min(.8, ++done / 52 * .8));
  const gl = new GLTFLoader(), url = f => G.assetBase + 'models/' + f, grab = async f => { const r = await fetch(url(f)); if (!r.ok) throw new Error(f + ' ' + r.status); return r; };
  const load = async f => { const r = {}; (await gl.parseAsync(await inflate(await (await grab(f + lo + '.glb.bin')).arrayBuffer()), '')).scene.traverse(o => { if (o.isMesh) { const nm = o.parent.type === 'Group' && o.parent.name ? o.parent.name : o.name; (r[nm] ||= {})[o.material.name] = o.geometry; } }); tick(); return r; };
  const [{ M, T }, C, P, ...Z] = await Promise.all([createShipMaterials(G, tick), load('level_props'), load('ship_props'), ...ZONES.map(z => load('ship_' + z)), ...ZONES.map(z => grab(`ship_${z}.json`).then(r => r.json()))]);
  const W = Object.assign({}, ...Z.slice(0, 5)), place = Object.fromEntries(ZONES.map((z, i) => [z, Z[5 + i]])), rand = rnd(31);
  for (const n in C) for (const k of ['decal', 'sign', 'lamp']) delete C[n][k]; // these use level 1's atlases, which this level does not download
  const groups = {}, S = {}; for (const z of ZONES) { groups[z] = new THREE.Group(); groups[z].name = 'zone_' + z; group.add(groups[z]); S[z] = new Merger(); }
  const zoneAt = z => (layout.zones.find(o => z >= o.z0 && z < o.z1) || layout.zones[0]).id, put = (lib, m, zone) => { const clean = zone === 'crew' || zone === 'bridge' || lib === W.cab; for (const k in lib) S[zone].add(lib[k], clean && k === 'steel' ? 'inox' : k, m, zone); };

  // ---- shells, already in world space, and the props the shells ask for
  for (const z of ZONES) { for (const n in Z[ZONES.indexOf(z)]) if (n.startsWith('w_')) put(W[n], mat4(0, 0, 0), z); for (const key in place[z]) if (ZONES.includes(key)) for (const [n, x, y, zz, yaw, sx, sy, sz] of place[z][key]) put(P[n] || W[n], mat4(x, y, zz, yaw, sx, sy, sz), key); }

  // ---- lift cabs: identical, door leaves standing shut at the blind end
  for (const id in layout.doors) { const d = layout.doors[id]; if (d.kind !== 'liftDoor') continue; const L = Object.values(layout.lifts).find(l => l.from === id || l.to === id), z = L.from === id ? L.z : L.z + L.dz, zone = zoneAt(z); put(W.cab, mat4(L.x, 0, z), zone); for (const s of [-1, 1]) put(W.m_leaf, mat4(L.x + s * .425, 0, 2 * z - d.z, s > 0 ? 0 : Math.PI), zone); }

  // ---- everything that stands on a collision box
  const stacks = createStacks({ M, C, groups, rand, skins: LIVERY.length }), turn = {};
  for (const b of layout.boxes) {
    const zone = zoneAt(b.z), m = (yaw = 0, sy = 1) => mat4(b.x, b.y - b.hy, b.z, b.yaw + yaw, 1, sy, 1), i = turn[b.kind] = (turn[b.kind] ?? -1) + 1;
    if (b.kind === 'container40') { stacks.add(b, zone); continue; }
    if (SHARED.has(b.kind)) { put(C[b.kind === 'crate' ? 'crate' + i % 3 : b.kind === 'pallets' ? 'pallets' + i % 2 : b.kind], m(0, b.kind === 'pallets' ? b.hy * 2 / 1.29 : 1), zone); if (b.kind === 'crate' && i % 3 !== 1) put(P[i % 2 ? 'tagB' : 'tagA'], m(), zone); continue; }
    const side = Math.sign(b.x) || 1;
    if (b.kind === 'hatch') put(P[b.hx > 3 ? 'hatchL' : 'hatchS'], m(), zone);
    else if (b.kind === 'locker') put(P[b.hx > 1.2 ? 'locker32' : b.hx > .6 ? 'locker16' : 'locker24'], m(b.hx < b.hz ? -side * HP : 0), zone);
    else if (b.kind === 'desk') put(P['desk' + (i * 2 + 1) % 3], m(-side * HP), zone);
    else if (b.kind === 'console') put(P.consoleE, m(b.z < -100 ? 0 : Math.PI), zone);
    else if (b.kind === 'bunk') put(P['bunk' + i % 3], m(side > 0 ? 0 : 0), zone);
    else if (b.kind === 'table') put(P[b.hx > b.hz ? 'table2' : 'table' + i % 2], m(), zone);
    else if (b.kind === 'counter') put(P[b.x < 0 ? 'counterD' : 'counterG'], m(b.x < 0 ? Math.PI : 0), zone);
    else if (b.kind === 'sofa') put(P['sofa' + i % 2], m(b.z < -160 ? 0 : Math.PI), zone);
    else if (b.kind === 'navdesk') put(P['navdesk' + i % 2], m(), zone);
    else if (KIND[b.kind]) { const k = KIND[b.kind], long = k[1] === 'long', n = long ? k[0] : k; put(P[Array.isArray(n) ? n[i % n.length] : n], m(long && b.hz > b.hx ? HP : 0), zone); }
  }
  put(P.armcase, mat4(layout.objectives.armoury.p[0], 0, layout.objectives.armoury.p[2], CASE), 'hold');
  layout.objectives.valves.forEach((v, k) => { const s = Math.sign(v.p[0]); put(P.valvestand, mat4(s * 13.75, 0, v.p[2], -s * HP), 'engine'); });

  // ---- lamp housings where layout.lights says. The lighting module draws the glowing part
  const D = new THREE.Object3D(), V = new THREE.Vector3();
  for (const l of layout.lights) {
    const zone = groups[l.zone] ? l.zone : zoneAt(l.p[2]), [x, y, z] = l.p, top = CEIL[zone], t = l.t || [x, 0, z];
    if (l.type === 'flood' || l.type === 'work') { D.position.set(x, y, z); D.lookAt(V.set(...t)); D.translateZ(-.05); D.updateMatrix(); put(C.floodhead, D.matrix.clone(), zone); if (top && top - y > .2 && l.type === 'flood') put(P.stem, mat4(x, y + .1, z, 0, 1.6, top - y - .1, 1.6), zone); }
    if (l.type === 'wall') put(C.walllamp, mat4(x, y, z, Math.round(Math.atan2(t[0] - x, t[2] - z) / HP) * HP), zone);
    if (l.type === 'strip' && !l.id.startsWith('cab')) { put(P.striplamp, mat4(x, y, z, l.axis === 'z' ? HP : 0, l.len ? l.len / 1.2 : 1), zone); if (top && top - y > .12) for (const s of [-.45, .45]) put(P.stem, mat4(x + (l.axis === 'z' ? 0 : s), y + .08, z + (l.axis === 'z' ? s : 0), 0, .7, top - y - .08, .7), zone); }
    if (l.type === 'beacon') put(P.beaconlamp, mat4(x, y, z), zone);
  }

  // ---- cargo ahead of the bridge
  for (const [x, y, z] of place.bridge.cargo || []) stacks.addFar(x, y, z, 'bridge');
  progress(.85); for (const z of ZONES) S[z].build(n => M[n] || (console.warn('ship: no material', n), M.paint), groups[z]); stacks.build();

  // ---- floors, uv = world metres / tile
  const floor = (zone, mat, x0, x1, z0, z1, name) => {
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0, Math.max(1, Math.round((x1 - x0) / 7)), Math.max(1, Math.round((z1 - z0) / 8))).rotateX(-HP).translate((x0 + x1) / 2, 0, (z0 + z1) / 2), p = g.attributes.position, u = g.attributes.uv, t = mat.userData.tile; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / t, -p.getZ(i) / t);
    const o = finish(new THREE.Mesh(g, mat), name, name, 'ground'); o.castShadow = false; groups[zone].add(o); return o;
  };
  const ground = floor('deck', M.floorDeck, -14.2, 14.2, -9, 62.4, 'ground');
  const grounds = [ground, floor('hold', M.floorHold, -14, 14, -76, -20, 'ground_hold'), floor('engine', M.floorEngine, -14, 14, -123, -76, 'ground_engine'), floor('crew', M.floorLino, -14, 14, -166, -132, 'ground_crew'), floor('bridge', M.floorBridge, -14, 14, -186, -166, 'ground_bridge')];
  for (const s of [-1, 1]) { const o = floor('crew', M.floorCarpet, s > 0 ? 7.4 : -13.8, s > 0 ? 13.8 : -7.4, -159, -141, 'ground_cabin' + (s > 0 ? 'E' : 'W')); o.position.y = .003; o.updateMatrix(); grounds.push(o); }

  // ---- sea: a square grid, fine near the hull and coarse at the horizon
  const wg = new THREE.PlaneGeometry(2, 2, lo ? 64 : 90, lo ? 64 : 90).rotateX(-HP); { const p = wg.attributes.position; for (let i = 0; i < p.count; i++) { const f = v => Math.sign(v) * (Math.abs(v) * 70 + Math.abs(v) ** 3.2 * 830); p.setXYZ(i, f(p.getX(i)), 0, f(p.getZ(i))); } wg.computeBoundingSphere(); }
  const water = new THREE.Mesh(wg, M.water); water.name = 'water'; water.frustumCulled = false; water.castShadow = false; water.position.set(0, layout.waterY, 27); group.add(water);

  // the rifle in the open case, propped up so its side shows to whoever steps out of the lift
  const rifle = await createRifleProp(G), nest = new THREE.Group(); nest.position.set(layout.objectives.armoury.p[0], 0, layout.objectives.armoury.p[2]); nest.rotation.y = CASE; rifle.position.set(.17, .925, -.05); { const f = new THREE.Vector3(1, 0, 0), u = new THREE.Vector3(0, .72, -.69).normalize(); rifle.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(u.clone().cross(f), u, f)); } nest.add(rifle); groups.hold.add(nest);

  // rain cover: always in the scene although nothing is drawn, so the rain map knows every roof even while its zone is hidden
  { const roof = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }), g = new THREE.Group(); g.name = 'roofs'; for (const [z0, z1, y] of [[-20.2, -119, 13.1], [-119, -127, 5], [-132, -166, 3], [-166, -187, 3.6]]) { const o = new THREE.Mesh(new THREE.PlaneGeometry(30.4, z0 - z1).rotateX(-HP).translate(0, y, (z0 + z1) / 2), roof); o.name = 'roof'; o.castShadow = true; o.matrixAutoUpdate = false; g.add(o); } group.add(g); }

  G.scene.add(group); const life = createLife({ G, M, P, W, C, groups, place }), upd = life.update; group.updateMatrixWorld(true); upd(0); progress(1);
  return { group, ground: grounds, materials: M, puddleMap: { texture: T.world, worldRect: [GROUND.x0, GROUND.z0, GROUND.x1, GROUND.z1] }, setCrane() { }, setPower() { }, setValve: life.setValve, setEngines: life.setEngines, update(dt) { upd(dt); stacks.update(G.camera.position); } };
}
