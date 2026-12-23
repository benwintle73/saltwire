"""Weather, harbour and machinery. Loops are built circularly (FFT filters, wrapped grains) so they have no seam."""
from voice import *
def rainloop(sec, seed, drops, fdrop, taud, floor, tilt, lfo=(.7, 1.), dropamp=1.):
    """stereo rain = Poisson drop impacts (each a damped resonant tick) over a shaped far-field hiss"""
    n = N(sec); r = rng('rain', seed); out = np.zeros((n, 2)); proto = []
    for _ in range(160):  # 160 drop prototypes at many pitches and sizes
        k = r.uniform(*taud); m = max(60, N(k * 7)); t = T(m); f = np.exp(r.uniform(np.log(fdrop[0]), np.log(fdrop[1]))); proto.append((np.sin(2 * np.pi * f * (t + t * t * r.uniform(-3, 10))) * .6 + bp(noise(m, r), f * .6, min(f * 2.6, 19000), 1) * 1.6) * np.exp(-t / k) * np.minimum(1, t / .0002))
    at = r.integers(0, n, drops); pr = r.integers(0, 160, drops); amp = dropamp * .05 / np.maximum(.09, r.uniform(0, 1, drops)) ** .85; pn = r.uniform(-1, 1, drops); a = (pn + 1) * np.pi / 4
    for i in range(160):  # vectorised: impulse train per prototype, circular convolution
        s = pr == i; imp = np.zeros((n, 2)); np.add.at(imp[:, 0], at[s], amp[s] * np.cos(a[s])); np.add.at(imp[:, 1], at[s], amp[s] * np.sin(a[s])); p = proto[i]; m = len(p)
        for c in (0, 1): y = S.oaconvolve(imp[:, c], p); y[:m - 1] += y[n:]; out[:, c] += y[:n]
    for c in (0, 1): out[:, c] += cfilt(noise(n, r), tilt) * clfo(n, range(1, 7), r, *lfo) * floor
    return out * clfo(n, (1, 2, 3, 5), r, lfo[0] ** .5, 1)[:, None]
def rain_yard(): x = rainloop(20, 'yard', 26000, (1700, 9000), (.0007, .003), 1.1, lambda f: cbp(420, 7800, 1)(f) * (f / 1000) ** -.28 * .6); return norm(cfilt(x, cbp(110, 14500, 1)), .8)
def rain_metal():
    x = rainloop(14, 'metal', 7200, (900, 6200), (.0015, .006), .25, cbp(900, 6000, 1), (.8, 1)); r = rng('rm'); pl = np.zeros((N(.12), 2)); f = np.exp(r.uniform(np.log(300), np.log(5200), 40))
    for c in (0, 1): pl[:, c] = modal(N(.12), f, .014 * (800 / f) ** .3, r.uniform(.2, 1, 40), r) / 4
    pl[0] += 1; return norm(cconv(x, pl), .8)
def rain_roof():
    """under a steel roof: low drumming, top end shut out, boxy modes"""
    x = rainloop(14, 'roof', 15000, (160, 1500), (.003, .012), .9, lambda f: cbp(90, 700, 1)(f) * .9, (.75, 1)); return norm(cconv(cfilt(x, cbp(70, 2400, 1)), space('tunnel', 2)[:N(.5)] * .8 + 0), .8)
def water():
    """slap and suck against concrete piles, 24 s"""
    n = N(24); r = rng('water'); out = np.zeros((n, 2)); at = 0.
    while at < 23.2:
        m = N(1.5); t = T(m); g = r.uniform(.4, 1); y = bp(noise(m, r), 140, 900, 1) * env(m, .05, .16) * 1.8 + bp(noise(m, r), 700, 4200) * env(m, .07, .2, .03) * .55 + bubbles(m, 46, r, .05, 1.1, (260, 1500), .55, (.006, .02), .3) + lp(noise(m, r), 160) * env(m, .03, .12) * 2.4; cadd(out, pan(finish(y, .2), r.uniform(-.8, .8)), N(at), g); at += r.uniform(.5, 1.7)
    for c in (0, 1): out[:, c] += cfilt(noise(n, r), cbp(130, 1100, 1)) * clfo(n, range(4, 15), r, .12, .6) * .5
    return norm(cconv(out, space('yard', 7) * .25 + np.eye(1, N(1.7)).T), .8)
