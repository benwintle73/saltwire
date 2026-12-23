"""Level 2 (the Halvorsen Meridian), the rail yard of level 1, the marksman rifle and the heavy.
The main engine turns at 100 rpm, one revolution per beat of the score, so engine and music share a clock."""
from music import *
# ---------------------------------------------------------------- marksman rifle
def marksman(i):
    r = rng('marksman', i); n = N(.8); v = lambda a, s=.05: a * r.uniform(1 - s, 1 + s)
    core, g = blast(n, r, v(.0021), v(1.25), v(.0042), v(175), v(41, .02), v(.03), v(.085), v(.8), v(.034), v(.6), v(.026), (800, 5200))
    crack = nwave(n, .0006) * 1.1 + friedlander(n, .003, 1.2, .0065) * .28                          # supersonic edge, then gas
    roll = bp(sat(pink(n, r) * env(n, .006, .15) * 3, 1.6), 60, 900) * .6
    rail = modal(n, [v(208), v(352), v(561), v(1240)], [.06, .05, .035, .02], [1, .8, .5, .25], r, .004, .001) * .24
    act = clack(n, v(900), r, .040, .03, 10, .8) * .22 + scrape(n, 700, 4200, r, .10, .21, 110) * .10 + clack(n, v(560), r, .310, .05, 13, 1.) * .34 + body(n, r, 112, .035, .310) * .3 + clack(n, v(1500), r, .36, .02, 8) * .14   # the long slide: back at 40 ms, home at 310, locks at 360 (weapons/defs.js)
    x = st(core + crack + roll + rail) + g + np.stack([hp(noise(n, r), 3200) * env(n, .004, .11) for _ in (0, 1)], 1) * .15 + st(act)
    x = x + lp(x, 120, 1) * .7; x = peak(peak(x, 300, -2.5, 1), 2700, 2.5, .8); x = x * (1 + 1. * np.exp(-T(n) / .0014))[:, None]
    x = transient(mb(x, ((-11, 2.4, 4), (-14, 3, 3), (-17, 2.2, 3.5))), .7)
    x = clip(norm(x, 2.5)); x = x * (.78 + .22 * np.exp(-np.maximum(0, T(n) - .0012) / .0015))[:, None]; return finish(norm(x, .97), .25)
def mk_magout(i): r = rng('mkout', i); n = N(.45); x = clack(n, 1500, r, .004, .014, 9) * .8 + scrape(n, 600, 4200, r, .03, .16, 90) * 1.3 + clack(n, 540, r, .17, .045, 11) * .7 + body(n, r, 115, .03, .17) * .7; return foley(x, k=i)
def mk_magin(i):  # event = magazine seats; palm slap follows at +0.24
    r = rng('mkin', i); n = N(.6); x = scrape(n, 500, 3600, r, 0, .05, 90) * .6 + clack(n, 430, r, .002, .05, 13, .8) + body(n, r, 92, .045, .002) * 1.3 + clack(n, 1700, r, .024, .018, 9) * .6 + clack(n, 700, r, .24, .03, 10, .7) * .6 + body(n, r, 112, .035, .24) * 1.1 + bp(noise(n, r), 400, 3200) * env(n, .001, .014, .24) * 1.1; return foley(x, k=i)
def mk_bolt(i):  # event = lever fully back; let go at +0.098, home at +0.146
    r = rng('mkbolt', i); n = N(.6); x = clack(n, 700, r, .002, .04, 12, .9) * .8 + body(n, r, 125, .03, .002) * .7 + scrape(n, 900, 6000, r, .094, .055, 170, .8) * .9 + clack(n, 520, r, .146, .06, 14, 1.) * 1.25 + body(n, r, 96, .045, .146) * 1.2 + modal(n, [1900, 2850, 4300], [.14, .1, .06], [.14, .1, .05], r, .146); return foley(x, .14, k=i)
def tail2(gun, kind, i=0):
    """shot tails for the ship"""
    r = rng('tail2', gun, kind, i); src = dict(c=carbine, s=shotgun, m=marksman)[gun](i); k = dict(c=1., s=1.12, m=1.3)[gun]; n = N(dict(deck=1.7, hold=3.1, engine=1.6, crew=.62)[kind] * (k if kind != 'crew' else 1)); w = pad(conv(src, space(kind, 5 + i)), n)
    if kind == 'deck': far = np.stack([lp(noise(n, r) * env(n, .10, .36 * k), 900) for _ in (0, 1)], 1); w += far * np.sqrt((w ** 2).mean() / (far ** 2).mean()) * .6       # rolls away over the water
    y = hp(lp(shelf(w, 160, -5, False), 6500, 1), 150 if kind == 'hold' else 85); return finish(norm(comp(y * np.minimum(1, T(n) / .012)[:, None], -20, 2, .004, .2), .8), .5)
# ---------------------------------------------------------------- the heavy
def servo(n, r, at, dur, f0, f1): t = np.clip((T(n) - at) / dur, 0, 1); p = np.cumsum(f0 + (f1 - f0) * np.sin(np.pi * t)) / SR; e = np.sin(np.pi * t) ** .6; return (np.sign(np.sin(2 * np.pi * p)) * .3 + np.sin(4 * np.pi * p) * .4 + bp(noise(n, r), f0, f0 * 4) * .5) * e
def hv_step(i):
    r = rng('hvstep', i); n = N(.7); y = body(n, r, r.uniform(46, 54), .13, .012) * 2.6 + bp(noise(n, r), 90, 700, 1) * env(n, .0015, .05, .012) * 2.4 + clack(n, r.uniform(300, 380), r, .016, .06, 14, .6) * .55 + servo(n, r, .0, .10, 340, 520) * .10 + servo(n, r, .2, .2, 260, 410) * .13 + clack(n, r.uniform(700, 900), r, .2 + r.uniform(0, .05), .03, 9) * .2
    return fin(y, .95, .16, i, 1.8)
def hv_core(r, n):
    v = lambda a, s=.05: a * r.uniform(1 - s, 1 + s); core, g = blast(n, r, v(.0019), v(.8), v(.005), v(165), v(52), v(.022), v(.055), v(1.), v(.032), v(.8), v(.026), (800, 3000)); drum = modal(n, [v(264), v(431), v(702), v(1180)], [.05, .042, .03, .018], [1, .9, .6, .35], r, .001, .0008)
    return core + g.mean(1) + drum * .8 + clack(n, v(760), r, v(.085), .035, 12) * .34 + body(n, r, 88, .04, .085) * .4
def hv_near(i):  # 500 rounds a minute: short enough to stay a drum and not a smear
    r = rng('hvgun', i); n = N(.5)
    x = hv_core(r, n); w = conv(x, space('engine', i))[:n].mean(1); x = clip(norm(transient(mb(hp(x, 50) + w * .2, ((-13, 2.5, 2), (-15, 3, 3), (-18, 2.5, 2))), .7), 2.3)); return finish(norm(x * (.6 + .4 * np.exp(-np.maximum(0, T(n) - .0015) / .003)), .95), .2)
