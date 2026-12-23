// LOD0 (top) against LOD1 (bottom), close up
import { load, save } from './lib.mjs';
export default async ({ page, ev }) => { await load(page); save('lod', await ev(() => { const e = studio(); e.pos.set(0, 0, 0); e.anim.reset(e.pos, 0); Object.assign(e.inp, { aim: 1, crouch: .2 }); for (let i = 0; i < 90; i++) e.anim.update(e.inp, 1 / 60); e.body.glow(3); e.body.boost(1); e.body.commit(e.pos); return sheet(4, 2, 420, 480, i => { e.body.show(i >> 2); return orbit(e.pos, [3.5, 4.6, 1.6, .3][i % 4], 3.9, 1.3, .98, 28); }); })); };