def wind():
    n = N(20); r = rng('wind'); out = np.zeros((n, 2)); g = clfo(n, (1, 2, 3, 4, 7), r, 0, 1) ** 1.6
    for c in (0, 1):
        w = noise(n, r); low = cfilt(w, cbp(60, 380, 1)) * 1.6
        for f, q in ((410, 30), (560, 40), (760, 60)): low += cfilt(w, cbp(f - q, f + q, 2)) * clfo(n, (1, 3, 5, 6), r, 0, 1) ** 2 * 1.5                  # lashings and container gaps whistling
        out[:, c] = low * (.18 + g)
    return norm(out, .8)
def harbour():
    """far city/port bed: ship generators, distant plant, 24 s"""
    n = N(24); r = rng('harb'); t = T(n); out = np.zeros((n, 2)); q = lambda f: round(f * 24) / 24
    for c in (0, 1):
        y = cfilt(noise(n, r), lambda f: cbp(35, 220, 1)(f)) * 1.1 * clfo(n, (1, 2, 3), r, .7, 1)
        for f, a in ((29.2, .10), (58.4, .16), (87.5, .10), (116.9, .06), (49.8, .09), (99.7, .06)): y += a * np.sin(2 * np.pi * q(f) * t + r.uniform(0, 6)) * clfo(n, (1, 2, 4), r, .5, 1)
        out[:, c] = y
    return norm(out, .8)
def hum():
    n = N(4); r = rng('hum'); t = T(n); y = sum(a * np.sin(2 * np.pi * 100 * k * t + r.uniform(0, 6)) for k, a in ((1, .5), (2, .3), (3, .32), (4, .12), (5, .2), (7, .13), (9, .08), (13, .05))); y = sat(y, 1.4) + cfilt(noise(n, r), cbp(2500, 7000)) * np.abs(np.sin(2 * np.pi * 50 * t)) ** 6 * .6 * clfo(n, (2, 5, 9), r, .2, 1); return norm(y, .7)
def generator():
    n = N(4); r = rng('gen'); t = T(n); y = np.zeros(n); f = 27.
    for k in range(int(f * 4)): m = N(.09); cadd(y, (sweep(m, 150, 62, .012) * env(m, .002, .02) + bp(noise(m, r), 200, 1600) * env(m, .001, .012) * 1.1) * (1, .82, .93, .75)[k % 4], N(k / f) + r.integers(-60, 60))
    y += cfilt(noise(n, r), cbp(300, 2600, 1)) * .22 + .06 * np.sin(2 * np.pi * 324 * t) + .04 * np.sin(2 * np.pi * 972 * t); return norm(cconv(y, space('hut', 4) * .5 + np.eye(1, N(.45)).T).mean(1), .75)
def crane():
    """hoist motor whine under load + gear mesh + cable tick + sheave groan, 8 s"""
    n = N(8); r = rng('crane'); t = T(n); w = 1 + .006 * np.sin(2 * np.pi * 3 * t / 8) + .003 * np.sin(2 * np.pi * 11 * t / 8); d = np.cumsum(w - 1) / SR; d -= t * d[-1] / (8 - 1 / SR); u = t + d; ph = lambda f: 2 * np.pi * round(f * 8) / 8 * u
    y = sat(sum(a * np.sin(ph(f) + r.uniform(0, 6)) for f, a in ((48, .22), (96, .42), (144, .4), (192, .3), (288, .3), (432, .18))), 1.5) * .6; y += (np.sin(ph(612)) * .34 + np.sin(ph(1224)) * .2 + np.sin(ph(1836)) * .05) * (.6 + .4 * np.sin(ph(12))); y += cfilt(noise(n, r), cbp(300, 2600, 1)) * (.7 + .25 * np.sin(ph(24)))
    for k in range(32): m = N(.2); cadd(y, clack(m, 480 * r.uniform(.9, 1.1), r, 0, .03, 9, .6) * .22 + body(m, r, 90, .03) * .3, N(k * .25) + r.integers(-300, 300))
    for k in range(3): m = N(1.6); tt = T(m); g = np.sin(2 * np.pi * np.cumsum(r.uniform(170, 260) * (1 + .15 * np.sin(2 * np.pi * r.uniform(.4, .9) * tt))) / SR); cadd(y, sat(g * (1 + .6 * lp(r.standard_normal(m), 40, 1) * 8), 3) * np.hanning(m) * .13, N(k * 2.6 + r.uniform(0, .6)))
    return norm(cconv(y, space('yard', 8) * .3 + np.eye(1, N(1.7)).T).mean(1), .85)
def alarm():
    """two-tone warning horn through a corroded speaker, 2.4 s loop"""
    n = N(2.4); t = T(n); y = np.zeros(n)
    for at, f in ((0, 688), (.42, 512)): m = N(.38); tt = T(m); h = sum(np.sin(2 * np.pi * f * k * tt) / k for k in (1, 2, 3, 5)) * np.clip(tt / .012, 0, 1) * np.clip((.36 - tt) / .03, 0, 1); cadd(y, h, N(at))
    y = cfilt(sat(y, 2.5), cbp(420, 2600, 2)); return norm(cconv(y, space('yard', 11) * .16 + np.eye(1, N(1.7)).T).mean(1), .8)
