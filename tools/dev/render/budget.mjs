// node tools/shot.mjs tools/dev/render/budget.mjs   triangle/draw breakdown per pass, heaviest meshes, compile check
export default async ({ ev, shot }) => {
  const r = await ev(() => { const T = __G.test, R = __G.renderer, out = [], P = { canyon: [1, -9.4, 33, .05], plaza: [2, -9.5, 4, -.25], quay: [4, -3, -27, .1], ship: [4, 6, -44, -.3], lane: [1, 6.6, 33, 0] };
    const n0 = R.info.programs.length; const orig = R.render.bind(R); let log = [];
    R.render = (s, c) => { const a = R.info.render.triangles, b = R.info.render.calls; orig(s, c); log.push([s.name || (s === __G.scene ? 'scene' : s === __G.viewScene ? 'view' : 'fs'), R.info.render.calls - b, R.info.render.triangles - a]); };
    for (const k in P) { const [st, x, z, y] = P[k]; T.start(st); T.step(.5); T.pose(x, 0, z, y, 0); log = []; T.render(1); out.push(k + ' ' + JSON.stringify(log.filter(l => l[2] > 20)) + ' | ' + __G.lighting.stats()); }
    // worst case: seven enemies on screen, all close enough for the full model where possible, while firing
    for (const [k, st, x, z, y, en] of [['fight canyon', 1, -9.4, 33, 0, [[-9, 26], [-11, 24], [-7.5, 23], [-9.5, 20], [-6, 27], [-12, 19], [-8, 15]]], ['fight lane', 1, 6.6, 33, 0, [[6, 26], [8, 25], [5, 22], [7, 20], [9, 23], [6.5, 17], [8, 15]]], ['fight plaza', 2, -9.5, 4, -.25, [[-7, -4], [-5, -3], [-3, -5], [-9, -7], [-1, -4], [-6, -8], [2, -8]]]]) { T.start(st); T.step(.3); __G.player.god = true; __G.enemies.clear(); __G.mission.queue.length = 0; T.pose(x, 0, z, y, 0); for (const [a, b] of en) __G.enemies.spawn({ pos: [a, 0, b], yaw: 0, mode: 'idle' }); T.step(.35); T.pose(x, 0, z, y, 0); __G.input.keys.add('Mouse0'); T.step(.07); log = []; T.render(1); __G.input.keys.delete('Mouse0'); out.push(k + ' ' + JSON.stringify(log.filter(l => l[2] > 20)) + ' | ' + __G.lighting.stats()); }
    out.push('warm-up ' + JSON.stringify(__G.lighting.warm));
    const m = []; __G.scene.traverse(o => { if (o.isMesh) { const g = o.geometry, t = (g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : 1); m.push([o.name || o.material.name || o.type, t | 0, o.frustumCulled, o.castShadow]); } }); m.sort((a, b) => b[1] - a[1]);
    out.push('heaviest ' + m.slice(0, 26).map(a => a.join(':')).join('  ')); out.push('meshes ' + m.length + ' programs before/after ' + n0 + '/' + R.info.programs.length); return out.join('\n'); });
  console.log(r);
};