def hv_far(i): r = rng('hvfar', i); n = N(1.7); x = pad(hv_core(r, N(.6)), n); w = conv(x, space('hold', 10 + i))[:n].mean(1); y = lp(x, 1700) * .8 + lp(w, 1300) * .8 + sweep(n, 100, 46, .035) * env(n, .003, .1) * .6; return finish(norm(clip(norm(comp(hp(y, 45), -20, 2.5, .003, .15, 3), 1.3)), .92), .5)
WIND = 1.35     # HEAVY.windup in src/enemies/heavy.js
def hv_windup(i):
    """THE warning. He sounds his horn: a rising two-note siren (a semitone apart, so it beats) chopped in step with his lamps, faster and faster. Energy at 1-3.5 kHz where the guns leave room."""
    r = rng('windup', i); n = N(WIND + .12); t = T(n); u = np.clip(t / WIND, 0, 1); f = 760 * 2 ** (1.0 * u ** 1.3); ph = np.cumsum(f) / SR; ph2 = np.cumsum(f * 2 ** (1 / 12)) / SR
    ph_ = t * (14 + 22 * u); gate = np.clip((np.sin(ph_) + .1) * 6, 0, 1); gate = lp(gate, 90, 1)                  # same formula as the blinking louvres
    tone = lambda p: sum(np.sin(2 * np.pi * k * p) * a for k, a in ((1, .8), (2, 1.), (3, .75), (4, .35), (5, .2)))
    y = sat((tone(ph) + tone(ph2) * .8) * .6, 2.2) * (.25 + .75 * gate) * np.clip(t / .015, 0, 1) * (.65 + .35 * u); y = peak(bp(y, 700, 6500, 1), 2300, 5, .8)
    y += sat(np.sin(2 * np.pi * np.cumsum(70 + 160 * u ** 2) / SR) * 1.4, 2) * .22 * u + clack(n, 900, r, .001, .03, 12) * .5; y *= t < WIND; y += clack(n, 1300, r, WIND, .03, 10) * 1.1; return finish(norm(clip(norm(y, 1.5)), .95), .02)
def hv_plate(i):
    """an armour plate cracks off and rings on the floor: the reward sound for shooting the right place"""
    r = rng('hvplate', i); n = N(1.3); y = hp(noise(n, r) * env(n, .00003, .005), 1500) * 3 + clack(n, 480, r, 0, .12, 18, 1.2) * 1.5 + modal(n, [r.uniform(900, 980), 1470, 2310, 3480, 5200], [.3, .24, .18, .1, .06], [.5, .55, .5, .35, .2], r, 0, .0002) * .8 + friedlander(n, .002) * .7
    at = r.uniform(.42, .5); g = .5
    for _ in range(4): y += clack(n, r.uniform(620, 760), r, at, .07, 12, .9) * g; at += .16 * g ** .5 + .03; g *= .62
    return fin(y, .95, .14, i, 1.8)
def hv_stagger(i): r = rng('hvstag', i); n = N(1.3); y = servo(n, r, .02, .5, 900, 240) * .4 + servo(n, r, .45, .4, 420, 260) * .25 + body(n, r, 52, .12, .3) * 2.2 + clack(n, 340, r, .31, .08, 14, .7) * .7 + bp(noise(n, r), 1800, 7000) * env(n, .02, .25, .05) * .4 + body(n, r, 48, .1, .75) * 1.6; return fin(y, .95, .14, i, 1.6)
def hv_death(i):
    r = rng('hvdeath', i); n = N(2.6); t = T(n); down = np.exp(-t / .7); y = sat(np.sin(2 * np.pi * np.cumsum(60 + 620 * down) / SR) * 1.3 + .4 * np.sin(2 * np.pi * np.cumsum(121 + 1240 * down) / SR), 2) * env(n, .01, .55) * .5 + bp(noise(n, r), 1500, 8000) * env(n, .03, .4, .1) * .5
    for at, g in ((.62, .7), (1.05, 1.), (1.32, .5)): y += body(n, r, r.uniform(38, 46), .2, at) * 3 * g + clack(n, r.uniform(210, 300), r, at + .004, .12, 18, .8) * .9 * g + bp(noise(n, r), 90, 900) * env(n, .002, .09, at) * 2 * g
    for _ in range(7): y += clack(n, r.uniform(600, 1500), r, r.uniform(1.1, 2.), .04, 8) * r.uniform(.05, .2)
    return fin(y, .95, .2, i, 1.6)
# ---------------------------------------------------------------- beds
def sea():
    """open ocean from a ship's side, 20 s: swell rumble, crests breaking, foam running off, slaps on the plating"""
    n = N(20); r = rng('sea'); out = np.zeros((n, 2)); swell_ = clfo(n, (2, 3, 5), r, 0, 1)
    for c in (0, 1):
        cr = np.roll(swell_, N(.35 * c)) ** 2.2; foam = np.roll(cr, N(.7)); w = noise(n, r); out[:, c] = cfilt(w, cbp(38, 240, 1)) * (.5 + 1.1 * cr) * 1.5 + cfilt(w, cbp(160, 1500, 1)) * (.14 + .95 * cr) + cfilt(noise(n, r), cbp(1300, 6000, 1)) * (.04 + .3 * foam) * clfo(n, range(9, 30), r, .5, 1) * .8
    for _ in range(11): m = N(2.2); y = body(m, r, r.uniform(44, 60), .16, .02) * 2.4 + bp(noise(m, r), 110, 800, 1) * env(m, .03, .22) * 2 + bp(noise(m, r), 1200, 6500) * env(m, .12, .4, .08) * .5 + bubbles(m, 60, r, .1, 1.6, (400, 2400), .4, (.004, .014), .4); cadd(out, pan(finish(y, .3), r.uniform(-.9, .9)), r.integers(n), r.uniform(.35, .9))
    return norm(out, .8)
def hold():
    """a sealed steel volume 13 m high, 16 s: slow air, plates singing in the swell"""
    n = N(16); r = rng('hold'); out = np.zeros((n, 2))
    for c in (0, 1):
        w = noise(n, r); y = cfilt(w, cbp(45, 300, 2)) * 1.1 * clfo(n, (1, 2, 3), r, .6, 1)
        for f, q, a in ((61, 1.6, 2.6), (92, 2, 2.4), (138, 2.5, 1.8), (205, 3, 1.5), (311, 4, 1.1), (466, 5, .7)): y += cfilt(noise(n, r), cbp(f - q, f + q, 2)) * a * 2.4 * clfo(n, (1, 2, 3, 5), r, 0, 1) ** 2
        out[:, c] = y + cfilt(w, cbp(700, 2600, 2)) * .02
    return norm(out, .8)
