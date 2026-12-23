// LEVEL 1 soundscape: storm dusk over the container yard and the rail yard. Rooms, beds, machines, small life, and how threat plays the score.
import { clamp, lerp, smooth, rnd } from './util.js';
// inside boxes: [room, x0, x1, z0, z1, feather]
const INSIDE = [['tunnel', -7.4, 4.8, 19.03, 21.37, 1.2], ['warehouse', 16, 30, -26, -2, 1.6], ['warehouse', -65.5, -57, 12, 33, 1.6], ['hut', -4.6, -.8, -11.2, -7.5, .7]];
const TRAFO = [{ x: -62.4, y: 2.6, z: -33 }, { x: -56.4, y: 2.6, z: -42.4 }], QUIET = { x: 0, y: 0, z: 0 };
export const yard = {
  rooms: ['yard', 'canyon', 'tunnel', 'warehouse', 'hut'], start: 'yard', metal: /container|openWall|warehouse|hutWall|boxcar|tankcar|shed|loco/, wet: { yard: .8 },
  loops: [['rain_yard', 'ambience'], ['rain_metal', 'ambience'], ['rain_roof', 'ambience'], ['wind', 'ambience'], ['harbour', 'ambience'], ['rail', 'ambience'], ['m_drone', 'music'], ['m_pulse', 'music'], ['m_perc', 'music'], ['m_bass', 'music'], ['m_high', 'music'], ['m_rail', 'music']],
  spatial: [['water', 'water', 'ambience'], ['crane', 'crane', 'world'], ['alarm', 'alarm', 'world'], ['wires0', 'wires', 'world'], ['wires1', 'wires', 'world']],
  tail(A) { const R = A.room; return R.tunnel + R.hut > .5 ? 'tun' : R.warehouse > .5 ? 'int' : 'yard'; },
  thunderLP: A => A.inside > .5 ? 900 : 0,
  weights(A, x, z, w) {
    let left = 1; for (const [r, x0, x1, z0, z1, f] of INSIDE) { const k = (r === 'tunnel' ? smooth(-.5, f, Math.min(x - x0, x1 - x)) * (z > z0 && z < z1 ? 1 : 0) : smooth(-.2, f, Math.min(x - x0, x1 - x, z - z0, z1 - z))) * left; w[r] += k; left -= k; }
    const c = smooth(3, 7, z) * (1 - smooth(34, 37, z)) * smooth(-31, -29, x); w.canyon = left * c * .85; w.yard = left * (1 - c * .85);
  },
  beds(A, x, y, z, t) {
    const R = A.room, ins = A.inside = R.tunnel + R.warehouse + R.hut, west = A.west = smooth(-28, -38, x), m = A.near;
    A.setLoop('rain_yard', .92 * (1 - .66 * ins)); A.tone('rain_yard', lerp(20000, 1700, Math.sqrt(ins))); A.setLoop('rain_metal', (.18 + .9 * Math.exp(-m / 2.6)) * (1 - .45 * ins)); A.setLoop('rain_roof', R.tunnel * 1.05 + R.hut * .9 + R.warehouse * .75);
    A.setLoop('wind', (1 - .6 * ins) * (1 + smooth(-20, -45, z) * .8 + west * .35), .6); A.setLoop('harbour', (1 - .4 * ins) * lerp(.7, 1.3, smooth(40, -45, z)) * (1 - .5 * west), .6); A.setLoop('rail', (.35 + 1.05 * west) * (1 - .35 * ins), .8);
    const W = A.loops.get('water'); if (W) { const d = Math.max(0, z + 50); A.setLoop('water', 1.1 / (1 + (d / 9) ** 1.7) * (1 - .5 * ins), .3); A.place(W.p, clamp(x, -62, 28), -1.4, -51.5); A.tone('water', 18000 * Math.exp(-d / 30) + 500, .3); }
  },
  machines(A) {
    const G = A.G, M = G.mission, run = A.craneOn && M?.holding && M.st < 66 && !A.done, C = G.layout.crane?.load || { from: [0, 0, 0], to: [0, 0, 0] }, q = A.cp ||= { x: 0, y: 0, z: 0 }, f = clamp((M?.st || 0) / 66, 0, 1); if (A.craneOn && M && !M.holding) A.craneOn = false;
    q.x = lerp(C.from[0], C.to[0], f); q.y = lerp(13, 9, f); q.z = lerp(C.from[2], C.to[2], f); A.emit('crane', run ? q : null, 9, 90); A.emit('alarm', run ? A.ap ||= { x: 9.6, y: 5, z: -4 } : null, 7, 90, A.duckRadio > .5 ? .5 : 1);
    // the yard is dead until the breaker goes in: then the transformers and the overhead line sing
    const on = A.powered = !!M?.power, e = G.camera.position, w = A.wp ||= { x: 0, y: 8, z: 0 }; w.x = e.x > -46.5 ? -43.2 : -49.8; w.z = clamp(e.z, -36, 34); const a = TRAFO[(e.x - TRAFO[0].x) ** 2 + (e.z - TRAFO[0].z) ** 2 < (e.x - TRAFO[1].x) ** 2 + (e.z - TRAFO[1].z) ** 2 ? 0 : 1];
    A.emit('wires0', on ? a : null, 3.2, 34, 1.1); A.emit('wires1', on ? w : null, 5, 24, .42, true);
  },
  life(A, dt) {
    if (A.every('fog', dt, 42, 90) && A.threat < .5) A.play('foghorn', { bus: 'ambience', vary: .015, send: 0, lp: A.inside > .5 ? 400 : 0 });
    if (A.every('groan', dt, 13, 36)) A.play('groan', { bus: 'ambience', pos: A.around(12, 26, 6), ref: 14, max: 60, vary: .14, send: .25, occ: false });
    if (A.every('gull', dt, 16, 48) && A.threat < .4) A.play('gull', { bus: 'ambience', pos: A.around(18, 40, 16), ref: 24, max: 80, vary: .08, send: .2, occ: false, lp: A.inside > .5 ? 700 : 0 }); // the last birds going in
    if (A.every('clank', dt, 14, 40)) A.play('rail_clank', { bus: 'ambience', vary: .1, send: 0, gain: lerp(.45, 1.15, A.west || 0), pan: rnd(-.9, -.2), lp: A.inside > .5 ? 800 : 0 });
    if (A.every('drip', dt, .25, A.inside > .4 ? 1.1 : 1.5) && (A.near < 3 || A.inside > .4)) A.drip();
  },
  threat: (A, M) => M.holding && M.st > 2 ? (M.st > 46 ? .8 : .5) : 0,
  score(A, h, lv, M) {
    const r = A.west || 0, d = A.dead; lv('m_drone', d ? .35 : (1 - .35 * smooth(.4, .9, h)) * (1 - .4 * r)); lv('m_rail', d ? 0 : r * (1 - .65 * smooth(.3, .6, h))); // across the tracks the rails themselves keep time
    lv('m_pulse', smooth(.10, .28, h)); lv('m_perc', smooth(.34, .55, h)); lv('m_bass', smooth(.42, .62, h)); lv('m_high', smooth(.72, .95, h));
  },
  bind(A, on) {
    on('mission:dead', p => A.play('dead_panel', { pos: A.at(p.p), ref: 3, occ: false, send: .15 }));
    on('mission:power', p => { if (!p.on) return; A.play('power_on', { bus: 'world', vary: 0, send: 0 }); A.play('st_power', { bus: 'music', vary: 0, send: 0, delay: A.toBeat(1.1) }); });
  },
  finale(A) { A.play('st_complete', { bus: 'music', vary: 0, send: 0 }); A.setLoop('m_drone', .5, 2); },
};
