import * as THREE from 'three';
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = t => { t = clamp(t); return t * t * (3 - 2 * t); };
export const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export const rnd = (a = 1, b) => b === undefined ? (Math.random() * 2 - 1) * a : a + Math.random() * (b - a);

// Damped spring on n channels. k stiffness, c damping. Fixed substeps keep it identical at any frame rate.
export class Spring {
  constructor(n, k, c) { this.x = new Float64Array(n); this.v = new Float64Array(n); this.to = new Float64Array(n); this.k = k; this.c = c; this.acc = 0; }
  update(dt) {
    const { x, v, to, k, c } = this; const n = Math.max(1, Math.ceil(dt / 0.004)), h = dt / n;
    for (let s = 0; s < n; s++) for (let i = 0; i < x.length; i++) { v[i] += ((to[i] - x[i]) * k - v[i] * c) * h; x[i] += v[i] * h; }
  }
  kick(...a) { for (let i = 0; i < a.length; i++) this.v[i] += a[i]; }
  zero() { this.x.fill(0); this.v.fill(0); this.to.fill(0); }
}

// Keyed track: rows of [time, ...values, ease?]. ease shapes the approach INTO that key: 's' smooth (default), 'i' accelerating, 'o' settling, 'l' linear.
const E = { s: smooth, i: t => t * t, o: t => 1 - (1 - t) * (1 - t), l: t => t };
export function track(keys, t, out, n = out.length) {
  let i = 0; while (i < keys.length && keys[i][0] <= t) i++;
  if (i === 0 || i === keys.length) { const k = keys[i ? i - 1 : 0]; for (let j = 0; j < n; j++) out[j] = k[j + 1]; return out; }
  const a = keys[i - 1], b = keys[i], u = (E[b[n + 1]] || smooth)((t - a[0]) / (b[0] - a[0])); for (let j = 0; j < n; j++) out[j] = a[j + 1] + (b[j + 1] - a[j + 1]) * u; return out;
}
export const quatXYZ = (q, x, y, z, e = _e) => q.setFromEuler(e.set(x, y, z, 'YXZ'));
const _e = new THREE.Euler();