def crew():
    """ventilation, fluorescent tubes, a fridge two rooms away: 9.6 s"""
    n = N(9.6); r = rng('crew'); t = T(n); q = lambda f: round(f * 9.6) / 9.6; out = np.zeros((n, 2)); h = sum(np.sin(2 * np.pi * q(f) * t + r.uniform(0, 6)) * a for f, a in ((60, .035), (120, .045), (180, .02), (240, .03), (360, .02), (720, .012)))
    for c in (0, 1): out[:, c] = cfilt(noise(n, r), lambda f: cbp(110, 1500, 1)(f) * (f / 300) ** -.35) * clfo(n, (1, 2, 5, 7), r, .8, 1) + h + cfilt(noise(n, r), cbp(505, 540, 2)) * .5
    return norm(out, .8)
def bridge():
    """rack fans, gyro repeater ticking twice a beat, a radar motor going round every 2.4 s"""
    n = N(9.6); r = rng('bridge'); t = T(n); q = lambda f: round(f * 9.6) / 9.6; out = np.zeros((n, 2))
    for c in (0, 1): out[:, c] = cfilt(noise(n, r), cbp(240, 1700, 1)) * .5 + sum(np.sin(2 * np.pi * q(f + c) * t) * a for f, a in ((196, .045), (392, .03), (588, .016), (1176, .006))) + cfilt(noise(n, r), cbp(150, 420, 1)) * (.55 + .35 * np.sin(2 * np.pi * (t / 2.4 + .1 * c))) * .6
    for k in range(32): m = N(.05); cadd(out, pan(clack(m, 2600 if k % 2 else 2250, r, 0, .006, 5) * .05, .35), N(k * .3))
    return norm(out, .8)
ENG = 4.8
def eng_near():
    """seven cylinders, one turn per beat. Crossheads thump, rockers click, the turbo sings on top. Mono, sits on the machine."""
    n = N(ENG); r = rng('engnear'); t = T(n); q = lambda f: round(f * ENG) / ENG; y = np.zeros(n); cyl = (1., .62, .78, .7, .86, .6, .74)
    for k in range(56): m = N(.3); cadd(y, body(m, r, 62 + 5 * (k % 7), .05) * 1.6 + bp(noise(m, r), 110, 900, 1) * env(m, .006, .035) * 1.5 + (clack(m, 900 + 90 * (k % 7), r, .018, .016, 8, .8) * .22), N(k * .6 / 7) + r.integers(-50, 50), cyl[k % 7])
    for k in range(8): m = N(.5); cadd(y, body(m, r, 46, .09) * 2.6 + clack(m, 310, r, .006, .05, 12, .5) * .4, N(k * .6)); m = N(.35); cadd(y, scrape(m, 400, 2600, r, 0, .26, 60) * .5, N(k * .6 + .3))
    whine = sum(np.sin(2 * np.pi * q(f) * t + .8 * np.sin(2 * np.pi * t / 1.2)) * a for f, a in ((612, .045), (1224, .04), (2447, .022), (918, .03))); y += whine + cfilt(noise(n, r), cbp(160, 2200, 1)) * (.26 + .2 * np.cos(2 * np.pi * (t / .6 - .12))); return norm(clip(norm(cconv(y, space('engine', 3) * .22 + np.eye(1, N(1.8)).T).mean(1), 1.3)), .85)
def eng_low():
    """what comes up through the floor: the beat, with enough 90-180 Hz to exist on a phone"""
    n = N(ENG); r = rng('englow'); y = np.zeros(n)
    for k in range(8): m = N(.55); cadd(y, sat(sweep(m, 74, 37, .05) * env(m, .012, .15) * 1.4, 2.), N(k * .6), 1. if k % 2 == 0 else .82); cadd(y, bp(noise(m, r), 70, 210) * env(m, .02, .1) * 2.4, N(k * .6))
    for k in range(56): m = N(.12); cadd(y, sweep(m, 98, 84, .03) * env(m, .012, .025), N(k * .6 / 7), .3)
    y = norm(y + cfilt(noise(n, r), cbp(34, 130, 1)) * .8); h = cfilt(sat(y * 1.6, 4., .35), cbp(88, 260, 2)); return norm(cfilt(y, cbp(28, 90, 2)) * .55 + norm(h, .8), .85)
def steam(): n = N(4); r = rng('steam'); return norm(cfilt(noise(n, r), cbp(1500, 6000, 2)) * clfo(n, range(3, 26), r, .65, 1) + cfilt(noise(n, r), cbp(480, 900, 1)) * .3, .7)
def doorwork():
    """hydraulics unsealing a watertight door, 4.8 s: pump, ratchet, dogs drawing back"""
    n = N(4.8); r = rng('doorwork'); t = T(n); y = sat(sum(np.sin(2 * np.pi * round(f * 4.8) / 4.8 * t) * a for f, a in ((58, .12), (116, .34), (174, .28), (348, .22), (696, .13))), 1.6) * (.75 + .25 * np.sin(2 * np.pi * 10 / 1.2 * t)) * .6 + cfilt(noise(n, r), cbp(500, 3000, 1)) * .3
    for k in range(16): m = N(.25); cadd(y, clack(m, 620 * r.uniform(.96, 1.04), r, 0, .035, 11, .8) * .5 + body(m, r, 95, .03) * .5, N(k * .3))
    for k in range(4): m = N(.8); cadd(y, clack(m, 260, r, 0, .11, 14, .7) * .9 + body(m, r, 60, .1) * 1.6, N(k * 1.2 + .15))
    return norm(cconv(y, space('hold', 3) * .25 + np.eye(1, N(4.)).T).mean(1), .85)
def tune():
    """'Harbour Lights Off': our own little dance tune, on a galley radio nobody switched off. F major, 8 bars, same clock as the score."""
    r = rng('tune'); o = np.zeros(L8); ch = [(53, (57, 60, 62)), (50, (57, 60, 65)), (55, (58, 62, 65)), (48, (58, 60, 64)), (57, (55, 60, 64)), (50, (54, 60, 66)), (55, (58, 62, 65)), (53, (57, 60, 65))]
    mel = [(0, 1.5, 72), (1.5, .5, 69), (2, 1, 65), (3, 1, 67), (4, 2.5, 69), (7, 1, 65), (8, 1.5, 70), (9.5, .5, 67), (10, 1, 62), (11, 1, 65), (12, 3, 64), (15.5, .5, 67), (16, 1.5, 72), (17.5, .5, 74), (18, 2, 76), (20, 1.5, 74), (21.5, .5, 72), (22, 2, 69), (24, 1, 70), (25, 1, 69), (26, 1, 67), (27, 1, 64), (28, 3, 65)]
    for b, (root, cs) in enumerate(ch):
        for q in range(4):
            n = N(.5); f = HZ(root - 12 + (7 if q == 2 else 0)); 
            if q % 2 == 0: cadd(o, (np.sin(2 * np.pi * f * T(n)) + .4 * np.sin(4 * np.pi * f * T(n))) * env(n, .006, .16), N((b * 4 + q) * BEAT), .5)
            else: cadd(o, sum(modal(n, [HZ(c), HZ(c) * 2, HZ(c) * 3], [.10, .07, .04], [1, .5, .25], r) for c in cs) * .16, N((b * 4 + q) * BEAT + .012))
            for sw in (0, .66): m = N(.12); cadd(o, bp(noise(m, r), 2500, 7000) * env(m, .012, .025), N((b * 4 + q + sw) * BEAT), .14 if sw == 0 else .08)
    for at, d, m in mel: n = N(d * BEAT + .06); t = T(n); f = HZ(m) * (1 + .006 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / .3, 0, 1)); p = 2 * np.pi * np.cumsum(f) / SR; cadd(o, (np.sin(p) + .42 * np.sin(3 * p) + .2 * np.sin(5 * p) + .08 * np.sin(2 * p)) * np.clip(t / .03, 0, 1) * np.clip((n / SR - t) / .06, 0, 1) * (.75 + .25 * np.exp(-t / .3)), N(at * BEAT), .30)
    y = cfilt(o, cbp(290, 3300, 3)); y = sat(norm(y) * 1.4, 1.8); y += cfilt(noise(L8, r), cbp(700, 3600)) * .05 * clfo(L8, range(2, 9), r, .3, 1); return norm(cconv(cfilt(y, lambda f: 1 + 1.2 * np.exp(-(np.log2(f / 1100) / .5) ** 2)), space('crew', 4) * .3 + np.eye(1, N(.5)).T).mean(1), .8)
