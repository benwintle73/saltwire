"""Shared DSP for Saltwire's synthesised audio. 48 kHz float. Everything is deterministic (seeded)."""
import numpy as np
from scipy import signal as S
SR = 48000
def N(sec): return int(round(sec * SR))
def T(n): return np.arange(n) / SR
def rng(*k): return np.random.default_rng(abs(hash_(k)) % 2**32)
def hash_(k):
    h = 2166136261
    for c in repr(k): h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    return h
db = lambda x: 10 ** (x / 20)
todb = lambda x: 20 * np.log10(np.maximum(np.abs(x), 1e-9))

# ---- filters (causal, so transients never pre-ring)
def filt(x, kind, f, order=2):
    f = np.clip(np.asarray(f, float), 8, SR * .49)
    return S.sosfilt(S.butter(order, f, kind, fs=SR, output='sos'), x, axis=0)
def lp(x, f, o=2): return filt(x, 'lowpass', f, o)
def hp(x, f, o=2): return filt(x, 'highpass', f, o)
def bp(x, a, b, o=2): return filt(x, 'bandpass', [a, b], o)
def peak(x, f, gain_db, q=1.):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + a * A, -2 * c, 1 - a * A]); d = np.array([1 + a / A, -2 * c, 1 - a / A]); return S.lfilter(b / d[0], d / d[0], x, axis=0)
def shelf(x, f, gain_db, high=True):
    y = hp(x, f, 1) if high else lp(x, f, 1); return x + y * (db(gain_db) - 1)

# ---- sources and envelopes
def noise(n, r): return r.standard_normal(n) * .35
def pink(n, r):
    X = np.fft.rfft(r.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); X /= np.sqrt(np.maximum(f, 20)); y = np.fft.irfft(X, n); return y / np.std(y) * .3
def env(n, a, tau, at=0.):
    """linear attack a (s), exponential decay tau (s), starting at time `at`"""
    t = T(n) - at; e = np.where(t < 0, 0, np.minimum(1, t / max(a, 1e-5)) * np.exp(-np.maximum(0, t - a) / tau)); return e
def sweep(n, f0, f1, tau, ph=0.): return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-T(n) / tau)) / SR + ph)
def friedlander(n, T0, b=1.2, at=0.):
    """muzzle blast overpressure: instant rise, exponential fall through a negative phase"""
    t = T(n) - at; return np.where(t < 0, 0, (1 - t / T0) * np.exp(-b * np.maximum(t, 0) / T0))
def nwave(n, dur, at=0.):
    t = (T(n) - at) / dur; return np.where((t >= 0) & (t <= 1), 1 - 2 * t, 0)
def modal(n, fs, taus, amps, r, at=0., hit=.0004):
    """bank of damped modes struck by a short raised-cosine contact pulse"""
    out = np.zeros(n); i0 = N(at); m = n - i0
    if m <= 0: return out
    t = T(m)
    for f, k, a in zip(fs, taus, amps):
        if f < SR * .45: out[i0:] += a * np.exp(-t / k) * np.sin(2 * np.pi * f * t + r.uniform(-.4, .4))
    h = max(3, N(hit)); w = np.hanning(h + 2)[1:-1]; w /= w.sum(); return S.fftconvolve(out, w)[:n]
def modes(base, count, r, spread=.06, stretch=1.45, tau=.05, tilt=.8):
    """inharmonic plate/bar-like mode set -> freqs, taus, amps"""
    k = np.arange(count); f = base * (1 + k * stretch * .55 + (k ** 1.6) * .16) * (1 + r.uniform(-spread, spread, count))
    return f, tau * (base / f) ** .6 * r.uniform(.6, 1.3, count), (1 / (1 + k)) ** tilt * r.uniform(.5, 1.2, count)
def clack(n, base, r, at=0., tau=.03, count=9, bright=1., noise_amt=.5):
    """hard mechanical contact: modal ring + contact noise"""
    f, k, a = modes(base, count, r, tau=tau); y = modal(n, f, k, a * (np.linspace(1, bright, count)), r, at, .00025)
    return y / (np.max(np.abs(y)) + 1e-9) + noise_amt * bp(noise(n, r) * env(n, .0002, .0035, at), base * .8, min(16000, base * 9)) * 3
