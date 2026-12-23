// LEVEL 2: aboard the Halvorsen Meridian. One flat walking plane (y 0) for every deck; two lifts join places that are really on different decks.
// Metres, +Y up. The player fights north (toward -Z): open deck -> lift down -> cargo hold -> engine room -> lift up -> crew deck -> bridge.
import { makeKit, coversOf } from '../kit.js';
const { boxes, box, cont, cont20 } = makeKit();
const steel = (kind, x, z, hx, hz, h, o = {}) => box(kind, x, z, hx, hz, h, { nocover: true, ...o });
// a wall along x (at z) or z (at x) with door gaps. gaps: [[from, to], ...]; lintels fill the space over a door
const wallX = (kind, z, x0, x1, h, gaps = [], dh = 2.5, t = .15) => { let a = x0; for (const [p, q] of [...gaps, [x1, x1]]) { if (p > a) steel(kind, (a + p) / 2, z, (p - a) / 2, t, h); if (q > p && h > dh) steel(kind, (p + q) / 2, z, (q - p) / 2, t, h - dh, { y0: dh, part: 'lintel' }); a = q; } };
const wallZ = (kind, x, z0, z1, h, gaps = [], dh = 2.5, t = .15) => { let a = z0; for (const [p, q] of [...gaps, [z1, z1]]) { if (p > a) steel(kind, x, (a + p) / 2, t, (p - a) / 2, h); if (q > p && h > dh) steel(kind, x, (p + q) / 2, t, (q - p) / 2, h - dh, { y0: dh, part: 'lintel' }); a = q; } };
const roof = (kind, x, z, hx, hz, y) => steel(kind, x, z, hx, hz, .2, { y0: y, part: 'roof' });
// lift cab, inside 3.2 x 3.6. open: 1 = door on the south side (+z), -1 = north. Both cabs of a pair are identical inside, so the ride can move the player between them.
const doors = {}, cab = (id, x, z, open) => {
  for (const s of [1, -1]) { steel('liftWall', x + s * 1.75, z, .15, 2, 3); steel('liftWall', x + s * 1.375, z + open * 1.9, .525, .1, 3, { part: 'jamb' }); }
  steel('liftWall', x, z + open * 1.9, .85, .1, .6, { y0: 2.4, part: 'lintel' }); steel('liftWall', x, z - open * 1.9, 1.9, .1, 3, { part: 'back' }); roof('liftRoof', x, z, 1.9, 2, 3);
  doors[id] = { kind: 'liftDoor', id, x, z: z + open * 1.9, y: 1.2, hx: .85, hz: .08, hy: 1.2, yaw: 0, surface: 'metal' };
};
// ---- A. weather deck z 62..-8. Bulwark at x +-14, sea beyond. Boarding ladder at the starboard quarter.
for (const s of [1, -1]) box('bulwark', s * 14.1, 27, .1, 35.5, 1.1, { see: true }); box('bulwark', 0, 62.3, 14, .1, 1.1, { see: true }); steel('superFront', -8, -4.6, 6, .3, 12); steel('superFront', 8, -4.6, 6, .3, 12); steel('superFront', 0, -4.6, 2, .3, 8.8, { y0: 3.2, part: 'lintel' });
box('winch', -4, 57, 1.1, .8, 1.3); box('winch', 4.4, 57.4, 1.1, .8, 1.3); for (const x of [-11.5, 0, 9]) box('bollard', x, 60.6, .35, .35, .75); box('crate', 8, 53.6, .8, .8, 1.3, { surface: 'wood', yaw: .2 }); box('lashbin', -.8, 53.6, 1.2, .5, 1.1); box('spool', -10.6, 55, .95, .6, 1.5, { surface: 'wood', yaw: .5 });
const bay = (z, cols) => { for (const [x, h] of cols) for (let l = 0; l < h; l++) cont(x, z, 'z', l); };
bay(45, [[-9.1, 2], [-6.5, 3], [1.3, 2], [3.9, 3], [6.5, 1]]); bay(27, [[-3.9, 2], [-1.3, 3], [1.3, 2], [9.1, 2]]);
box('lashbin', -2.6, 47.6, 1.2, .5, 1.1); box('vent', -1.6, 41.4, .6, .6, 1.5); box('crate', 10.6, 46, .8, .8, 1.3, { surface: 'wood', yaw: .3 }); box('drums', 11.8, 40.2, .75, .6, 1); box('lashbin', -12, 43.6, .5, 1.2, 1.1);
for (const z of [36, 18]) for (const x of [-13.2, -4.8, 4.8, 13.2]) steel('lashPost', x, z, .22, .35, 5.4); // lashing bridges, walkway overhead (looks only)
box('lashbin', -8, 33.4, 1.2, .5, 1.1); box('crate', -9.6, 27, .8, .8, 1.3, { surface: 'wood' }); box('vent', -7.6, 22.4, .6, .6, 1.5); box('lashbin', 5.2, 30.4, 1.2, .5, 1.1); box('pallets', 4.4, 23.6, .65, .65, 1.3, { surface: 'wood' }); box('drums', 12.2, 21.4, .75, .6, 1);
box('hatch', -6.4, 9.6, 4.2, 3.6, 1.15); box('hatch', 5.4, 11, 2.6, 2.6, 1.15); box('craneBase', 10.8, 5, 1.2, 1.2, 11); box('lashbin', -.6, 13.4, .5, 1.2, 1.1); box('vent', -1, 4.4, .6, .6, 1.5); box('crate', 3.8, 3.6, .8, .8, 1.3, { surface: 'wood', yaw: .3 }); box('vent', -11.6, 1.6, .6, .6, 1.5);
cab('deck', 0, -6.4, 1);
// ---- B. cargo hold z -20.2..-76, 13 m high. Container cells with cross lanes.
cab('hold', 0, -22.2, -1); wallX('holdWall', -20.2, -14, 14, 13); wallZ('holdWall', -13.9, -76, -20.2, 13); wallZ('holdWall', 13.9, -76, -20.2, 13); roof('holdRoof', 0, -48, 14, 28, 13);
bay(-36, [[-11.7, 3], [-9.1, 4], [-3.9, 2], [-1.3, 3], [6.5, 4], [9.1, 3]]); bay(-57, [[-7.8, 3], [-5.2, 4], [2.6, 4], [5.2, 2], [11.7, 3]]);
box('crate', 4.4, -27.4, .8, .8, 1.3, { surface: 'wood', yaw: .2 }); box('lashbin', -6, -28, 1.2, .5, 1.1); box('drums', 1.6, -34, .75, .6, 1); box('crate', 2.4, -39.6, .8, .8, 1.3, { surface: 'wood' }); box('pallets', -6.4, -37, .65, .65, 1.3, { surface: 'wood' });
box('forklift', 9.6, -46.4, .75, 1.5, 2.1, { yaw: 1.1 }); box('barrier', -7, -46.6, 1.5, .3, 1.05, { surface: 'concrete' }); box('lashbin', 1.6, -46, 1.2, .5, 1.1); box('spool', -11.4, -47.6, .95, .6, 1.5, { surface: 'wood' }); box('crate', 5.6, -48.4, .8, .8, 1.3, { surface: 'wood', yaw: .4 });
box('lashbin', -1.4, -55, .5, 1.2, 1.1); box('drums', -11.6, -58, .75, .6, 1); box('crate', 8.3, -59.6, .8, .8, 1.3, { surface: 'wood' }); box('barrier', -4.4, -67.4, 1.5, .3, 1.05, { surface: 'concrete' }); box('barrier', 4.6, -68, 1.5, .3, 1.05, { surface: 'concrete' }); box('generator', -10.6, -70, 1, 1.8, 1.7); box('crate', 10.4, -71, .8, .8, 1.3, { surface: 'wood', yaw: .1 });
wallX('bulkhead', -76, -14, 14, 13, [[-1.1, 1.1]], 2.5, .25); doors.water = { kind: 'waterDoor', id: 'water', x: 0, z: -76, y: 1.25, hx: 1.1, hz: .12, hy: 1.25, yaw: 0, surface: 'metal' };
// ---- C. engine room z -76..-119, 10 m high. One huge engine down the middle, generators in the side aisles.
wallZ('engineWall', -13.9, -119, -76.2, 10); wallZ('engineWall', 13.9, -119, -76.2, 10); wallX('engineWall', -119, -14, 14, 10, [[-1.9, 1.9]], 3.2); roof('engineRoof', 0, -97.6, 14, 21.6, 10);
box('mainEngine', 0, -97, 2.8, 11, 6.2); for (const [x, z] of [[-9.2, -87], [-9.2, -98], [9.2, -92], [9.2, -104]]) box('genset', x, z, 1.2, 2.5, 2.1);
box('pumpset', -5, -80.6, 1.3, .6, 1.1); box('pumpset', 5.2, -81.4, 1.3, .6, 1.1); box('pumpset', 5.6, -98, .6, 1.3, 1.1); box('pumpset', -5.6, -92.6, .6, 1.3, 1.1); box('pumpset', -5.6, -104.4, .6, 1.3, 1.1); box('drums', 11.8, -98, .75, .6, 1); box('crate', -11.6, -92.6, .8, .8, 1.3, { surface: 'wood' }); box('locker', -13.2, -103, .4, 1.2, 2); box('locker', 13.2, -88, .4, 1.2, 2);
box('console', 6.4, -113.4, 1.6, .4, 1.1); box('console', -6.4, -113, 1.6, .4, 1.1); box('drums', -11.4, -114.6, .75, .6, 1); box('crate', 11.2, -114.6, .8, .8, 1.3, { surface: 'wood', yaw: .2 });
cab('engine', 0, -121, 1);
// ---- D. crew deck z -132..-166, 2.7 m ceilings: lobby, two corridors, six cabins, mess hall in the middle, lounge.
const H = 2.7; cab('crew', 0, -134, -1); wallX('crewWall', -136, -13.9, 13.9, H, [[-1.9, 1.9]], 3.2); wallZ('crewWall', -13.9, -166, -136, H); wallZ('crewWall', 13.9, -166, -136, H); roof('crewRoof', 0, -151, 14, 15.2, H);
for (const s of [1, -1]) { wallZ('crewWall', s * 7.4, -159, -141, H, [[-157, -155.6], [-150.8, -149.4], [-144.8, -143.4]], 2.15, .08); wallZ('crewWall', s * 4.8, -157.6, -142.4, H, [[-151.2, -148.8]], 2.15, .08); wallX('crewWall', -141, s > 0 ? 7.4 : -13.8, s > 0 ? 13.8 : -7.4, H, [], 2.15, .08); wallX('crewWall', -159, s > 0 ? 7.4 : -13.8, s > 0 ? 13.8 : -7.4, H, [], 2.15, .08); for (const z of [-147, -153]) wallX('crewWall', z, s > 0 ? 7.4 : -13.8, s > 0 ? 13.8 : -7.4, H, [], 2.15, .08);
  for (const z of [-144, -150, -156]) { box('bunk', s * 12.7, z - 2, 1.05, .5, 1.9); box('desk', s * 13.2, z + 1.4, .5, .9, .95, { surface: 'wood' }); box('locker', s * 8.4, z - 2.5, .8, .35, 2, { nocover: true }); } }
