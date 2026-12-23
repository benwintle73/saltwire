// The rail yard (section E of the layout): places the rolling stock, skips what the walls hide, and runs the substation switch.
import * as THREE from 'three';
import { mat4 } from './build.js';
const HP = Math.PI / 2, lin = h => { const c = new THREE.Color(h); return [Math.sqrt(c.r), Math.sqrt(c.g), Math.sqrt(c.b)]; };
const LIVERY = { boxcar: ['#8a4a35', '#4f6f6a', '#a3802e', '#54657a', '#7c3b34'], tankcar: ['#cfcabb', '#565c5f', '#b9bdba'], flatcar: ['#7c4030', '#4c5f66', '#7a6a44', '#5a6148'] };

export function placeRail({ layout, put, Y }) {
  const n = {}; put(Y.r_track, mat4(0, 0, 0)); put(Y.r_sub, mat4(0, 0, 0), 'yardSub'); put(Y.r_shed, mat4(0, 0, 0), 'yardHigh'); put(Y.r_high, mat4(0, 0, 0), 'yardHigh'); put(Y.r_shedin, mat4(0, 0, 0), 'yardShed'); put(Y.r_walls, mat4(0, 0, 0), 'yardWall');
  let car = 0; const stock = (lib, far, m, zone, tint) => { const { steel, ...rest } = lib; put(rest, m, zone, 0, tint); put({ steel }, m, `yardW${car}-${zone}`); put(far, m, `yardF${car++}-${zone}`); }; // running gear in a mesh of its own, with a plain one for the distance
  for (const b of layout.boxes) {
    const zone = b.x < -52.4 && b.z < -26.5 ? 'yardSub' : b.x < -57 && b.z > 12 ? 'yardShed' : b.z > 1.5 ? 'yardRS' : 'yardRN', i = n[b.kind] = (n[b.kind] ?? -1) + 1;
    switch (b.kind) {
      case 'boxcar': { const m = mat4(b.x, 0, b.z, i % 2 ? Math.PI : 0, 1, 1, 1.042); stock(Y.boxcar, Y.wfar, m, zone, lin(LIVERY.boxcar[i % 5])); put(Y['bcm' + i % 5], m, zone); break; }
      case 'tankcar': { const m = mat4(b.x, 0, b.z, 0, 1, 1, 1.05); stock(Y.tankcar, Y.wfar, m, zone, lin(LIVERY.tankcar[i % 3])); put(Y.tcm0, m, zone); break; }
      case 'flatcar': stock(b.hz < 6.2 ? Y.flatcar12 : Y.flatcar, Y.wfar, mat4(b.x, 0, b.z, 0, 1, 1, b.hz < 6.2 ? .96 : 1.045), zone, lin(LIVERY.flatcar[i % 4])); break;
      case 'loco': stock(Y.loco, Y.lfar, mat4(b.x, 0, b.z, 0, 1, 1, 1.035), zone); break;
      case 'signalbox': case 'workbench': case 'wheelset': case 'buffer': put(Y[b.kind], mat4(b.x, 0, b.z), zone); break;
      case 'sleepers': put(Y.sleepers, mat4(b.x, 0, b.z, b.yaw + (b.hz > b.hx ? HP : 0)), zone); break;
      case 'transformer': put(Y.transformer, mat4(b.x, 0, b.z, b.hx > b.hz ? HP : 0), zone); break;
    }
  }
}

