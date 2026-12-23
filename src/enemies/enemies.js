// Tidewatch: contractors, their lamp-carrying leaders, and (level 2) the Breakwater. Pool, spawning, hit capsules, per-frame update. Behaviour lives in ai.js and heavy.js, motion in pose.js / ragdoll.js.
import * as THREE from 'three';
import { loadRig, Body, B } from './rig.js';
import { Animator } from './pose.js';
import { Ragdoll, PARTICLES } from './ragdoll.js';
import { Nav } from './nav.js';
import { Director, Enemy } from './ai.js';
import { Heavy, CAPS as HCAPS } from './heavy.js';
const POOL = 14, LAMPS = 5, HEAVIES = 3, MAX_BODIES = 8, LOD_NEAR = 13; // the last LAMPS of the pool are squad leaders
// [from bone, to bone, radius from, radius to, part, extend]
const CAPS = [[B.head, B.head, .135, .135, 'head'], [B.hips, B.chest, .185, .20, 'torso'], [B.chest, B.neck, .205, .15, 'torso'], [B.uarmL, B.uarmR, .105, .105, 'torso'], [B.uarmL, B.farmL, .085, .070, 'limb'], [B.farmL, B.handL, .068, .055, 'limb'], [B.uarmR, B.farmR, .085, .070, 'limb'], [B.farmR, B.handR, .068, .055, 'limb'], [B.thighL, B.shinL, .115, .085, 'limb'], [B.shinL, B.footL, .080, .065, 'limb'], [B.thighR, B.shinR, .115, .085, 'limb'], [B.shinR, B.footR, .080, .065, 'limb']];