# ---- level 1, rail yard
def rail():
    """16 s of a railway that has not quite stopped: far rolling stock, a diesel idling behind the hill"""
    n = N(16); r = rng('rail'); out = np.zeros((n, 2)); t = T(n); q = lambda f: round(f * 16) / 16; roll = clfo(n, (1, 2, 3), r, .15, 1)
    for c in (0, 1): out[:, c] = cfilt(noise(n, r), cbp(38, 190, 1)) * (.5 + roll) + cfilt(noise(n, r), cbp(240, 900, 1)) * roll ** 2 * .16 + sum(np.sin(2 * np.pi * q(f) * t + r.uniform(0, 6)) * a for f, a in ((36, .12), (54, .12), (72, .1), (108, .06))) * clfo(n, (1, 2), r, .6, 1)
    ir = space('yard', 30)
    for k in range(9): m = N(.35); y = lp(body(m, r, 70, .05) * 1.6 + body(m, r, 74, .05, .14) * 1.2 + clack(m, 420, r, .002, .05, 10) * .3 + clack(m, 430, r, .142, .05, 10) * .25, 900); cadd(out, pan(y, -.4 + .1 * k), N(k * 16 / 9), .34 * roll[N(k * 16 / 9)])
    return norm(cconv(out, ir * .4 + np.eye(1, N(1.7)).T), .8)
def wires():
    """high voltage in the rain, 4 s: 100 Hz corona buzz and a thin singing"""
    n = N(4); r = rng('wires'); t = T(n); g = np.abs(np.sin(2 * np.pi * 50 * t)); y = cfilt(noise(n, r), cbp(1500, 9000, 1)) * g ** 8 * 1.6 * clfo(n, (3, 7, 11, 17), r, .35, 1) + sum(np.sin(2 * np.pi * 100 * k * t + r.uniform(0, 6)) * a for k, a in ((1, .28), (2, .3), (3, .14), (4, .16), (6, .12), (8, .06))) + sum(np.sin(2 * np.pi * f * t) * a * clfo(n, (1, 2, 3), r, 0, 1) for f, a in ((1318.5, .05), (1760., .035), (2637., .02)))
    for _ in range(18): m = N(.02); cadd(y, hp(noise(m, r) * env(m, .0001, .002), 2500), r.integers(n), r.uniform(.4, 1.4))
    return norm(y, .75)
# ---------------------------------------------------------------- one-shots
def far(y, kind, k, wet=.9, dry=.35, f=6000): n = len(y); w = conv(y, space(kind, 40 + k))[:n].mean(1); return finish(norm(clip(norm(y * dry + lp(w, f, 1) * wet, 1.1))), .3) * .92
def spray(i): r = rng('spray', i); n = N(3.); y = body(n, r, 40, .3, .02) * 2.8 + bp(noise(n, r), 70, 500, 1) * env(n, .04, .3) * 2.6 + bp(noise(n, r), 900, 8000, 1) * env(n, .28, .45, .12) * 1.3 + bubbles(n, 240, r, .6, 2.7, (1200, 6500), .55, (.0008, .003)) + bp(noise(n, r), 2500, 10000) * env(n, .5, .4, .5) * .5; return finish(norm(clip(norm(y, 1.3))), .4)
def lash(i): r = rng('lash', i); n = N(1.7); y = hp(groan(20 + i)[:, 0], 170)[:n] * .5; y = pad(y, n); [y.__iadd__(clack(n, r.uniform(900, 1700), r, a, .05, 9) * r.uniform(.1, .5)) for a in r.uniform(.1, 1.3, 4)]; t = T(n); f = r.uniform(300, 420) * (1 + .25 * np.sin(2 * np.pi * r.uniform(.5, .9) * t)); y += sat(np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 + 6 * lp(r.standard_normal(n), 30, 1)), 2) * np.exp(-((t - .5) / .25) ** 2) * .3; return far(y, 'deck', i, .5, .8)
def chain(i):
    r = rng('chain', i); n = N(2.4); y = np.zeros(n); at = .02
    while at < 1.5: y += clack(n, r.uniform(1100, 2600), r, at, .045, 7, 1., .3) * r.uniform(.15, 1) * np.exp(-at / .8); at += r.exponential(.055) + .012
    return far(y, 'hold', i, .8, .5)
def hullboom(i): r = rng('hullboom', i); n = N(4.6); y = body(n, r, r.uniform(34, 44), .35, .02) * 3 + modal(n, np.sort(np.exp(r.uniform(np.log(70), np.log(620), 14))), np.full(14, .5), r.uniform(.2, .8, 14), r, .02, .004) * .8 + pad(groan(30 + i)[:, 0] * .8, n); return far(y, 'hold', 10 + i, 1., .4, 2600)
def clank(i): r = rng('clank', i); n = N(3.); y = clack(n, (210, 340, 270)[i], r, .01, .2, 18, .9) + body(n, r, 70, .08, .01) * .8 + (clack(n, 390, r, .31, .15, 14) * .4 if i else 0); return far(y, 'hold', 20 + i, 1., .15, 3500)
def burst(i): r = rng('burst', i); n = N((1.6, 2.4, 1.1)[i]); t = T(n); y = lp(hp(noise(n, r), 1100, 1), 6500) * 1.4 * (env(n, .015, n / SR * .22) + .18 * env(n, .05, n / SR * .4)) * (1 + .3 * lp(r.standard_normal(n), 50, 1) * 6) + clack(n, 700, r, .001, .03, 9) * .5 + bp(noise(n, r), 300, 1200) * env(n, .02, .12) * .8; return fin(y, .9, .2, i)
def cool(i): r = rng('cool', i); n = N(.6); y = clack(n, r.uniform(1500, 3200), r, .001, .03, 7, .8, .2) + (clack(n, r.uniform(1400, 2600), r, r.uniform(.07, .2), .03, 6, .8, .2) * .6 if i % 2 else 0); return far(y, 'engine', i, .5, .8)
def beep(i):
    """instruments: small, glassy, never the same place twice"""
    r = rng('beep', i); n = N(.9); f = (1174.7, 880, 1760, 1318.5, 659.3)[i]; y = glass(n, [f, f * 2.001], r, 0, .07, .004); y = y + (glass(n, [f * 1.5, f * 3], r, .12, .08, .004) * .7 if i in (1, 4) else 0) + (glass(n, [f, f * 2], r, .18, .05, .004) * .5 if i == 2 else 0); return finish(norm(bp(y, 400, 6500, 1)), .1) * .8
