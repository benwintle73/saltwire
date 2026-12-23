"""Tidewatch masked radio barks: nonsense syllables through a glottal source + moving formants, then a mask and a bad radio.
No words, no real speech. Each bark type has its own rhythm and pitch contour so players can learn them."""
from foley import *
V = dict(a=(730, 1150, 2450, 3400), e=(530, 1750, 2500, 3500), i=(310, 2100, 2850, 3600), o=(520, 900, 2400, 3300), u=(340, 950, 2250, 3300), er=(480, 1350, 1750, 3300), ah=(640, 1080, 2350, 3300))
def res_tv(x, F, bw, B=96):
    """time-varying two-pole resonator, coefficients updated every 2 ms"""
    y = np.empty_like(x); z = np.zeros(2)
    for i in range(0, len(x), B): f = F[min(i, len(F) - 1)]; R = np.exp(-np.pi * bw / SR); a = [1, -2 * R * np.cos(2 * np.pi * f / SR), R * R]; y[i:i + B], z = S.lfilter([1 - R], a, x[i:i + B], zi=z)
    return y
def utter(syl, f0, contour, r, effort=.6):
    """syl: [(consonant, vowel, dur)] -> dry voice"""
    total = sum(s[2] for s in syl) + .12; n = N(total); t = T(n); F = np.zeros((4, n)); amp = np.zeros(n); fr = np.zeros(n); burst = np.zeros(n); at = .015; keys = [[], [], [], []]; kt = []
    for c, v, d in syl:
        a, b = N(at), N(at + d); vf = np.array(V[v]) * r.uniform(.95, 1.05); lag = .035 if c else .01
        loc = dict(t=(350, 1800, 2700, 3500), k=(320, 2000, 2300, 3400), b=(260, 800, 2200, 3300), s=(330, 1700, 2600, 3500), m=(250, 1100, 2100, 3200), r=(330, 1150, 1600, 3300), h=vf).get(c, vf)
        kt += [at, at + lag + .02, at + d * .85]
        for k in range(4): keys[k] += [loc[k], vf[k], vf[k] * r.uniform(.96, 1.04)]
        e = np.clip((t - at - lag * .6) / .018, 0, 1) * np.clip((at + d - t) / .03, 0, 1); amp = np.maximum(amp, e * r.uniform(.75, 1))
        if c in ('t', 'k', 'b'): burst += bp(noise(n, r), *dict(t=(2800, 7000), k=(1300, 3600), b=(300, 1500))[c]) * env(n, .0004, .011, at + .004) * 2.6
        if c in ('s', 'h'): burst += bp(noise(n, r), *dict(s=(3600, 8500), h=(700, 3500))[c]) * np.where((t > at - .02) & (t < at + .06), np.sin(np.pi * np.clip((t - at + .02) / .08, 0, 1)), 0) * .9
        if c == 'm': amp = np.maximum(amp, np.where((t > at) & (t < at + lag), .4, 0))
        at += d
    for k in range(4): F[k] = np.interp(t, kt, keys[k])
    u = np.clip(t / total, 0, 1); p = f0 * np.interp(u, np.linspace(0, 1, len(contour)), contour) * (1 + .018 * lp(r.standard_normal(n), 14, 1) * 12); ph = np.cumsum(p) / SR; sub = ph % 1
    g = np.where(sub < .6, np.sin(np.pi * sub / .6) ** 2, 0); g = np.diff(g, prepend=0) * 60; g = sat(g, 1 + effort * 2) * (1 + .22 * np.sin(np.pi * ph) * effort)                 # rasp: every other pulse weaker
    exc = (g + noise(n, r) * .28 * (.3 + effort)) * amp; exc = np.diff(exc, prepend=0) * 5 + exc * .25; y = sum(res_tv(exc, F[k], bw) * a for k, (bw, a) in enumerate(((80, 1), (110, 1.5), (160, 1.3), (240, .8)))); return y / (np.abs(y).max() + 1e-9) + burst * .16
