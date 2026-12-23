// Shared: renders the real engine through an OfflineAudioContext while stepping the game, returns 16-bit stereo wav.
import fs from 'fs';
export async function render(page, name, sec, setup, tick, arg) {
  const b64 = await page.evaluate(async ([sec, setup, tick, arg]) => {
    const G = __G, A = G.audio; await A.bank.load(); const ctx = new OfflineAudioContext(2, Math.round(sec * 48000), 48000); const S = {}; new Function('G', 'S', 'arg', setup)(G, S, arg);
    A.attach(ctx); A.on = true; A.heard = {}; A.count = {}; const f = new Function('G', 'S', 't', 'arg', tick), dt = 1 / 60, W = []; let peakV = 0;
    for (let i = 1; i * dt < sec - .01; i++) ctx.suspend(i * dt).then(() => { f(G, S, i * dt, arg); G.test.step(dt); peakV = Math.max(peakV, A.voices.length); ctx.resume(); });
    const r = await ctx.startRendering(); A.on = false; const l = r.getChannelData(0), q = r.getChannelData(1), o = new Float32Array(l.length * 2); for (let i = 0; i < l.length; i++) { o[2 * i] = l[i]; o[2 * i + 1] = q[i]; }
    console.log('rendered, peak voices', peakV, JSON.stringify(A.heard)); const u = new Uint8Array(o.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s);
  }, [sec, setup, tick, arg]);
  fs.mkdirSync('shots/audio', { recursive: true }); fs.writeFileSync(`shots/audio/${name}.f32`, Buffer.from(b64, 'base64')); console.log('wrote', name);
}
