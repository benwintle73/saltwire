// node tools/dev/level/run.mjs tools/dev/level/crane.mjs --q high : crane drop sequence, wall albedo, laneE lamp, tint/wetness isolation
export default async ({ ev, shot }) => {
  await ev(() => { __G.test.start(0); __G.enemies.clear?.(); document.querySelectorAll('body > *:not(#view):not(script)').forEach(e => { e.style.visibility = 'hidden'; }); __G.viewScene.visible = false; });
  const pose = v => ev(v => __G.test.pose(...v), v);
  for (const t of process.env.SHORT ? [] : [0, .3, .6, .93, 1]) { await ev(t => __G.level.setCrane(t), t); await pose([-9.5, 0, -2, -.75, .22]); await shot('cr_' + t * 100); }
  for (const t of [.75, .94, 1]) { await ev(t => __G.level.setCrane(t), t); await pose([7.5, 0, -4.5, .4, .1]); await shot('land_' + t * 100); }
  if (process.env.SHORT) { await pose([-6, 0, -36, -.5, .12]); return shot('land_ship'); }
  await pose([6.2, 0, 33.5, -.75, .38]); await shot('cr_lampE');
  await ev(() => { const { THREE, scene } = __G; const h = new THREE.HemisphereLight(0xdfeaff, 0x6a6258, 2.2), d = new THREE.DirectionalLight(0xffe8cc, 2.4); d.position.set(30, 40, 30); scene.add(h, d); });
  await pose([-26.5, 0, 30, .6, .05]); await shot('cr_wall');
  console.log(JSON.stringify(await ev(() => __G.renderer.info.programs.map(p => p.cacheKey.includes('lvl:') && [/lvl:\w+/.exec(p.cacheKey)[0], /sw\w*/.exec(p.cacheKey)?.[0]]).filter(Boolean))));
};
