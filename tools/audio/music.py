"""Original score, 'Low Water'. D phrygian, 100 BPM. All layers share one grid: 8 bars = 19.2 s (drone = 16 bars).
Layers stack with threat: drone -> pulse -> perc + bass -> high."""
from ambience import *
BPM = 100.; BEAT = 60 / BPM; BAR = 4 * BEAT; L8 = N(8 * BAR); L16 = 2 * L8; HZ = lambda m: 440 * 2 ** ((m - 69) / 12)
D1, D2, D3 = 26, 38, 50
def saw(f, n, r, det=0.): p = (np.arange(n) * f * (1 + det) / SR + r.uniform()) % 1; y = 2 * p - 1; d = f / SR; q = np.where(p < d, p / d, np.where(p > 1 - d, (p - 1) / d, 0)); return y - np.where(p < d, 2 * q - q * q - 1, np.where(p > 1 - d, q * q + 2 * q + 1, 0))  # polyBLEP
def swell(n, a, b): t = T(n); s = n / SR; return np.sin(np.pi / 2 * np.clip(t / a, 0, 1)) ** 2 * np.sin(np.pi / 2 * np.clip((s - t) / b, 0, 1)) ** 2
def pad_note(m, sec, r, bright=900, n_v=5):
    n = N(sec); out = np.zeros((n, 2)); mv = .5 + .5 * np.sin(2 * np.pi * r.uniform(.07, .13) * T(n) + r.uniform(0, 6))
    for v in range(n_v): x = saw(HZ(m), n, r, r.uniform(-.0045, .0045)); out += pan(lp(x, bright * .4) * (1 - mv) + lp(x, bright) * mv, (v / (n_v - 1) - .5) * 1.6) / n_v
    return out
def bowed(m, sec, r):
    """scraped steel cable harmonic"""
    n = N(sec); t = T(n); f = HZ(m); y = sum(np.sin(2 * np.pi * f * k * (1 + 1e-4 * k * k) * t + 1.2 * np.cumsum(lp(r.standard_normal(n), 5, 1)) * .012) * a for k, a in ((1, .7), (2.01, .3), (3.98, .16), (5.43, .1))); return (y + bp(noise(n, r), f * .97, f * 1.03) * 5) * swell(n, sec * .45, sec * .5)
def bell(m, r, tau=2.2):
    n = N(5); f = HZ(m); return modal(n, [f, f * 2.003, f * 2.76, f * 4.07, f * 5.4], [tau, tau * .5, tau * .35, tau * .18, tau * .1], [1, .3, .34, .16, .1], r, 0, .004) + lp(noise(n, r), 1200) * env(n, .001, .02) * .3
def boom(r, f=48, tau=.32, hit=1.): n = N(max(.8, tau * 7)); return sat(sweep(n, f * 3.4, f, .028) * env(n, .001, tau) * 1.3, 1.9) + bp(noise(n, r), 90, 700, 1) * env(n, .0006, .035) * 2.2 * hit + hp(noise(n, r), 1800) * env(n, .0002, .005) * .5 * hit
def clang(r, base=310, tau=.22): n = N(1.4); f = np.sort(np.exp(r.uniform(np.log(base), np.log(base * 16), 22))); return norm(modal(n, f, tau * (base / f) ** .4, r.uniform(.3, 1, 22) * (f / base) ** -.3, r, 0, .0004) + bp(noise(n, r), base, base * 8) * env(n, .0003, .012) * 2, .9)
def tick(r, f=6000, tau=.012): n = N(.12); return bp(noise(n, r), f * .6, min(f * 1.8, 18000)) * env(n, .0003, tau) * 2
def snare(r): n = N(.5); return bp(noise(n, r), 180, 5200, 1) * env(n, .0005, .06) * 2.4 + modal(n, [172, 263, 391], [.06, .05, .03], [1, .6, .4], r) * .8
HALL = space('warehouse', 50); BIG = space('yard', 51)
def fx(x, wet, ir=HALL): return cfilt(x if x.ndim == 2 else st(x), cbp(25, 17000, 2)) + cconv(x, ir) * wet
def tilt(f): return (.42 + .58 * f ** 2 / (f ** 2 + 125 ** 2)) * (1 + 1.5 * f ** 2 / (f ** 2 + 1500 ** 2)) * (1 + .9 * np.exp(-(np.log2(f / 420) / 1.3) ** 2)) * f ** 2 / (f ** 2 + 30 ** 2)  # leave the sub for the guns, keep it audible on small speakers
def master(x, lufs_peak=.85, thr=-16, ratio=2.2):  # compress on a doubled buffer so the detector state is circular too
    x = norm(cfilt(x, tilt), .9); y = comp(np.concatenate([x, x]), thr, ratio, .006, .16)[len(x):]; return norm(clip(norm(y, 1.12)), lufs_peak)
