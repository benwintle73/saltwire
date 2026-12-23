"""Impacts, casings, footsteps, body, feedback ticks, UI."""
from guns import *
def fin(x, pk=.92, room=.08, k=0, drive=1.15): n = len(x); w = conv(x, space('yard', 40 + k))[:n].mean(1); return finish(norm(clip(norm(x + w * room, drive))), .05) * pk / .95
def grains(n, count, r, t0, spread, f, tau, amp=1.):
    """debris: tiny broadband ticks with random band"""
    y = np.zeros(n)
    for _ in range(count):
        i = N(t0 + r.exponential(spread)); m = min(N(tau * 8), n - i)
        if m < 40: continue
        c = np.exp(r.uniform(np.log(f[0]), np.log(f[1]))); t = T(m); y[i:i + m] += amp * r.uniform(.1, 1) ** 2 * np.exp(-t / (tau * r.uniform(.4, 1.4))) * (np.sin(2 * np.pi * c * t + r.uniform(0, 6)) * .6 + r.standard_normal(m) * .3)
    return y
def imp_metal(i):
    r = rng('impm', i); n = N(.75); f = np.sort(np.exp(r.uniform(np.log(260), np.log(7800), 34))); k = .075 * (400 / f) ** .45 * r.uniform(.5, 1.6, 34); a = r.uniform(.2, 1, 34) * (f / 400) ** -.25  # corrugated sheet: dense, uneven modes, quick loss
    plate = modal(n, f, k, a, r, 0, .00015); y = hp(noise(n, r) * env(n, .00003, .0025), 2000) * 2.4 + norm(plate, .75) + bp(noise(n, r), 250, 900) * env(n, .0005, .02) * 1.6
    y += grains(n, 14, r, .01, .09, (4000, 11000), .0018, .13); return fin(y, k=i, drive=2.)
def imp_concrete(i):
    r = rng('impc', i); n = N(.6); y = hp(noise(n, r) * env(n, .00004, .004), 900) * 2.6 + bp(noise(n, r), 180, 1100) * env(n, .0004, .022) * 3 + friedlander(n, .0015) * .5
    y += grains(n, 46, r, .008, .1, (1200, 7000), .0016, .26) + bp(noise(n, r), 1500, 7000) * env(n, .012, .09) * .3; return fin(y, k=i, drive=2.6)
def imp_wood(i):
    r = rng('impw', i); n = N(.45); b = r.uniform(190, 270); y = modal(n, [b, b * 1.62, b * 2.71, b * 4.3, b * 6.9], [.028, .022, .015, .009, .006], [1, .8, .7, .5, .4], r, 0, .0005) + hp(noise(n, r) * env(n, .00005, .003), 1200) * 1.7 + grains(n, 24, r, .004, .035, (900, 5200), .0024, .34); return fin(y, k=i)
def imp_wet(i):
    r = rng('impt', i); n = N(.6); y = hp(noise(n, r) * env(n, .00005, .003), 1000) * 1.7 + bp(noise(n, r), 220, 1500) * env(n, .0006, .018) * 2.2 + bp(noise(n, r), 1800, 9000) * env(n, .008, .045) * 1.1 + bubbles(n, 40, r, .012, .5, (1100, 5200), .3, decay=.08); return fin(y, k=i)
def imp_body(i):
    r = rng('impb', i); n = N(.38); y = bp(noise(n, r), 140, 800) * env(n, .0004, .02) * 3.4 + body(n, r, 110, .05) * .9 + hp(noise(n, r) * env(n, .00004, .0022), 1500) * 1.3 + clack(n, r.uniform(800, 1100), r, .0006, .012, 9, .7) * .5 + bp(noise(n, r), 900, 3800) * env(n, .004, .028) * .5; return fin(y, k=i)
