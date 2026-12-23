"""Render everything, measure it, set per-variant gain from the loudness table, pack into sprite sheets, encode, write manifest.
usage: python build.py [sheet ...]     (no args = all)"""
import sys, os, json, subprocess, wave
from music import *
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../assets/audio')); TMP = os.environ.get('TMPDIR', '/tmp') + '/saltwire_audio'; os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
v = lambda f, n, *a: [f(*a, i) if a else f(i) for i in range(n)]
# target: max K-weighted level (dB, 100 ms window; loops 400 ms) heard at the sound's reference distance. This table IS the mix.
SHEETS = {
 'guns': ('wav', 2, 0, {'carbine': (-9.5, lambda: v(carbine, 6)), 'shotgun': (-8, lambda: v(shotgun, 6))}),
 'feedback': ('wav', 1, 0, {'hit': (-18, lambda: v(hitmark, 3)), 'head': (-15, lambda: v(headtink, 3)), 'kill': (-13.5, lambda: v(killthud, 2)), 'armour': (-20, lambda: v(armour, 4))}),
 'tails': ('mp3', 2, 160, {'tail_c_yard': (-20, lambda: [tail('c', 'yard', i) for i in range(3)]), 'tail_c_int': (-18, lambda: [tail('c', 'int', i) for i in range(2)]), 'tail_c_tun': (-17, lambda: [tail('c', 'tun', i) for i in range(2)]), 'tail_s_yard': (-16.5, lambda: [tail('s', 'yard', i) for i in range(2)]), 'tail_s_int': (-15, lambda: [tail('s', 'int', i) for i in range(2)]), 'tail_s_tun': (-15, lambda: [tail('s', 'tun', 0)])}),
 'enemy': ('mp3', 1, 128, {'enemy_near': (-12, lambda: v(enemy_near, 6)), 'enemy_far': (-15, lambda: v(enemy_far, 4)), 'estep': (-27, lambda: v(estep, 6)), 'bodyfall': (-20, lambda: v(bodyfall, 3))}),
 'barks': ('mp3', 1, 96, {'bark_' + k: (-20, (lambda k: lambda: [bark(k, i) for i in range(4)])(k)) for k in B}),
 'handling': ('mp3', 1, 128, {'magout': (-22, lambda: v(magout, 2)), 'magin': (-20, lambda: v(magin, 2)), 'bolt': (-20, lambda: v(bolt, 2)), 'shell': (-21, lambda: v(shellin, 4)), 'pump': (-18, lambda: v(pump, 3)), 'dry': (-24, lambda: v(dry, 2)), 'switch': (-25, lambda: v(switch, 2)), 'adson': (-33, lambda: v(adson, 3)), 'adsoff': (-35, lambda: v(adsoff, 3)), 'case_wet': (-33, lambda: v(lambda i: casing(i, 1), 5)), 'case_metal': (-31, lambda: v(lambda i: casing(i, 0), 4)), 'hull': (-31, lambda: v(hull, 4))}),
 'impacts': ('mp3', 1, 128, {'imp_metal': (-19, lambda: v(imp_metal, 6)), 'imp_concrete': (-20, lambda: v(imp_concrete, 5)), 'imp_wood': (-20, lambda: v(imp_wood, 5)), 'imp_wet': (-21, lambda: v(imp_wet, 5)), 'imp_body': (-19, lambda: v(imp_body, 5)), 'ricochet': (-23, lambda: v(ricochet, 6)), 'whiz': (-17, lambda: v(whiz, 6))}),
 'moves': ('mp3', 1, 112, {**{'step_' + k: (t, (lambda k, c: lambda: [step(k, i) for i in range(c)])(k, c)) for k, t, c in (('wet', -30, 8), ('metal', -29, 6), ('wood', -30, 6), ('concrete', -31, 6))}, 'land': (-23, lambda: v(land, 3)), 'jump': (-30, lambda: v(jump, 2)), 'rustle': (-40, lambda: v(rustle, 5)), 'hurt': (-16, lambda: v(hurt, 4)), 'heart': (-22, lambda: v(heartbeat, 2))}),
 'ui': ('mp3', 1, 128, {**{'ui_' + k: (t, (lambda k: lambda: [ui(k)])(k)) for k, t in (('hover', -37), ('click', -29), ('objective', -30), ('checkpoint', -29), ('use', -22))}, 'sq_in': (-27, lambda: v(lambda i: squelch('in', i), 3)), 'sq_out': (-29, lambda: v(lambda i: squelch('out', i), 3))}),
 'world': ('mp3', 2, 64, {'thunder_near': (-15, lambda: v(lambda i: thunder('near', i), 2)), 'thunder_far': (-23, lambda: v(lambda i: thunder('far', i), 3)), 'foghorn': (-31, lambda: v(foghorn, 2)), 'groan': (-35, lambda: v(groan, 4))}),
 'drips': ('mp3', 1, 96, {'drip_wet': (-41, lambda: v(lambda i: drip(i, 0), 5)), 'drip_metal': (-39, lambda: v(lambda i: drip(i, 1), 5))}),
 'stings': ('mp3', 2, 112, {'st_complete': (-17, lambda: [st_complete()]), 'st_death': (-18, lambda: [st_death()]), 'st_wave': (-19, lambda: [st_wave()]), 'st_stage': (-24, lambda: [st_stage()])}),
 'ir': ('mp3', 2, 192, {'ir_' + k: (None, (lambda k: lambda: [space(k)])(k)) for k in ('yard', 'canyon', 'tunnel', 'warehouse', 'hut')}),
 'beds1': ('mp3', 2, 112, {'rain_yard~': (-31, lambda: [rain_yard()]), 'rain_metal~': (-33.5, lambda: [rain_metal()])}),
 'beds2': ('mp3', 2, 96, {'rain_roof~': (-31, lambda: [rain_roof()]), 'wind~': (-37, lambda: [wind()]), 'harbour~': (-39, lambda: [harbour()]), 'water~': (-33, lambda: [water()])}),
 'machines': ('mp3', 1, 112, {'hum~': (-37, lambda: [hum()]), 'generator~': (-28, lambda: [generator()]), 'crane~': (-24, lambda: [crane()]), 'alarm~': (-27, lambda: [alarm()]), 'carrier~': (-45, lambda: [carrier()])}),
 'mus_drone': ('mp3', 2, 112, {'m_drone~': (-31, lambda: [drone()])}), 'mus_pulse': ('mp3', 2, 128, {'m_pulse~': (-31, lambda: [pulse()])}),
 'mus_perc': ('mp3', 2, 128, {'m_perc~': (-23.5, lambda: [perc()])}), 'mus_bass': ('mp3', 2, 128, {'m_bass~': (-26, lambda: [bass()])}), 'mus_high': ('mp3', 2, 128, {'m_high~': (-29, lambda: [high()])}),
}
MARK, LEAD, GAP, PRE, POST = .1, .4, .08, .05, .1
def write_wav(p, x):
    r = np.random.default_rng(1); d = (r.random(x.shape) - r.random(x.shape)) * .5 * (np.abs(x) > 0)                # TPDF dither, silence stays silent
    with wave.open(p, 'wb') as w: w.setnchannels(1 if x.ndim == 1 else x.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.clip(np.round(x * 32767 + d), -32768, 32767).astype('<i2').tobytes())
