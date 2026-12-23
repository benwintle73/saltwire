// Quality tiers and the frame-time governor.
// lights: per-pixel cap | sh: shadow taps | dyn: dynamic shadow lights | rs: reflection scale (0 = analytic streaks) | maxPx: pixel budget before scaling
export const TIERS = {
  low:    { samples: 0, lights: 3, sh: 1, dyn: 1, wet: 0, refl: 0,   ao: 0, vol: 7,  volRes: .2,  rain: 1600, splash: 220,  lens: 0,  scale: .8, maxPx: 1280 * 720 },
  medium: { samples: 2, lights: 4, sh: 3, dyn: 1, wet: 1, refl: .35, ao: 0, vol: 10, volRes: .25, rain: 3200, splash: 550,  lens: .5, scale: 1,  maxPx: 1920 * 1080 },
  high:   { samples: 4, lights: 6, sh: 4, dyn: 2, wet: 1, refl: .5,  ao: 8, vol: 13, volRes: .25, rain: 5200, splash: 900,  lens: .5, scale: 1,  maxPx: 1920 * 1080 },
  ultra:  { samples: 4, lights: 8, sh: 7, dyn: 3, wet: 1, refl: .6,  ao: 13, vol: 20, volRes: .33, rain: 7000, splash: 1100, lens: .5, scale: 1, maxPx: 3840 * 2160 },
};
const ORDER = ['low', 'medium', 'high', 'ultra'], SCALES = [1, .9, .8, .7, .6];
// Measures GPU time with timer queries when the driver exposes them, otherwise the presented frame interval.
export class Governor {
  constructor(gl, apply, mobile) { this.base = mobile ? 'low' : 'high'; this.top = mobile ? 1 : 2; this.gl = gl; this.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2'); this.apply = apply; this.q = []; this.free = []; this.auto = false; this.tier = 'high'; this.si = 0; this.reset(); }
  reset() { this.gpu = 0; this.cpu = 0; this.n = 0; this.t = 0; this.good = 0; this.bad = 0; this.hold = 3; this.ceil = {}; }
  set(q) { this.auto = q === 'auto'; this.tier = this.auto ? this.base : TIERS[q] ? q : 'high'; this.si = 0; this.reset(); this.apply(this.tier, SCALES[0]); }
  begin() { if (!this.auto || !this.ext || this.live || this.q.length > 5) return; const q = this.free.pop() || this.gl.createQuery(); this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q); this.live = q; }
  end() { if (!this.live) return; this.gl.endQuery(this.ext.TIME_ELAPSED_EXT); this.q.push(this.live); this.live = null; }
  frame(raw) {
    if (!this.auto) return; const gl = this.gl;
    if (this.q.length && gl.getQueryParameter(this.q[0], gl.QUERY_RESULT_AVAILABLE)) { const q = this.q.shift(), ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; if (!gl.getParameter(this.ext.GPU_DISJOINT_EXT) && ms < 200) this.gpu = this.gpu ? this.gpu * .92 + ms * .08 : ms; this.free.push(q); }
    if (!(raw > .002 && raw < .2)) return; const ms = raw * 1000; this.cpu = this.cpu ? this.cpu * .95 + ms * .05 : ms; if (this.hold > 0) { this.hold -= raw; return; }
    // over: GPU above 15.2 ms, or (no timer) presented slower than ~56 fps. under: GPU below 9.5 ms; without a timer never climb back past a level that failed
    const gpu = this.gpu > 0, over = gpu ? this.gpu > 15.2 : this.cpu > 17.9, under = gpu ? this.gpu < 9.5 : this.cpu < 16.9; this.bad = over ? this.bad + raw : Math.max(0, this.bad - raw * .5); this.good = under ? this.good + raw : 0;
    if (this.bad > 1.2) this.step(-1); else if (this.good > (gpu ? 8 : 25)) this.step(1);
  }
  step(d) {
    let i = ORDER.indexOf(this.tier); const key = () => ORDER[i] + this.si; if (d < 0) { this.ceil[key()] = (this.ceil[key()] || 0) + 1; if (this.si < (i === 1 ? 4 : 3)) this.si++; else if (i > 0) { i--; this.si = 1; } else if (this.si < SCALES.length - 1) this.si++; else { this.hold = 4; this.bad = 0; return; } }
    else { const oi = i, os = this.si; if (this.si > 0) this.si--; else if (i < this.top) { i++; this.si = 2; } else { this.good = 0; return; } if (this.ceil[key()] >= 2) { i = oi; this.si = os; this.good = -60; return; } } // failed twice: stay below it
    this.tier = ORDER[i]; this.bad = this.good = 0; this.gpu = 0; this.cpu = 0; this.hold = d < 0 ? 1.5 : 3; this.apply(this.tier, SCALES[this.si]);
  }
}