wallX('crewWall', -142.4, -4.8, 4.8, H, [[-1.2, 1.2]], 2.15, .08); wallX('crewWall', -157.6, -4.8, 4.8, H, [[-1.2, 1.2]], 2.15, .08);
box('table', -2.6, -147, .55, 1.5, .95, { surface: 'wood' }); box('table', 2.6, -147, .55, 1.5, .95, { surface: 'wood' }); box('table', -2.6, -153, .55, 1.5, .95, { surface: 'wood' }); box('counter', 2.4, -153.8, 1.5, .4, 1.1);
box('counter', -9.6, -138.4, 1.7, .4, 1.1); box('locker', 9, -136.7, 1.6, .4, 2); box('crate', 5.6, -139, .8, .8, 1.3, { surface: 'wood' }); box('sofa', -8.6, -162.4, 1.6, .55, .95, { surface: 'wood' }); box('sofa', 8.8, -162.8, 1.6, .55, .95, { surface: 'wood' }); box('table', -3.4, -162, 1.2, .55, .95, { surface: 'wood' });
// ---- E. bridge z -166..-186, 3.4 m ceiling. Glass on three sides.
wallX('bridgeWall', -166, -13.9, 13.9, 3.4, [[-1.2, 1.2]], 2.4); roof('bridgeRoof', 0, -176, 14, 10.2, 3.4);
for (const s of [1, -1]) { steel('bridgeWall', s * 13.9, -176, .12, 10, 1, { part: 'sill' }); steel('bridgeGlass', s * 13.9, -176, .06, 10, 2.4, { y0: 1, see: true }); steel('bridgeWall', s * 9.4, -176.2, .22, .22, 3.4, { part: 'pillar' }); } steel('bridgeWall', 0, -186, 13.9, .12, 1, { part: 'sill' }); steel('bridgeGlass', 0, -186, 13.9, .06, 2.4, { y0: 1, see: true });
box('helm', 0, -182.4, 3, .5, 1.15); box('navdesk', -7.4, -181.6, 1.7, .5, 1.15); box('navdesk', 7.4, -181.6, 1.7, .5, 1.15); box('charttable', -5.4, -173.4, 1.5, .8, 1.0); box('charttable', 5.4, -173.4, 1.5, .8, 1.0); box('rackIT', -11.8, -168.4, 1.4, .5, 2.2); box('rackIT', 11.8, -168.4, 1.4, .5, 2.2); box('captchair', 0, -178.2, .5, .5, 1.25);