def build(names):
    mp = OUT + '/manifest.json'; man = json.load(open(mp)) if os.path.exists(mp) else {'sr': SR, 'mark': MARK, 'xf': .02, 'sheets': {}}; rep = {}
    for name in names:
        kind, ch, kbps, snds = SHEETS[name]; parts = [np.zeros((N(LEAD), ch) if ch == 2 else N(LEAD))]; at = LEAD
        if kind == 'mp3': i = N(MARK); m = np.array([.25, .5, .75, 1, .75, .5, .25]) * .9; parts[0][i - 3:i + 4] = m if ch == 1 else st(m)
        ent = {}
        for key, (target, fn) in snds.items():
            loop = key.endswith('~'); k = key.rstrip('~'); ent[k] = []
            for j, x in enumerate(fn()):
                x = x if x.ndim == ch else (x.mean(1) if ch == 1 else st(x)); x = cfilt(x, lambda f: f ** 2 / (f ** 2 + 18 ** 2)) if loop else x; pk = np.abs(x).max()
                if target is None: x = x / pk * .9; g = pk / .9; L = 0
                else: L = loud(x, .4 if loop else .1); g = db(target - L)
                rep[f'{k}{j}'] = x
                if loop: assert len(x) % 160 == 0, k; x = np.concatenate([x[-N(PRE):], x, x[:N(POST)]])
                ent[k].append([round(at + (PRE if loop else 0), 6), round((len(x) - (N(PRE + POST) if loop else 0)) / SR, 6), round(float(g), 4)]); parts += [x, np.zeros((N(GAP), ch) if ch == 2 else N(GAP))]; at = sum(len(p) for p in parts) / SR
            print(f'  {k:14s} x{len(ent[k])}  gain {np.mean([e[2] for e in ent[k]]):.3f}' + ('  loop' if loop else ''), flush=True)
        y = np.concatenate(parts); f = f'{name}.{kind}'; w = f'{OUT if kind == "wav" else TMP}/{name}.wav'; write_wav(w, y)
        if kind == 'mp3': subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-compression_level', '0', '-map_metadata', '-1', f'{OUT}/{f}'], check=True)
        man['sheets'][name] = {'file': f, 'ch': ch, 'loop': any(k.endswith('~') for k in snds), 's': ent}; print(name, f'{len(y) / SR:.1f}s', os.path.getsize(f'{OUT}/{f}') // 1024, 'KB', flush=True)
    json.dump(man, open(mp, 'w'), separators=(',', ':')); print('total KB', sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) // 1024, 'files', len(os.listdir(OUT))); return rep
if __name__ == '__main__': build(sys.argv[1:] or list(SHEETS))