def ricochet(i):
    r = rng('ric', i); n = N(.9); t = T(n); f0 = r.uniform(3000, 4600); f = f0 * (.34 + .66 * np.exp(-t / r.uniform(.16, .32))) * (1 + .035 * np.sin(2 * np.pi * r.uniform(24, 46) * t) * np.exp(-t / .3))
    ph = 2 * np.pi * np.cumsum(f) / SR; tumble = .55 + .45 * np.sin(2 * np.pi * np.cumsum(r.uniform(50, 85) * np.exp(-t / .5)) / SR); y = (np.sin(ph) + .35 * np.sin(2.01 * ph) + .2 * np.sin(3.03 * ph)) * tumble * env(n, .004, .2)
    air = bp(noise(n, r), 1500, 8000) * env(n, .003, .12) * .5; return fin(y * .6 + air * tumble + hp(noise(n, r) * env(n, .00005, .002), 2500) * 1.5, .8, .3, i)
def whiz(i):
    r = rng('whiz', i); n = N(.32); t = T(n); c = r.uniform(.05, .07); w = np.exp(-((t - c) / .022) ** 2) + .32 * np.exp(-np.maximum(0, t - c) / .06) * (t > c)
    hi, lo = bp(noise(n, r), 2600, 9000), bp(noise(n, r), 700, 2600); x = np.clip((t - c + .02) / .05, 0, 1); y = (hi * (1 - x) + lo * x * 1.6) * w * 1.6
    y += nwave(n, .0004, c) * .9 + hp(noise(n, r) * env(n, .00005, .0016, c), 2500) * 2.0; return finish(norm(y), .05) * .9
def casing(i, wet):
    r = rng('case', i, wet); n = N(.7); y = np.zeros(n); at = .0015; g = 1.; gap = r.uniform(.075, .12); base = r.uniform(3100, 4300)
    for b in range(4 if wet else 6):
        k = .012 if wet else .032; y += clack(n, base * r.uniform(.97, 1.03), r, at, k * r.uniform(.7, 1.3), 6, 1., .3) * g
        if wet: y += bubbles(n, 5, r, at + .002, at + .05, (1500, 5500), .35 * g) + bp(noise(n, r), 800, 5000) * env(n, .001, .008, at) * g * .8
        else: f, kk, a = modes(410, 7, r, tau=.06); y += modal(n, f, kk, a, r, at, .0006) * g * .10
        at += gap; gap *= r.uniform(.55, .72); g *= .52 if wet else .62
        if at > n / SR - .1: break
    return fin(y, .85, .05, i)
def hull(i):
    r = rng('hull', i); n = N(.6); y = np.zeros(n); at = .0015; g = 1.; gap = r.uniform(.1, .14)
    for b in range(4): y += (clack(n, r.uniform(900, 1150), r, at, .012, 6, .6, .5) + clack(n, r.uniform(2300, 2700), r, at + .001, .02, 5) * .35 + bubbles(n, 4, r, at, at + .04, (1000, 3500), .25)) * g; at += gap; gap *= .66; g *= .5
    return fin(y, .85, .05, i)
# footsteps: heel strike, then toe roll; boot + armour weight on each surface
def step(kind, i):
    r = rng('step', kind, i); n = N(.42); y = np.zeros(n); toe = r.uniform(.055, .085)
    for at, g in ((.002, 1.), (toe, .55)):
        y += body(n, r, r.uniform(82, 105), .036, at) * g * 1.3
        if kind == 'wet':
            y += bp(noise(n, r), 260, 2400, 1) * env(n, .004, .022, at) * 1.3 * g + bp(noise(n, r), 2000, 8500) * env(n, .009, .038, at + .004) * .55 * g + bubbles(n, 80, r, at + .008, at + .2, (900, 6000), .3 * g, (.0012, .004), .045)
        if kind == 'metal':
            f, k, a = modes(r.uniform(190, 260), 16, r, .1, 1., .08, .25); y += norm(modal(n, f, k, a, r, at, .0009), .8) * g + bp(noise(n, r), 900, 6500) * env(n, .001, .012, at) * 1.9 * g + bubbles(n, 8, r, at + .01, at + .15, (1200, 5000), .16 * g)
        if kind == 'wood':
            b = r.uniform(130, 175); y += modal(n, [b, b * 1.7, b * 2.9, b * 4.6], [.04, .028, .016, .01], [1, .7, .5, .3], r, at, .0014) * g * .7 + bp(noise(n, r), 600, 4500) * env(n, .001, .013, at) * 2. * g
        if kind == 'concrete':
            y += bp(noise(n, r), 350, 3800, 1) * env(n, .0015, .014, at) * 1.5 * g + grains(n, 16, r, at + .003, .03, (1500, 6500), .002, .2 * g) + bubbles(n, 10, r, at + .01, at + .15, (1200, 5000), .15 * g)
    y += cloth(n, r, .03, .16, .12) + clack(n, r.uniform(1700, 2600), r, .02 + r.uniform(0, .05), .008, 5) * .05; return fin(comp(y, -16, 2.5, .002, .05), .9, .05, i)
