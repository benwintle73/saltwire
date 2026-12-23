// Tuning for both guns. Angles in radians, metres, seconds. View space: x right, y up, -z forward.
const D = Math.PI / 180;
// Climb pattern per shot: [pitch, yaw] in degrees. Up first, then a slow right hook, then left: learnable.
const CLIMB = [[.62, 0], [.56, .05], [.52, .10], [.47, .16], [.42, .20], [.38, .22], [.35, .20], [.32, .12], [.30, 0], [.29, -.12], [.28, -.22], [.27, -.28], [.27, -.28], [.26, -.22], [.26, -.10], [.25, .04], [.25, .16], [.25, .24], [.25, .26], [.25, .20]].map(a => a.map(v => v * D));
export const DEFS = [
  {
    id: 'carbine', key: 'kv', name: 'KV-40 MARROW', magSize: 30, reserveMax: 180, auto: true, period: 60 / 720, damage: 27, headMult: 2, limbMult: .8, falloff: [32, 75, .62], force: 1, pellets: 1, range: 150,
    spread: { hip: .0062, ads: .00035, bloomHip: .0030, bloomAds: .00055, maxHip: .026, maxAds: .0045, move: .010, air: .022, recover: 7.5 }, climb: CLIMB,
    adsTime: .2, adsFov: .80, eye: .285, viewFov: 45, hip: { p: [.110, -.138, -.262], r: [.012, .052, -.012] },
    kick: { pos: [.10, .16, 1.55], rot: [2.1, .75, 1.7], ads: .36, punch: [.17, .10, .22] }, flash: { color: '#ffb469', intensity: 8, dur: .05 }, bolt: .046,
  },
  {
    id: 'shotgun', key: 'dh', name: 'DOCKHAND 12', magSize: 6, reserveMax: 36, auto: false, period: 60 / 75, damage: 17, headMult: 1.6, limbMult: .85, falloff: [8.5, 24, .28], force: 1.6, pellets: 9, cone: .034, coneAds: .026, range: 60,
    spread: { hip: .034, ads: .026, bloomHip: .012, bloomAds: .004, maxHip: .05, maxAds: .032, move: .006, air: .015, recover: 4.5 }, climb: [[3.1 * D, .35 * D], [3.1 * D, -.4 * D]],
    adsTime: .22, adsFov: .95, eye: .255, viewFov: 46, hip: { p: [.106, -.118, -.285], r: [.012, .050, -.012] },
    kick: { pos: [.25, .75, 4.3], rot: [7.6, 1.7, 3.6], ads: .5, punch: [.85, .28, .75] }, flash: { color: '#ffa552', intensity: 24, dur: .08 }, bolt: .078,
  },
  { // found in the hold of level 2. A torso takes one round up close and two at range, a head always one
    id: 'marksman', key: 'ls', name: 'LONGSHORE 9', magSize: 9, reserveMax: 36, auto: false, period: .46, damage: 106, headMult: 2.4, limbMult: .7, falloff: [16, 40, .76], force: 2.2, pellets: 1, range: 220,
    spread: { hip: .016, ads: .00012, bloomHip: .016, bloomAds: .0012, maxHip: .045, maxAds: .004, move: .020, air: .04, recover: 5 }, climb: [[2.15 * D, .16 * D], [2.15 * D, -.22 * D], [2.0 * D, .24 * D]],
    adsTime: .30, adsFov: .59, eye: .170, viewFov: 29, hip: { p: [.114, -.130, -.285], r: [.014, .050, -.012] },
    kick: { pos: [.16, .42, 3.5], rot: [4.6, 1.0, 2.6], ads: .30, punch: [.62, .22, .5], heave: [.10, .30, 1.05] }, flash: { color: '#ffc07a', intensity: 22, dur: .075 }, bolt: .36,
  },
];
export const PUMP = { start: .13, back: .27, fwd: .31, end: .47, travel: .092 };
// ---- carbine reloads. gun: [t, x,y,z, rx,ry,rz]; mag: offset in gun space; hand: [t, anchor, finger openness on the way]
const HOME = [0, 0, 0, 0, 0, 0];
const TRAVEL = { bolt: .056, handle: .060, hand: .062 };
const RELOAD = {
  tac: {
    dur: 2.0, fireFrom: 1.52, adsFrom: 1.5, commit: 1.22,
    gun: [[0, ...HOME], [.30, .010, .078, -.085, .26, .30, -.70], [.44, .010, .084, -.090, .28, .32, -.76], [.56, .006, .060, -.092, .22, .33, -.72, 'o'], [.95, .012, .088, -.088, .32, .36, -.80], [1.20, .012, .084, -.090, .30, .36, -.79], [1.27, .012, .106, -.094, .35, .35, -.75, 'o'], [1.40, .012, .088, -.088, .29, .34, -.72], [1.52, .010, .080, -.080, .27, .30, -.64], [1.95, ...HOME]],
    mag: [[0, ...HOME], [.44, ...HOME], [.60, -.006, -.170, .012, -.10, 0, 0, 'i'], [.84, -.150, -.420, .160, -.5, .2, .3, 'o'], [.90, -.150, -.420, .160, -.5, .2, .3], [1.10, -.010, -.135, .020, -.17, 0, .05, 'o'], [1.15, 0, -.095, .004, -.03, 0, 0], [1.22, ...HOME, 'i']],
    hand: [[0, 'fore'], [.05, 'fore'], [.36, 'mag', .8], [1.26, 'mag'], [1.37, 'slapLow', .9], [1.44, 'slap', .1, 'i'], [1.50, 'slapLow', 0, 'o'], [1.84, 'fore', .8]],
    ev: [[.46, 'magout'], [1.22, 'magin'], [1.44, 'slap']],
  },
  empty: {
    dur: 2.6, fireFrom: 1.98, adsFrom: 1.96, commit: 1.86,
    gun: [[0, ...HOME], [.15, .012, .030, -.010, .12, .10, -.05], [.27, .000, .080, -.075, .12, .32, -.92, 'o'], [.60, .010, .088, -.088, .30, .36, -.80], [.92, .012, .084, -.090, .30, .36, -.79], [.99, .012, .108, -.094, .36, .35, -.75, 'o'], [1.10, .012, .088, -.088, .29, .34, -.72], [1.38, .000, .040, -.030, .06, .20, -.14], [1.50, -.002, .040, -.030, .05, .20, -.12], [1.68, .002, .036, .008, .10, .16, -.16, 'i'], [1.80, -.004, .036, -.038, .03, .19, -.10, 'o'], [2.05, -.004, .016, -.010, .03, .09, -.06], [2.5, ...HOME]],
    mag: [[0, ...HOME], [.55, -.150, -.420, .160, -.5, .2, .3], [.82, -.010, -.135, .020, -.17, 0, .05, 'o'], [.87, 0, -.095, .004, -.03, 0, 0], [.94, ...HOME, 'i']],
    hand: [[0, 'fore'], [.10, 'fore'], [.46, 'mag', .5], [.97, 'mag'], [1.06, 'slapLow', .9], [1.13, 'slap', .1, 'i'], [1.19, 'slapLow', 0, 'o'], [1.46, 'rack', .9], [1.77, 'rack'], [2.24, 'fore', .8]],
    ev: [[.22, 'magdrop'], [.94, 'magin'], [1.13, 'slap'], [1.68, 'bolt'], [1.76, 'boltfwd']],
  },
};
const RACK = [1.50, 1.68, 1.76, 1.80]; // handle: start, full back, release, home
const slow = (r, k) => { const f = a => a.map(e => [e[0] * k, ...e.slice(1)]); return { dur: r.dur * k, fireFrom: r.fireFrom * k, adsFrom: r.adsFrom * k, commit: r.commit * k, gun: f(r.gun), mag: f(r.mag), hand: f(r.hand), ev: f(r.ev) }; };
// ---- marksman: everything weighs more. Its tactical reload is its own; the empty one is the carbine's routine at a heavier pace, ending on the big lever
const HEAVY = {
  tac: {
    dur: 2.5, fireFrom: 1.98, adsFrom: 1.92, commit: 1.48,
    gun: [[0, ...HOME], [.34, .012, .066, -.078, .22, .26, -.58], [.54, .012, .076, -.084, .26, .29, -.68], [.68, .006, .046, -.090, .17, .30, -.62, 'o'], [1.12, .014, .080, -.082, .29, .33, -.74], [1.42, .014, .076, -.084, .28, .33, -.72], [1.51, .014, .108, -.092, .35, .32, -.67, 'o'], [1.66, .012, .080, -.082, .27, .31, -.66], [1.78, .012, .094, -.082, .30, .30, -.62, 'o'], [1.94, .010, .070, -.074, .24, .27, -.55], [2.45, ...HOME]],
    mag: [[0, ...HOME], [.54, ...HOME], [.74, -.006, -.150, .012, -.10, 0, 0, 'i'], [1.02, -.150, -.420, .160, -.5, .2, .3, 'o'], [1.08, -.150, -.420, .160, -.5, .2, .3], [1.33, -.010, -.140, .022, -.19, 0, .05, 'o'], [1.39, 0, -.088, .004, -.03, 0, 0], [1.48, ...HOME, 'i']],
    hand: [[0, 'fore'], [.06, 'fore'], [.44, 'mag', .8], [1.53, 'mag'], [1.65, 'slapLow', .9], [1.73, 'slap', .1, 'i'], [1.80, 'slapLow', 0, 'o'], [2.24, 'fore', .8]],
    ev: [[.56, 'magout'], [1.48, 'magin'], [1.73, 'slap']],
  },
  empty: slow(RELOAD.empty, 1.22),
};
// per gun: reload tracks, rack times, part travel, when the empty magazine is out of the gun, palm anchors for the slap (under the magazine)
export const KIT = {
  carbine: { reload: RELOAD, rack: RACK, travel: TRAVEL, away: [.22, .50], palm: [-.005, -.263, -.052] },
  marksman: { reload: HEAVY, rack: RACK.map(t => t * 1.22), travel: { bolt: .062, handle: .068, hand: .068 }, away: [.268, .61], palm: [-.005, -.210, -.056], slide: { len: .054, back: .04, hold: .075, home: .31, shut: .36 } },
};
// first time in the hands: raised, turned to the light, then settled. Any trigger, aim or reload cuts it short
export const SHOW = { dur: 1.5, gun: [[0, ...HOME], [.30, -.052, .056, .010, .20, .50, .34, 'o'], [.62, -.060, .062, .006, .15, .62, .42], [.95, -.030, .050, -.012, .24, .10, -.42], [1.12, -.026, .046, -.014, .23, .06, -.45], [1.5, ...HOME]] };
// ---- shotgun: intro, repeated shell, outro (plus a pump when the chamber was empty)
export const SHELLS = {
  intro: .34, each: .50, push: .36, outro: .36,
  gun: [[0, ...HOME], [.34, .020, .080, -.080, .26, .34, -.98]], sway: [[0, 0, 0, 0, 0, 0, 0], [.30, 0, -.004, 0, -.01, 0, .02], [.36, 0, .012, .006, .035, 0, .02, 'o'], [.50, 0, 0, 0, 0, 0, 0]],
};
