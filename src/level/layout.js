// THE MAP. Single source of truth for gameplay geometry: colliders, cover, spawns, objectives, light anchors.
// Metres. +Y up. Player starts at z=+50 and fights north (toward -Z) to the quay at z=-50. x: west(-) east(+).
import { makeKit, coversOf } from './kit.js';
const { boxes, box, cont, cont20 } = makeKit();

// ---- perimeter ----
// the wall to the rail yard has two gaps: z 2..9 and z -27..-20
box('wall', -30.3, 32, .3, 23, 4, { surface: 'concrete' }); box('wall', -30.3, -9, .3, 11, 4, { surface: 'concrete' }); box('wall', -30.3, -39, .3, 12, 4, { surface: 'concrete' }); box('wall', 30.3, 2, .3, 53, 4, { surface: 'concrete' });
box('wall', 0, 54.3, 30, .3, 4, { surface: 'concrete' });
// ---- A. gatehouse z 54..36 ----
box('guardbooth', -5, 43, 1.6, 2, 3, { surface: 'metal' });
box('truck', 8, 44.5, 1.3, 5.6, 3.6, { yaw: .12 });
box('wallseg', -20, 37.5, 10, .25, 3.2, { surface: 'concrete' }); box('wallseg', 17.5, 37.5, 12.5, .25, 3.2, { surface: 'concrete' }); // gate opening x -10..5
box('barrier', -7.2, 38.6, 1.5, .3, 1.05, { surface: 'concrete', yaw: .1 }); box('barrier', 2.4, 36.2, 1.5, .3, 1.05, { surface: 'concrete', yaw: -.15 });
box('pallets', -13.5, 45, .65, .65, 1.2, { surface: 'wood' }); box('pallets', 1.5, 48.5, .65, .65, 1.2, { surface: 'wood', yaw: .3 });
cont20(-24, 47, 'z'); cont20(20, 49, 'x'); cont20(20, 49, 'x', 1);
// ---- B. canyon: blocks of stacks. columns x per block, rows z ----
const W = [-21, -18.4, -15.8], M = [-3.9, -1.3, 1.3], E = [11.7, 14.3, 16.9], R1 = 28.6, R2 = 11.8;
const H1 = { W: [2, 3, 3], M: [3, 2, 3], E: [3, 3, 2] }, H2 = { W: [3, 2, 2], M: [2, 3, 2], E: [2, 3, 3] };
for (const [k, X] of [['W', W], ['M', M], ['E', E]]) X.forEach((x, i) => { for (let l = 0; l < H1[k][i]; l++) cont(x, R1 + (l ? ((i * 7 + l * 3) % 3 - 1) * .18 : 0), 'z', l); for (let l = 0; l < H2[k][i]; l++) cont(x, R2 + (l ? ((i * 5 + l) % 3 - 1) * .2 : 0), 'z', l); });
// walk-through container (open both ends) bridging the cross gap between M blocks: x -7.4..4.8 at z 20.2
{ const x = -1.3, z = 20.2; box('openWall', x, z - 1.17, 6.095, .05, 2.59, { part: 'side' }); box('openWall', x, z + 1.17, 6.095, .05, 2.59, { part: 'side' }); box('openRoof', x, z, 6.095, 1.22, .1, { y0: 2.49 }); cont(x + .3, z, 'x', 1); }
// lane dressing / cover
box('barrier', -10.6, 31, 1.5, .3, 1.05, { surface: 'concrete' }); box('barrier', -8.2, 24.6, 1.5, .3, 1.05, { surface: 'concrete', yaw: .2 });
box('crate', -12.6, 19.4, .8, .8, 1.3, { surface: 'wood', yaw: .25 }); box('drums', -7.0, 13.6, .75, .6, 1.0, {}); box('barrier', -10.4, 8.2, 1.5, .3, 1.05, { surface: 'concrete' });
box('pallets', 4.6, 30, .65, .65, 1.35, { surface: 'wood' }); box('crate', 8.8, 25.2, .8, .8, 1.3, { surface: 'wood', yaw: -.2 }); box('barrier', 7, 15.6, 1.5, .3, 1.05, { surface: 'concrete', yaw: -.12 }); box('drums', 9.6, 9, .75, .6, 1.0, {});
box('forklift', -25.6, 21, .75, 1.5, 2.1, { yaw: .5 }); box('crate', -28, 12, .8, .8, 1.3, { surface: 'wood' }); box('pallets', -24, 32, .65, .65, 1.3, { surface: 'wood' });
box('generator', 23, 26, 1, 1.8, 1.7, {}); box('crate', 27.6, 18, .8, .8, 1.3, { surface: 'wood', yaw: .1 }); cont20(26.5, 8, 'z'); box('barrier', 22, 13.5, 1.5, .3, 1.05, { surface: 'concrete', yaw: .3 });
// ---- C. crane plaza z 4..-28. RTG crane straddles x -14..10 ----
for (const [x, z] of [[-15, -4], [-15, -16], [9.6, -4], [9.6, -16]]) box('craneLeg', x, z, .55, .7, 14);
box('craneSill', -15, -10, .4, 5.3, .9, { y0: .25 }); box('craneSill', 9.6, -10, .4, 5.3, .9, { y0: .25 });
box('hutWall', -2.7, -11.2, 2, .1, 2.9, { part: 'back' }); box('hutWall', -4.6, -9.4, .1, 1.9, 2.9, { part: 'west' }); box('hutWall', -.8, -9.4, .1, 1.9, 1.05, { part: 'eastLow' }); box('hutGlass', -.8, -9.4, .06, 1.9, 1.3, { y0: 1.05, see: true, part: 'eastGlass' });
box('hutWall', -4.05, -7.5, .65, .1, 2.9, { part: 'frontL' }); box('hutWall', -1.35, -7.5, .65, .1, 2.9, { part: 'frontR' }); box('hutRoof', -2.7, -9.35, 2.1, 2.05, .2, { y0: 2.9 }); // door x -3.4..-2.0 facing +z
box('console', -2.7, -10.7, 1.3, .35, 1.05, {});
box('flatbed', 3.2, -14.5, 1.3, 4.2, 1.25, { yaw: 0 }); // the crane lowers a container on to this
box('barrier', -8.5, -1.2, 1.5, .3, 1.05, { surface: 'concrete' }); box('barrier', 3.4, -2.2, 1.5, .3, 1.05, { surface: 'concrete', yaw: .15 }); box('barrier', -9.6, -8.8, .3, 1.5, 1.05, { surface: 'concrete' });
box('crate', 6.4, -7, .8, .8, 1.3, { surface: 'wood', yaw: .4 }); box('spool', -8, -19.6, .95, .6, 1.5, { surface: 'wood', yaw: .3 }); box('barrier', -2.5, -20.5, 1.5, .3, 1.05, { surface: 'concrete' }); box('drums', 5.6, -22, .75, .6, 1.0, {});
cont20(-22, -3, 'x'); cont20(-22.6, -14, 'z'); cont20(-22.6, -14, 'z', 1); box('crate', -18.6, -20, .8, .8, 1.3, { surface: 'wood' }); box('barrier', -18, -9.5, 1.5, .3, 1.05, { surface: 'concrete', yaw: -.3 });
// warehouse x 16..30, z -26..-2. doors: west (z -12..-7), south (x 21..25), north (x 20..24)
const wh = (x, z, hx, hz, h = 7, o = {}) => box('warehouse', x, z, hx, hz, h, { surface: 'metal', ...o });
wh(16, -4.5, .15, 2.5); wh(16, -19, .15, 7); wh(16, -9.5, .15, 2.5, 3, { y0: 4, part: 'lintel' });
wh(18.5, -2, 2.5, .15); wh(27.5, -2, 2.5, .15); wh(23, -2, 2, .15, 3, { y0: 4, part: 'lintel' });
wh(18, -26, 2, .15); wh(27, -26, 3, .15); wh(22, -26, 2, .15, 3, { y0: 4, part: 'lintel' }); wh(23, -14, 7, 12, .2, { y0: 7, part: 'roof' });
box('rack', 27.8, -9, .6, 3.6, 4.4, {}); box('rack', 27.8, -19, .6, 3.6, 4.4, {}); box('crate', 20.4, -14.4, .8, .8, 1.3, { surface: 'wood' }); box('crate', 20.6, -16.2, .8, .8, 1.3, { surface: 'wood', yaw: .2 }); box('pallets', 23.4, -8, .65, .65, 1.35, { surface: 'wood' }); box('forklift', 23.5, -20.5, .75, 1.5, 2.1, { yaw: -.6 });
// ---- D. quay z -28..-50. ship moored alongside z<-52 ----
box('quayRail', -14, -49.8, 16, .1, 1.1, { see: true }); box('quayRail', 23, -49.8, 7, .1, 1.1, { see: true }); // gangway gap x 2..16
for (const x of [-20, -8, 4, 18, 27]) box('bollard', x, -48.4, .35, .35, .75);
box('mast', -14, -29.35, .3, .3, 9);
cont(-20, -36, 'x'); cont(-20, -36, 'x', 1); cont20(-24, -43, 'z'); cont20(17, -34, 'x'); cont20(17, -34, 'x', 1); cont20(25, -40, 'z');
box('barrier', -9.4, -33, 1.5, .3, 1.05, { surface: 'concrete', yaw: .2 }); box('barrier', 1.6, -31.5, 1.5, .3, 1.05, { surface: 'concrete' }); box('crate', 7.6, -36, .8, .8, 1.3, { surface: 'wood', yaw: .3 }); box('spool', -4.4, -38.4, .95, .6, 1.5, { surface: 'wood' }); box('barrier', 11.4, -41, 1.5, .3, 1.05, { surface: 'concrete', yaw: -.2 }); box('drums', -13, -42, .75, .6, 1.0, {}); box('winch', -1.5, -45, 1.1, .8, 1.3, {}); box('crate', 4.6, -43.6, .8, .8, 1.3, { surface: 'wood' });

