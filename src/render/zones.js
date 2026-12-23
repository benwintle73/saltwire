import * as THREE from 'three';
import { LOOKS, SKIES, mixLook } from './looks.js';
// Decides, every frame, which zones are drawn and how they look. Reads the camera, not G.zone, so menus and test poses work too.
// Zones joined by a doorway are loaded together (side A / side B in the shader), so walking through changes nothing but a gentle exposure drift.
// Moving to another group happens in a closed lift: shadow maps are redrawn over the next frames and the looks blend while the cab hums.
export function createZones(G, U, { set, sky, rain, post, water }) {
  const { layout } = G, groups = set.groups, st = set.st, lvl = G.level.group, objs = {}, ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  lvl.traverse(o => { const m = /^zone_([a-z]+)/.exec(o.name); if (m) (objs[m[1]] ||= []).push(o); });
  const two = ['uSkyC', 'uAmbC', 'uSwC', 'uRoomC', 'uFogC'].map(k => U[k].value), fr = new THREE.Frustum(), m4 = new THREE.Matrix4(), box = new THREE.Box3(), clone = l => mixLook(l, l, 0);
  let cur = -1, soft = false, fade = 1; const A = {}, C = {}, eng = {}, bri = {}, pal = {}, old = [clone(LOOKS.yard), clone(LOOKS.yard)], eye = clone(LOOKS.yard), tA = {}, tB = {};
  G.events.on('lift:move', () => { soft = true; });
  const zoneOf = p => layout.zones.find(q => p.x >= q.x0 - 30 && p.x <= q.x1 + 30 && p.z >= q.z0 && p.z < q.z1) || layout.zones[0];
  const lookOf = id => {
    if (id === 'engine') { const o = mixLook(LOOKS.engine, LOOKS.engineRed, 1 - st.amber, eng), dark = 1 - .55 * (1 - st.amber) * (1 - st.red); for (let k = 0; k < 3; k++) { o.sw[k] = LOOKS.engine.sw[k] * st.amber + LOOKS.engineRed.sw[k] * st.red; o.amb[k] *= dark; o.room[k] *= dark; } return o; }
    if (id === 'bridge') { const o = mixLook(LOOKS.bridge, LOOKS.bridgeGold, ss(.05, 1, st.dawn), bri), k = ss(.16, .8, st.dawn); for (let j = 0; j < 3; j++) o.sw[j] = LOOKS.bridgeGold.sw[j] * k; return o; }
    return LOOKS[id];
  };
  const write = (l, i) => { const o = i * 4, [S, M, W, F, D] = two; for (let k = 0; k < 3; k++) { S[o + k] = l.sky[k]; M[o + k] = l.amb[k]; W[o + k] = l.sw[k]; F[o + k] = l.room[k]; } S[o + 3] = l.wet; M[o + 3] = l.env; W[o + 3] = l.out; F[o + 3] = l.vol; D.set(l.fog, o); };
  function palette(g) {
    const id = g.zones[g.zones.length - 1], a = SKIES[g.zones[0]] || SKIES[id] || SKIES.deck, p = id === 'bridge' ? mixLook(SKIES.bridge, SKIES.bridgeGold, ss(.05, 1, st.dawn), pal) : a, H = U.uHz.value; H.set(p.z, 0); H.set(p.h, 3); H.set(p.g, 6); H.set(p.r, 9); U.uHzK.value.z = p.k[0]; U.uHzK.value.w = p.k[1];
    sky.own.uDark.value.fromArray(p.dark); sky.own.uLit.value.fromArray(p.lit); sky.own.uSky.value.set(p.city, p.sun, 0, 0); const e = -.02 + .165 * ss(.1, 1, st.dawn), c = Math.cos(e); sky.own.uSunD.value.set(U.uHzK.value.x * c, Math.sin(e), U.uHzK.value.y * c);
  }
  const show = (id, v) => { for (const o of objs[id] || []) o.visible = v; };
  const api = {
    eye, lock: false, get zone() { return api._z; },
    // all zones of a group on (-1: of the whole level), everything else off; returns the undo
    showGroup(g) { const was = []; for (const id in objs) for (const o of objs[id]) { was.push([o, o.visible]); o.visible = g < 0 || groups[g].zones.includes(id); } return () => { for (const [o, v] of was) o.visible = v; }; },
    // returns true when the view was cut to another place
    update(dt, first) {
      const cam = G.camera, p = cam.position, z = api._z = zoneOf(p), gi = Math.max(0, groups.findIndex(g => g.zones.includes(z.id))), g = groups[gi]; let cut = false;
      if (gi !== cur) { cut = !soft || first; if (!cut) { mixLook(eye, eye, 0, old[0]); mixLook(eye, eye, 0, old[1]); } fade = cut ? 1 : 0; cur = gi; U.uSplit.value = g.split; set.setGroup(gi, cut, p); } soft = false; fade = Math.min(1, fade + dt / 2.4);
      const a = lookOf(g.zones[0]), b = g.zones[1] ? lookOf(g.zones[1]) : a, f = fade * fade * (3 - 2 * fade), la = f < 1 ? mixLook(old[0], a, f, tA) : a, lb = f < 1 ? mixLook(old[1], b, f, tB) : b; write(la, 0); write(lb, 1);
      mixLook(la, lb, g.zones[1] ? ss(2.2, -2.2, p.z - g.split) || (p.z < g.split - 2.2 ? 1 : 0) : 0, eye); const k = g.zones[1] ? [0, 0, 0] : la.key; U.uKeyC.value.set(k[0], k[1], k[2], a.out ? .75 : .4); palette(g);
      set.setBase(z.indoor ? (z.id === 'crew' ? .5 : .32) : .4);
      // the other side of the doorway is drawn only when the door is open and its frame is in view
      if (!api.lock) { let other = true; if (g.door) { const D = g.door, d = D.id && layout.doors[D.id]; if (Math.abs(p.z - g.split) > 1.2) { fr.setFromProjectionMatrix(m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); box.min.set(-D.x - .1, -.1, g.split - .4); box.max.set(D.x + .1, D.h + .1, g.split + .4); other = (!d || (d.open ?? 0) > 0) && fr.intersectsBox(box); } }
        for (const id in objs) show(id, id === z.id || (other && g.zones.includes(id))); const out = !z.indoor || z.id === 'bridge' || (g.zones.includes('bridge') && other); sky.mesh.visible = water.visible = out; rain.amt.value = !out ? 0 : z.id === 'bridge' || z.indoor ? Math.max(0, 1 - st.dawn * 1.6) : 1; }
      for (let j = 0; j < 3; j++) rain.air.value.setComponent(j, .05 + U.uHz.value[3 + j] * .55 + eye.amb[j] * .3);
      if (layout.id === 2) { const t = U.uTime.value, r = .013 * Math.sin(t * .43) + .006 * Math.sin(t * .27 + 1); U.uRoll.value = r; water.rotation.z = r; water.position.y = layout.waterY + .5 * Math.sin(t * .37); water.updateMatrix(); water.updateMatrixWorld(true); }
      return cut;
    },
  };
  return api;
}