def estep(i):
    r = rng('estep', i); n = N(.46); y = pad(step('wet', 20 + i), n) * .8 + body(n, r, 72, .05) * .9
    for _ in range(4): y += clack(n, r.uniform(700, 1700), r, r.uniform(.01, .16), .01, 6, .5) * r.uniform(.06, .17)
    return fin(y, .9, .06, i)
def land(i): r = rng('land', i); n = N(.6); y = body(n, r, 62, .09) * 2.4 + pad(step('wet', 30 + i), n) * .9 + bp(noise(n, r), 120, 900) * env(n, .002, .04) * 1.6 + clack(n, 900, r, .012, .02, 9, .5) * .28 + bubbles(n, 60, r, .01, .5, (600, 4200), .3, decay=.09) + cloth(n, r, .02, .25, .3); return fin(y, .94, .06, i)
def jump(i): r = rng('jump', i); n = N(.3); y = cloth(n, r, 0, .2, 1.) + clack(n, 1300, r, .03, .01, 7) * .12 + pad(step('wet', 40 + i), n) * .5; return fin(y, .7, .04, i)
def rustle(i): r = rng('rustle', i); n = N(.3); return fin(cloth(n, r, 0, .28, 1.) + clack(n, r.uniform(1500, 2600), r, r.uniform(.05, .15), .008, 5) * .08, .6, .03, i)
def bodyfall(i):
    r = rng('fall', i); n = N(1.1); y = np.zeros(n)
    for at, g in ((.02, .6), (.21 + r.uniform(0, .06), 1.), (.40 + r.uniform(0, .08), .45)):
        y += body(n, r, r.uniform(58, 76), .09, at) * 2.2 * g + bp(noise(n, r), 150, 1100) * env(n, .002, .045, at) * 1.8 * g + clack(n, r.uniform(520, 900), r, at + .004, .028, 11, .6) * .42 * g + bubbles(n, 40, r, at, at + .4, (600, 4200), .34 * g, decay=.08) + bp(noise(n, r), 1500, 7000) * env(n, .012, .06, at) * .5 * g
    y += clack(n, 1500, r, .56, .03, 7) * .16 + clack(n, 1250, r, .66, .03, 7) * .10; return fin(y, .95, .1, i)
def hurt(i):
    """player hit: suit plate thud + breath knocked out (filtered, no voice)"""
    r = rng('hurt', i); n = N(.5); y = body(n, r, 70, .09) * 2.2 + bp(noise(n, r), 160, 900) * env(n, .0006, .03) * 3 + clack(n, 640, r, .001, .03, 10, .6) * .5 + hp(noise(n, r) * env(n, .00005, .003), 1200) * 1.4
    b = bp(noise(n, r), 380, 1500, 1) * env(n, .03, .07, .05) * .8 + bp(noise(n, r), 2200, 3400) * env(n, .03, .05, .06) * .3; return fin(y + b, .95, .05, i)
