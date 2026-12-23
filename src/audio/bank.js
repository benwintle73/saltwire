// Sound bank: fetches the sprite sheets listed in manifest.json, decodes them and cuts them into AudioBuffers.
// Decoding uses an OfflineAudioContext, so it can run on the loading screen before any user gesture.
// mp3 encoder delay differs per browser, so every mp3 sheet carries a click at a known time and cuts are made relative to it.
// Sheets marked lv:1 or lv:2 belong to one level and are only fetched there. `lo` is a 24 kHz copy for phones.
const ORDER = ['guns', 'guns2', 'feedback', 'handling', 'mk', 'enemy', 'heavy', 'impacts', 'moves', 'ui', 'tails', 'tails2', 'ir', 'ir2', 'barks', 'beds', 'beds1', 'beds3', 'machines2', 'beds2', 'mus_drone', 'mus2_drone', 'machines', 'machines1', 'shots1', 'shots2', 'stings', 'world', 'drips', 'mus_pulse', 'mus2_pulse', 'mus_perc', 'mus2_drive', 'mus_bass', 'mus_high', 'mus2_high', 'mus_rail', 'stings1', 'mus2_rise', 'mus2_sun', 'stings2', 'horn2', 'gulls'];
const FOLD = new Set(['world', 'beds2']); // phones: distant thunder, horns and far-off beds are kept in mono to halve their memory
const nap = () => new Promise(r => setTimeout(r));
export class Bank {
  constructor(base, sr, level = 1) { this.sr = sr; this.level = level; this.base = base; this.snd = new Map(); this.failed = []; this.ready = null; this.onsheet = null; }
  load() { return this.ready ||= this._load().catch(e => { console.warn('audio bank unavailable:', e.message); }); }
  get(name) { return this.snd.get(name); }
  async _load() {
    const Off = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!Off) throw new Error('no Web Audio');
    const r = await fetch(this.base + 'manifest.json'); if (!r.ok) throw new Error('manifest ' + r.status); const man = this.man = await r.json(), dec = new Off(1, 1, this.sr || man.sr);
    const here = Object.keys(man.sheets).filter(n => (man.sheets[n].lv || this.level) === this.level), names = ORDER.filter(n => here.includes(n)).concat(here.filter(n => !ORDER.includes(n))), url = e => this.base + (this.sr === 24000 && e.lo || e.file);
    const files = names.map(n => fetch(url(man.sheets[n])).then(q => q.ok ? q.arrayBuffer() : Promise.reject(new Error(String(q.status)))).catch(e => e));  // download in parallel, decode in priority order
    for (let i = 0; i < names.length; i++) {
      const n = names[i], sh = man.sheets[n]; try { const ab = await files[i]; if (ab instanceof Error) throw ab; this.cut(await dec.decodeAudioData(ab), sh, man); this.onsheet?.(n); } catch (e) { this.failed.push(n); console.warn('audio sheet failed:', n, e.message); }
      await nap();
    }
    return this;
  }
  cut(src, sh, man) {
    const sr = src.sampleRate, ch = Array.from({ length: src.numberOfChannels }, (_, c) => src.getChannelData(c)); let off = 0; const fold = this.sr === 24000 && ch.length === 2 && FOLD.has(sh.file.split('.')[0]);
    if (sh.file.endsWith('.mp3')) { const a = ch[0], end = Math.min(a.length, sr * .32 | 0); let m = 0, at = 0; for (let i = 0; i < end; i++) { const v = Math.abs(a[i]); if (v > m) { m = v; at = i; } } off = at - Math.round(man.mark * sr); sh.offset = off; }
    for (const name in sh.s) this.snd.set(name, sh.s[name].map(([s, d, g]) => {
      const s0 = Math.max(0, Math.round(s * sr) + off), len = Math.min(Math.round(d * sr), ch[0].length - s0), b = new AudioBuffer({ length: len, numberOfChannels: ch.length, sampleRate: sr });
      ch.forEach((x, c) => { const y = x.slice(s0, s0 + len); if (sh.loop) { const X = Math.round(man.xf * sr); for (let i = 0; i < X; i++) { const k = i / X; y[len - X + i] = y[len - X + i] * (1 - k) + x[s0 - X + i] * k; } } b.copyToChannel(y, c); }); if (fold) { const [l, r] = ch.map((x, c) => b.getChannelData(c)), m = new AudioBuffer({ length: len, numberOfChannels: 1, sampleRate: sr }), o = m.getChannelData(0); for (let i = 0; i < len; i++) o[i] = (l[i] + r[i]) * .707; return { b: m, g }; } // loops: last 20 ms slides into the rendered pre-roll
      return { b, g };
    }));
  }
}
