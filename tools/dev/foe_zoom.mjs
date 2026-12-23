// Long-lens enemy close-ups, HUD and gun hidden: front, side, and a frame-by-frame death.
export default async ({ ev, shot }) => {
  await ev(() => { const G = __G; G.test.start(1); G.player.god = true; G.test.step(.5); G.enemies.clear(); G.mission.queue.length = 0; G.mission.timers.length = 0; G.mission.update = () => { }; document.querySelector('#hud').style.display = 'none'; G.viewScene.visible = false; });
  const cam = (p, t, f) => ev(([p, t, f]) => { const c = __G.camera; c.position.set(...p); c.lookAt(...t); c.fov = f; c.updateProjectionMatrix(); c.updateMatrixWorld(); }, [p, t, f]);
  await ev(() => { const G = __G; G.enemies.spawn({ pos: [-4.6, 0, -3.6], yaw: 0, squad: 'x', mode: 'alert' }); G.test.pose(-7, 0, 3, -.3, 0); G.test.step(.7); }); const at = () => ev(() => __G.enemies.list[0].pos.toArray());
  let e = await at(); await cam([e[0] - 1, 1.5, e[2] + 3], [e[0], 1.05, e[2]], 45); await shot('z_front'); await cam([e[0] + 2.6, 1.4, e[2] + .8], [e[0], 1.05, e[2]], 45); await shot('z_side');
  await ev(() => { const G = __G, e = G.enemies.list[0], V = G.THREE.Vector3; for (let i = 0; i < 4 && e.alive; i++) { e.damage(27, { part: 'torso', point: new V(e.pos.x, 1.3, e.pos.z), dir: new V(.2, 0, -1).normalize(), force: 1 }); G.test.step(.083); } });
  for (const [n, s] of [['d1', .15], ['d2', .25], ['d3', .4], ['d4', 1.2]]) { await ev(s => __G.test.step(s), s); await cam([e[0] - 1.6, 1.5, e[2] + 4], [e[0] + .2, .8, e[2] - .6], 45); await shot('z_' + n); }
};
