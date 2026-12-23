// node tools/shot.mjs tools/dev/render/shadow.mjs   same frame with and without body shadows (r_sa / r_sb), plus which lights hold the dynamic slots
export default async ({ ev, shot }) => {
  const P = { c: [1, -9.4, 34, 0, [[-9.2, 27], [-7.6, 25]]], q: [4, 6, -29, 0, [[4.5, -36.5]]], p: [2, -9.5, 4, -.25, [[-5.6, -2.5]]] };
  for (const k of (process.env.ONLY || 'c,q,p').split(',')) for (const on of [1, 0]) {
    console.log(k, on, await ev(([a, on]) => { const [st, x, z, yaw, en] = a, G = __G, T = G.test; T.start(st); T.step(.3); G.player.god = true; G.enemies.clear(); G.mission.queue.length = 0; T.pose(x, 0, z, yaw, -.2); for (const [ex, ez] of en) G.enemies.spawn({ type: 'rifle', pos: [ex, 0, ez], yaw: 0, mode: 'idle' }); T.step(.4); T.pose(x, 0, z, yaw, -.2); G.viewScene.visible = false;
      G.lighting.set.setDyn(on ? 2 : 0); G.lighting.U.uTime.value = 5; T.render(20); return G.lighting.set.slots.map(s => (G.lighting.set.L[s.i]?.id || '-') + ':' + s.w.toFixed(2)).join(' '); }, [P[k], on])); await shot(`r_s${on ? 'a' : 'b'}_${k}`);
  }
};