export async function createEnemies(G) {
  const iron = Object.values(G.layout.squads).some(s => Object.values(s).flat().some(q => q[4] === 'heavy')), [rig, rigH] = await Promise.all([loadRig(G), iron ? loadRig(G, 'heavy') : null]), nav = new Nav(G), dir = new Director(G, nav), pool = [], list = [], V = () => new THREE.Vector3(), headC = V(), headO = new THREE.Vector3(0, .105, -.012), headH = new THREE.Vector3(0, .085, -.02), os = V(), a = V(), b = V(), hp = V(), hw = V(), hn = V(), cam = V(), frustum = new THREE.Frustum(), pm = new THREE.Matrix4(), sph = new THREE.Sphere(V(), 1.3);
  for (let i = 0; i < POOL + (iron ? HEAVIES : 0); i++) { const big = i >= POOL, K = big ? rigH : rig, look = !big && i >= POOL - LAMPS ? 1 : 0, body = new Body(K, G.scene, look), anim = new Animator(K, body), doll = new Ragdoll(K, anim), e = new (big ? Heavy : Enemy)(dir, body, anim, doll); e.look = look; e.prev = Array.from({ length: PARTICLES }, V); e.id = i; pool.push(e); // park everyone in front of the start camera so warmup compiles their shaders, hidden again on first update
    e.pos.set(-6 + (i % 7) * 1.6, 0, 30 - (i / 7 | 0) * 2); anim.reset(e.pos, 0); anim.update(e.inp, 1 / 60); body.commit(e.pos); body.show(i & 1); }
  let warm = true; const warmDone = () => { if (!warm) return; warm = false; for (const e of pool) if (e.free) e.body.show(-1); };
  dir.list = list; const rm = e => { const i = list.indexOf(e); if (i >= 0) list.splice(i, 1); e.free = true; e.alive = false; e.leaveCover(); dir.shoot.delete(e); e.body.show(-1); e.goal = null; e.cancelPath(); e.req.dead = e.req.live; };
  const api = {
    list, dir, nav, rig, rigH, pool, perf: { ai: 0, anim: 0, doll: 0 },
    spawn(o) {
      warmDone(); const kind = o.kind === 'heavy' && rigH ? 'heavy' : 'trooper', at = o.pos.x ?? o.pos[0], az = o.pos.z ?? o.pos[2], look = kind === 'heavy' ? 0 : o.look ?? (Math.abs(Math.round(at * 7.3) + Math.round(az * 3.1)) % 3 === 0 ? 1 : 0); // about one in three leads; the same spawn always looks the same
      const own = pool.filter(q => q.kind === kind); let e = own.find(q => q.free && !q.req.live && q.look === look) || own.find(q => q.free && !q.req.live) || own.find(q => q.free); if (!e) { e = list.filter(q => !q.alive && q.kind === kind).sort((x, y) => y.bodyT - x.bodyT)[0] || list.find(q => q.kind === kind); rm(e); }
      const p = G.player.pos; dir.player.x = p.x; dir.player.z = p.z; e.init(o); list.push(e); e.anim.update(e.inp, 1 / 60); e.doll.anchors(e.prev); e.body.commit(e.pos); e.body.show(1); return e;
    },
    clear() { warmDone(); for (let i = list.length - 1; i >= 0; i--) rm(list[i]); dir.reset(); },
    // nearest living body capsule along a ray (d normalised)
    raycast(o, d, max = 200) {
      let best = max, hit = null, part = null;
      for (const e of list) {
        if (!e.alive) continue; const S = e.body.s, big = e.big, P = e.body.P, h = P[B.hips]; os.copy(o).divideScalar(S); best /= S; const back = () => { best *= S; }, cx = h.x - os.x, cy = h.y + .12 - os.y, cz = h.z - os.z, t = cx * d.x + cy * d.y + cz * d.z, q = cx * cx + cy * cy + cz * cz - t * t; if (t < -1.3 || t - 1.3 > best || q > 1.35) { back(); continue; } let cap = null;
        headC.copy(big ? headH : headO).applyQuaternion(e.body.Q[B.head]).add(P[B.head]);
        for (const c of big ? HCAPS : CAPS) { const A = c[0] === B.head ? headC : P[c[0]], Z = c[0] === B.head ? headC : P[c[1]], s = rayCap(os, d, A, Z, c[2], c[3]); if (s >= 0 && s < best) { best = s; hit = e; part = cap = c[4]; hn.copy(hp).sub(b).normalize(); hw.copy(hp); } }
        if (big && cap) part = e.zoneAt(cap, hw, d); back();
      }
      return hit ? { enemy: hit, part, dist: best, point: o.clone().addScaledVector(d, best), normal: hn.clone() } : null;
    },
    update(dt) {
      warmDone(); if (!(dt > 0)) return; const T = performance.now(), p = G.player; dir.update(dt); if (dir.known || list.length) nav.see(p.pos.x, dir.player.eye, p.pos.z, 700); nav.update(420); let bodies = 0;
      for (const e of list) if (e.alive) e.update(dt); else bodies++; const T1 = performance.now();
      G.camera.getWorldPosition(cam); frustum.setFromProjectionMatrix(pm.multiplyMatrices(G.camera.projectionMatrix, G.camera.matrixWorldInverse));
      for (let i = list.length - 1; i >= 0; i--) {
        const e = list[i], d = cam.distanceTo(e.pos) * (G.camera.fov / 78);
        if (e.alive) { e.doll.anchors(e.prev); e.pdt = dt; e.anim.update(e.inp, dt); e.body.commit(e.pos); }
        else { // corpse: simulate, sleep, then sink when there are too many or it is old and unseen
          e.bodyT += dt; const g = e.bodyT < .5 ? (Math.random() < .5 ? 5 : .4) : 0; e.body.glow(g); const moving = !e.doll.asleep; if (moving) e.doll.step(dt, G.physics); const h = e.body.P[B.hips], S = e.body.s; e.pos.set(h.x * S, 0, h.z * S); if (e.big) e.body.heat = g * .5;
          sph.center.set(e.pos.x, .4, e.pos.z); if (!e.sink && e.doll.asleep && (bodies > MAX_BODIES || e.bodyT > 75) && (bodies > MAX_BODIES || !frustum.intersectsSphere(sph))) { e.sink = .001; bodies--; } if (e.sink) { e.sink += dt * .22; if (e.sink > .5) { rm(e); continue; } }
          if (moving || e.sink) e.body.commit(e.pos, e.sink);
        }
        e.body.boost(1 + 3.6 * Math.min(1, Math.max(0, (d - 9) / 20))); // the slit shrinks below a pixel far away: keep it readable
        const near = (G.mobile ? 6 : LOD_NEAR) + (e.body.lod === 0 ? 1.5 : 0); e.body.show(d < near ? 0 : 1);
      }
      api.perf.ai += (T1 - T - api.perf.ai) * .05; api.perf.anim += (performance.now() - T1 - api.perf.anim) * .05;
    },
  };
  // ray vs tapered capsule (radius interpolated at the closest axis point). leaves hp = hit point, b = axis point
  function rayCap(o, d, A, Z, r0, r1) {
    a.subVectors(Z, A); const L2 = a.lengthSq(), wx = o.x - A.x, wy = o.y - A.y, wz = o.z - A.z, de = d.x * a.x + d.y * a.y + d.z * a.z, dw = d.x * wx + d.y * wy + d.z * wz, ew = a.x * wx + a.y * wy + a.z * wz; let s = 0; if (L2 > 1e-8) { const den = L2 - de * de; s = den > 1e-8 ? (ew - dw * de) / den : 0; s = Math.min(1, Math.max(0, s)); }
    let t = s * de - dw; if (t < 0) return -1; if (L2 > 1e-8) { s = Math.min(1, Math.max(0, (ew + t * de) / L2)); t = s * de - dw; } b.copy(A).addScaledVector(a, s); const r = r0 + (r1 - r0) * s, x = o.x + d.x * t - b.x, y = o.y + d.y * t - b.y, z = o.z + d.z * t - b.z, q = x * x + y * y + z * z; if (q > r * r) return -1; t -= Math.sqrt(r * r - q); if (t < 0) return -1; hp.copy(o).addScaledVector(d, t); return t;
  }
  return api;
}
