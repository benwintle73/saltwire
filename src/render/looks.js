// How each place looks: sky and room light, haze, exposure. Colours are linear. Everything here is a uniform, so changing it never compiles anything.
// Zones on both sides of a real doorway are loaded as a pair (A south, B north of the split) and every pixel picks its own side, so nothing changes when the player steps through.
//   sky   light from the open sky, scaled by how much sky a point sees      amb  light that is always there
//   sw    colour of the switchable bounce light stored in the probes (engine lamps, sun on the bridge)
//   out   1 = haze takes the sky's colour, 0 = haze takes `room`            fog  density, extra near the floor, falloff, and last the strength of the baked bounce light (1; less when its lamps give way to the sun)
//   wet   standing film of water on the floor where it does not rain       vol  strength of light beams in the air
//   rim, fill   viewmodel: light from ahead and above, light from the shoulder      far  how strongly distant bodies are darkened against the haze
const look = o => ({ sky: [0, 0, 0], amb: [.02, .03, .034], sw: [0, 0, 0], out: 0, wet: 0, env: 1, fog: [.004, .004, .2, 1], room: [.02, .02, .02], vol: 1, exp: 1.42, rim: [.3, .45, .52], fill: [.4, .52, .58], far: 1, key: [0, 0, 0], ...o });
export const LOOKS = {
  yard: look({ sky: [.95, 1.24, 1.66], amb: [.050, .078, .118], out: 1, fog: [.0022, .0030, .16, 1], vol: .75, exp: 1.6, rim: [.75, .9, 1.1], fill: [.42, .52, .62], key: [4.6, 2.1, .80] }),
  deck: look({ sky: [1.02, 1.44, 1.90], amb: [.09, .13, .17], out: 1, fog: [.0030, .0042, .14, 1], vol: .8, exp: 1.62, rim: [.75, .95, 1.15], fill: [.65, .8, .92], key: [2.6, 1.6, 1.15] }),
  hold: look({ amb: [.16, .20, .24], wet: .72, fog: [.0030, .0014, .14, 1], room: [.115, .160, .200], vol: 1.0, exp: 1.8, rim: [.5, .62, .72], fill: [.55, .66, .74] }),
  engine: look({ amb: [.25, .285, .32], sw: [1, .62, .32], wet: .34, fog: [.0024, .0030, .22, 1], room: [.092, .088, .084], vol: .75, exp: 2.1, rim: [.72, .52, .34], fill: [.72, .6, .48] }),
  engineRed: look({ amb: [.29, .23, .27], sw: [.34, .035, .02], wet: .34, fog: [.0036, .005, .22, 1], room: [.105, .030, .030], vol: 1.2, exp: 2.3, rim: [.62, .3, .28], fill: [.62, .46, .44] }),
  crew: look({ amb: [.43, .43, .425], wet: 0, fog: [.002, .001, .3, 1], room: [.22, .215, .20], vol: .25, exp: 1.85, rim: [.8, .74, .62], fill: [.8, .76, .68] }),
  bridge: look({ sky: [.62, .92, 1.25], amb: [.32, .38, .43], out: 1, fog: [.0016, 0, .2, 1], vol: .35, exp: 2.1, rim: [.5, .75, .92], fill: [.52, .7, .8] }),
  bridgeGold: look({ sky: [1.5, 1.05, .8], amb: [.50, .32, .17], sw: [1.9, 1.05, .42], out: 1, fog: [.0020, 0, .2, .2], vol: .7, exp: 1.6, rim: [1.3, .95, .62], fill: [.95, .8, .64] }),
};
// The sky of each group. z zenith, h horizon, g glow low towards the bright side, r rose above it, dark/lit clouds, k sharpness and height of the glow, city 1 = skyline
export const SKIES = {
  yard: { z: [.050, .090, .155], h: [.150, .205, .275], g: [1.35, .52, .100], r: [.30, .10, .085], dark: [.022, .040, .068], lit: [.23, .285, .375], k: [3, 6.5], city: 1, sun: 0 },
  deck: { z: [.055, .095, .150], h: [.150, .215, .270], g: [.42, .27, .17], r: [.13, .10, .13], dark: [.036, .058, .088], lit: [.15, .20, .26], k: [3.4, 8], city: 0, sun: 0 },
  bridge: { z: [.050, .088, .145], h: [.140, .205, .265], g: [.40, .24, .15], r: [.14, .10, .13], dark: [.034, .056, .086], lit: [.145, .19, .25], k: [3.4, 8], city: 0, sun: 0 },
  bridgeGold: { z: [.150, .215, .330], h: [.46, .37, .31], g: [2.1, .92, .27], r: [.62, .26, .20], dark: [.115, .110, .145], lit: [.80, .46, .28], k: [3.2, 5], city: 0, sun: 1 },
};
// writes into o without allocating once its arrays exist
export function mixLook(a, b, t, o = {}) { for (const k in a) { const p = a[k], q = b[k]; if (Array.isArray(p)) { const r = o[k] ||= []; for (let i = 0; i < p.length; i++) r[i] = p[i] + (q[i] - p[i]) * t; } else o[k] = p + (q - p) * t; } return o; }