def drone():
    r = rng('drone'); o = np.zeros((L16, 2))
    for bar, ln, notes in ((0, 8, (D1, D2, 45)), (8, 4, (22, 34, 41)), (12, 2, (24, 36, 43)), (14, 2, (27, 39, 46))):  # D | Bb | C | Eb -> D
        for k, m in enumerate(notes): sec = ln * BAR + 2.6; cadd(o, pad_note(m, sec, r, 520 if k < 2 else 760) * swell(N(sec), 2.6, 2.6)[:, None], N(bar * BAR) - N(1.3), (.75, .6, .34)[k])
    sub = sum(np.sin(2 * np.pi * round(HZ(m) * L16 / SR) / L16 * np.arange(L16)) * a for m, a in ((D1, .3),)); o += st(sub * clfo(L16, (1, 2, 3), r, .4, 1))
    w = np.zeros((L16, 2))
    for beat, m, g in ((9, 62, .5), (11.5, 65, .42), (13, 63, .5), (27, 57, .42), (41, 62, .42), (43.5, 67, .36), (45, 65, .46), (58, 63, .4), (60, 62, .36)): cadd(w, pan(bell(m, r), r.uniform(-.5, .5)), N(beat * BEAT), g * .34)
    for bar, m, p in ((3, 86, -.7), (6, 81, .6), (10, 77, -.4), (13, 87, .7)): cadd(w, pan(bowed(m, 5.5, r), p), N(bar * BAR), .055)
    for bar in (1.5, 7.2, 11.6): cadd(w, groan(int(bar)), N(bar * BAR), .10)
    air = np.stack([cfilt(noise(L16, r), cbp(300, 2200, 1)) * clfo(L16, (1, 2, 3, 5), r, .1, 1) for _ in (0, 1)], 1) * .10
    return master(o * .8 + cconv(o, HALL) * .25 + w + cconv(w, HALL) * 1.1 + air, .8)
