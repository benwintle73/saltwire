// Triangles and draws of a whole phone frame without enemies or gun: every zone, a grid of free spots, eight ways to look, water door open.
// TOUCH=1 node tools/shot.mjs tools/dev/ship/tris.mjs --q low --w 420 --h 194 --level 2    env Z=engine,hold  STEP=metres  TOP=meshes listed for the worst view
export default async ({ ev }) => {
  await ev(() => { __G.test.start(0); __G.enemies.clear?.(); __G.viewScene.visible = false; __G.layout.doors.water.open = 1; });
  for (const z of (process.env.Z || 'deck,hold,engine,crew,bridge').split(',')) console.log(z, await ev(({ z, step, top }) => {
    const { THREE, physics: F, layout, scene, camera, renderer: R } = __G, Z = layout.zones.find(o => o.id === z), out = [], num = () => R.info.render.triangles;
    __G.test.pose(0, 0, (Z.z0 + Z.z1) / 2, 0, 0); for (let i = 0; i < 40; i++) __G.test.render(1); // shadow maps of a new place are drawn once, over a few frames
    for (let zz = Z.z1 - 1; zz > Z.z0 + .5; zz -= step) for (let x = -12.5; x < 13; x += step * .9) { if (F.blockedAt(x, zz, .1, .3, 1.7) || (Math.abs(x) > 1.6 && ((zz < -4.5 && zz > -24) || (zz < -119 && zz > -132)))) continue; for (let k = 0; k < 8; k++) { const p = [+x.toFixed(1), 0, +zz.toFixed(1), k * Math.PI / 4, .05]; __G.test.pose(...p); __G.level.update(.02); __G.test.render(1); out.push([num(), R.info.render.calls, p]); } }
    out.sort((a, b) => b[0] - a[0]); const w = out[0]; __G.test.pose(...w[2]); __G.level.update(.02); __G.test.render(1); camera.updateMatrixWorld();
    const V = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), r = []; scene.traverseVisible(o => { if (!o.isMesh || (o.isInstancedMesh && !o.count) || (o.frustumCulled && !V.intersectsObject(o))) return; const g = o.geometry; r.push([o.name || o.type, Math.round((g.index ? g.index.count : g.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : 1))]); }); r.sort((a, b) => b[1] - a[1]);
    return JSON.stringify({ views: out.length, worst: Math.round(w[0] / 1e3) + 'k', draws: Math.max(...out.map(o => o[1])), at: w[2], median: Math.round(out[out.length >> 1][0] / 1e3) + 'k', scenePass: Math.round(r.reduce((a, b) => a + b[1], 0) / 1e3) + 'k', top: r.slice(0, top).map(a => a.join(' ')).join(', ') });
  }, { z, step: +(process.env.STEP || 6), top: +(process.env.TOP || 14) }));
};