def scrape(n, lo, hi, r, at, dur, rough=70, up=0.):
    """sliding friction: noise with stick-slip roughness"""
    t = T(n) - at; w = np.clip(t / dur, 0, 1); e = np.where((t > 0) & (t < dur), np.sin(np.pi * w) ** .7, 0)
    g = .45 + .55 * np.abs(lp(r.standard_normal(n), rough, 1)); g /= g.mean(); return bp(noise(n, r), lo, hi) * e * g * (1 + up * w)
def bubbles(n, count, r, t0, t1, f=(900, 4200), amp=1., tau=(.002, .007), decay=None):
    """splash droplets / entrained bubbles: Minnaert-style damped chirps, pitch rising as they reach the surface"""
    y = np.zeros(n)
    for _ in range(count):
        at = r.uniform(t0, t1) if decay is None else min(t1, t0 + r.exponential(decay)); i = int(at * SR); fr = np.exp(r.uniform(np.log(f[0]), np.log(f[1]))); k = r.uniform(*tau); m = min(N(k * 7), n - i)
        if m < 8: continue
        t = T(m); a = amp * r.uniform(.15, 1) ** 2.6 * (f[0] / fr) ** .35; y[i:i + m] += a * np.sin(2 * np.pi * fr * (t + t * t * r.uniform(3, 14))) * np.exp(-t / k) * np.minimum(1, t / .0003)
    return y

# ---- dynamics
def sat(x, d=2., asym=0.): return (np.tanh(x * d + asym) - np.tanh(asym)) / np.tanh(d)
def follow(x, a, rel, hop=8):
    p = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); m = -(-len(p) // hop); q = np.pad(p, (0, m * hop - len(p))).reshape(m, hop).max(1)
    ka, kr = np.exp(-hop / SR / a), np.exp(-hop / SR / rel); e = np.empty(m); v = 0.
    for i, s in enumerate(q.tolist()): k = ka if s > v else kr; v = s + (v - s) * k; e[i] = v
    return np.interp(np.arange(len(p)), np.arange(m) * hop, e)
def comp(x, thr=-18, ratio=3, a=.002, rel=.08, makeup=0.):
    e = todb(follow(x, a, rel)); g = db(-np.maximum(0, e - thr) * (1 - 1 / ratio) + makeup); return x * (g if x.ndim == 1 else g[:, None])
def mb(x, bands=((-16, 3, 0), (-18, 3, 0), (-20, 2.5, 0)), f=(180, 2400)):
    lo = lp(lp(x, f[0]), f[0]); hi = hp(hp(x, f[1]), f[1]); mid = lp(lp(hp(hp(x, f[0]), f[0]), f[1]), f[1])
    return sum(comp(b, t, r, .0015 if i else .004, .07 if i else .12, m) for i, (b, (t, r, m)) in enumerate(zip((lo, mid, hi), bands)))
def transient(x, amt=.8, fast=.0006, slow=.018):
    """attack enhancer: boosts where the fast envelope leads the slow one"""
    f, s = follow(x, fast, .03, 4), follow(x, slow, .06, 4); g = 1 + amt * np.clip((f - s) / (f + 1e-5), 0, 1); return x * (g if x.ndim == 1 else g[:, None])
def clip(x, ceil=.97, knee=.7):
    a = np.abs(x) / ceil; return np.sign(x) * ceil * np.where(a < knee, a, knee + (1 - knee) * np.tanh((a - knee) / (1 - knee)))
def norm(x, pk=.95): return x / (np.max(np.abs(x)) + 1e-12) * pk
def finish(x, fade=.02, dc=22):
    """DC block + declick ends"""
    x = hp(x, dc, 1); m = min(len(x) // 3, N(fade)); w = np.cos(np.linspace(0, np.pi / 2, m)) ** 2; x = x.copy(); x[-m:] = (x[-m:].T * w).T; return x * min(1, .97 / (np.max(np.abs(x)) + 1e-12))
def st(l, r=None): return np.stack([l, l if r is None else r], 1)
def pan(x, p): a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
def pad(x, n): return x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])])
def mix(n, *parts):
    """parts: (signal, gain, at seconds)"""
    two = any(p[0].ndim == 2 for p in parts); y = np.zeros((n, 2) if two else n)
    for x, g, at in parts:
        i = N(at); m = min(len(x), n - i)
        if m > 0: y[i:i + m] += (st(x[:m]) if two and x.ndim == 1 else x[:m]) * g
    return y

