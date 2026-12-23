// turntable + close-ups of the contractor in the studio
import { load, save } from './lib.mjs';
export default async ({ page, ev }) => {
  await load(page);
  const run = (name, f, a) => ev(f, a).then(u => save(name, u));
  await run('turn', () => { const e = studio(), T = __G.THREE; e.pos.set(0, 0, 0); e.anim.reset(e.pos, 0); const I = e.inp; I.yaw = I.aimYaw = 0; I.vel.set(0, 0, 0); I.aim = 0; I.look.yaw = 0; const go = n => { for (let i = 0; i < n; i++) e.anim.update(I, 1 / 60); e.body.glow(3.6); e.body.commit(e.pos); }; go(60); const A = [180, 145, 90, 0].map(a => a * Math.PI / 180); return sheet(4, 2, 480, 760, i => { if (i === 4) { I.aim = 1; go(90); } return orbit(e.pos, A[i % 4], 4.1, 1.25, .95, 28); }); });
  await run('close', () => { const e = __G.enemies.pool[0]; return sheet(4, 2, 480, 480, i => { const P = e.pos; return [orbit(P, 3.0, 1.5, 1.68, 1.55, 24), orbit(P, 2.3, 1.5, 1.7, 1.52, 24), orbit(P, 1.4, 1.5, 1.6, 1.5, 24), orbit(P, .5, 1.6, 1.7, 1.4, 28), orbit(P, 2.7, 1.7, 1.2, 1.25, 26), orbit(P, 3.9, 1.7, 1.3, 1.25, 26), orbit(P, 2.6, 1.9, .5, .35, 24), orbit(P, .6, 2.0, .9, .7, 26)][i]; }); });
};