// The old west wall is 4 m high with two gateways. From one side, low things on the other side can only be seen through those gaps.
// Zones are boxes on the map; a zone is drawn if some straight line from the eye through a gap can reach it.
const WALL = -30.3, GAPS = [[2, 9], [-27, -20]], EYE = 3.6;
const LOW = { yardRS: [-66, -30.6, 1.5, 39], yardRN: [-56, -30.6, -49, 1.5], yardSub: [-66, -52.4, -46, -26.5], yardShed: [-65.6, -57, 12, 33], yardWall: [-66, -30.6, -49, 39] };
export function createSight(group, layout, reach) {
  const sets = Object.keys(LOW).map(k => ({ box: LOW[k], list: group.children.filter(o => o.name.startsWith(k + '_')), on: true }));
  // the other way round: from the rail yard, whatever in the old yard stays below the wall or stands inside the warehouse
  const east = group.children.filter(o => o.isMesh && !o.isInstancedMesh && /^(gate|canyon|plaza|quay|ware|yard)/.test(o.name) && !/_far|decal_ground/.test(o.name)).map(o => { o.geometry.computeBoundingBox(); const b = o.geometry.boundingBox; return { o, b, on: true }; }).filter(({ o, b }) => b.min.x > WALL + .2 && (b.max.y < 4.2 || /^ware_(wood|steel|rubber|wrap)/.test(o.name)));
  const eastSeen = (p, b) => { if (p.x > WALL - .6 || p.y > EYE || p.z < -49.9) return true; for (const [g0, g1] of GAPS) for (const x of [b.min.x, b.max.x]) { const t = (x - p.x) / (WALL - p.x); if (p.z + (g1 + .5 - p.z) * t > b.min.z && p.z + (g0 - .5 - p.z) * t < b.max.z) return true; } return false; };
  const gear = group.children.map(o => { const m = /^yardW(\d+)-(\w+?)_/.exec(o.name); if (!m) return null; const far = group.children.find(q => q.name.startsWith(`yardF${m[1]}-`)); o.geometry.computeBoundingBox(); far.visible = far.castShadow = false; return { o, far, b: o.geometry.boundingBox, set: sets.find(s => s.box === LOW[m[2]]) }; }).filter(Boolean);
  const tall = layout.boxes.filter(b => /^container/.test(b.kind) && b.level > 0 && b.x > WALL), rays = []; for (const [a, b] of GAPS) for (let z = a - .2; z <= b + .21; z += .37) rays.push(z);
  const open = new Uint8Array(rays.length), last = new THREE.Vector3(1e6, 0, 0); let free = true;
  const blocked = (px, pz, gz) => { const dx = WALL - px, dz = gz - pz; for (const b of tall) { let t0 = 0, t1 = 1; const ax = (b.x - b.hx - px) / dx, bx = (b.x + b.hx - px) / dx; t0 = Math.max(t0, Math.min(ax, bx)); t1 = Math.min(t1, Math.max(ax, bx)); if (Math.abs(dz) < 1e-4) { if (Math.abs(pz - b.z) > b.hz) continue; } else { const az = (b.z - b.hz - pz) / dz, bz = (b.z + b.hz - pz) / dz; t0 = Math.max(t0, Math.min(az, bz)); t1 = Math.min(t1, Math.max(az, bz)); } if (t0 < t1) return true; } return false; };
  const seen = (p, [x0, x1, z0, z1]) => { if (free) return true; for (let i = 0; i < rays.length; i++) if (open[i]) { const a = p.z + (rays[i] - p.z) * (x0 - p.x) / (WALL - p.x), b = p.z + (rays[i] - p.z) * (x1 - p.x) / (WALL - p.x), m = .3 + .3 * (x0 - p.x) / (WALL - p.x); if (Math.max(a, b) + m > z0 && Math.min(a, b) - m < z1) return true; } return false; };
  return { update(p) {
    if (last.distanceToSquared(p) < .01) return; last.copy(p); free = p.y > EYE || p.x < WALL + .6 || p.z < -49.9;
    if (!free) for (let i = 0; i < rays.length; i++) open[i] = blocked(p.x, p.z, rays[i]) ? 0 : 1;
    for (const s of sets) { const v = seen(p, s.box); if (v !== s.on) { s.on = v; for (const o of s.list) o.visible = v; } }
    for (const g of gear) { const n = g.b.distanceToPoint(p) < reach; g.o.visible = g.set.on && n; g.far.visible = g.set.on && !n; }
    for (const s of east) { const v = eastSeen(p, s.b); if (v !== s.on) { s.on = v; s.o.visible = v; } }
  } };
}

