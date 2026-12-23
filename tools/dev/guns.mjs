// Fixed gun-feel review frames. SET=a|b splits the work in two.
export default async ({ ev, shot }) => {
  await ev(() => { const G = __G; G.test.start(1); G.player.god = true; G.test.step(1); G.enemies.clear(); G.mission.queue.length = 0; G.mission.timers.length = 0; });
  const P = [-9.5, 0, 34, 0, 0], reset = () => ev(p => { __G.input.keys.clear(); __G.test.pose(...p); __G.enemies.clear(); __G.mission.queue.length = 0; }, P), key = (k, on = true) => ev(([k, on]) => { on ? __G.input.down(k) : __G.input.up(k); }, [k, on]), step = s => ev(s => __G.test.step(s), s);
  if (process.env.SET !== 'b') {
    await reset(); await step(.6); await shot('g_idle'); await key('Mouse0'); await step(.25); await shot('g_fire'); await key('Mouse0', false); await step(.45); await shot('g_smoke'); await key('Mouse2'); await step(.5); await shot('g_ads');
    await key('Mouse0'); await step(.18); await shot('g_adsfire'); await reset(); await step(.4); await key('KeyR'); await step(.7); await shot('g_rel1'); await step(.6); await shot('g_rel2');
  } else {
    await reset(); await key('Digit2'); await step(1.2); await key('Digit2', false); await shot('g_sg'); await key('Mouse0'); await step(1 / 60); await step(1 / 60); await shot('g_sgfire'); await key('Mouse0', false); await step(.3); await shot('g_pump'); await key('Mouse2'); await step(.6); await shot('g_sgads'); await key('Mouse2', false); await step(.4); await key('KeyR'); await step(1); await shot('g_shell');
    await ev(() => { __G.test.pose(-9.5, 0, 34, 0, 0); __G.input.keys.clear(); __G.test.step(3); __G.input.keys.add('KeyW'); __G.input.keys.add('ShiftLeft'); __G.test.step(.5); }); await shot('g_sprint');
  } };
