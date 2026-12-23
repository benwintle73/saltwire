// Draw calls, shader programs, CPU cost and garbage while firing in the real game.
export default async ({ ev, shot }) => {
  console.log(JSON.stringify(await ev(() => {
    const G = __G, T = G.test, o = {}; T.start(0); G.player.god = true; G.enemies.clear(); T.pose(-9, 0, 33, .06); T.step(1); const I = G.renderer.info; T.render(2); const p0 = I.programs.length; I.reset?.(); T.render(1); o.idle = [I.render.calls, I.render.triangles]; const r = G.weapons.rig, vs = G.viewScene.visible; G.viewScene.visible = false; I.reset?.(); T.render(1); o.noView = [I.render.calls, I.render.triangles]; G.viewScene.visible = vs;
    G.input.down('Mouse0'); T.step(.6); I.reset?.(); T.render(1); o.firing = [I.render.calls, I.render.triangles]; G.input.up('Mouse0'); T.step(.5); G.input.down('Digit2'); T.step(.05); G.input.up('Digit2'); T.step(1); G.input.down('Mouse0'); T.step(.1); T.render(1); G.input.up('Mouse0'); T.step(1); T.render(1); o.newPrograms = I.programs.length - p0; G.input.down('Digit1'); T.step(.05); G.input.up('Digit1'); T.step(1);
    const up = G.weapons.update; const time = f => { const m0 = performance.memory?.usedJSHeapSize, a = performance.now(); for (let i = 0; i < 600; i++) { G.time.t += 1 / 60; up(1 / 60); G.input.endFrame(); } return [+((performance.now() - a) / 600).toFixed(3), performance.memory ? performance.memory.usedJSHeapSize - m0 : 0]; }; time(); o.cpuMsIdle = time(); G.weapons.slots[0].reserve = 9999; G.input.down('Mouse0'); o.cpuMsFire = time(); G.input.up('Mouse0'); return o;
  })));
};