def loose(i): r = rng('loose', i); n = N(1.5); y = np.zeros(n); at = .02; g = 1.; [y.__iadd__(clack(n, (1900, 420, 2700)[i] * r.uniform(.97, 1.03), r, .02 + .17 * k + r.uniform(0, .05), (.05, .03, .09)[i], 8, .9, .3) * .75 ** k) for k in range(5)]; return far(y, 'crew', i, .5, .8)
def gull(i):
    """far-off gull: two to four falling cries. Sea birds own the light at both ends of the night."""
    r = rng('gull', i); n = N(2.6); y = np.zeros(n); at = .05
    for k in range((3, 2, 4, 3)[i]):
        d = r.uniform(.24, .4) * (1.4 if k == 0 else 1); m = N(d); u = T(m) / d; f = r.uniform(1050, 1250) * (.82 + .55 * np.sin(np.pi * np.clip(u * 1.25, 0, 1)) ** .7) * (1 - .22 * u); p = np.cumsum(f) / SR; z = sum(np.sin(2 * np.pi * q * p + .6 * np.sin(2 * np.pi * 31 * T(m))) * a for q, a in ((1, .5), (2, 1.), (3, .7), (4, .3))) * np.sin(np.pi * u) ** .6 * (.8 + .2 * np.sin(2 * np.pi * 62 * T(m))); y[N(at):N(at) + m] += z * .8 ** k; at += d + r.uniform(.06, .16)
    return far(lp(y, 5000), 'yard', i, .9, .5, 4200)
def turbo():
    """9 s: the turbocharger and the shaft running down to nothing"""
    r = rng('turbo'); n = N(9); t = T(n); k = np.exp(-t / 2.6); y = sum(np.sin(2 * np.pi * np.cumsum(40 + f * k) / SR) * a for f, a in ((1224, .5), (612, .5), (2447, .2), (1830, .15))) * env(n, .05, 2.4) * .6 + bp(noise(n, r), 300, 2600, 1) * env(n, .1, 2.) * .7
    at, gap = .1, .66
    while at < 8.4: y += (body(n, r, 48, .12, at) * 2.2 + clack(n, 300, r, at, .06, 11, .5) * .5) * np.exp(-at / 7); at += gap; gap *= 1.13
    y += bp(noise(n, r), 1600, 9000) * env(n, .4, 1.6, 2.2) * .35 + clack(n, 190, r, 8.3, .3, 16, .5) * .7; return fin(y, .95, .3, 1)
def doorstart(): r = rng('doorstart'); n = N(1.8); y = clack(n, 380, r, .01, .09, 14) + body(n, r, 72, .1, .01) * 1.6 + servo(n, r, .15, 1.2, 160, 420) * .35 + bp(noise(n, r), 1200, 7000) * env(n, .03, .3, .5) * .6 + clack(n, 300, r, .95, .1, 14) * .8 + body(n, r, 66, .1, .95) * 1.3; return far(y, 'hold', 1, .5, .9)
def dooropen(): r = rng('dooropen'); n = N(4.8); t = T(n); y = bp(noise(n, r), 700, 8000, 1) * env(n, .02, .5) * .9 + body(n, r, 46, .25, .02) * 2.6 + clack(n, 230, r, .02, .2, 18, .6) * .9 + pad(groan(41)[:, 0] * 1.1, n) + servo(n, r, .3, 2.6, 90, 170) * .3 + clack(n, 170, r, 2.95, .3, 18, .6) * 1.2 + body(n, r, 40, .28, 2.95) * 3; return far(y, 'hold', 2, .6, .8, 5000)
def liftshut(): r = rng('liftshut'); n = N(1.6); y = scrape(n, 200, 2600, r, 0, 1.0, 45) * 1.2 + servo(n, r, 0, 1.0, 210, 300) * .22 + clack(n, 330, r, 1.0, .09, 14, .7) * 1.1 + body(n, r, 68, .1, 1.0) * 1.8 + clack(n, 900, r, 1.12, .03, 9) * .4; return fin(y, .95, .2, 3)
def liftopen(): r = rng('liftopen'); n = N(1.7); y = clack(n, 800, r, .0, .03, 9) * .4 + scrape(n, 200, 2600, r, .05, 1.0, 45) * 1.2 + servo(n, r, .05, 1.0, 210, 310) * .22 + clack(n, 300, r, 1.06, .1, 14, .7) * .9 + body(n, r, 64, .1, 1.06) * 1.4; return fin(y, .95, .2, 4)
def liftrun():
    """4.9 s between lift:move and lift:stop: brake off, motor takes the load, guide rails tick past, brake on"""
    r = rng('liftrun'); n = N(5.3); t = T(n); sp = np.clip(t / .9, 0, 1) * np.clip((4.95 - t) / .7, 0, 1); p = np.cumsum(30 + 118 * sp) / SR; y = sat(sum(np.sin(2 * np.pi * k * p) * a for k, a in ((1, .6), (2, .5), (3, .3), (5, .16), (8, .1))), 1.6) * np.sqrt(sp) * .6 + bp(noise(n, r), 120, 1500, 1) * sp * .8
    for at in np.arange(1., 4.4, .42): y += (clack(n, 520, r, at, .05, 10) * .3 + body(n, r, 80, .05, at) * .5) * r.uniform(.6, 1)
    for at, g in ((.02, .9), (4.86, 1.2)): y += (clack(n, 260, r, at, .12, 15, .6) + body(n, r, 55, .13, at) * 2.) * g
    return fin(y, .95, .25, 5)
