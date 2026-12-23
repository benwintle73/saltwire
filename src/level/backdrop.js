// Set beyond the playable bounds: cargo on the ship, neighbouring stacks, ship-to-shore cranes, silos and skyline in depth bands.
import { mat4 } from './build.js';
const HP = Math.PI / 2;
export function placeBackdrop({ put, W, addC, rand, SKINS }) {
  const skin = () => Math.floor(rand() * SKINS), pick = a => a[Math.floor(rand() * a.length)];
  // ship cargo: 4 bays between the lashing bridges
  for (const [x, hs] of [[-12.95, [3, 4, 4, 5, 5, 4]], [-.05, [2, 3, 5, 5, 4, 4]], [12.85, [3, 3, 4, 5, 5, 5]], [25.3, [4, 4, 5, 5, 4, 4]]]) hs.forEach((h, r) => { for (let l = r > 1 ? h - 2 : 0; l < h; l++) addC('c40l', skin(), mat4(x, 5.05 + l * 2.6, -56.1 - r * 2.55, HP + (rand() < .5 ? Math.PI : 0))); });
  // neighbouring yard blocks, just over the walls
  const block = (x, z, nx, h0, h1) => { for (let i = 0; i < nx; i++) { const h = h0 + Math.floor(rand() * (h1 - h0 + 1)); for (let l = Math.max(1, i > 0 && i < nx - 1 ? h - 1 : 1); l < h; l++) addC('c40l', skin(), mat4(x + i * 2.62, l * 2.6, z, rand() < .5 ? 0 : Math.PI)); } }; // level 0 is hidden by the wall
  for (const z of [44, 29, 13, -4, -19, -36]) { block(-81, z, 5, 3, 5); block(34.5, z, 5, 3, z < 0 ? 5 : 4); }
  for (const x of [-24, -6, 14]) block(x, 66, 4, 3, 5); for (const [x, h] of [[-64.5, 4], [-51, 3], [-41.5, 4]]) block(x, 48.5, 4, h - 1, h); // behind the rail yard's south wall
  // cranes. boom points +z in the asset, so yaw PI puts it over the water
  const w = (n, x, z, yaw = 0, s = 1, zone = 'backN', y = 0) => put(W[n], mat4(x, y, z, yaw, s, s, s), zone);
  w('b_sts', -104, -42, Math.PI, .8, 'backW'); w('b_sts', 74, -42, Math.PI, .8, 'backE');
  w('b_sts', -52, -150, 0, .95); w('b_sts', -18, -152, 0, .95); w('b_sts', 46, -150, .0, .95); w('b_sts', 96, -165, .1, 1);
  for (let i = 0; i < 9; i++) { const x = -110 + i * 27; for (let l = 0; l < 2 + (i * 7) % 4; l++) for (let k = 0; k < 2; k++) addC('c40l', skin(), mat4(x + k * 12.6, l * 2.6 - .5, -131 - (i % 3) * 3, HP), .8); }
  w('b_shed', -88, -168, .1, 1.2); w('b_shed', 14, -174, 0, 1.3); w('b_silo', 60, -178, 0, 1.1); w('b_silo', -138, -52, HP, 1, 'backW'); w('b_silo', 96, 20, -HP, 1, 'backE'); w('b_shed', 70, -6, HP, 1, 'backE'); w('b_shed', -112, 20, -HP, 1, 'backW'); w('b_shed', 8, 104, Math.PI, 1, 'backS');
  for (const [x, z, s] of [[-120, -205, .9], [-92, -215, 1.2], [-64, -210, .75], [-34, -222, 1.35], [-8, -212, .95], [30, -220, 1.2], [58, -214, 1.5], [84, -222, .9], [118, -210, 1.15], [150, -190, .8]]) w('b_tower', x, z, rand() * .5, s);
  for (const [x, z, s] of [[-178, -20, 1.1], [-168, 62, .8], [-140, 104, 1.2]]) w('b_tower', x, z, .2, s, 'backW'); for (const [x, z, s] of [[150, -40, .9], [140, 50, 1.2], [118, 95, .8]]) w('b_tower', x, z, .3, s, 'backE'); for (const [x, s] of [[-60, 1], [-20, 1.3], [44, .9]]) w('b_tower', x, 150, .1, s, 'backS');
  w('b_mast', -76, 24, HP, .8, 'backW'); w('b_mast', -77, -26, HP, .8, 'backW'); w('b_mast', -48, 62, Math.PI, .8, 'backW'); w('b_mast', 47, 36, -HP, .8, 'backE'); w('b_mast', 48, -32, -HP, .8, 'backE'); w('b_mast', -30, -128, 0, .8); w('b_mast', 30, -128, 0, .8); w('b_mast', 2, 76, Math.PI, .8, 'backS');
}
