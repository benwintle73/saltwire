// The two contractor looks next to each other. node tools/shot.mjs tools/dev/enemies/looks.mjs --w 320 --h 180 --q low
import { load, save } from './lib.mjs';
export default async ({ page, ev }) => {
  await load(page); save('looks', await ev(() => {
    studio(); const P = __G.enemies.pool, a = P.find(e => e.look === 0), b = P.find(e => e.look === 1), D = Math.PI / 180; for (const [e, x] of [[a, -.5], [b, .5]]) { for (const L of e.body.lods) for (const m of L) __S.add(m); e.body.show(0); e.pos.set(x, 0, 0); e.anim.reset(e.pos, 0); Object.assign(e.inp, { yaw: 0, aimYaw: 0, aimPitch: 0, aim: 0, crouch: 0, reload: -1, slack: 0, stumble: 0, high: 0, lean: 0 }); e.inp.vel.set(0, 0, 0); e.inp.look.yaw = 0; for (let i = 0; i < 60; i++) e.anim.update(e.inp, 1 / 60); e.body.glow(4); e.body.boost(1); e.body.commit(e.pos); }
    const c = { x: 0, y: 0, z: 0 }; return sheet(3, 2, 640, 620, i => i < 3 ? orbit(c, [180, 140, 0][i] * D, 4.6, 1.4, .98, 27) : (i === 5 && [a, b].forEach(e => { e.body.show(1); }), orbit(i === 5 ? c : b.pos, [165, 215, 180][i - 3] * D, i === 5 ? 9 : 1.5, 1.6, i === 5 ? 1 : 1.5, i === 5 ? 14 : 30)));
  }));
};
