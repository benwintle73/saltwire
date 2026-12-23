"""Weapons: KV-40 Marrow carbine, Dockhand 12 shotgun, Tidewatch rifle, tails, and all weapon handling."""
from dsp import *
def blast(n, r, T0, crack, crack_tau, f0, f1, sw, body_tau, mid, mid_tau, grit, grit_tau, gb=(900, 5200)):
    """layered gunshot, returns mono core + stereo grit"""
    t = T(n)
    fr = friedlander(n, T0, 1.5) * 1.1 + nwave(n, .00028) * .7                      # pressure front
    cr = hp(noise(n, r) * env(n, .00004, crack_tau), 1600) * 2.6 * crack               # crack
    bd = sat(sweep(n, f0, f1, sw, .9) * env(n, .0006, body_tau), 2.2)                  # chest thump
    sub = np.sin(2 * np.pi * f1 * 1.05 * t) * env(n, .008, body_tau * 1.3) * .35
    md = sat(bp(noise(n, r), 190, 950) * env(n, .0004, mid_tau) * 4, 2.4) * mid
    boom = sat(shelf(bp(noise(n, r), 130, 2600, 1), 700, -4) * (env(n, .0008, body_tau * .5) + .3 * env(n, .004, body_tau * 1.4)) * 5, 2.2) * mid  # broadband body: what makes it a gun and not a kick drum
    core = fr * .9 + cr + bd * .68 + sub * .45 + md * 1.15 + boom * 1.35
    g = [sat(bp(noise(n, r), *gb) * (env(n, .0003, grit_tau) + .22 * env(n, .002, grit_tau * 4)) * 5, 3.2, .15) * grit for _ in (0, 1)]
    return core, np.stack(g, 1)
def carbine(i):
    r = rng('carbine', i); n = N(.40); v = lambda a, s=.05: a * r.uniform(1 - s, 1 + s)
    core, g = blast(n, r, v(.0011), v(1.0), v(.0032), v(190), v(52, .02), v(.015), v(.033), v(.66), v(.017), v(.5), v(.015))
    # bolt: carrier back at ~11 ms, home at ~46 ms (well inside the 83 ms cycle), plus a buffer-tube 'tunk'
    b1 = clack(n, v(1450), r, v(.011, .1), .014, 8, .8); b2 = clack(n, v(1120), r, v(.046, .05), .022, 10, .9)
    tube = modal(n, [v(332), v(518), v(871)], [.022, .018, .012], [.8, .6, .4], r, .047, .001)
    coil = np.sin(2 * np.pi * np.cumsum(2600 + 1900 * np.exp(-T(n) / .02)) / SR) * env(n, .001, .016) * .10  # near-future rail 'zip'
    air = hp(noise(n, r), 3800) * env(n, .004, .055) * .13
    x = st(core + b1 * .17 + b2 * .21 + tube * .16 + coil) + g + pan(air, -.3) + pan(hp(noise(n, r), 3800) * env(n, .004, .06) * .13, .3)
    x = peak(peak(x, 330, -3, 1.1), 3100, 2.5, .9)
    x = x - lp(x, 95) * (1 - np.exp(-np.maximum(0, T(n) - .028) / .02))[:, None] * .75               # sub gets out of the way before the next round (83 ms cycle)
    x = transient(mb(x, ((-13, 2.2, 3), (-15, 3, 3.5), (-17, 2.2, 4))), .8)
    return finish(norm(clip(norm(x, 2.5)), .96), .08)
def shotgun(i):
    r = rng('shotgun', i); n = N(.75); v = lambda a, s=.05: a * r.uniform(1 - s, 1 + s)
    core, g = blast(n, r, v(.0024), v(.95), v(.0055), v(150), v(38, .02), v(.034), v(.095), v(.95), v(.042), v(.62), v(.03), (650, 4600))
    second = friedlander(n, .004, 1.2, .0042) * .2                                        # wad/gas following the shot column
    roar = sat(pink(n, r) * env(n, .003, .12) * 3, 1.6); roar = bp(roar, 70, 1500) * .5
    stock = modal(n, [v(146), v(233), v(402), v(655)], [.05, .04, .03, .02], [1, .7, .5, .3], r, .003, .002) * .22
    x = st(core + second + roar + stock) + g + np.stack([hp(noise(n, r), 3000) * env(n, .004, .09) for _ in (0, 1)], 1) * .16
    x = peak(peak(x, 290, -2, 1), 2500, 2, .8); x = x * (1 + .9 * np.exp(-T(n) / .0014))[:, None]       # keep the front edge the loudest thing
    x = transient(mb(x, ((-11, 2.4, 3.5), (-14, 3, 3), (-17, 2.2, 3))), .7)
    x = clip(norm(x, 2.6)); x = x * (.78 + .22 * np.exp(-np.maximum(0, T(n) - .0012) / .0015))[:, None]; return finish(norm(x, .97), .2)
