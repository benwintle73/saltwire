// Terminal 9: dresses the collision boxes of layout.js. Geometry and textures come from tools/blender/level_*.py.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createMaterials, SKINS } from './materials.js';
import { Merger, instanced, finish, mat4 } from './build.js';
import { createCrane } from './crane.js';
import { placeBackdrop } from './backdrop.js';
import { placeRail, createSight, createSwitch, createRing } from './rail.js';
const HP = Math.PI / 2, rnd = s => { let a = s | 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

// models ship gzipped; pass through if the server already decoded them
const inflate = b => { const h = new Uint8Array(b, 0, 2); return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b; };
export async function createLevel(G, progress = () => { }) {
  const { layout } = G, group = new THREE.Group(); group.name = 'level'; let done = 0; const tick = () => progress(Math.min(.8, ++done / 51 * .8));
  const lo = G.mobile || G.settings.quality === 'low'; // phones load the light model set (LO=1 in tools/blender/level_*.py)
  const gl = new GLTFLoader(), load = async n => { const r = {}; (await gl.parseAsync(await inflate(await (await fetch(G.assetBase + `models/level_${n}${lo ? '_lo' : ''}.glb.bin`)).arrayBuffer()), '')).scene.traverse(o => { if (o.isMesh) { const nm = o.parent.type === 'Group' && o.parent.name ? o.parent.name : o.name; (r[nm] ||= {})[o.material.name] = o.geometry; } }); tick(); return r; };
  const json = f => fetch(G.assetBase + f).then(r => r.json());
  const [{ M, T }, P, W, Y, emitters, atlas] = await Promise.all([createMaterials(G, tick), load('props'), load('world'), load('rail'), json('models/level_emitters.json'), json('textures/level_atlas.json')]);
  const S = new Merger(), rand = rnd(9), res = n => n.startsWith('cont') ? M.cont[+n[4]] : M[n];
  const ONE = new Set(['onlamp', 'onsign', 'offlamp', 'lamp', 'sign', 'dglass', 'glass', 'fence']); // few triangles: one mesh each for the whole rail yard
  const put = (lib, m, zone, skin, tint) => { for (const k in lib) S.add(lib[k], k === 'cont' ? 'cont' + skin : k, m, zone?.startsWith('yard') && ONE.has(k) ? 'yardAll' : zone, k === 'paint' ? tint : null); };
  const mains = lib => { const o = {}; for (const k in lib) o[{ sign: 'onsign', lamp: 'onlamp' }[k] || k] = lib[k]; return o; }; // crane and hut screens are dead until the power is back

  // ---- one-off structures, already in world space
  for (const n of ['w_walls', 'w_gate', 'w_crane', 'w_hut', 'w_flatbed', 'w_warehouse', 'w_quay', 'w_ship', 'w_dress']) put(n === 'w_crane' || n === 'w_hut' ? mains(W[n]) : W[n], mat4(0, 0, 0), n === 'w_hut' || n === 'w_flatbed' || n === 'w_crane' ? 'plaza' : n === 'w_ship' ? 'ship' : n === 'w_warehouse' ? 'ware' : null);
  put(W.w_boat, mat4(14.6, layout.waterY + .42, -51.75), 'ship');

  // ---- containers
  const near = {}, far = {}, addC = (set, geo, skin, m, dim = 1) => ((set[geo] ||= [])[skin] ||= []).push({ m, c: new THREE.Color().setScalar(Math.sqrt(dim * (.82 + rand() * .3))) });
  const grid = new Map(); let ci = 0;
  for (const b of layout.boxes) {
    const top = b.y + b.hy, base = b.y - b.hy, m = (sy = 1, dy = 0) => mat4(b.x, dy, b.z, b.yaw, 1, sy, 1), i = ci++;
    switch (b.kind) {
      case 'container40': case 'container20': { // never the same livery as the neighbour or the box below
        const key = (dx, dl) => `${Math.round((b.x + dx) / 1.3)}|${Math.round(b.z)}|${b.level + dl}`; let k, tries = 0; do k = Math.floor(rand() * SKINS); while (++tries < 12 && [grid.get(key(-2.6, 0)), grid.get(key(0, -1)), grid.get(key(-2.6, 1))].includes(k)); grid.set(key(0, 0), k);
        addC(near, b.kind === 'container40' ? 'c40' : 'c20', k, mat4(b.x, base, b.z, (b.axis === 'x' ? HP : 0) + (rand() < .5 ? Math.PI : 0))); break;
      }
      case 'barrier': put(P.barrier, m()); break;
      case 'crate': put(P['crate' + i % 3], m()); break;
      case 'pallets': put(P['pallets' + i % 2], m(top / 1.29)); break;
      case 'bollard': case 'drums': case 'spool': case 'forklift': case 'generator': case 'winch': case 'rack': put(P[b.kind], m()); break;
    }
  }
  put(P.openbox, mat4(-1.3, 0, 20.2, HP), 'canyonN', 4);

  placeRail({ layout, put, Y, P });

  // ---- light fixtures: housings only, the lighting module draws the glowing lens
  const V = new THREE.Vector3(), D = new THREE.Object3D();
  for (const l of layout.lights) {
    if (l.type === 'flood') { D.position.set(...l.p); D.lookAt(V.set(...l.t)); D.translateZ(-.05); D.updateMatrix(); put(P.floodhead, D.matrix.clone()); }
    if (l.type === 'wall') put(P.walllamp, mat4(...l.p, Math.round(Math.atan2(l.t[0] - l.p[0], l.t[2] - l.p[2]) / HP) * HP)); // squared to the surface behind it
  }
  for (const [x, z] of [[-9.3, 39.4], [4.2, 39.9], [-8.7, 37], [12.8, -13.2], [12.9, -5.8], [15.2, -26.9], [5.4, -9.4], [.9, -9.5], [.9, -19.7], [7.2, -46.4], [10.9, -46.4], [-29, 26], [28.6, 30], [-12.9, 5.2], [-31.6, 9.6], [-31.7, 1.2], [-37.9, 9.3], [-56.4, 24.9], [-52.2, -36.8], [-61.9, -27.2], [-31.8, -19.4]]) put(P.cone, mat4(x, 0, z, x));

  const add = o => (group.add(o), o);
  const razor = []; for (let z = -48; z < 54; z += 3) { razor.push({ m: mat4(30.08, 4.12, z, HP, 1, 1.15, 1.15) }); if (z < 39) razor.push({ m: mat4(-66.08, 4.12, z, HP, 1, 1.15, 1.15) }); } for (const [a, b] of [[-49.5, -27.2], [-19.8, 1.8], [9.2, 54]]) { const n = Math.round((b - a) / 3); for (let i = 0; i < n; i++) razor.push({ m: mat4(-30.08, 4.12, a + (i + .5) * (b - a) / n, HP, (b - a) / n / 3, 1.15, 1.15) }); } for (let x = -64.5; x < -31; x += 3) razor.push({ m: mat4(x, 4.12, 39.08, 0, 1, 1.15, 1.15) }); for (let x = -28.5; x < 30; x += 3) razor.push({ m: mat4(x, 4.12, 54.08, 0, 1, 1.15, 1.15) }); for (let x = -28.5; x < -10.5; x += 3) razor.push({ m: mat4(x, 3.18, 37.5) }); for (let x = 7; x < 30; x += 3) razor.push({ m: mat4(x, 3.18, 37.5) });
  add(instanced(P.razor.razor, M.razor, razor, 'razor', 'all', 'razor'));

  // ---- everything outside the bounds: ship cargo, stacks, cranes, skyline
  placeBackdrop({ put, W, addC: (geo, skin, m, dim) => addC(far, geo, skin, m, dim), rand, SKINS });
  progress(.85); S.build(res, group);
  for (const [set, zone] of [[near, 'yard'], [far, 'backdrop']]) for (const g in set) set[g].forEach((list, k) => { for (const part in P[g]) if (part === 'cont') add(instanced(P[g][part], M.cont[k], list, `${zone}_${g}_${k}`, zone, 'cont', true)); });
  for (const g in near) { const all = near[g].flat(); for (const part in P[g]) if (part !== 'cont') add(instanced(P[g][part], M[part], all.map(e => ({ m: e.m, c: e.c })), `yard_${g}_${part}`, 'yard', part)); }

  // ---- ground: one flat quad grid at y 0, uv = world metres / 2.4
  const floor = (x0, x1, mat, name) => { const g = new THREE.PlaneGeometry(x1 - x0, 104, 6, 10); g.rotateX(-HP); g.translate((x0 + x1) / 2, 0, 2); const p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / 2.4, -p.getZ(i) / 2.4); const o = finish(new THREE.Mesh(g, mat), name, 'ground', 'ground'); o.castShadow = false; return add(o); };
  const ground = floor(-30.3, 30, M.ground, 'ground'); floor(-66, -30.3, M.rground, 'yard_decal_ground'); // the name keeps it out of the mirror pass
  const wg = new THREE.PlaneGeometry(700, 330); wg.rotateX(-HP); { const u = wg.attributes.uv; for (let i = 0; i < 4; i++) u.setXY(i, u.getX(i) * 100, u.getY(i) * 47); } const water = finish(new THREE.Mesh(wg, M.water), 'water', 'water', 'water'); water.position.set(0, layout.waterY, -215); water.updateMatrix(); water.castShadow = false; add(water);

  // ---- crane
  const mesh = (lib, skin) => { const g = new THREE.Group(); for (const k in lib) { const o = new THREE.Mesh(lib[k], k === 'cont' ? M.cont[skin] : M[{ sign: 'onsign', lamp: 'onlamp' }[k] || k]); o.castShadow = !['decal', 'glass', 'dglass', 'sign', 'lamp'].includes(k); o.receiveShadow = true; g.add(o); } return g; };
  const cable = new THREE.Group(); for (const x of [-.6, .6]) for (const z of [-.5, .5]) { const o = new THREE.Mesh(W.m_cable.steel, M.steel); o.position.set(x, 0, z); cable.add(o); }
  const crane = createCrane(layout, { trolley: mesh(W.m_trolley), hoist: mesh(W.m_hoist), spreader: mesh(W.m_spreader), cable }, mesh(P.c20, 0)); group.add(crane.group);
  // blinking warning lamps on the gantry
  const box = new THREE.BoxGeometry(.26, .3, .26); { const u = box.attributes.uv, r = atlas.signs.c_red; for (let i = 0; i < u.count; i++) u.setXY(i, (r[0] + r[2]) / 2, (r[1] + r[3]) / 2); } const blink = add(instanced(box, M.blink, [[-16.4, 15.9, -4], [11, 15.9, -4], [-16.4, 15.9, -16], [11, 15.9, -16]].map(p => ({ m: mat4(...p) })), 'blink', 'plaza', 'blink')); blink.castShadow = false;

  const sight = createSight(group, layout, lo ? 13 : 24), ring = createRing(group.children.filter(o => o.isInstancedMesh && /^backdrop_c40l_|^razor/.test(o.name))), mainsSwitch = createSwitch(G, M, mesh(Y.m_lever), group);
  G.scene.add(group); group.updateMatrixWorld(true); progress(1);
  let time = 0; const wn = M.water.normalMap;
  return {
    group, ground, materials: M, emitters, puddleMap: { texture: T.gw, worldRect: [-66, -50, 30, 54] },
    setCrane: crane.set, setPower: mainsSwitch.set,
    update(dt) { time += dt; crane.update(dt); mainsSwitch.update(dt); sight.update(G.camera.position); ring.update(G.camera); wn.offset.set(time * .012, time * .02); M.blink.emissiveIntensity = mainsSwitch.on ? Math.max(0, Math.sin(time * 3.6)) ** 3 * 16 + .15 : .05; },
  };
}
