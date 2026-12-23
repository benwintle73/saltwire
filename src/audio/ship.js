// LEVEL 2 soundscape: the Halvorsen Meridian. Five places with their own air, one engine heard through all of them until it dies, and a score that turns major with the sunrise.
import { clamp, lerp, smooth, rnd } from './util.js';
const Z = [['deck', 99, -14], ['hold', -14, -76], ['engine', -76, -127], ['crew', -127, -166], ['bridge', -166, -299]], CABS = [['deck', -6.4], ['hold', -22.2], ['engine', -121], ['crew', -134]];
// how much of each bed gets into each place, and through how much steel (lowpass Hz): [level, cutoff]
const BED = {
  sea: { deck: [1.4, 20000], hold: [.75, 170], engine: [.15, 120], crew: [.8, 240], bridge: [.6, 750], lift: [.35, 190] },
  wind: { deck: [2.1, 20000], hold: [.2, 220], engine: [0, 200], crew: [.25, 320], bridge: [1.1, 1100], lift: [.2, 260] },
  rain_metal: { deck: [1.15, 20000], hold: [.3, 480], engine: [0, 400], crew: [.10, 500], bridge: [.5, 2800], lift: [.2, 500] },
  hold: { deck: [0, 900], hold: [1, 20000], engine: [.25, 500], crew: [0, 500], bridge: [0, 500], lift: [.4, 700] },
  crew: { deck: [0, 900], hold: [0, 900], engine: [0, 900], crew: [1, 20000], bridge: [.35, 1400], lift: [.6, 1800] },
  bridge: { deck: [0, 900], hold: [0, 900], engine: [0, 900], crew: [0, 900], bridge: [1, 20000], lift: [0, 900] },
  eng_low: { deck: [.22, 200], hold: [.5, 180], engine: [1.35, 20000], crew: [.42, 170], bridge: [.16, 140], lift: [.7, 260] },
};
const STEAM = [{ x: -5, y: 1.6, z: -80.6 }, { x: 5.4, y: 2, z: -98 }, { x: -5.4, y: 1.8, z: -105 }, { x: 12.6, y: 3, z: -90 }, { x: -12.8, y: 3, z: -110 }], RADIO = { x: 2.4, y: 1.35, z: -153.3 }, DOOR = { x: 0, y: 1.4, z: -75.6 };
const PHRASE = 19.2, MUSIC = ['m2_drone', 'm2_pulse', 'm2_drive', 'm2_high', 'm2_rise', 'm2_sun'];
const near = (l, e) => { let b = null, m = 1e9; for (const p of l) { const d = (p.x - e.x) ** 2 + (p.z - e.z) ** 2; if (d < m) { m = d; b = p; } } return b; };
export const ship = {
  rooms: ['deck', 'hold', 'engine', 'crew', 'bridge', 'lift'], start: 'deck', metal: /container/, wet: { deck: .7, hold: 1.5, engine: 1.1, bridge: .8 },
  loops: [['sea', 'ambience'], ['wind', 'ambience'], ['rain_metal', 'ambience'], ['hold', 'ambience'], ['crew', 'ambience'], ['bridge', 'ambience'], ['eng_low', 'ambience'], ...MUSIC.map(m => [m, 'music'])],
  spatial: [['eng_near', 'eng_near', 'world'], ['steam0', 'steam', 'world'], ['door_work', 'door_work', 'world'], ['tune', 'tune', 'world']],
  tail(A) { const R = A.room; return R.deck > .5 ? 'deck' : R.hold > .5 ? 'hold' : R.engine > .5 ? 'engine' : 'crew'; },
  thunderLP: A => lerp(260, 20000, clamp(A.room.deck + A.room.bridge * .12, 0, 1) ** 2),
  weights(A, x, z, w) {
    const D = A.G.layout.doors || {}; let left = 1; if (Math.abs(x) < 1.8) for (const [id, c] of CABS) { const k = smooth(2.1, 1.3, Math.abs(z - c)) * (1 - .55 * (D[id]?.open ?? 0)); w.lift += k; left -= k; }
    let i = 0; while (i < 4 && z < Z[i][2]) i++; const a = Z[i][0], f = 2.2, n = smooth(-f, f, Z[i][2] - z), p = i ? smooth(-f, f, z - Z[i][1]) : 0; // n, p: half of the neighbour's air at the threshold itself
    if (n > 0 && i < 4) { w[Z[i + 1][0]] += left * n; left -= left * n; } if (p > 0) { w[Z[i - 1][0]] += left * p; left -= left * p; } w[a] += left;
  },
  sun(A) { const M = A.G.mission; return A.done ? 1 : M?.stage === 6 ? smooth(.2, 1, M.hold || 0) : 0; },
  beds(A, x, y, z, t, dt) {
    const R = A.room, day = A.day = this.sun(A); A.inside = clamp(1 - R.deck, 0, 1); A.spin = A.engineOn === false ? Math.max(0, (A.spin ?? 0) - dt / 6) : 1; const s = A.spin;
    for (const k in BED) {
      let g = 0, f = 0; for (const r in R) { const b = BED[k][r]; g += R[r] * b[0]; f += R[r] * Math.log(b[1]); } if (k === 'sea') g *= 1 - .5 * day; else if (k === 'wind') g *= 1 - .75 * day; else if (k === 'rain_metal') g *= (1 - day) * (.45 + .75 * Math.exp(-A.near / 3)) * (R.deck > .5 ? 1 : 1.6); else if (k === 'eng_low') g *= smooth(0, .5, s);
      A.setLoop(k, g, .35); A.tone(k, Math.exp(f), .2);
    }
    if (s !== A.spun) { A.spun = s; for (const k of ['eng_low', 'eng_near']) A.loops.get(k)?.src.playbackRate.setTargetAtTime(.1 + .9 * s ** 1.4, t, .12); }
  },
  machines(A) {
    const G = A.G, M = G.mission, e = G.camera.position, s = A.spin ?? 1, q = A.ep ||= { x: 0, y: 2.2, z: 0 }; q.x = clamp(e.x, -3.1, 3.1); q.z = clamp(e.z, -108.3, -85.7); A.emit('eng_near', s > .02 ? q : null, 6, 46, smooth(0, .4, s)); // the nearest flank of a 22 m machine
    A.emit('steam0', s > .3 && A.room.engine > .02 ? near(STEAM, e) : null, 2.4, 17, s); A.emit('tune', RADIO, 3.2, 30, M?.stage === 6 ? .4 : 1);
    A.emit('door_work', M?.stage === 1 && M.flags?.w > 0 && M.flags.w < 16 ? DOOR : null, 6, 60);
    const turning = M?.stage === 2 && M.useT > .02; if (turning && !A.turnV) A.turnV = A.play('valve_turn', { bus: 'world', vary: .02, send: .2 }); else if (!turning && A.turnV) { A.kill(A.turnV, .05); A.turnV = null; }
    if (A.shutV && !M?.ride) { A.kill(A.shutV, .05); A.shutV = null; A.play('lift_open', { bus: 'world', gain: .6, rate: 1.15 }); } // stepped back out
  },
  life(A, dt) {
    const R = A.room, day = A.day || 0, sky = R.deck + R.bridge, lp = R.deck > .5 ? 0 : 800, e = A.G.player.pos, spin = A.spin ?? 1;
    if (A.every('spray', dt, 4, 10) && (R.deck > .4 && !A.seen || R.bridge > .5 && day < .5)) { const side = Math.random() < .5 ? -1 : 1; A.play('spray', { bus: 'ambience', pos: { x: side * 15, y: 1, z: e.z + rnd(-14, 14) }, ref: 9, max: 60, vary: .1, send: .1, occ: false, lp }); }
    if (A.every('lash', dt, 3, 9)) { if (R.deck > .4) A.play('lash', { bus: 'ambience', pos: A.around(4, 16, 4), ref: 7, max: 40, vary: .14, send: .2, occ: false }); else if (R.crew + R.bridge > .5 && Math.random() < .6) A.play('lash', { bus: 'ambience', pos: A.around(3, 8, 2.6), ref: 4, max: 24, rate: 1.35, gain: .5 * (1 - day * .6), vary: .14, lp: 1500, occ: false }); }
    if (A.every('hull', dt, 11, 28) && R.deck < .5 && day < .5) A.play(Math.random() < .5 ? 'hullboom' : 'groan', { bus: 'ambience', pos: A.around(8, 20, 7), ref: 14, max: 60, vary: .14, send: .3 * R.hold + .1, gain: R.hold > .5 ? 1 : R.engine > .5 ? lerp(1.1, .4, spin) : .4, lp: R.hold + R.engine > .5 ? 0 : 420, occ: false });
    if (A.every('drip', dt, .2, .9) && R.hold > .4) A.drip(.45, 8);
    if (A.every('chain', dt, 5, 14) && R.hold > .4) A.play('chain', { bus: 'ambience', pos: A.around(4, 14, 9), ref: 9, max: 40, vary: .1, send: .35, occ: false });
    if (A.every('clank', dt, 8, 22) && R.hold > .4) A.play('clank', { bus: 'ambience', pos: A.around(12, 30, 3), ref: 16, max: 70, vary: .1, send: .4, occ: false });
    if (A.every('burst', dt, 3, 8) && R.engine > .5 && spin > .7) { const p = STEAM[Math.random() * STEAM.length | 0]; A.play('burst', { pos: p, ref: 4, max: 34, vary: .12, send: .2 }); }
    if (A.every('cool', dt, .3, 2.6) && R.engine > .5 && spin < .2) A.play('cool', { bus: 'ambience', pos: A.around(3, 9, 3), ref: 4, max: 24, vary: .2, send: .3, occ: false }); // hot steel shrinking in the silence
    if (A.every('loose', dt, 7, 19) && R.crew > .5) A.play('loose', { bus: 'ambience', pos: A.around(3, 9, 1), ref: 4, max: 20, vary: .08, send: .15 });
    if (A.every('beep', dt, 1.4, 4.6) && R.bridge > .4) A.play('beep', { bus: 'ambience', pos: A.around(2, 7, 1.2), ref: 3, max: 20, vary: 0, send: .1, occ: false });
    if (A.every('gull', dt, 2.5, 7) && day > .45 && sky > .4) A.play('gull', { bus: 'ambience', pos: A.around(14, 34, 12), ref: 26, max: 90, vary: .1, send: .1, occ: false, gain: .7 + day * .6, lp: R.deck > .5 ? 0 : 4200 });
    if (A.every('fog', dt, 45, 95) && A.threat < .5 && sky > .5) A.play('foghorn', { bus: 'ambience', vary: .015, send: 0, gain: .8, lp });
  },
  threat: (A, M) => M.holding && M.st > 1 ? (M.stage === 6 ? .8 : M.hold > .6 ? .8 : .5) : 0,
  // Stage 6 is scored to the clock: 0 s all tension, 19 s the horns bring the tune in the major, 38 s full daylight.
  score(A, h, lv, M) {
    const d = A.dead, six = M?.stage === 6 && !d && !A.done, s = six ? (M.hold || 0) * 50 : 0, rise = six && s > PHRASE - .8, sun = six && s > PHRASE * 2 - .8, ride = M?.ride ? .3 : 1;
    if (six && !A.horned && sun) { A.horned = true; A.play('ship_horn', { bus: 'world', vary: 0, send: 0, delay: A.toBeat(0, 2.4) }); } if (!six) A.horned = false;
    lv('m2_drone', d ? .35 : (1 - .35 * smooth(.4, .9, h)) * (rise ? .4 : 1)); lv('m2_pulse', smooth(.10, .28, h) * ride * (sun ? .7 : 1)); lv('m2_drive', smooth(.36, .58, h) * ride * (sun ? .72 : 1)); lv('m2_high', smooth(.70, .92, h) * (rise ? 0 : 1)); lv('m2_rise', rise ? (sun ? .85 : 1) : 0, 2.4); lv('m2_sun', sun ? 1 : 0, 2.4);
  },
  stage(A, s) { if (s === 6) A.regrid(MUSIC, A.G.mission.st || 0); if (s < 3) A.shutV = A.turnV = null; },
  bind(A, on) {
    const w = { bus: 'world', vary: 0, send: .12 };
    on('mission:engines', p => { if (p.on) { A.engineOn = true; A.spin = 1; A.regrid(['eng_low', 'eng_near'], null); } else { A.engineOn = false; if (p.quiet) A.spin = 0; else { A.play('turbo', { pos: { x: 0, y: 3, z: clamp(A.G.player.pos.z, -106, -88) }, ref: 12, max: 90, vary: 0, send: .2, occ: false }); A.play('st_engines', { bus: 'music', vary: 0, send: 0, delay: 1.6 }); } } });
    on('sea:spray', p => { A.seen = true; A.play('spray', { bus: 'ambience', pos: A.at(p.pos), ref: 9, max: 60, vary: .1, send: .1, occ: false }); }); // if the effects ever announce their waves, use those
    on('mission:pickup', p => A.play('pickup', { ...w })); on('mission:helm', () => A.play('helm', { ...w }));
    on('lift:start', p => { A.liftDown = p.down; A.shutV = A.play('lift_shut', w); }); on('lift:move', () => { A.shutV = null; A.play('lift_run', { ...w, rate: A.liftDown ? .93 : 1.0 }); }); on('lift:stop', () => A.play('lift_open', { ...w, delay: .25 }));
    on('door:start', p => A.play('door_start', { pos: A.at(p.pos), ref: 7, max: 70, vary: 0, occ: false, send: .3 })); on('door:open', p => A.play('door_open', { pos: A.at(p.pos), ref: 9, max: 80, vary: 0, occ: false, send: .3 }));
    on('valve:shut', p => { A.kill(A.turnV, .03); A.turnV = null; A.play('valve_shut', { pos: A.at(p.p, 1.2), ref: 4, max: 60, vary: .02, occ: false, send: .2 }); });
  },
  finale(A) { // the fight can end on any beat; the last cadence waits for the next one
    A.play('st_complete2', { bus: 'music', vary: 0, send: 0, delay: A.toBeat() }); A.setLoop('m2_drone', 0, 1); for (const [k, v] of [['sea', .45], ['wind', .25], ['rain_metal', 0]]) A.setLoop(k, v, 2.5);
    for (const [dl, p] of [[2.5, -.5], [6, .4], [9.5, -.2], [13, .6], [17, -.6]]) A.play('gull', { bus: 'ambience', send: 0, pan: p, delay: dl, vary: .1, lp: 5000 }); A.play('foghorn', { bus: 'ambience', send: 0, delay: 10.4, rate: 1.335, vary: 0, gain: 1.6 }); // the launch answers, a fourth up
  },
};
