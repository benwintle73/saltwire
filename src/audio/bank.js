// Sound bank: fetches the sprite sheets listed in manifest.json, decodes them and cuts them into AudioBuffers.
// Decoding uses an OfflineAudioContext, so it can run on the loading screen before any user gesture.
// mp3 encoder delay differs per browser, so every mp3 sheet carries a click at a known time and cuts are made relative to it.
const ORDER = ['guns', 'feedback', 'handling', 'enemy', 'impacts', 'moves', 'ui', 'tails', 'ir', 'barks', 'beds1', 'beds2', 'mus_drone', 'machines', 'stings', 'world', 'drips', 'mus_pulse', 'mus_perc', 'mus_bass', 'mus_high'];
const nap = () => new Promise(r => setTimeout(r));
export class Bank {
  constructor(base, sr) { this.sr = sr; this.base = base; this.snd = new Map(); this.failed = []; this.ready = null; this.onsheet = null; }
  load() { return this.ready ||= this._load().catch(e => { console.warn('audio bank unavailable:', e.message); }); }
  get(name) { return this.snd.get(name); }
  async _load() {
    const Off = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!Off) throw new Error('no Web Audio');
    const r = await fetch(this.base + 'manifest.json'); if (!r.ok) throw new Error('manifest ' + r.status); const man = this.man = await r.json(), dec = new Off(1, 1, this.sr || man.sr);
    const names = ORDER.filter(n => man.sheets[n]).concat(Object.keys(man.sheets).filter(n => !ORDER.includes(n)));
    const files = names.map(n => fetch(this.base + man.sheets[n].file).then(q => q.ok ? q.arrayBuffer() : Promise.reject(new Error(String(q.status)))).catch(e => e));  // download in parallel, decode in priority order
    for (let i = 0; i < names.length; i++) {
      const n = names[i], sh = man.sheets[n]; try { const ab = await files[i]; if (ab instanceof Error) throw ab; this.cut(await dec.decodeAudioData(ab), sh, man); this.onsheet?.(n); } catch (e) { this.failed.push(n); console.warn('audio sheet failed:', n, e.message); }
      await nap();
    }
    return this;
  }
  cut(src, sh, man) {
    const sr = src.sampleRate, ch = Array.from({ length: src.numberOfChannels }, (_, c) => src.getChannelData(c)); let off = 0;
    if (sh.file.endsWith('.mp3')) { const a = ch[0], end = Math.min(a.length, sr * .32 | 0); let m = 0, at = 0; for (let i = 0; i < end; i++) { const v = Math.abs(a[i]); if (v > m) { m = v; at = i; } } off = at - Math.round(man.mark * sr); sh.offset = off; }
    for (const name in sh.s) this.snd.set(name, sh.s[name].map(([s, d, g]) => {
      const s0 = Math.max(0, Math.round(s * sr) + off), len = Math.min(Math.round(d * sr), ch[0].length - s0), b = new AudioBuffer({ length: len, numberOfChannels: ch.length, sampleRate: sr });
      ch.forEach((x, c) => { const y = x.slice(s0, s0 + len); if (sh.loop) { const X = Math.round(man.xf * sr); for (let i = 0; i < X; i++) { const k = i / X; y[len - X + i] = y[len - X + i] * (1 - k) + x[s0 - X + i] * k; } } b.copyToChannel(y, c); }); // loops: last 20 ms slides into the rendered pre-roll
      return { b, g };
    }));
  }
}