def radio(x, r, tail=.07):
    """sealed mask cavity -> cheap mic -> companded digital radio -> little speaker"""
    n = len(x) + N(.05 + tail); y = np.zeros(n); a = N(.035); y[a:a + len(x)] = x; y = y + .55 * bp(y, 420, 820) + .4 * peak(y, 1500, 9, 2.5)
    y = comp(y, -26, 6, .003, .09, 12); hold = 5; q = lp(y, 4200, 4); q = np.repeat(q[::hold], hold)[:n]; q = np.round(q * 40) / 40                                     # sample-hold + coarse quantise
    y = .55 * y + .6 * q; y = y * (1 + .22 * np.sign(np.sin(2 * np.pi * 47 * T(n)))); y = sat(y * 1.6, 2.6, .1); y = bp(y, 420, 3300, 3); gate = np.where((T(n) > .012) & (T(n) < n / SR - .03), 1, 0)
    y = (y + bp(noise(n, r), 900, 4200) * .11) * gate; y += (hp(noise(n, r), 1200) * (env(n, .0004, .007, .008) * .8 + env(n, .0005, .02, n / SR - tail) * .5)); return finish(norm(clip(norm(peak(y, 2100, 4, 1.2), 1.3)), .9), .02)
B = dict(  # type: (f0, contour, syllable count, durations, effort)
    spot=(142, (1.0, 1.35, 1.15), (2, 3), (.12, .19), .9), flank=(118, (1.05, .95, 1.12, .85), (4, 5), (.09, .14), .5), cover=(124, (1.2, 1.1, .8), (2, 3), (.11, .17), .7), reload=(112, (1.1, 1.0, .82), (2, 3), (.12, .17), .55),
    hurt=(150, (1.5, 1.05, .8), (1, 1), (.22, .32), 1.), mandown=(134, (1.3, 1.2, 1.35, .9), (3, 4), (.12, .19), .95), lost=(106, (.95, 1.0, .9, 1.15), (3, 5), (.12, .18), .35))
def bark(kind, i):
    r = rng('bark', kind, i); f0, con, ns, ds, ef = B[kind]; f0 *= (1., .88, 1.1, .95)[i % 4]; cs = ['t', 'k', 'b', 's', 'm', 'r', '']; vs = list(V)
    if kind == 'hurt': syl = [('h', ('ah', 'er', 'o')[i % 3], r.uniform(*ds))]
    else: syl = [(cs[r.integers(7)] if k else cs[r.integers(3)], vs[r.integers(7)], r.uniform(*ds) * (1.45 if k == m - 1 else 1)) for m in [r.integers(ns[0], ns[1] + 1)] for k in range(m)]
    return radio(utter(syl, f0, con, r, ef), r)
def squelch(kind, i=0):
    """handler radio: key-up chirp + noise burst / tail"""
    r = rng('squelch', kind, i)
    if kind == 'in': n = N(.24); y = bp(noise(n, r), 700, 4200) * (env(n, .0008, .035) + .16 * env(n, .02, .08)) * 1.6 + np.sin(2 * np.pi * np.where(T(n) < .1, 1240, 1660) * T(n)) * np.where((T(n) > .045) & (T(n) < .155), .22, 0) * np.minimum(1, np.minimum(np.abs(T(n) - .045), np.abs(.155 - T(n))) / .006) + clack(n, 1900, r, 0, .006, 6) * .5
    else: n = N(.3); y = bp(noise(n, r), 600, 4600) * np.where(T(n) < .11, .55, 0) * (1 + .3 * np.sin(2 * np.pi * 60 * T(n))) + clack(n, 1500, r, .108, .008, 7) * .55 + bp(noise(n, r), 900, 3500) * env(n, .001, .02, .11) * .7
    return finish(norm(clip(norm(sat(bp(y, 380, 4200, 2), 1.6), 1.1)), .85), .03)
def carrier(sec=4.):
    """loop: what an open channel sounds like under subtitles"""
    n = N(sec); r = rng('carrier'); y = cfilt(noise(n, r), cbp(600, 3200, 3)) * clfo(n, range(3, 22), r, .5, 1.); t = T(n); y += .10 * np.sin(2 * np.pi * 150 * t) * clfo(n, (1, 2, 3), r) + .05 * np.sin(2 * np.pi * 1050 * t) * clfo(n, (2, 5), r, 0, 1)
    for _ in range(26): m = N(r.uniform(.003, .012)); cadd(y, bp(noise(m, r), 1200, 3400) * np.hanning(m), r.integers(n), 1.6)
    return norm(y, .7)