// ---- E. rail yard x -66..-30, z 39..-50. Three tracks run north-south at x -40, -46.5 and -53. The substation in the north-west corner feeds the crane.
box('wall', -66.3, -5.5, .3, 45, 4, { surface: 'concrete' }); box('wall', -48.3, 39.3, 18, .3, 4, { surface: 'concrete' }); box('quayRail', -48, -49.8, 18, .1, 1.1, { see: true });
const wagon = (kind, x, z, h, hz = 6.5, o = {}) => box(kind, x, z, 1.4, hz, h, o);
wagon('boxcar', -40, 24, 3.9); wagon('boxcar', -40, -8, 3.9); wagon('tankcar', -40, -24, 3.7);
wagon('flatcar', -46.5, 28, 1.2); wagon('boxcar', -46.5, 11, 3.9); wagon('loco', -46.5, -6, 4.1, 8); wagon('flatcar', -46.5, -24.5, 1.2, 6);
wagon('tankcar', -53, 23, 3.7); wagon('boxcar', -53, 4, 3.9); wagon('flatcar', -53, -12, 1.2);
for (const x of [-40, -46.5, -53]) box('buffer', x, -35.5, 1.2, .45, 1.15, {});
// loco shed x -65.5..-57, z 12..33: open at both ends, side door on the east at z 20..24
const shed = (x, z, hx, hz, h = 6.5, o = {}) => box('shed', x, z, hx, hz, h, { surface: 'metal', nocover: true, ...o });
shed(-57, 16, .15, 4); shed(-57, 28.5, .15, 4.5); shed(-57, 22, .15, 2, 2.9, { y0: 3.6, part: 'lintel' }); shed(-65.6, 22.5, .15, 10.5); shed(-61.3, 22.5, 4.3, 10.5, .2, { y0: 6.5, part: 'roof' });
shed(-64.2, 12, 1.4, .15); shed(-58.2, 12, 1.2, .15); shed(-64.2, 33, 1.4, .15); shed(-58.2, 33, 1.2, .15); shed(-61.1, 12, 1.7, .15, 2.4, { y0: 4.1, part: 'lintel' }); shed(-61.1, 33, 1.7, .15, 2.4, { y0: 4.1, part: 'lintel' });
box('workbench', -64.6, 26, .5, 2, 1.0, {}); box('wheelset', -60, 17, .75, 1.3, 1.1, {}); box('crate', -59, 29.5, .8, .8, 1.3, { surface: 'wood', yaw: .2 }); box('drums', -63.6, 15.5, .75, .6, 1, {});
// dressing and cover
box('signalbox', -34.4, 17, 1.5, 2.2, 3.1, {}); box('sleepers', -34.6, 27, .8, 1.4, 1.1, { surface: 'wood' }); box('sleepers', -43.3, 2.2, 1.4, .8, 1.1, { surface: 'wood', yaw: .15 }); box('sleepers', -57.5, -4, 1.4, .8, 1.1, { surface: 'wood', yaw: -.2 });
box('barrier', -35, 1.2, 1.5, .3, 1.05, { surface: 'concrete', yaw: .5 }); box('barrier', -34.6, -14, 1.5, .3, 1.05, { surface: 'concrete' }); box('barrier', -43.2, -19, .3, 1.5, 1.05, { surface: 'concrete' }); box('barrier', -49.8, -19.5, 1.2, .3, 1.05, { surface: 'concrete' });
box('spool', -49.7, 18, .95, .6, 1.5, { surface: 'wood', yaw: .6 }); box('crate', -36, -24, .8, .8, 1.3, { surface: 'wood', yaw: .3 }); box('pallets', -49.8, 33, .65, .65, 1.3, { surface: 'wood' }); box('drums', -56.6, -20.5, .75, .6, 1, {}); box('generator', -61.5, 4, 1, 1.8, 1.7, {});
cont20(-62, -14, 'z'); cont20(-35, -40, 'x'); cont20(-35, -40, 'x', 1); box('barrier', -43, -40.5, 1.5, .3, 1.05, { surface: 'concrete', yaw: .2 }); box('crate', -47.6, -43, .8, .8, 1.3, { surface: 'wood' });
// substation x -65..-53, z -46..-28: mesh fence with openings on the east (z -36..-32) and south (x -61..-57)
box('fence', -53, -30, .06, 2, 2.6, { see: true }); box('fence', -53, -41, .06, 5, 2.6, { see: true }); box('fence', -55, -28, 2, .06, 2.6, { see: true }); box('fence', -63, -28, 2, .06, 2.6, { see: true }); box('fence', -59, -46, 6, .06, 2.6, { see: true });
box('transformer', -62.4, -33, 1.3, 1.7, 2.7, {}); box('transformer', -56.4, -42.4, 1.7, 1.3, 2.7, {}); box('switchgear', -60, -40.6, 1.7, .45, 2.1, {}); box('barrier', -57, -32.4, 1.5, .3, 1.05, { surface: 'concrete' });

