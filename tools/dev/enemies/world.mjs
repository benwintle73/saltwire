// contractors in the real level and lighting: near, 12 m, 30 m, backlit. Also shader programs after warmup and draw calls per man
//   node tools/shot.mjs tools/dev/enemies/world.mjs --w 1280 --h 720 --q high
export default async ({ page, ev, shot: snap }) => {
  const info = await ev(() => { const G = __G, R = G.renderer; G.test.start(1); for (let i = 0; i < 5; i++) G.test.step(1 / 60); G.test.render?.(); return { prog: R.info.programs.length, covers: G.enemies.dir.covers.length, test: Object.keys(G.test) }; }); console.log(JSON.stringify(info));
  const shot = async (name, stage, p, yaw, list) => {
    const r = await ev(([stage, p, yaw, list]) => {
      const G = __G, T = G.THREE; G.test.start(stage); G.enemies.clear(); const P = G.player; P.pos.set(p[0], 0, p[1]); P.yaw = yaw; P.pitch = 0; P.god = true;
      const es = list.map(([d, side, pose, turn = 0]) => { const x = p[0] - Math.sin(yaw) * d + Math.cos(yaw) * side, z = p[1] - Math.cos(yaw) * d - Math.sin(yaw) * side, e = G.enemies.spawn({ pos: new T.Vector3(x, 0, z), yaw: yaw + Math.PI + turn, squad: 't', mode: 'guard' }); e.update = () => { Object.assign(e.inp, { aim: 0, crouch: 0, ...pose }); }; return e; });
      for (let i = 0; i < 50; i++) { P.pos.set(p[0], 0, p[1]); P.yaw = yaw; P.pitch = 0; G.test.step(1 / 60); } const R = G.renderer; const c0 = R.info.render.calls; return { calls: c0, prog: R.info.programs.length };
    }, [stage, p, yaw, list]); await snap('enemy_world_' + name); r.after = await ev(() => { const i = __G.renderer.info; return [i.programs.length, __G.enemies.clear()][0]; }); console.log(name, JSON.stringify(r));
  };
  // long clear sight lines, spread over the map (x, z, yaw)
  const spots = await ev(() => { const N = __G.enemies.nav, o = []; for (let x = -26; x <= 26; x += 2) for (let z = -48; z <= 48; z += 3) for (let k = 0; k < 16; k++) { const a = k * Math.PI / 8, c = Math.cos(a), s = Math.sin(a), f = (d, w) => [x - s * d + c * w, z - c * d - s * w]; let ok = true; for (const w of [-1.6, 0, 1.6]) { const p = f(1, w), q = f(31, w); if (!N.ok(...p) || !N.ok(...q) || !N.line(...p, ...q)) { ok = false; break; } } if (ok && !o.some(q => Math.hypot(q[0] - x, q[1] - z) < 14)) o.push([x, z, a]); } return o; }); console.log(JSON.stringify(spots));
  const L = (process.env.ONLY || 'near,mid,far').split(','), n = +(process.env.N || 2);
  for (const [i, [x, z, a]] of spots.slice(0, n).entries()) {
    if (L.includes('near')) await shot('near' + i, 1, [x, z], a, [[2.9, -.95, {}, .5], [3.6, .35, { aim: 1, crouch: .25 }]]);
    if (L.includes('mid')) await shot('mid' + i, 1, [x, z], a, [[8, -1.5, {}], [10, .2, { aim: 1, crouch: .3 }], [13, -.6, { crouch: 1, aim: 1 }]]);
    if (L.includes('squad')) for (const d of [10, 20, 30]) await shot('squad' + d + '_' + i, 1, [x, z], a, [[d, -1.5, {}, .4], [d, -.5, { aim: 1, crouch: .3 }], [d + .5, .5, { aim: 1, crouch: 1 }], [d - .5, 1.4, { aim: 1 }], [d, -2.6, { high: 1, crouch: .16 }, -.5]]);
    if (L.includes('far')) await shot('far' + i, 1, [x, z], a, [[27, -1.4, {}], [30, -.3, { aim: 1 }], [29, .9, {}, 1.4]]);
  }
};
