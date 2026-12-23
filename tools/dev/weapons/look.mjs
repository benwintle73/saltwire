// Contact sheet of weapon poses. env: SET=idle,ads,... (default all)   node tools/shot.mjs tools/dev/weapons/look.mjs
export default async ({ page, ev, shot }) => {
  const sets = (process.env.SET || 'idle,ads,fire,sprint,tac,empty,sg,sgads,sgreload,sgfire').split(','), P = process.env.PRE || 'w';
  await ev(() => { document.body.classList.add('playing'); __G.enemies.clear(); __G.test.start(0); __G.enemies.clear(); __G.enemies.spawn = () => { }; __G.player.god = true; const p = (window.SPOT || [-9, 0, 33, .06]); __G.test.pose(...p); __G.test.step(.6); window.key = (c, on) => on ? __G.input.down(c) : __G.input.up(c); });
  const step = s => ev(s => __G.test.step(s, 1 / 60), s), key = (c, on) => ev(([c, on]) => key(c, on), [c, on]), W = f => ev(f);
  for (const s of sets) {
    if (s === 'idle') { await step(.4); await shot(P + '_idle'); }
    if (s === 'ads') { await key('Mouse2', 1); await step(.5); await shot(P + '_ads'); await key('Mouse2', 0); await step(.4); }
    if (s === 'fire') { await key('Mouse0', 1); await step(.017); await shot(P + '_fire0'); await step(.30); await shot(P + '_fire1'); await key('Mouse0', 0); await step(.55); await shot(P + '_smoke'); await step(1); }
    if (s === 'adsfire') { await key('Mouse2', 1); await step(.4); await key('Mouse0', 1); await step(.35); await shot(P + '_adsfire'); await key('Mouse0', 0); await key('Mouse2', 0); await step(1); }
    if (s === 'sprint') { await key('ShiftLeft', 1); await key('KeyW', 1); await step(.7); await shot(P + '_sprint'); await key('ShiftLeft', 0); await key('KeyW', 0); await step(.6); }
    if (s === 'tac' || s === 'empty') { await W(s === 'tac' ? () => { __G.weapons.slots[0].mag = 12; } : () => { const w = __G.weapons; w.slots[0].mag = 0; w.slots[0].open = true; w.view.lock = 1; }); await key('KeyR', 1); await step(1 / 60); await key('KeyR', 0); let t = 0; for (const k of (process.env.T ? process.env.T.split(',').map(Number) : s === 'tac' ? [.42, .62, 1.12, 1.24, 1.44, 1.7] : [.3, .9, 1.13, 1.5, 1.68, 2.0])) { await step(k - t); t = k; await shot(`${P}_${s}_${k}`); } await step(2); }
    if (s === 'sg') { await key('Digit2', 1); await step(1 / 60); await key('Digit2', 0); await step(1); await shot(P + '_sg'); }
    if (s === 'sgads') { await key('Mouse2', 1); await step(.5); await shot(P + '_sgads'); await key('Mouse2', 0); await step(.4); }
    if (s === 'sgfire') { await W(() => { __G.weapons.slots[1].mag = 6; }); await step(.5); await key('Mouse0', 1); await step(.017); await key('Mouse0', 0); await shot(P + '_sgfire'); await step(.27); await shot(P + '_sgpump'); await step(1); }
    if (s === 'sgreload') { await W(() => { __G.weapons.slots[1].mag = 2; }); await key('KeyR', 1); await step(1 / 60); await key('KeyR', 0); let t = 0; for (const k of [.36, .62, .70, .80]) { await step(k - t); t = k; await shot(`${P}_sgrel_${k}`); } await step(3.5); }
  }
};