export const layout = {
  id: 2, name: 'Halvorsen Meridian', mission: 'Dead Reckoning', boxes, covers: coversOf(boxes), doors,
  bounds: { x0: -14, x1: 14, z0: -186, z1: 62.2 }, start: { p: [11, 0, 58.6], yaw: 50 }, navSeeds: [[0, -26], [0, -80], [0, -138], [0, -170]],
  // rides: walk in, door shuts behind you, dz moves you to the twin cab
  lifts: { down: { from: 'deck', to: 'hold', x: 0, z: -6.4, dz: -15.8 }, up: { from: 'engine', to: 'crew', x: 0, z: -121, dz: -13 } },
  zones: [{ id: 'deck', x0: -14, x1: 14, z0: -14, z1: 63 }, { id: 'hold', x0: -14, x1: 14, z0: -76, z1: -14, indoor: true }, { id: 'engine', x0: -14, x1: 14, z0: -127, z1: -76, indoor: true }, { id: 'crew', x0: -14, x1: 14, z0: -166, z1: -127, indoor: true }, { id: 'bridge', x0: -14, x1: 14, z0: -187, z1: -166, indoor: true }],
  menuCam: [-3, 2.1, 56, 8], waterY: -9,
  // first draft: the lighting module owns the final list. zone = which part of the ship it belongs to
  lights: [
    { id: 'dkStern', zone: 'deck', type: 'flood', p: [-12.6, 8, 52], t: [-2, 0, 54], color: '#ffb066', key: true }, { id: 'dkBridge1', zone: 'deck', type: 'flood', p: [-4.8, 6.4, 36], t: [-3, 0, 46], color: '#e4f0ff', key: true }, { id: 'dkBridge2', zone: 'deck', type: 'flood', p: [4.8, 6.4, 18.2], t: [5, 0, 28], color: '#ffd0a0', key: true }, { id: 'dkCrane', zone: 'deck', type: 'flood', p: [10.8, 10.6, 3.4], t: [0, 0, 11], color: '#e4f0ff', key: true }, { id: 'dkLift', zone: 'deck', type: 'wall', p: [2.6, 3.6, -4.2], t: [1, 0, 2], color: '#ffb066' },
    { id: 'hdA', zone: 'hold', type: 'flood', p: [0, 11.6, -30], t: [0, 0, -33], color: '#d8ecff', key: true }, { id: 'hdB', zone: 'hold', type: 'flood', p: [-3, 11.6, -47], t: [0, 0, -46], color: '#ffb066', key: true }, { id: 'hdC', zone: 'hold', type: 'flood', p: [2, 11.6, -68], t: [0, 0, -69], color: '#d8ecff', key: true }, { id: 'hdDoor', zone: 'hold', type: 'beacon', p: [1.8, 3, -75.4], color: '#ff9a1a' },
    { id: 'enA', zone: 'engine', type: 'flood', p: [-8, 9, -82], t: [-6, 0, -88], color: '#ffb066', key: true }, { id: 'enB', zone: 'engine', type: 'flood', p: [8, 9, -97], t: [7, 0, -99], color: '#ff8a3a', key: true }, { id: 'enC', zone: 'engine', type: 'flood', p: [-7, 9, -108], t: [-6, 0, -106], color: '#ffb066', key: true }, { id: 'enLift', zone: 'engine', type: 'strip', p: [0, 4, -117.6], t: [0, 0, -115], color: '#cfe6ff' },
    { id: 'crLobby', zone: 'crew', type: 'strip', p: [0, 2.6, -138.6], t: [0, 0, -138.6], color: '#fff2e0' }, { id: 'crW', zone: 'crew', type: 'strip', p: [-6.1, 2.6, -149], t: [-6.1, 0, -149], color: '#fff2e0' }, { id: 'crE', zone: 'crew', type: 'strip', p: [6.1, 2.6, -149], t: [6.1, 0, -149], color: '#fff2e0', flicker: true }, { id: 'crMess', zone: 'crew', type: 'strip', p: [0, 2.6, -150], t: [0, 0, -150], color: '#ffe2b8' }, { id: 'crLounge', zone: 'crew', type: 'strip', p: [0, 2.6, -162], t: [0, 0, -162], color: '#ffe2b8' },
    { id: 'brA', zone: 'bridge', type: 'strip', p: [-5, 3.3, -174], t: [-5, 0, -174], color: '#9fd8ff' }, { id: 'brB', zone: 'bridge', type: 'strip', p: [5, 3.3, -174], t: [5, 0, -174], color: '#9fd8ff' },
  ],
  objectives: { liftDown: { p: [0, 0, -6.4], r: 1.3 }, door: { p: [0, 0, -74.8], r: 1.5 }, valves: [{ p: [-12.4, 0, -108], r: 1.5 }, { p: [12.4, 0, -84], r: 1.5 }], liftUp: { p: [0, 0, -121], r: 1.3 }, bridge: { p: [0, 0, -168], r: 2 }, helm: { p: [0, 0, -181], r: 1.5 }, armoury: { p: [5.6, 0, -25], r: 1.4 } },
  // [x, z, yawDeg, path?, kind?]
  squads: {
    deck1: { patrol: [[-2.6, 44, 0, [[-2.6, 44], [-2.6, 39]]], [10, 42, 0, [[10, 42], [10, 37]]], [-12, 38, 0, [[-12, 38], [-12, 49]]]] }, deck2: { alert: [[-9, 20, 180], [5, 20, 180], [12, 17, 180], [-12, 24, 180]] }, deck3: { alert: [[-11, 4, 180], [2, 1, 180], [8, 1, 180], [-4, -2, 180]] },
    hold1: { guard: [[-6.4, -40, 180], [2.6, -43, 180], [11.8, -41, 180], [-9.6, -45, 180]] }, hold2: { alert: [[-11, -65, 180], [-1.4, -64, 180], [8.6, -64, 180]] }, holdWave: { alert: [[-12, -51, 0], [-1.4, -49, 0], [9, -50, 0], [12, -44, 0]] },
    eng1: { guard: [[-6, -88, 180], [6, -86, 180], [11.6, -96, 180], [-11.8, -98, 180]] }, eng2: { alert: [[-6.6, -112, 180], [0, -111, 180, , 'heavy'], [6.8, -110, 180]] }, eng3: { alert: [[-10, -80, 0], [10, -79, 0], [0, -83, 0]] },
    crew1: { guard: [[-6.1, -147, 180], [6.1, -152, 180], [0, -150, 180], [-10, -144, 270]] }, crew2: { alert: [[10, -156, 90], [-10, -156, 270], [0, -162, 180], [6, -163, 180]] },
    bridge1: { guard: [[0, -176, 180, , 'heavy'], [-9, -178, 180], [9, -178, 180], [-3, -184, 180]] }, bw1: { alert: [[-6, -160.6, 0], [6, -160.6, 0], [0, -158.8, 0]] }, bw2: { alert: [[-10.6, -161, 0], [10.6, -161, 0], [0, -155, 0, , 'heavy']] },
  },
};