# ---- one-shots
def foghorn(i):
    r = rng('fog', i); n = N(6.5); t = T(n); f = (73.4, 65.4)[i]; e = np.clip(t / .35, 0, 1) * np.clip((3.2 - t) / .5, 0, 1); p = 2 * np.pi * np.cumsum(f * (1 - .05 * np.exp(-t / .12) + .002 * np.sin(2 * np.pi * 4.1 * t))) / SR; y = sat(sum(np.sin(k * p + k) / k ** .8 for k in range(1, 9)) * .5 + .3 * np.sin(p * 1.4983), 1.8) * e + lp(noise(n, r), 400) * e * .15
    y = lp(peak(y, 210, 6, 1.5), 620, 2); w = conv(y, space('yard', 12 + i))[:n]; late = np.stack([np.concatenate([np.zeros(N(.62 + .05 * c)), lp(w[:, c], 330)])[:n] for c in (0, 1)], 1); return finish(norm(st(y) * .3 + w + late * .7), .8) * .9
def groan(i):
    """hull / stack under load: stick-slip driving long steel modes"""
    r = rng('groan', i); n = N(3.6); t = T(n); e = np.sin(np.pi * np.clip(t / 2.6, 0, 1)) ** .8; rate = r.uniform(26, 60) * (1 + .5 * np.sin(2 * np.pi * r.uniform(.2, .5) * t + r.uniform(0, 6))); ph = np.cumsum(rate) / SR; k = np.diff(np.floor(ph), prepend=0) > 0; exc = np.zeros(n); exc[k] = r.uniform(.4, 1, k.sum()); exc = exc * e + noise(n, r) * .02 * e
    m = N(1.2); f = np.sort(np.exp(r.uniform(np.log(95), np.log(1500), 18))); h = modal(m, f, .35 * (120 / f) ** .5, (f / 100) ** -.45 * r.uniform(.3, 1, 18), r, 0, .002); y = S.fftconvolve(exc, h)[:n]; w = conv(y, space('warehouse', 12 + i))[:n]; return finish(norm(lp(w * .9 + st(y) * .3, 1700)), .7) * .85
def thunder(kind, i):
    r = rng('thunder', kind, i); near = kind == 'near'; sec = 6.5 if near else 7.5; n = N(sec); t = T(n); out = np.zeros((n, 2))
    for c in (0, 1):  # a branching channel = a random train of N-waves arriving over time, high end lost with distance
        q = rng('thunder', kind, i, 'ch'); imp = np.zeros(n)
        for _ in range(320 if near else 200): at = (.02 if near else .25) + abs(q.exponential(.65 if near else 1.5)); j = N(at + r.uniform(0, .012)); L = q.uniform(.004, .03); m = N(L); imp[min(j, n - m - 1):][:m] += nwave(m, L) * q.uniform(.1, 1) ** 2 * np.exp(-at / (1.2 if near else 2.4))
        y = lp(imp, 900 if near else 230, 1); y += lp(noise(n, r), 110 if near else 80, 2) * 5 * clfo(n, range(3, 16), r, .1, 1) * np.exp(-t / (1.8 if near else 2.6)) * np.clip(t / (.03 if near else .7), 0, 1)
        if near: y += hp(noise(n, r), 500) * (env(n, .002, .05, .02) * 2.4 + env(n, .004, .12, .07) * 1.1 + env(n, .01, .3, .2) * .22) * (.5 + .5 * np.sign(lp(r.standard_normal(n), 60, 1)))
        out[:, c] = y
    w = np.stack([pad(S.fftconvolve(out[:, c], space('yard', 20 + i)[:, c]), n) for c in (0, 1)], 1); return finish(norm(clip(norm(comp(out * .6 + w * .5, -18, 2.5, .004, .3), 1.5))), 1.2) * .95
def drip(i, metal):
    r = rng('drip', i, metal); n = N(.3); y = bubbles(n, 2, r, .001, .03, (900, 2400), 1., (.006, .014)) + hp(noise(n, r) * env(n, .0001, .0015), 2500) * .5
    if metal: f, k, a = modes(r.uniform(420, 700), 8, r, .1, 1., .06); y += modal(n, f, k, a, r, .001, .001) * .35
    return fin(y, .8, .12, i)
def creak(i): r = rng('creak', i); return groan(10 + i)