const covers = coversOf(boxes);
export const layout = {
  id: 1, name: 'Terminal 9', mission: 'Low Water',
  boxes, covers, bounds: { x0: -66, x1: 30, z0: -49.7, z1: 54 },
  start: { p: [-3, 0, 51], yaw: 0 }, crane: { x0: -15, x1: 9.6, z: -10, halfSpan: 6, height: 14, load: { from: [-2.7, 9.5, -17.5], to: [3.2, 1.25, -14.5] } },
  waterY: -2.2, ship: { x: 4, z: -63, len: 90, beam: 20, deckY: 5, gangway: { x: 9, z0: -49.6, z1: -53, y1: 1.6 } },
  // Strength, cone and range per type or id: src/render/lightdefs.js. power: off (dim = share left) until setPower. axis/len: direction and length of a tube.
  // colours: linear-ish hex. type: flood (tall mast LED/sodium spot), wall (caged lamp), strip (tube), beacon (rotating amber), sign, fire
  lights: [
    { id: 'gateFlood', type: 'flood', p: [-12, 9, 38], t: [-3, 0, 45], color: '#ffb066', key: true }, { id: 'booth', type: 'strip', p: [-5, 2.7, 43], t: [-5, 0, 43], color: '#cfe6ff' },
    { id: 'canyonW', type: 'flood', p: [-13.4, 8.4, 20.5], t: [-9, 0, 28], color: '#ff9a4a', key: true }, { id: 'canyonE', type: 'flood', p: [10.3, 8.4, 20.5], t: [6.5, 0, 13], color: '#bfe0ff', key: true },
    { id: 'farW', type: 'wall', p: [-29.8, 3.4, 15], t: [-26, 0, 15], color: '#ffb066' }, { id: 'farE', type: 'wall', p: [29.8, 3.4, 20], t: [26, 0, 20], color: '#ffb066' },
    { id: 'craneA', type: 'flood', p: [-6, 13.6, -4.5], t: [-6, 0, -9], color: '#d8ecff', key: true }, { id: 'craneB', type: 'flood', p: [4, 13.6, -15.5], t: [3, 0, -13], color: '#d8ecff', key: true, power: true }, { id: 'hut', type: 'strip', p: [-2.7, 2.8, -9.4], t: [-2.7, 0, -9.4], color: '#9fffd0', power: true, dim: .45 },
    { id: 'whDoor', type: 'wall', p: [15.7, 4.6, -9.5], t: [12, 0, -9.5], color: '#ffb066' }, { id: 'whA', type: 'strip', p: [22, 6.6, -9], t: [22, 0, -9], color: '#e8f4ff', axis: 'z', len: 1.9 }, { id: 'whB', type: 'strip', p: [22, 6.6, -19], t: [22, 0, -19], color: '#e8f4ff', flicker: true, axis: 'z', len: 1.9 },
    { id: 'quayW', type: 'flood', p: [-14, 9, -30], t: [-10, 0, -40], color: '#ff9a4a', key: true }, { id: 'shipFlood', type: 'flood', p: [14, 13, -54], t: [6, 0, -40], color: '#e4f0ff', key: true }, { id: 'beacon', type: 'beacon', p: [8.9, 3, -4], color: '#ff9a1a' },
    { id: 'laneE', type: 'wall', p: [10.3, 3.3, 31.5], t: [6, 0, 30.5], color: '#ffb066' },
    { id: 'gateE', type: 'wall', p: [16.8, 4.6, 49], t: [8, 0, 44], color: '#ffb066' }, { id: 'hullW', type: 'wall', p: [-9, 4.2, -49.3], t: [-9, 2, -53], color: '#d8ecff' }, { id: 'hullE', type: 'wall', p: [18, 4.2, -49.3], t: [18, 2, -53], color: '#d8ecff' },
    { id: 'tunnelWork', type: 'work', p: [-12.2, 1.75, 19.9], t: [-1.3, 1.0, 20.2], color: '#ffb066', key: true }, // work lamp on the crate, shining through the walk-through container
    { id: 'canyonWork', type: 'work', p: [-11.7, 2.7, 20.3], t: [-9, 0, 31.5], color: '#ffd2a0', key: true }, // second head on the same crate, low and facing the approach: long body shadows
    // rail yard. power: comes on with the substation (level.setPower), dim emergency glow before that
    { id: 'railS', type: 'flood', p: [-43.2, 10, 34], t: [-43, 0, 22], color: '#ffb066', key: true }, { id: 'railMid', type: 'flood', p: [-49.8, 10, -1], t: [-44, 0, 6], color: '#ffd9a8', key: true, power: true }, { id: 'railN', type: 'flood', p: [-49.5, 10, -32], t: [-46, 0, -22], color: '#d8ecff', key: true, power: true },
    { id: 'railLoco', type: 'work', p: [-46.5, 2.7, -14.25], t: [-46, .4, -27], color: '#ffe2b8', key: true }, // headlamp of the locomotive, straight up the middle track
    { id: 'gapS', type: 'wall', p: [-30.75, 3.4, 10.6], t: [-35, 0, 9], color: '#ffb066' }, { id: 'gapN', type: 'wall', p: [-30.75, 3.4, -18.9], t: [-35, 0, -20], color: '#ffb066' }, { id: 'shedE', type: 'wall', p: [-56.7, 4.6, 18.6], t: [-52, 0, 18.6], color: '#ffb066' }, { id: 'substE', type: 'wall', p: [-60.95, 2.35, -33], t: [-57, 0, -33], color: '#ffb066' }, { id: 'railEnd', type: 'wall', p: [-38.2, 3.7, -40], t: [-42, 0, -40], color: '#ffb066' },
    { id: 'shedIn', type: 'strip', p: [-61.2, 5.9, 22], t: [-61.2, 0, 22], color: '#e8f4ff', axis: 'z', len: 2.4 }, { id: 'subst', type: 'wall', p: [-60, 3.4, -41.1], t: [-60, 0, -36], color: '#ff5a3a' }, { id: 'signal', type: 'sign', p: [-34.4, 2.6, 14.7], t: [-34.4, 2.6, 8], color: '#35d6ff', w: 2.2, h: .6 },
    { id: 'signGate', type: 'sign', p: [-14, 2.5, 37.15], t: [-14, 2.5, 30], color: '#ff4a30', w: 2.4, h: .7 }, { id: 'signLane', type: 'sign', p: [-14.5, 3.6, 28.6], t: [-9, 3.6, 28.6], color: '#35d6ff', w: 2.6, h: .8 },
    { id: 'signPlaza', type: 'sign', p: [15.75, 5.6, -16], t: [8, 5.6, -16], color: '#35d6ff', w: 5, h: 1.1 }, { id: 'signQuay', type: 'sign', p: [16.9, 3.9, -35.35], t: [16.9, 3.9, -44], color: '#ff4a30', w: 3, h: .8 },
  ],
  zones: [{ id: 'yard', x0: -66, x1: 30, z0: -50, z1: 54 }], menuCam: [-9.4, 2.1, 37, 9],
  objectives: { power: { p: [-60, 0, -39.3], r: 1.6 }, hut: { p: [-2.7, 0, -9.6], r: 1.7 }, extract: { p: [9, 0, -48.2], r: 2.2 } },
  // spawns per squad: [x,z,yawDeg,role?]. Enemies are placed out of the player's sight or as patrols.
  squads: {
    gate: { patrol: [[-9, 27, 0, [[-9, 27], [-10, 20]]], [-11.6, 21, 0, [[-11.6, 21], [-12, 10]]], [6.5, 26, 0, [[6.5, 26], [6.5, 12]]]] },
    canyon: { alert: [[-9, 6, 0], [7, 5, 0], [-26, 8, 0], [22, 17, 0]] },
    plaza: { guard: [[-10, -6, 0], [3, -5, 0], [-3, -14, 0], [12, -9, 0]] },
    rail1: { guard: [[-36, -2, 90], [-43.4, 14, 90], [-43.2, -11, 90], [-50, 8, 90]] }, rail2: { alert: [[-56, 8, 270], [-61, 14, 270], [-50, -28, 0], [-43, -29, 0]] }, sub: { guard: [[-57.5, -30.5, 0], [-55, -36, 270], [-63, -43, 180]] },
    back1: { alert: [[-44, -44, 0], [-34, -31, 0], [-36, 30, 180]] }, back2: { alert: [[-10, -4, 90], [3, -5, 90], [-20, 1, 90]] },
    wave1: { alert: [[-26, -25, 180], [-22, -26, 180], [22, -29, 180]] }, wave2: { alert: [[23, -23, 180], [24, 2, 180], [-27, 1, 90], [0, -30, 180]] }, wave3: { alert: [[-26, -26, 180], [8, -30, 180], [22, -28, 180], [-9, -30, 180]] },
    quay: { guard: [[-6, -41, 180], [6, -40, 180], [14, -45, 180], [-14, -46, 180], [21, -44, 180]] },
  },
};