def enemy_core(r, n):
    v = lambda a, s=.06: a * r.uniform(1 - s, 1 + s)
    core, g = blast(n, r, v(.0008), v(.75), v(.0045), v(260), v(72), v(.011), v(.03), v(.8), v(.02), v(.75), v(.02), (1100, 3600))
    # hard, nasal: resonant suppressor-can plus a two-stage 'tk-chak'. Deliberately less sub than the player's gun.
    can = modal(n, [v(640), v(1010), v(1480), v(2210)], [.02, .018, .014, .01], [1, .8, .7, .4], r, .0003, .0005)
    pre = clack(n, v(2300), r, 0, .006, 6) * .16; bolt = clack(n, v(1750), r, v(.058), .018, 9) * .22
    return core * .8 + g.mean(1) * 1.2 + can * .5 + pre + bolt
def enemy_near(i):
    r = rng('enemy', i); n = N(.55); x = enemy_core(r, n); tail = conv(x, space('canyon', i))[:n].mean(1)
    x = transient(mb(peak(hp(x, 70), 1200, 3, .8) + tail * .16, ((-14, 2.5, 1), (-16, 3, 3), (-18, 2.5, 3))), .7); return finish(norm(clip(norm(x, 2.3)), .95), .15)
def enemy_far(i):
    """same gun at 40 m+: air has eaten the top, the ground wave and slapback arrive smeared"""
    r = rng('enemyfar', i); n = N(1.5); x = pad(enemy_core(r, N(.5)), n); w = conv(x, space('yard', 10 + i))[:n].mean(1); w2 = conv(x, space('canyon', 20 + i))[:n].mean(1)
    y = lp(x, 2100, 2) * .8 + lp(w, 1500) * .85 + lp(w2, 1900) * .5; y += sweep(n, 120, 58, .03) * env(n, .003, .07) * .5; y = comp(hp(y, 60), -20, 2.5, .003, .15, 3); return finish(norm(clip(norm(y, 1.3)), .92), .4)
def tail(gun, kind, i):
    """player shot tail, separate from the body so it can be choked on the next round"""
    r = rng('tail', gun, kind, i); src = (carbine if gun == 'c' else shotgun)(i); long = gun == 's'; n = N(dict(yard=1.9, int=1.7, tun=.95)[kind] * (1.12 if long else 1))
    if kind == 'yard':
        w = conv(src, space('canyon', 3 + i))[:N(3)]; w2 = conv(src, space('yard', 5 + i))[:N(3)]; y = pad(w, n) * .55 + pad(w2, n) * .8
        far = np.stack([lp(noise(n, r) * env(n, .12, .42 if long else .34), 900 if long else 1100) for _ in (0, 1)], 1); y += far * np.sqrt((y ** 2).mean() / (far ** 2).mean()) * .5  # roll over the water
    elif kind == 'int': y = pad(conv(src, space('warehouse', 5 + i)), n)
    else: y = pad(conv(src, space('tunnel', 5 + i)), n)
    y = hp(lp(shelf(y, 160, -5, False), 6500, 1), 90); fade = np.minimum(1, T(n) / .012)[:, None]                        # duck out of the way of the transient
    return finish(norm(comp(y * fade, -20, 2, .004, .2), .8), .5)
# ---- handling
def lay(n, *p): return mix(n, *p)
def body(n, r, f=120, tau=.02, at=0.):  # damped thud: falling pitch + low noise, not a tone
    t = np.maximum(0, T(n) - at); return (np.sin(2 * np.pi * f * (t + .006 * (1 - np.exp(-t / .006)))) * .32 + bp(noise(n, r), f * .8, f * 4.5, 1) * 1.5) * env(n, .0008, tau * .55, at)
def foley(x, room=.10, pk=.9, k=0):
    n = len(x); w = conv(x, space('hut', k))[:n].mean(1); return finish(norm(clip(norm(transient(comp(x + w * room, -20, 2.5, .003, .06), .5), 1.15)), pk), .03)
