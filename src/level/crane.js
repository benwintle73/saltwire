// RTG crane motion: trolley (x), hoist cart (z), spreader + crate (y), cables stretch between them.
import * as THREE from 'three';
const RAIL = 15.66, H20 = 2.59, ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export function createCrane(layout, parts, crate) {
  const g = new THREE.Group(), { from: F, to: T } = layout.crane.load, { trolley, hoist, spreader, cable } = parts; g.name = 'craneMoving'; g.add(trolley, hoist, spreader, cable, crate);
  let t = 0, sway = 0, time = 0;
  const pose = () => {
    const k = ss(.04, .50, t), x = F[0] + (T[0] - F[0]) * k, z = F[2] + (T[2] - F[2]) * ss(.10, .46, t), y = F[1] + (T[1] - F[1]) * ss(.38, .93, t), lift = ss(.95, 1, t) * 4.2, a = sway * (1 - ss(.7, .92, t)) * .05;
    const sx = x + Math.sin(time * .9) * a, sz = z + Math.sin(time * .7 + 1) * a * .6, top = y + H20 + lift;
    trolley.position.set(x, 0, 0); hoist.position.set(x, RAIL, z); crate.position.set(sx, y, sz); spreader.position.set(sx, top, sz);
    cable.position.set((x + sx) / 2, top + .85, z); cable.scale.set(1, RAIL + 1.3 - top - .85, 1); // both ends stay hidden inside spreader and drum
  };
  pose(); return { group: g, set(v) { t = Math.min(1, Math.max(0, v)); sway = t > .02 && t < .98 ? 1 : .35; pose(); }, update(dt) { time += dt; if (t < .95) pose(); } };
}