# ---- spaces
def diffuse(dur, rt, r, build=.004, bands=(125, 250, 500, 1000, 2000, 4000, 8000)):
    """noise tail with a per-octave RT60"""
    n = N(dur); t = T(n); y = np.zeros(n); w = noise(n, r)
    for f, k in zip(bands, rt): y += bp(w, f / 1.41, min(f * 1.41, 20000), 2) * 10 ** (-3 * t / k)
    return y * (1 - np.exp(-t / build))
def taps(dur, lst, r):
    """discrete slap echoes [(time, gain, lowpass)], each smeared a little by corrugation"""
    n = N(dur); y = np.zeros(n)
    for t, g, f in lst:
        m = N(.004); s = np.zeros(n); i = N(t)
        if i + m >= n: continue
        s[i] = 1; s[i:i + m] += r.standard_normal(m) * np.exp(-T(m) / .0012) * .28; y += lp(s, f, 1) * g
    return y
def space(kind, seed=0, ch=2):
    out = []
    for c in range(ch):
        r = rng('ir', kind, seed, c); j = lambda a: a * r.uniform(.93, 1.07)
        if kind == 'yard': y = .55 * diffuse(1.7, (1.5, 1.35, 1.1, .9, .7, .45, .28), r, .05) + taps(1.7, [(j(.052), .8, 6000), (j(.091), .55, 4500), (j(.148), .5, 3400), (j(.231), .34, 2500), (j(.342), .22, 1900), (j(.51), .12, 1400)], r) * 1.6
        if kind == 'canyon':  # parallel corrugated steel five metres apart: flutter
            f = j(.0292); y = .5 * diffuse(1.6, (1.3, 1.3, 1.2, 1.05, .8, .5, .3), r, .02) + taps(1.6, [(f * k * r.uniform(.985, 1.015) + .002, .95 * .74 ** k, 7500 * .84 ** k + 700) for k in range(1, 13)], r) * 1.7
        if kind == 'tunnel': f = .0136; y = .5 * diffuse(1.0, (.8, .85, .8, .7, .55, .36, .22), r, .001) + taps(1.0, [(f * k * r.uniform(.97, 1.03), .85 * .8 ** k, 9000 * .88 ** k + 800) for k in range(1, 18)], r) + modal(N(1.0), [70, 141, 212, 283, 437, 611], [.12, .12, .11, .1, .08, .07], [.012, .018, .022, .024, .02, .015], r)
        if kind == 'warehouse': y = .7 * diffuse(2.6, (2.5, 2.4, 2.2, 1.9, 1.45, .85, .42), r, .018) + taps(2.6, [(j(.021), .5, 8000), (j(.041), .5, 7000), (j(.068), .42, 5500), (j(.094), .3, 4500), (j(.137), .25, 3500)], r)
        if kind == 'hut': y = .8 * diffuse(.45, (.36, .33, .28, .24, .2, .16, .12), r, .0008) + taps(.45, [(j(.0052), .7, 9000), (j(.0083), .6, 8000), (j(.0121), .45, 7000), (j(.0177), .3, 6000)], r)
        # level 2, the ship
        if kind == 'deck': y = .35 * diffuse(1.3, (1.1, 1., .85, .7, .5, .32, .2), r, .06) + taps(1.3, [(j(.038), .8, 6500), (j(.074), .5, 4800), (j(.127), .42, 3600), (j(.226), .3, 2400), (j(.43), .16, 1500)], r) * 1.5                      # open to the sea: containers and the white superstructure answer, nothing else
        if kind == 'hold': y = .8 * diffuse(4., (5.2, 4.8, 4.2, 3.5, 2.5, 1.4, .7), r, .05) + taps(4., [(j(.031), .4, 7000), (j(.077), .5, 5200), (j(.122), .42, 4200), (j(.171), .36, 3300), (j(.243), .3, 2600), (j(.36), .2, 2000)], r) * 1.2 + modal(N(4.), [41, 58, 83, 117, 166, 235], [1.1, 1., .9, .7, .5, .4], [.012, .014, .012, .01, .008, .006], r)   # steel cathedral
        if kind == 'engine': y = .8 * diffuse(1.8, (2., 1.8, 1.5, 1.25, .95, .6, .32), r, .008) + taps(1.8, [(j(.013), .5, 7000), (j(.027), .5, 6000), (j(.046), .42, 5000), (j(.071), .34, 4000)], r) + modal(N(1.8), [93, 148, 214, 322], [.4, .35, .3, .2], [.012, .012, .01, .008], r)
        if kind == 'crew': y = .7 * diffuse(.5, (.42, .36, .34, .3, .26, .2, .14), r, .0008) + taps(.5, [(j(.0061), .7, 8000), (j(.0104), .6, 7500), (j(.0157), .45, 6500), (j(.0233), .35, 5500), (j(.034), .22, 5000)], r)
        if kind == 'bridge': y = .6 * diffuse(.75, (.5, .5, .55, .6, .55, .42, .3), r, .002) + taps(.75, [(j(.0092), .6, 11000), (j(.0181), .55, 11000), (j(.0297), .42, 10000), (j(.0465), .3, 9000)], r)              # glass on three sides
        if kind == 'lift': y = .6 * diffuse(.4, (.5, .45, .38, .32, .26, .2, .14), r, .0005) + taps(.4, [(j(.0047), .8, 9000), (j(.0094), .65, 8000), (j(.0141), .5, 7000), (j(.0188), .4, 6000)], r) + modal(N(.4), [86, 131, 197, 263], [.14, .13, .1, .08], [.03, .03, .025, .02], r)
        out.append(finish(hp(y, 45), .06))
    y = np.stack(out, 1); return y / np.sqrt((y ** 2).sum(0).mean())