def cloth(n, r, at, dur, g=1.): return bp(noise(n, r), 500, 5200, 1) * np.where((T(n) > at) & (T(n) < at + dur), np.sin(np.pi * np.clip((T(n) - at) / dur, 0, 1)) ** 1.5, 0) * (.4 + .6 * np.abs(lp(r.standard_normal(n), 38, 1)) * 8) * g
def magout(i):
    r = rng('magout', i); n = N(.38); x = clack(n, 2300, r, .004, .010, 8) * .7 + scrape(n, 900, 6000, r, .03, .11, 120) * 1.4 + clack(n, 760, r, .125, .03, 9) * .6 + body(n, r, 150, .02, .125) * .5 + cloth(n, r, .12, .2, .35); return foley(x, k=i)
def magin(i):  # event = magazine seats; palm slap follows at +0.19..0.22 s (weapons/defs.js RELOAD)
    r = rng('magin', i); n = N(.5); x = clack(n, 620, r, .002, .035, 11, .8) + body(n, r, 118, .03, .002) + clack(n, 2600, r, .019, .012, 8) * .55 + scrape(n, 700, 4800, r, 0, .045, 110) * .5 + body(n, r, 135, .026, .203) * .9 + clack(n, 880, r, .203, .022, 9, .7) * .55 + bp(noise(n, r), 500, 3800) * env(n, .001, .012, .202) * 1.2 + cloth(n, r, .2, .2, .25); return foley(x, k=i)
def bolt(i):  # event = handle fully back; release at +0.08, home at +0.105
    r = rng('bolt', i); n = N(.42); x = clack(n, 1500, r, .002, .02, 9) * .6 + scrape(n, 1200, 7000, r, 0, .05, 160) * .5 + scrape(n, 900, 6000, r, .068, .042, 200, 1.) * .9 + clack(n, 980, r, .105, .034, 12, 1.) * 1.15 + body(n, r, 165, .022, .105) * .7 + modal(n, [2900, 4300, 6150], [.09, .07, .05], [.12, .09, .05], r, .105); return foley(x, k=i)
def shellin(i):  # event = shell pushed home
    r = rng('shellin', i); n = N(.28); x = clack(n, 840, r, .002, .018, 9) * .85 + body(n, r, 190, .015, .002) * .7 + clack(n, 1350, r, .012, .008, 6, .5) * .35 + scrape(n, 500, 3200, r, .004, .055, 90) * .8 + clack(n, 2300, r, .058, .012, 7) * .4 + modal(n, [2700, 3900], [.04, .03], [.14, .1], r, .06); return foley(x, k=i)
def pump(i):  # event = 20 ms before the back stop; forward stroke +0.06, locks at +0.195
    r = rng('pump', i); n = N(.46); x = scrape(n, 600, 5000, r, 0, .022, 150, .8) * .9 + clack(n, 720, r, .019, .03, 11) + body(n, r, 128, .024, .019) * .8 + scrape(n, 700, 5600, r, .075, .115, 170, .8) * .95 + clack(n, 560, r, .195, .042, 13, 1.) * 1.25 + body(n, r, 104, .034, .195) * 1.1 + clack(n, 2100, r, .204, .02, 7) * .4; return foley(x, .14, .94, i)
def dry(i): r = rng('dry', i); n = N(.16); x = clack(n, 2050, r, .001, .008, 8) + clack(n, 3400, r, .021, .006, 6) * .4 + body(n, r, 240, .008, .001) * .4; return foley(x, k=i)
def switch(i): r = rng('switch', i); n = N(.42); x = cloth(n, r, 0, .22, 1.1) + clack(n, 1100, r, .09, .02, 8) * .35 + clack(n, 700, r, .21, .03, 10) * .75 + body(n, r, 140, .02, .21) * .6 + clack(n, 2500, r, .245, .012, 7) * .3; return foley(x, k=i)
def adson(i): r = rng('adson', i); n = N(.2); x = cloth(n, r, 0, .11, 1.0) + clack(n, 1900, r, .052, .009, 7) * .32 + body(n, r, 170, .012, .052) * .3; return foley(x, .08, .7, i)
def adsoff(i): r = rng('adsoff', i); n = N(.2); x = cloth(n, r, 0, .14, 1.) + clack(n, 1300, r, .03, .008, 6) * .14; return foley(x, .08, .6, i)
