// Enemy review frames: close-up, squad at range, fight, death.
export default async ({ ev, shot }) => {
  await ev(() => { const G = __G; G.test.start(1); G.player.god = true; G.test.step(.5); G.enemies.clear(); G.mission.queue.length = 0; G.mission.timers.length = 0; G.mission.update = () => { }; });
  const set = (p, foes, s = .8) => ev(([p, foes, s]) => { const G = __G; G.enemies.clear(); for (const f of foes) G.enemies.spawn({ pos: [f[0], 0, f[1]], yaw: f[2] || 0, squad: 'x', mode: f[3] || 'guard' }); G.test.pose(...p); G.test.step(s); G.test.pose(...p); }, [p, foes, s]);
  if (process.env.SET !== 'b') {
    await set([-9.5, 0, 34, 0, -.02], [[-9.1, 31.6, 0]]); await shot('e_close'); await set([-7, 0, 1.5, -.15, 0], [[-6, -3.5, .2], [-4, -5.5, 0], [-9, -6, .3], [-1, -6, 0]], 2.2); await shot('e_plaza10');
    await set([-9.5, 0, 34, 0, 0], [[-9, 14, 0], [-11, 12, 0], [-7.5, 11, 0]], 1.5); await shot('e_lane20');
  } else {
    await set([-3, 0, -28, 0, 0], [[-6, -41, Math.PI], [3, -43, Math.PI], [8, -42, Math.PI]], 2); await shot('e_quay'); await set([-7, 0, 2, -.15, 0], [[-6, -2, 0], [-4, -4, 0]], .4);
    await ev(() => { const G = __G, e = G.enemies.list[0], e2 = G.enemies.list[1], V = G.THREE.Vector3; e.damage(200, { part: 'torso', point: new V(e.pos.x, 1.3, e.pos.z), dir: new V(.2, 0, -1).normalize(), force: 2 }); e2.damage(30, { part: 'torso', point: new V(e2.pos.x, 1.3, e2.pos.z), dir: new V(0, 0, -1), force: 1 }); G.test.step(.3); }); await shot('e_hit'); await ev(() => __G.test.step(1.6)); await shot('e_dead');
    await set([4.2, 0, 20.2, Math.PI / 2, 0], [[-3.5, 20.2, -Math.PI / 2]], .6); await shot('e_tunnel');
  } };