def pulse():
    r = rng('pulse'); o = np.zeros((L8, 2)); root = [0, 0, 0, 0, -4, -4, -2, 1]
    for s in range(128):  # sixteenths
        b = s // 16; k = s % 16; acc = (1, .28, .45, .3, .7, .25, .5, .34, .9, .28, .45, .62, .66, .3, .52, .4)[k]; n = N(.16); m = D2 + root[b] + (12 if k == 11 else 0); x = (saw(HZ(m), n, r) + saw(HZ(m), n, r, .006)) * env(n, .003, .055); x = lp(x, 260 + 900 * acc * (.55 + .45 * np.sin(2 * np.pi * s / 128)), 2); cadd(o, pan(x, .25 * (-1) ** s), N(s * BEAT / 4), acc * .7)
        if k % 2 == 0 or r.uniform() < .22: cadd(o, pan(tick(r, r.uniform(5200, 8200), .006), .5 * (-1) ** (s // 2)), N(s * BEAT / 4) + r.integers(0, 90), .10 * (1.5 if k % 4 == 2 else .8))
    for b in range(8): cadd(o, boom(r, 46, .22, .25), N(b * BAR), .55); cadd(o, boom(r, 46, .18, .2), N(b * BAR + BEAT * .5), .3)
    for b, p in ((1, .5), (5, -.5)): cadd(o, pan(clang(r, 700, .5), p), N(b * BAR + 3.5 * BEAT), .07)
    return master(fx(o, .16), .85)
def perc():
    r = rng('perc'); o = np.zeros((L8, 2)); w = np.zeros((L8, 2)); G = lambda s: N(s * BEAT / 4)
    kick = ('x.....x...x.....', 'x.....x...x..x..'); hit = ('....x.......x...', '....x.......x..x'); tom = ('..........x.x.xx', '......x.x..x.x.x')
    for b in range(8):
        for s in range(16):
            at = b * 16 + s; fill = b == 7 and s >= 8
            if kick[b % 2][s] == 'x': cadd(o, boom(r, 50, .20), G(at), .95)
            if hit[b % 2][s] == 'x' and not fill: cadd(o, snare(r), G(at), .55); cadd(w, pan(clang(r, r.uniform(300, 380), .16), r.uniform(-.35, .35)), G(at), .34)
            if (tom[b % 2][s] == 'x' and b % 2) or fill: cadd(w, pan(boom(r, 78 + 9 * (s % 4), .12, .8), .7 * (-1) ** s), G(at), .5 if not fill else .42 + .03 * (s - 8))
            cadd(o, pan(tick(r, 7200 if s % 2 else 5600, .009 if s % 4 else .02), .35 * (-1) ** s), G(at) + r.integers(0, 110), .22 * (1, .35, .7, .45)[s % 4])
        if b in (0, 4): cadd(w, boom(r, 36, .55, 1.4), G(b * 16), .8); cadd(w, clang(r, 190, .5), G(b * 16), .3)
    return master(fx(o + w * .7, .10) + cconv(w, HALL) * .42, .92, -14, 3)
def bass():
    r = rng('bass'); o = np.zeros((L8, 2)); line = {0: 'D..DD.D..D.DF.E.', 1: 'D..DD.D..D.DC.E.', 2: 'D..DD.D..D.DF.E.', 3: 'D..DD.D..G.GF.E.', 4: 'B..BB.B..B.BC.B.', 5: 'B..BB.B..B.BD.C.', 6: 'C..CC.C..C.CD.C.', 7: 'E..EE.E..E.EF.EE'}; m = dict(D=26, E=27, F=29, G=31, B=22, C=24)
    for b in range(8):
        for s, c in enumerate(line[b]):
            if c == '.': continue
            n = N(.26); f = HZ(m[c] + 12); t = T(n); x = sum(saw(f, n, r, d) for d in (-.007, 0, .008)) / 3 + .5 * saw(f / 2, n, r); e = env(n, .002, .09) + .1 * env(n, .002, .3); cut = np.exp(-t / .05); x = lp(x, 420) * (1 - cut) + lp(x, 2400) * cut; x = sat(x * e * 2.2, 2.6); x = x * .7 + bp(x, 700, 2600) * .7; cadd(o, x * np.clip((n / SR - t) / .02, 0, 1), N((b * 16 + s) * BEAT / 4), .8 if s % 4 == 0 else .6)
        cadd(o, st(sat(np.sin(2 * np.pi * HZ(m[line[b][0]] + 12) * T(N(BAR))) * swell(N(BAR), .03, .3), 1.2)), N(b * BAR), .22)
    return master(fx(o, .06), .88, -15, 3)
def high():
    r = rng('high'); o = np.zeros((L8, 2))
    for b, ns in ((0, (62, 63, 69)), (2, (62, 65, 70)), (4, (58, 65, 69)), (6, (60, 63, 70))):   # tremolo clusters
        for m in ns: n = N(2 * BAR); y = pad_note(m, 2 * BAR, r, 3400, 4) * (swell(n, 1.2, .5) * (.45 + .55 * np.abs(np.sin(np.pi * T(n) / (BEAT / 4))) ** 1.5))[:, None]; cadd(o, y, N(b * BAR), .17)
    for b, m in ((0, D1), (4, 22), (6, 24), (7, 27)):                                             # low brass-like braam
        n = N(BAR * 1.1); x = sum(saw(HZ(m + 12 * k), n, r, d) for k in (0, 1, 2) for d in (-.006, .005)) / 6; f = swell(n, .09, 1.6); x = sat((lp(x, 380) + lp(x, 1500) * f ** 2) * f * 2.4, 2.4); cadd(o, pan(x, -.15), N(b * BAR), .55); cadd(o, clang(r, 240, .45), N(b * BAR), .22)
    for s in range(128):
        if s % 16 in (2, 3, 5, 8, 10, 11, 14): cadd(o, pan(clang(r, r.choice([820, 1090, 1460]), .035), r.uniform(-.8, .8)), N(s * BEAT / 4), .09)
    return master(fx(o, .30), .85)
def chord(o, notes, at, sec, r, g, br=1500, a=.5, b=2.): [cadd(o, pad_note(m, sec, r, br) * swell(N(sec), a, b)[:, None], N(at), g) for m in notes]
def st_complete():
    r = rng('complete'); n = N(11); o = np.zeros((n + N(6), 2)); cadd(o, boom(r, 37, .7, 1.2), 0, .9); cadd(o, clang(r, 200, .7), 0, .25)
    chord(o, (22, 34, 41, 50, 58), 0, 3.0, r, .32, 1400, .12, 1.); chord(o, (24, 36, 43, 52, 60), 2.4, 3.0, r, .33, 1700, .4, 1.); chord(o, (26, 38, 45, 54, 57, 64), 4.8, 6.0, r, .36, 2300, .5, 4.4); cadd(o, boom(r, 37, .9, .9), N(4.8), .8)
    for at, m in ((.6, 62), (1.2, 65), (1.8, 69), (3.0, 67), (4.2, 72), (4.8, 74), (6.0, 69), (7.2, 66)): cadd(o, pan(bell(m, r, 2.), r.uniform(-.4, .4)), N(at), .26)
    o = o[:n]; return finish(norm(clip(norm(comp(cfilt(o + conv(o, HALL)[:n] * .5, tilt), -16, 2, .01, .3), 1.2))), 2.) * .92
def st_death():
    r = rng('death'); n = N(4.5); o = st(boom(r, 34, .8, .6)); o = pad(o, n); chord(o, (26, 27, 38), .02, 4.2, r, .4, 700, .02, 3.6); t = T(n); o *= 1; o += st(np.sin(2 * np.pi * np.cumsum(180 * np.exp(-t / 1.4) + 30) / SR) * env(n, .05, .9)) * .3; return finish(norm(clip(norm(cfilt(o + conv(o, HALL)[:n] * .5, tilt), 1.1))), 1.5) * .9
def st_wave():
    r = rng('wave'); n = N(4); o = np.zeros((n, 2)); t = T(n); rv = np.stack([bp(noise(n, r), 300, 5000, 1) * np.exp(-((t - 1.05) / .4) ** 2) * (t < 1.1) for _ in (0, 1)], 1); o += rv * .8; m = N(2.8); x = sum(saw(HZ(D1 + 12 * k), m, r, d) for k in (0, 1, 2) for d in (-.007, .006)) / 6; f = swell(m, .03, 2.4); cadd(o, sat((lp(x, 420) + lp(x, 1700) * f * f) * f * 2.4, 2.4), N(1.1), .8); cadd(o, boom(r, 38, .5, 1.3), N(1.1), .9); cadd(o, clang(r, 230, .6), N(1.1), .3); o = o[:n]; return finish(norm(clip(norm(cfilt(o + conv(o, HALL)[:n] * .35, tilt), 1.15))), 1.) * .9
def st_stage():
    r = rng('stage'); n = N(3.6); o = np.zeros((n + N(4), 2)); cadd(o, boom(r, 41, .4, .5), 0, .7); [cadd(o, bell(m, r, 1.3), N(a), .3) for a, m in ((0, 50), (.15, 57), (.3, 63))]; o = o[:n]; return finish(norm(cfilt(o + conv(o, HALL)[:n] * .5, tilt)), 1.2) * .85
