// Downloads, cost, compiles after warm-up, the world prop and a shot in the real game:  node tools/shot.mjs tools/dev/weapons/final.mjs --level 1|2
export default async ({ ev, shot }) => {
  console.log(JSON.stringify(await ev(async () => { const G = __G, W = G.weapons, o = { layout: G.layout.id, files: performance.getEntriesByType('resource').filter(e => /weapons_/.test(e.name)).map(e => e.name.split('/').pop() + ' ' + Math.round(e.encodedBodySize / 1024)) };
    G.player.god = true; G.test.start(0); G.mission.tick = () => {}; G.enemies.clear(); G.mission.queue.length = 0; const c = G.layout.id === 2 ? [0, 0, -44, .1] : null; if (c) G.test.pose(...c); G.test.step(.5); G.test.render(1); const I = G.renderer.info, p0 = I.programs.length, t0 = I.memory.textures, g0 = I.memory.geometries;
    if (c) { W.give('marksman'); G.test.step(2.6); G.test.render(1); G.input.down('Mouse0'); G.test.step(.034); G.input.up('Mouse0'); G.test.render(1); } o.id = W.hud().id; o.newPrograms = I.programs.length - p0; o.newTextures = I.memory.textures - t0; o.newGeo = I.memory.geometries - g0; let v = 0; G.viewScene?.traverseVisible(m => { if (m.isMesh) v += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3 * (m.geometry.instanceCount && m.geometry.instanceCount < 1e6 ? m.geometry.instanceCount : 1); }); o.viewTris = Math.round(v); o.shaderErrors = I.programs.filter(p => p.diagnostics).length; return o; })));
  if (await ev(() => __G.layout.id === 2)) {
    await shot('z_fire'); await ev(() => { __G.test.step(.09); }); await shot('z_recoil'); await ev(() => { __G.test.step(1.2); }); await shot('z_hip');
    await ev(async () => { const G = __G, { createRifleProp } = await import('/src/weapons/pickup.js'), r = await createRifleProp(G); G.weapons.drop('marksman'); G.scene.add(r); r.position.set(5.6, 1.05, -26.4); r.rotation.set(0, 1.35, -1.35); r.visible = true; G.test.pose(5.6, 0, -25, 0, -.35); G.test.step(1.5); }); await shot('z_prop'); console.log('own', await ev(() => [__G.weapons.has('marksman'), __G.weapons.hud().id]));
    await ev(() => { __G.test.pose(6, 0, -141.5, 0); __G.test.step(1); }); await shot('z_crew');
  }
};