def valveturn(): r = rng('valveturn'); n = N(1.7); t = T(n); f = 520 * (1 + .3 * t) * (1 + .1 * np.sin(2 * np.pi * 2.6 * t)); k = np.clip(np.sin(2 * np.pi * 2.6 * t) * 1.6, 0, 1); y = sat(np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 + 7 * lp(r.standard_normal(n), 45, 1)), 2.5) * k * .4 + scrape(n, 400, 3800, r, 0, 1.65, 26) * 1.1; y += sum(clack(n, 640, r, a, .04, 9) * .3 for a in (.02, .4, .79, 1.17, 1.55)); return fin(y, .85, .2, 6)
def valveshut(i): r = rng('valveshut', i); n = N(2.6); y = clack(n, 280, r, .005, .16, 18, .7) * 1.3 + body(n, r, 58, .16, .005) * 2.4 + bp(noise(n, r), 900, 9000, 1) * env(n, .03, .45, .12) * 1.1 + bp(noise(n, r), 150, 700) * env(n, .05, .5, .1) * 1.1 + clack(n, 210, r, .85, .12, 14, .6) * .6 + body(n, r, 50, .12, .85) * 1.2; return fin(y, .95, .3, i)
def pickup(): r = rng('pickup'); n = N(1.1); y = scrape(n, 300, 2400, r, 0, .2, 50) * .9 + cloth(n, r, .1, .4, .8) + clack(n, 480, r, .24, .06, 13, .8) * .9 + body(n, r, 96, .05, .24) * 1. + scrape(n, 900, 6000, r, .52, .09, 150) * .7 + clack(n, 560, r, .66, .06, 13) * 1.1 + body(n, r, 100, .04, .66) + modal(n, [1900, 2850], [.16, .1], [.12, .08], r, .66); return foley(y, .14, k=3)
def helm(): r = rng('helm'); n = N(2.4); y = clack(n, 640, r, .01, .03, 9) * .8 + body(n, r, 110, .03, .01) + clack(n, 700, r, .2, .03, 9) * .7 + clack(n, 420, r, .46, .06, 12) + body(n, r, 84, .06, .46) * 1.2 + sum(glass(n, [f, f * 2.002], r, .55 + k * .09, .35, .006) for k, f in enumerate((587.3, 880, 1174.7))) * .5 + servo(n, r, .6, 1.5, 70, 130) * .35; return fin(y, .9, .15, 7)
def deadpanel(): r = rng('deadpanel'); n = N(1.7); t = T(n); y = clack(n, 420, r, 0, .05, 12, .7) + body(n, r, 85, .08) * 1.4 + clack(n, 1500, r, .1, .02, 8) * .5 + sat(np.sin(2 * np.pi * np.cumsum(50 + 70 * np.exp(-np.maximum(0, t - .2) / .3)) / SR) * env(n, .05, .3, .12), 3) * .4 + clack(n, 1300, r, .62, .02, 8) * .4 + clack(n, 1250, r, .95, .02, 8) * .22; return fin(y, .9, .12, 8)
def poweron():
    """breaker slams, transformers take the load, floodlights strike one after another down the yard: 5 s stereo"""
    r = rng('poweron'); n = N(5.); t = T(n); y = clack(n, 300, r, .005, .14, 18, .9) * 1.4 + body(n, r, 48, .2, .005) * 3 + hp(noise(n, r) * env(n, .0002, .02), 2000) * 2 + sum(hp(noise(n, r) * env(n, .0001, .006, a), 1800) * 1.4 for a in (.09, .14, .23)); swellup = np.clip((t - .15) / 1.6, 0, 1) ** 1.5 * np.clip((5 - t) / 1.6, 0, 1); y += sat(sum(np.sin(2 * np.pi * 50 * k * t * 1.0) * a for k, a in ((1, .5), (2, .8), (3, .3), (4, .5), (6, .3), (10, .15))), 1.5) * swellup * .55
    o = st(y); ir = space('yard', 33)
    for k, a in enumerate((.75, 1.3, 1.8, 2.25, 2.7, 3.2)): m = N(.7); z = clack(m, 520 - 30 * k, r, 0, .09, 14, .7) * .9 + body(m, r, 90, .06) * 1.2; o = mix(n, (o, 1, 0), (pan(lp(z, 5200 * .8 ** k), (-.2, .3, -.5, .6, -.8, .8)[k]), .8 * .86 ** k, a))
    return finish(norm(clip(norm(o + conv(o, ir)[:n] * .5, 1.3))), .8)
def railclank(i):
    """buffers taking up slack along a far train"""
    r = rng('railclank', i); n = N(4.); y = np.zeros(n); at, gap = .02, r.uniform(.1, .16)
    for k in range((9, 5, 12)[i]): y += (clack(n, r.uniform(240, 330), r, at, .09, 13, .5) + body(n, r, 72, .08, at) * 1.4) * (.45 + .55 * np.sin(np.pi * (k + 1) / 13)); at += gap; gap *= .95
    return far(lp(y, 2200), 'yard', 20 + i, 1., .25, 2400)
def shiphorn():
    """the Meridian's own horn, from under it"""
    r = rng('shiphorn'); n = N(6.5); t = T(n); e = np.clip(t / .18, 0, 1) * np.clip((3.6 - t) / .35, 0, 1); y = sum(sat(sum(np.sin(2 * np.pi * k * np.cumsum(f * (1 - .03 * np.exp(-t / .1))) / SR + k) / k ** .7 for k in range(1, 10)) * .45, 1.8) for f in (HZ(D2), HZ(45), HZ(54))) * e * .5 + bp(noise(n, r), 200, 1800) * e * .2; y = lp(peak(y, 300, 4, 1.2), 2200); w = conv(y, space('deck', 9))[:n]; w2 = conv(y, space('hold', 9))[:n]; return finish(norm(st(y) * .6 + w * .5 + w2 * .3), 1.2) * .92
# ---------------------------------------------------------------- score, level 2: 'Dead Reckoning'
# D minor going round D | Bb | F | C, two bars each. Its tune is minor all the way down through the ship and turns major when the sun comes up.
ROOT = [26, 26, 22, 22, 29, 29, 24, 24]
def theme(third): return [(0, 1.5, 62), (1.5, .5, 64), (2, 2, third), (4, 3.8, 69), (8, 1.5, 70), (9.5, .5, 69), (10, 2, 65), (12, 2.8, 74), (15, 1, 72), (16, 1.5, 72), (17.5, .5, 69), (18, 2, 65), (20, 1.8, 67), (22, 2, 69), (24, 1.5, 67), (25.5, .5, 64), (26, 2, 72), (28, 2, 76), (30, 2, 74)]
def horn(m, sec, r, bright=1.):
    n = N(sec); t = T(n); v = 1 + .003 * np.sin(2 * np.pi * 4.7 * t) * np.clip((t - .35) / .5, 0, 1); f = HZ(m) * v * (1 - .018 * np.exp(-t / .03)); o = np.zeros((n, 2)); e = np.clip(t / .07, 0, 1) ** 1.3 * np.clip((sec - t) / .12, 0, 1)
    for d, p in ((-.0032, -.5), (0, 0), (.0036, .5)): ph = (np.cumsum(f * (1 + d)) / SR + r.uniform()) % 1; x = 2 * ph - 1; x = lp(x, 620 * bright, 1) * .8 + lp(x, 1900 * bright, 2) * (.35 + .65 * np.sin(np.pi * np.clip(t / sec, 0, 1)) ** .7) * .55; o += pan(hp(x, 90) * e, p) / 3
    return o
