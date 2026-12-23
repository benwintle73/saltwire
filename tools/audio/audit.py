"""Checks the files the game actually ships (decoded from mp3/wav, cut like bank.js does): peaks, DC, attack, loop seams, category balance."""
import json, subprocess, os, sys
from dsp import *
D = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../assets/audio')) + '/'; man = json.load(open(D + 'manifest.json')); bad = []; X = N(man['xf'])
print(f"{'sound':15s} n  peak*g  loud*g  attack   centroid  crest")
for sn, sh in man['sheets'].items():
    y = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', D + sh['file'], '-f', 'f32le', '-ar', '48000', '-'], capture_output=True, check=True).stdout, '<f4').reshape(-1, sh['ch']).astype(float); off = 0
    if sh['file'].endswith('mp3'): off = int(np.argmax(np.abs(y[:N(.32), 0]))) - N(man['mark'])
    for k, L in sh['s'].items():
        R = []
        for s, d, g in L:
            a = N(s) + off; x = y[a:a + N(d)].copy()
            if sh['loop']:
                w = np.linspace(0, 1, X, endpoint=False)[:, None]; pre = y[a - X:a]; mis = np.sqrt(((x[-X:] - pre) ** 2).mean() / (x ** 2).mean()); x[-X:] = x[-X:] * (1 - w) + pre * w
                j = np.concatenate([x[-N(.05):], x[:N(.05)]]); dj = np.abs(np.diff(j, axis=0)); step = dj[N(.05) - 1].max() / (np.percentile(np.abs(np.diff(x, axis=0)), 99) + 1e-9); seam = f'seam step/p99 {step:.2f}, pre-roll mismatch {todb(mis):.0f} dB'
                if step > 1.6: bad.append((k, seam))
            else: seam = ''
            pk = np.abs(x).max(); R.append((pk * g, loud(x, .4 if sh['loop'] else .1) + todb(g), attack_ms(x), centroid(x), crest(x)))
            if pk * g > 1.08: bad.append((k, 'peak %.2f' % (pk * g)))  # mp3 overshoot past 1.0 is harmless in the float graph; only level after gain matters
            if abs(x.mean()) > .002: bad.append((k, 'dc %.4f' % x.mean()))
            if k in ('carbine', 'shotgun', 'marksman', 'enemy_near', 'enemy_far', 'hv_near') and attack_ms(x) > 3: bad.append((k, 'attack %.1f ms' % attack_ms(x)))
        m = np.mean(R, 0); print(f'{k:15s} {len(L)}  {m[0]:.3f}  {m[1]:6.1f}  {max(r[2] for r in R):8.2f}  {m[3]:7.0f}  {m[4]:5.1f}  {seam}')
print('PROBLEMS:', bad or 'none')
