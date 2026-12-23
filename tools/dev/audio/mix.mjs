// Renders mock scenes through the real engine: a firefight, dry weapon tests per room, and an ambience walk.
import { render } from './offline.mjs';
const SET = `G.test.start(0); G.enemies.clear(); G.mission.timers = []; G.player.god = true; G.mission.stage = -1; G.audio.fogT = 999; G.audio.groanT = 999; G.audio.pend = {}; G.audio.heat = 0;
  S.V = (x, y, z) => new G.THREE.Vector3(x, y, z); S.E = (n, p) => G.events.emit(n, p); S.at = {}; S.once = (t, k, f) => { if (t >= k && !S.at[k + f]) { S.at[k + f] = 1; f(); } }; S.burst = (t, a, b, dt, f) => { if (t >= a && t < b) { S.n ??= {}; const k = a + '_' + b + dt, c = Math.floor((t - a) / dt + 1e-6); if (S.n[k] !== c) { S.n[k] = c; f(c); } } };`;
const FIGHT = SET + `G.test.pose(-10, 0, 30, 0, 0); S.e = [[-9, 22], [-12, 12], [-8, -8]].map(([x, z]) => ({ pos: S.V(x, 0, z), alive: true }));`;
const FTICK = `const { V, E, e } = S, n = V(0, 0, 1), d = V(0, 0, -1), eye = V(-10, 1.6, 30);
  S.burst(t, .8, 5, .42, i => E('player:step', { surface: 'wet', foot: i & 1 }));
  S.once(t, 2, () => E('mission:radio', { who: 'OKONJO', text: 'x', dur: 2 })); S.once(t, 4.6, () => E('enemy:bark', { enemy: e[0], type: 'spot' }));
  const shoot = i => { E('weapon:fire', { id: 'carbine', pos: eye, mag: 30 - i }); E('impact', { point: V(-9.5, 1.2, 23), normal: n, surface: i % 3 ? 'metal' : 'concrete', dir: d, source: 'player', power: 1 }); E('weapon:shell', { pos: V(-9, 0, 30), surface: 'wet', id: 'carbine' }); if (i % 3 == 2) E('enemy:hit', { enemy: e[0], part: 'torso', point: V(-9, 1.2, 22), normal: n, dir: d, damage: 30, killed: i == 17 }); };
  S.burst(t, 5.4, 7.0, 1 / 12, shoot); S.once(t, 6.9, () => E('enemy:death', { enemy: e[0], pos: e[0].pos }));
  for (const [a, k] of [[5.8, 1], [7.4, 2], [8.6, 1], [9.4, 2], [10.6, 1], [11.6, 0]]) S.burst(t, a, a + .5, .11, () => { E('enemy:fire', { enemy: e[k], pos: V(e[k].pos.x, 1.5, e[k].pos.z), dir: n }); E('impact', { point: V(-10.6, 1, 31), normal: n, surface: 'concrete', dir: n, source: e[k] }); E('bullet:whiz', { point: V(-9.4, 1.6, 30), dist: .8 }); });
  S.once(t, 7.8, () => E('weapon:reload', { id: 'carbine', step: 'magout' })); S.once(t, 8.5, () => E('weapon:reload', { id: 'carbine', step: 'magin' })); S.once(t, 9.0, () => E('weapon:reload', { id: 'carbine', step: 'bolt' })); S.once(t, 9.5, () => E('player:damage', { amount: 14, health: 70 }));
  S.burst(t, 9.6, 12.1, 1 / 12, shoot); S.once(t, 11, () => E('thunder', { delay: .4, intensity: 1 })); S.burst(t, 13, 15.6, .85, i => { E('weapon:fire', { id: 'shotgun', pos: eye, mag: 5 }); for (let q = 0; q < 8; q++) E('impact', { point: V(-9.5, 1.2, 24), normal: n, surface: 'metal', dir: d, source: 'player' }); }); S.burst(t, 13.35, 16, .85, () => E('weapon:reload', { id: 'shotgun', step: 'pump' }));`;
const GUN = SET + `const p = { yard: [-3, 47], tunnel: [-1, 20.2], warehouse: [22, -14], hut: [-2.7, -9] }[arg]; G.test.pose(p[0], 0, p[1], 0, 0); G.audio.beds(1, true);`;
const GTICK = `const eye = G.camera.position; S.once(t, .5, () => S.E('weapon:fire', { id: 'carbine', pos: eye, mag: 20 })); S.burst(t, 3, 5.5, 1 / 12, i => S.E('weapon:fire', { id: 'carbine', pos: eye, mag: 30 - i % 20 })); S.once(t, 8, () => S.E('weapon:fire', { id: 'shotgun', pos: eye, mag: 3 })); S.once(t, 8.35, () => S.E('weapon:reload', { id: 'shotgun', step: 'pump' }));`;
const WALK = `const P = [[-3, 47], [-10, 20], [-1, 20.2], [22, -14], [-2.7, -9], [4, -47], [23, 23]][Math.min(6, Math.floor(t / 4))]; G.test.pose(P[0], 0, P[1], 0, 0);`;
export default async ({ page }) => {
  await render(page, 'fight', 18, FIGHT, FTICK); for (const r of ['yard', 'tunnel', 'warehouse', 'hut']) await render(page, 'gun_' + r, 11, GUN, GTICK, r); await render(page, 'walk', 28, SET, WALK);
  await render(page, 'music', 40, SET, `G.audio.stir(0); G.audio.heat = [0, .22, .5, .95, 0][Math.min(4, Math.floor(t / 8))]; for (const b of ['ambience','world']) G.audio.bus[b].gain.value = 0;`);
};