def choir(m, sec, r, a=.7, b=.9): n = N(sec); y = pad_note(m, sec, r, 2600, 5); return sum(peak(y, f, g, 3) for f, g in ((640, 9), (1080, 8), (2700, 6))) / 5 * swell(n, a, b)[:, None]
CH = [(50, 57, 62), (46, 53, 62), (48, 53, 57), (48, 55, 60)]   # open voicings, no third over D
def drone2():
    r = rng('drone2'); o = np.zeros((L16, 2)); w = np.zeros((L16, 2)); B = lambda b: N(b * BEAT)
    for k in range(8):
        root = ROOT[(k * 2) % 8]
        for j, m in enumerate((root, root + 12, root + 19)): sec = 2 * BAR + 2.2; cadd(o, pad_note(m, sec, r, (420, 560, 720)[j]) * swell(N(sec), 2.2, 2.2)[:, None], B(8 * k) - N(1.1), (.8, .55, .3)[j])
        for m in CH[k % 4]: cadd(o, pad_note(m + 12, 2 * BAR + 1.6, r, 900) * swell(N(2 * BAR + 1.6), 2.4, 1.6)[:, None], B(8 * k), .07)
    for at, d, m in theme(65): cadd(w, horn(m - 12, d * BEAT, r, .55), B(32 + at), .22)             # far away, an octave down
    for beat, m in ((3, 74), (7, 69), (19, 77), (27, 72), (37, 81), (53, 76)): cadd(w, pan(bowed(m + 12, 4.5, r), r.uniform(-.7, .7)), B(beat), .045)
    for beat in (4, 20, 44): cadd(w, pan(bell(50, r, 3.), .3), B(beat), .16)                              # a ship's bell somewhere forward
    return master(o * .8 + cconv(o, HALL) * .3 + w + cconv(w, HALL) * 1.2, .8)
def pulse2():
    r = rng('pulse2'); o = np.zeros((L8, 2)); pat = {0: 1., 3: .75, 6: .85, 8: .6, 11: .7, 14: .8}
    for b in range(8):
        for s in range(16):
            a = pat.get(s, .22); m = ROOT[b] + 12 + {0: 0, 3: 7, 6: 12, 8: 0, 11: 7, 14: 12}.get(s, 0); n = N(.2); x = saw(HZ(m), n, r) + saw(HZ(m), n, r, .005) + .5 * saw(HZ(m + 12), n, r); x = lp(x, 300 + 1500 * a, 2) * env(n, .004, .035 + .05 * a) + bp(noise(n, r), 1500, 5000) * env(n, .001, .006) * .25; cadd(o, pan(x, (-.3, .3)[s % 2] * (1 if b % 2 else -1)), N((b * 16 + s) * BEAT / 4), a * .55)
        cadd(o, boom(r, 44, .24, .3), N(b * BAR), .6); cadd(o, boom(r, 44, .2, .2), N(b * BAR + 1.5 * BEAT), .34)
    return master(fx(o, .2), .85)
def drive2():
    """bass and percussion in one: the engine room as a drum kit"""
    r = rng('drive2'); o = np.zeros((L8, 2)); w = np.zeros((L8, 2)); G = lambda s: N(s * BEAT / 4); K = 'x..x..x...x..x..'
    for b in range(8):
        fill = b in (3, 7)
        for s in range(16):
            at = b * 16 + s
            if K[s] == 'x':
                cadd(o, boom(r, 49, .19), G(at), 1. if s == 0 else .78); n = N(.3); f = HZ(ROOT[b] + 12); t = T(n); x = sum(saw(f, n, r, d) for d in (-.007, 0, .008)) / 3 + .5 * saw(f / 2, n, r); c = np.exp(-t / .06); x = lp(x, 420) * (1 - c) + lp(x, 2300) * c; x = sat(x * (env(n, .002, .11) + .1 * env(n, .002, .3)) * 2.2, 2.6); x = x * .7 + bp(x, 700, 2600) * .7; cadd(o, x * np.clip((n / SR - t) / .02, 0, 1), G(at), .62)
            if s in (4, 12): cadd(o, snare(r), G(at), .5); cadd(w, pan(clang(r, 420 if s == 4 else 370, .24), .3 if s == 4 else -.3), G(at), .42)     # hammer on pipe
            if fill and s >= 10: cadd(w, pan(boom(r, 74 + 8 * (s % 4), .14, .8), .7 * (-1) ** s), G(at), .4)
            cadd(o, pan(tick(r, 6400 if s % 2 else 4800, .008 if s % 4 else .022), .4 * (-1) ** s), G(at) + r.integers(0, 100), .2 * (1, .4, .65, .45)[s % 4])
        if b % 4 == 0: cadd(w, boom(r, 35, .6, 1.4), G(b * 16), .8); cadd(w, clang(r, 170, .6), G(b * 16), .28)
    return master(fx(o + w * .7, .1) + cconv(w, HALL) * .45, .92, -14, 3)