def conv(x, ir):
    if x.ndim == 1: x = st(x)
    return np.stack([S.fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], 1)
# ---- circular helpers for loops: anything built with these is seamless by construction
def cfilt(x, fn):
    f = np.fft.rfftfreq(len(x), 1 / SR); H = fn(np.maximum(f, 1e-3)); return np.fft.irfft(np.fft.rfft(x, axis=0) * (H if x.ndim == 1 else H[:, None]), len(x), axis=0)
def cbp(lo, hi, o=2): return lambda f: 1 / np.sqrt(1 + (lo / f) ** (2 * o)) / np.sqrt(1 + (f / hi) ** (2 * o))
def cadd(y, x, at, g=1.):
    n = len(y); i = int(at) % n
    if y.ndim == 2 and x.ndim == 1: x = st(x)
    while len(x): m = min(len(x), n - i); y[i:i + m] += x[:m] * g; x = x[m:]; i = 0
def cconv(x, ir):
    n = len(x); h = np.zeros((n, 2)); cadd(h, ir, 0); x = st(x) if x.ndim == 1 else x; return np.fft.irfft(np.fft.rfft(x, axis=0) * np.fft.rfft(h, axis=0), n, axis=0)
def clfo(n, cycles, r, lo=.5, hi=1.):
    """smooth periodic random modulation"""
    t = np.arange(n) / n; y = sum(r.uniform(.4, 1) * np.sin(2 * np.pi * (k * t + r.uniform())) for k in cycles); y = (y - y.min()) / (np.ptp(y) + 1e-9); return lo + (hi - lo) * y

# ---- metering
def kweight(x): return hp(shelf(x, 1500, 4), 38)
def loud(x, win=.1):
    """max K-weighted level (dB) over a sliding window; one-shots use 100 ms, beds 400 ms"""
    y = kweight(x); p = (y ** 2) if y.ndim == 1 else (y ** 2).sum(1); w = min(len(p), N(win)); c = np.concatenate([[0], np.cumsum(p)]); return -.691 + 10 * np.log10((c[w:] - c[:-w]).max() / N(win) + 1e-12)
def attack_ms(x):
    """time from 10% to 90% of the peak of the first hit"""
    p = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); k = p.max(); b = np.argmax(p > .9 * k); a = np.argmax(p > .1 * k); return (b - a) / SR * 1000
def centroid(x):
    m = x if x.ndim == 1 else x.mean(1); X = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); return (X * f).sum() / X.sum()
def crest(x): return 20 * np.log10(np.abs(x).max() / np.sqrt((x ** 2).mean()))