// Instances that ring the whole place (stacks beyond the walls, razor wire): keep only those in front of the camera. Margins cover a fast turn.
export function createRing(list) {
  const S = list.map(o => ({ o, n: o.count, src: o.instanceMatrix.array.slice(), col: o.instanceColor?.array.slice() })), f = new THREE.Vector3(); let lx = 1e6, lz = 0, la = 9;
  for (const { o } of S) o.frustumCulled = false;
  return { update(cam) {
    const e = cam.matrixWorld.elements; f.set(-e[8], -e[9], -e[10]); const a = Math.atan2(f.x, f.z), steep = Math.abs(f.y) > .55; if (Math.abs(a - la) < .02 && Math.abs(e[12] - lx) + Math.abs(e[14] - lz) < .5 && !steep) return; la = a; lx = e[12]; lz = e[14];
    const l = Math.hypot(f.x, f.z) || 1, fx = f.x / l, fz = f.z / l, half = Math.min(1.5, Math.atan(Math.tan(cam.fov * Math.PI / 360) * cam.aspect / Math.max(.6, l)) + .24), c = Math.cos(half), s = Math.sin(half);
    for (const { o, n, src, col } of S) { const M = o.instanceMatrix.array, C = o.instanceColor?.array; let k = 0;
      for (let i = 0; i < n; i++) { const dx = src[i * 16 + 12] - lx, dz = src[i * 16 + 14] - lz; if (!steep && dx * dx + dz * dz > 64) { const u = dx * fx + dz * fz, v = Math.abs(dx * fz - dz * fx); if (v * c - u * s > 7) continue; } // signed distance outside the side plane
        for (let j = 0; j < 16; j++) M[k * 16 + j] = src[i * 16 + j]; if (C) for (let j = 0; j < 3; j++) C[k * 3 + j] = col[i * 3 + j]; k++; }
      o.count = k; o.instanceMatrix.needsUpdate = true; if (C) o.instanceColor.needsUpdate = true; }
  } };
}

// The throw switch and what happens when it closes: the lever swings up, arcs jump at the switch and on both transformers, lamps come on in a wave (materials.js).
const DOWN = .85, UP = -.85, ARCS = [[.16, -60.02, 1.35, -39.95, 1.], [.34, -62.04, 3.75, -33, 1.6], [.40, -62.04, 3.75, -33.85, 1.1], [.62, -56.4, 3.75, -42.76, 1.6], [.70, -57.25, 3.75, -42.76, 1.1], [1.0, -60, 4.4, -40.9, 1.2]];
export function createSwitch(G, M, lever, group) {
  lever.position.set(-60.02, 1.08, -40.10); lever.rotation.x = DOWN; lever.traverse(o => { o.castShadow = false; }); group.add(lever);
  // one zigzag ribbon per arc, crossed so it reads from every side
  const pos = [], idx = []; for (const [, x, y, z, s] of ARCS) for (const a of [0, HP]) { const n = 7, b = pos.length / 3; for (let i = 0; i <= n; i++) { const j = i && i < n ? Math.sin(i * 7.3 + x + a * 3) * .13 * s : 0, w = .012 * s; for (const e of [-w, w]) pos.push(x + (j + e) * Math.cos(a), y + (i / n - .5) * .85 * s, z + (j + e) * Math.sin(a)); } for (let i = 0; i < n; i++) { const q = b + i * 2; idx.push(q, q + 1, q + 3, q, q + 3, q + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); const arc = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(16, 24, 34), side: THREE.DoubleSide, toneMapped: false, fog: false })); arc.name = 'yardAll_arc'; arc.castShadow = false; arc.visible = false; group.add(arc);
  let on = false, t = 1e3, idle = 0, next = 0; const U = M.power.on, per = 14 * 6, P = new THREE.Vector3(), C = new THREE.Color(.55, .8, 1);
  return {
    get on() { return on; },
    // a checkpoint restart far from the switch simply finds the lamps burning
    set(v) { on = !!v; const p = G.player?.pos, near = p && Math.hypot(p.x + 60, p.z + 39.3) < 9; t = near && on ? 0 : 1e3; next = 0; U.value = on ? (near ? 0 : 60) : -1; lever.rotation.x = on && !near ? UP : DOWN; arc.visible = false; },
    update(dt) {
      idle += dt; if (!on) { U.value = -1 - idle % 60.415; return; } // negative time drives the fault lamps (25 whole pulses, so the wrap never shows)
      if (U.value < 60) U.value += dt; if (t > 3) return; t += dt; const k = Math.min(1, t / .22); lever.rotation.x = DOWN + (UP - DOWN) * k * k * (3 - 2 * k) + (t > .22 ? Math.sin((t - .22) * 40) * .05 * Math.exp((.22 - t) * 9) : 0);
      while (next < ARCS.length && t > ARCS[next][0]) { const a = ARCS[next++]; G.lighting?.flash({ pos: P.set(a[1], a[2], a[3]), color: C, intensity: 60 * a[4], dur: .16 }); }
      let i = -1; for (let q = 0; q < ARCS.length; q++) if (t > ARCS[q][0] && t < ARCS[q][0] + .26) i = q; arc.visible = i >= 0 && Math.sin(t * 90) > -.4; if (i >= 0) arc.geometry.setDrawRange(i * per, per);
    },
  };
}