def high2():
    r = rng('high2'); o = np.zeros((L8, 2)); cl = [(62, 65, 69, 76), (62, 65, 70, 77), (60, 65, 69, 76), (60, 64, 70, 73)]
    for k, ns in enumerate(cl):
        for m in ns: n = N(2 * BAR); cadd(o, pad_note(m, 2 * BAR, r, 3400, 4) * (swell(n, .9, .4) * (.4 + .6 * np.abs(np.sin(np.pi * T(n) / (BEAT / 4))) ** 1.5) * np.linspace(.65, 1.1, n))[:, None], N(k * 2 * BAR), .14)
        n = N(BAR * 1.4); m = ROOT[k * 2]; x = sum(saw(HZ(m + 12 * q), n, r, d) for q in (0, 1, 2) for d in (-.006, .005)) / 6; f = swell(n, .08, 2.); x = sat((lp(x, 380) + lp(x, 1600) * f ** 2) * f * 2.4, 2.4); cadd(o, pan(x, .15), N(k * 2 * BAR), .55); cadd(o, clang(r, 220, .5), N(k * 2 * BAR), .2)
    for s in range(128):
        if s % 8 in (0, 3, 6): n = N(.12); m = (86, 87, 86, 81)[(s // 8) % 4]; cadd(o, pan(lp(saw(HZ(m), n, r) + saw(HZ(m), n, r, .004), 5200) * env(n, .003, .03), .5 * (-1) ** s), N(s * BEAT / 4), .11)
    return master(fx(o, .32), .85)
def rise2():
    """horns take the tune, in the major, over a choir: it enters while the fight is still on"""
    r = rng('rise2'); o = np.zeros((L8, 2)); B = lambda b: N(b * BEAT); full = [(50, 57, 62, 66), (46, 53, 58, 65), (53, 57, 60, 65), (48, 55, 60, 64)]
    for k, ns in enumerate(full):
        for m in ns: cadd(o, choir(m, 2 * BAR + .9, r), B(8 * k) - N(.35), .34)
    for at, d, m in theme(66): cadd(o, horn(m, d * BEAT, r, 1.15), B(at), .55); cadd(o, horn(m - 12, d * BEAT, r, .8), B(at), .38)
    return master(o + cconv(o, HALL) * .45, .88)
def sun2():
    """full daylight: strings carry the tune above, bells run underneath, timpani and swelling metal"""
    r = rng('sun2'); o = np.zeros((L8, 2)); w = np.zeros((L8, 2)); B = lambda b: N(b * BEAT); arp = [(62, 66, 69, 74), (62, 65, 70, 74), (65, 69, 72, 77), (64, 67, 72, 76)]
    for at, d, m in theme(66):
        for q, g in ((12, .5), (24, .2)): n = N(d * BEAT + .12); cadd(o, pad_note(m + q, d * BEAT + .12, r, 5200, 5) * swell(n, .09, .16)[:, None], B(at), g)
    for k in range(4):
        for m in arp[k]: cadd(o, pad_note(m - 12, 2 * BAR + .8, r, 2400) * swell(N(2 * BAR + .8), .7, .9)[:, None], B(8 * k) - N(.3), .15)
        for q in (12, 24): cadd(o, pad_note(ROOT[2 * k] + q, 2 * BAR + .5, r, 700) * swell(N(2 * BAR + .5), .3, .5)[:, None], B(8 * k), .34 if q == 12 else .24)
        for s in range(16): cadd(w, pan(bell(arp[k][(0, 2, 1, 3)[s % 4]] + 12, r, .7), .6 * np.sin(s * 1.3)), B(8 * k + s / 2), .10 if s % 4 else .15)
        cadd(w, boom(r, HZ(ROOT[2 * k] + 12), .5, .5), B(8 * k), .75); [cadd(w, boom(r, HZ(ROOT[2 * k] + 12), .25, .4), B(8 * k + a), .3 + .1 * i) for i, a in enumerate((7, 7.5))]
        n = N(BEAT * 2); z = np.stack([bp(noise(n, r), 3000, 11000, 1) * (T(n) / (BEAT * 2)) ** 2.5 for _ in (0, 1)], 1); cadd(w, z, B(8 * k + 6), .28); m = N(2.4); cadd(w, np.stack([bp(noise(m, r), 3500, 12000, 1) * env(m, .002, .6) for _ in (0, 1)], 1), B(8 * k), .26)
    return master(o * .9 + cconv(o, HALL) * .5 + w * .8 + cconv(w, HALL) * .5, .88)
def rail1():
    """level 1, across the tracks: rail joints for a drum, a plucked wire, cold air. 8 bars."""
    r = rng('rail1'); o = np.zeros((L8, 2)); w = np.zeros((L8, 2)); B = lambda b: N(b * BEAT)
    for b in range(8):
        for a, g in ((0, .8), (.25, .6), (2, .6), (2.25, .45)): cadd(o, pan(lp(clang(r, 300, .07), 2600) * .6 + pad(boom(r, 62, .08, .5), N(1.4)) * .7, -.25 if a < 1 else .25), B(4 * b + a), g * .42)
        for s in range(8): cadd(o, pan(tick(r, 3600, .02), .5 * (-1) ** s), B(4 * b + s / 2), .07 if s % 2 else .035)
    for beat, m in ((1, 62), (2.5, 69), (3, 63), (9, 62), (10.5, 69), (11, 72), (17, 58), (18.5, 65), (19, 63), (25, 60), (26.5, 67), (27.5, 63)): n = N(1.8); cadd(w, pan(modal(n, [HZ(m) * k * (1 + .0006 * k * k) for k in range(1, 9)], [.5 / k ** .5 for k in range(1, 9)], [1 / k for k in range(1, 9)], r, 0, .0006), r.uniform(-.5, .5)), B(beat), .20)
    for bar, m in ((0, 74), (2, 75), (4, 70), (6, 72)): cadd(w, pan(bowed(m, 4.6, r), .5 * (-1) ** (bar // 2)), B(4 * bar), .09)
    return master(o + w + cconv(o + w, BIG) * .5, .82)
def out_(o, n, wet, fade, drive=1.2): o = o[:n]; return finish(norm(clip(norm(comp(cfilt(o + conv(o, HALL)[:n] * wet, tilt), -16, 2, .01, .3), drive))), fade) * .92
def st_power():
    """the yard answers: D opens to a wide F, bells climbing"""
    r = rng('stpower'); n = N(6.); o = np.zeros((n + N(3), 2)); chord(o, (26, 38, 45), .1, 2.6, r, .34, 900, .2, 1.); chord(o, (29, 41, 48, 57, 64), 1.8, 4., r, .3, 2000, .6, 2.4); [cadd(o, pan(bell(m, r, 1.8), r.uniform(-.5, .5)), N(a), .24) for a, m in ((.6, 62), (1.2, 69), (1.8, 72), (2.4, 76), (3., 81))]; cadd(o, boom(r, 43, .6, .5), N(1.8), .7); return out_(o, n, .5, 1.5)
def st_engines():
    """her heart stops"""
    r = rng('stengines'); n = N(6.5); o = np.zeros((n + N(3), 2)); t = T(n); cadd(o, boom(r, 34, .9, .8), 0, .9); m = N(3.4); g = 1 - .5 * np.clip(T(m) / 3.2, 0, 1) ** 1.5; x = sum(2 * (np.cumsum(HZ(k) * g * (1 + d)) / SR % 1) - 1 for k in (26, 38, 45) for d in (-.005, .004)) / 6; cadd(o, st(lp(x, 700) * swell(m, .05, 2.6)), 0, .8); chord(o, (38, 45, 53), 2.6, 3.8, r, .2, 800, 1.2, 2.2); [cadd(o, bell(k, r, 2.4), N(a), .2) for a, k in ((3.1, 74), (4., 69))]; return out_(o, n, .55, 2.)
def st_complete2():
    """landfall: lands in D major whatever bar the fight ended on, horns finish the sentence"""
    r = rng('complete2'); n = N(13.); o = np.zeros((n + N(8), 2)); cadd(o, boom(r, 37, .9, 1.1), 0, .9); m = N(3.); cadd(o, np.stack([bp(noise(m, r), 3000, 12000, 1) * env(m, .002, .8) for _ in (0, 1)], 1), 0, .3)
    for at, sec, ns in ((0, 3., (38, 50, 57, 62, 66)), (2.4, 3., (34, 46, 53, 62, 65)), (4.8, 3., (36, 48, 55, 60, 64)), (7.2, 5.8, (26, 38, 50, 57, 62, 66, 69, 76))): chord(o, ns, at, sec, r, .26, 2300, .25, 1. if at < 7 else 4.); [cadd(o, choir(m_, sec, r, .3, .9 if at < 7 else 3.), N(at), .2) for m_ in ns[2:6]]
    for at, d, m in ((0, .9, 69), (.9, .3, 74), (1.2, 1.2, 78), (2.4, .9, 77), (3.3, .3, 74), (3.6, 1.2, 70), (4.8, .9, 72), (5.7, .3, 74), (6., 1.2, 76), (7.2, 4.4, 74)): cadd(o, horn(m - 12, d, r, 1.1), N(at), .5); cadd(o, pad_note(m, d + .1, r, 4800) * swell(N(d + .1), .08, .15)[:, None], N(at), .3)
    for at, m in ((7.2, 86), (7.8, 81), (8.4, 78), (9., 88), (10.2, 86)): cadd(o, pan(bell(m, r, 2.), r.uniform(-.5, .5)), N(at), .16)
    cadd(o, boom(r, 37, 1., .9), N(7.2), .85); return out_(o, n, .5, 3.)
