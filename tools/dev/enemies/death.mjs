// ragdoll sequences in the studio, plus raycast accuracy
//   node tools/shot.mjs tools/dev/enemies/death.mjs --w 640 --h 360 --q low
import { load, save } from './lib.mjs';
export default async ({ page, ev }) => {
  // raycast: aim at bone centres from many directions, compare the reported part
  console.log(JSON.stringify(await ev(() => {
    const G = __G, T = G.THREE, E = G.enemies; E.clear(); const e = E.spawn({ pos: new T.Vector3(-3, 0, 30), yaw: 0, squad: 'x', mode: 'guard' }); for (let i = 0; i < 40; i++) { e.anim.update(e.inp, 1 / 60); } e.body.commit(e.pos);
    const P = e.body.P, h = P[0], r = { head: 0, torso: 0, legs: 0, miss: 0, n: 32 }; 
    const shoot = (x, y, z, a) => { const o = new T.Vector3(x + Math.sin(a) * 12, y + .3, z + Math.cos(a) * 12), d = new T.Vector3(x, y, z).sub(o).normalize(); return E.raycast(o, d, 50); };
    for (let i = 0; i < 32; i++) { const a = i / 32 * 6.283; if (shoot(e.anim.eye.x, e.anim.eye.y, e.anim.eye.z, a)?.part === 'head') r.head++; if (['torso', 'limb'].includes(shoot(h.x, h.y + .3, h.z, a)?.part)) r.torso++; if (!shoot(h.x + Math.cos(a) * .75, h.y + .3, h.z - Math.sin(a) * .75, a)) r.miss++; }
    r.eyeY = +e.anim.eye.y.toFixed(3); r.parts = {}; for (let y = .05; y < 2.1; y += .1) { const q = shoot(h.x, y, h.z, 3.1416); r.parts[y.toFixed(2)] = q ? q.part : '-'; } return r;
  })));
  await load(page);
  const seq = (name, setup, times) => ev(([setup, times]) => {
    const G = __G, T = G.THREE; const e = studio(); G.scene; const D = e.doll, S = new Function('return ' + setup)(); e.pos.set(...(S.pos || [0, 0, 0])); e.anim.reset(e.pos, 0); Object.assign(e.inp, { aim: 1, crouch: 0, ...(S.inp || {}) }); if (S.v) e.inp.vel.set(...S.v);
    for (let i = 0; i < 60; i++) { D.anchors(e.prev); e.anim.update(e.inp, 1 / 60); } const boxes = (S.boxes || []).map(b => ({ x: b[0], y: b[1], z: b[2], hx: b[3], hy: b[4], hz: b[5], yaw: b[6] || 0, c: Math.cos(b[6] || 0), s: Math.sin(b[6] || 0) })); for (const b of boxes) { const m = new T.Mesh(new T.BoxGeometry(b.hx * 2, b.hy * 2, b.hz * 2), new T.MeshStandardMaterial({ color: 0x777f86 })); m.position.set(b.x, b.y, b.z); m.rotation.y = b.yaw; __S.add(m); }
    const phys = { near: () => boxes, bounds: { x0: -50, x1: 50, z0: -50, z1: 50 } }; const hit = e.body.P[S.bone ?? 2].clone(); const dir = new T.Vector3(...S.dir).normalize(); e.doll.start(e.prev, 1 / 60, e.inp.vel, { dir, point: hit, part: S.part || 'torso', power: S.force || 1 });
    let t = 0; const o = e.body.P[0].clone(); return { u: sheet(8, 1, 240, 240, i => { while (t < times[i]) { if (!D.asleep) D.step(1 / 60, phys); t += 1 / 60; } e.body.commit(e.pos); return orbit(o, (S.ang ?? 90) * Math.PI / 180, 5.2, 1.6, .55, 32); }), asleep: D.asleep, min: Math.min(...e.body.P.map(p => p.y)) };
  }, [setup, times]).then(r => { save(name, r.u); console.log(name, 'asleep', r.asleep, 'lowest bone', r.min.toFixed(3)); });
  const T = [.02, .15, .3, .5, .8, 1.2, 2, 4];
  await seq('die_front', '({dir:[0,-.05,1],force:1})', T);
  await seq('die_head', '({dir:[0,0,1],part:"head",bone:4,force:1.2})', T);
  await seq('die_side', '({dir:[1,0,0],force:1.6,ang:0})', T);
  await seq('die_run', '({dir:[0,0,1],v:[0,0,-4.5],inp:{aim:0},force:.8})', T);
  await seq('die_cover', '({dir:[0,0,1],force:1.5,boxes:[[0,.55,1.0,1.4,.55,.35]]})', T);
};