def heartbeat(i): n = N(.55); r = rng('hb', i); return finish(norm(sat((sweep(n, 74, 40, .03) * env(n, .008, .06) + pad(np.concatenate([np.zeros(N(.19)), sweep(N(.3), 62, 38, .03) * env(N(.3), .008, .05)]), n) * .7) * 1.4, 1.6) + lp(noise(n, r), 180) * env(n, .01, .05) * .7)) * .9
# feedback
def hitmark(i):
    """tight tick under 45 ms: a damped 'tck' that cuts through gunfire at 2-4 kHz"""
    r = rng('hit', i); n = N(.07); d = 1 + (i - 1) * .025; y = modal(n, [1850 * d, 2780 * d, 4350 * d, 6900 * d], [.0065, .006, .0045, .003], [.7, 1, .7, .35], r, 0, .00012) + hp(noise(n, r) * env(n, .00003, .0012), 3000) * 1.4 + body(n, r, 330, .012) * .5; return finish(norm(clip(norm(y, 1.4))), .015)
def headtink(i):
    r = rng('head', i); n = N(.32); d = 1 + (i - 1) * .02; y = modal(n, [3150 * d, 4720 * d, 6640 * d, 9380 * d], [.05, .065, .04, .025], [.8, 1, .6, .4], r, 0, .0001) + hitlayer(n, r) * .9 + clack(n, 1300, r, .0008, .014, 8, .8) * .5; return finish(norm(clip(norm(y, 1.3))), .05)
def hitlayer(n, r): return hp(noise(n, r) * env(n, .00003, .0018), 2200) * 1.8 + body(n, r, 280, .016) * .6
def killthud(i): r = rng('kill', i); n = N(.36); y = sat(sweep(n, 165, 48, .022) * env(n, .0008, .075), 2) + bp(noise(n, r), 220, 1300) * env(n, .0004, .016) * 2 + modal(n, [1400, 2100, 3170], [.02, .03, .022], [.3, .34, .22], r, .0003) + modal(n, [1050, 1575], [.06, .05], [.2, .16], r, .052, .0006); return finish(norm(clip(norm(y, 1.3))), .08)
def armour(i): r = rng('arm', i); n = N(.3); y = clack(n, r.uniform(1050, 1400), r, 0, .022, 12, 1.) + hp(noise(n, r) * env(n, .00003, .002), 2500) * 1.6 + bp(noise(n, r), 240, 900) * env(n, .0004, .014) * 2; return fin(y, .92, .06, i)
# ui: glassy filtered tones, no naked sine beeps
def glass(n, fs, r, at=0., tau=.12, a=.002): return sum(np.sin(2 * np.pi * f * T(n) + .5 * np.sin(2 * np.pi * f * 2.004 * T(n)) * env(n, .001, tau * .4, at)) * env(n, a, tau * (fs[0] / f) ** .4, at) / (k + 1) ** .6 for k, f in enumerate(fs))
def ui(kind):
    r = rng('ui', kind)
    if kind == 'hover': n = N(.09); y = glass(n, [1180, 2950], r, 0, .018) * .6 + hp(noise(n, r) * env(n, .0005, .004), 3000) * .5
    if kind == 'click': n = N(.2); y = glass(n, [740, 1480, 2960], r, 0, .035) * .6 + body(n, r, 150, .03) + clack(n, 2400, r, 0, .006, 6) * .6
    if kind == 'objective': n = N(1.1); y = glass(n, [587.3, 1174.7, 1762], r, 0, .16, .004) * .7 + glass(n, [880, 1760, 2640], r, .13, .24, .004) * .7 + hp(noise(n, r) * env(n, .02, .1), 4000) * .12
    if kind == 'checkpoint': n = N(1.3); y = sum(glass(n, [f, f * 2.003], r, k * .07, .3, .01) for k, f in enumerate((293.7, 440, 587.3))) * .5 + lp(noise(n, r), 500) * env(n, .05, .2) * .5
    if kind == 'use': n = N(.6); y = clack(n, 420, r, 0, .05, 12, .7) + body(n, r, 85, .08) * 1.6 + clack(n, 1500, r, .09, .02, 8) * .4 + sat(np.sin(2 * np.pi * 120 * T(n)) * env(n, .06, .2, .1), 3) * .16
    w = conv(y, space('warehouse', 9))[:len(y)].mean(1); return finish(norm(y + w * .16), .05) * .8
