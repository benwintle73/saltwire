# Rail yard, level 1 section E: rolling stock, loco, shed, signal box, substation, gantries -> assets/models/level_rail.glb.bin. argv[1] = layout json, then optional function names (test build to /tmp)
# Wagons: origin = collider centre on the ground, long axis z. 'paint' is near white and gets its livery in level.js. onlamp/onsign wake with the power, offlamp glows until then.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from level_lib import *
from level_props import corr, sheet, lathe_x, Y, DK
L = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None; LT = {l['id']: l for l in L['lights']}; pi = np.pi; IRON, RUST, CREAM = '#5d5854', '#7d6656', '#d9d2bd'
TRACKS = [(-40, -35.0, 39), (-46.5, -35.0, 39), (-53, -35.0, 39), (-61.1, 8.6, 38.6)]
FX, BX = (0, pi / 2, 0), (0, -pi / 2, 0); side = lambda s: FX if s > 0 else BX
def rwheel(M, s, z, r=.46, x=.72, seg=14):  # wheel on the side s, tread, flange inside, dished face outside
    p = [(r + .028, -.06), (r + .028, -.04), (r, -.035), (r - .008, .07), (r * .80, .035), (r * .34, .035), (.001, .08)]
    q = [(a, s * b) for a, b in p]; V, F = lathe_x(q, seg); M.add(V, F if s > 0 else [f[::-1] for f in F], 'steel', '#8a837c', (s * x, r + .045, z), ang=35)
def axle(M, z, r=.46): M.cyl((-.72, r + .045, z), (.72, r + .045, z), .075, 8, 'steel', IRON); [rwheel(M, s, z, r) for s in (-1, 1)]
def bogie(M, z, n=2, pitch=1.75, r=.46):
    zs = [z + (i - (n - 1) / 2) * pitch for i in range(n)]; [axle(M, a, r) for a in zs]; h = (n - 1) / 2 * pitch; c = r + .045
    for s in (-1, 1):
        prof = [(-h - .32, c - .14), (-h - .2, c - .20), (-h + .30, c - .12), (-h + .55, c - .26), (h - .55, c - .26), (h - .30, c - .12), (h + .2, c - .20), (h + .32, c - .14), (h + .30, c + .20), (h - .15, c + .34), (.45, c + .46), (-.45, c + .46), (-h + .15, c + .34), (-h - .30, c + .20)]
        M.extrude(prof, .14, 'steel', IRON, (s * 1.05, 0, z), BX, b=.018)
        for a in zs: M.b2((s * 1.08, c - .17, a - .15), (s * 1.24, c + .15, a + .15), 'steel', '#6b6560', .02); M.cyl((s * 1.24, c, a), (s * 1.30, c, a), .095, 8, 'steel', '#8c7a55')
        for i in range(n - 1):
            m = (zs[i] + zs[i + 1]) / 2; [M.lathe([(.055 + .018 * (k % 2), k * .048) for k in range(6)], 6, 'steel', '#8a7f74', (s * 1.17, c - .16, m + q), ang=20) for q in (-.17, .17)]; M.b2((s * 1.10, c + .10, m - .30), (s * 1.25, c + .19, m + .30), 'steel', '#6b6560', .012); M.b2((s * 1.10, c - .24, m - .30), (s * 1.25, c - .16, m + .30), 'steel', '#6b6560', .012)
        [M.b2((s * .66, c - .20, a + q * (r + .05) - .04), (s * .80, c + .12, a + q * (r + .05) + .04), 'steel', '#4d4945', .01) for a in zs for q in (-1, 1)]
    M.b2((-1.02, c + .10, z - .24), (1.02, c + .42, z + .24), 'steel', IRON, .02)
def coupler(M, z, s, y=.92):  # centre buffer coupler, hoses, hand rail; s = outward sign
    M.b2((-.11, y - .10, z), (.11, y + .10, z + s * .16), 'steel', IRON, .02); M.b2((-.17, y - .15, z + s * .10), (.05, y + .15, z + s * .20), 'steel', '#7a7068', .03); M.b2((.07, y - .12, z + s * .10), (.15, y + .12, z + s * .17), 'steel', '#7a7068', .02)
    for x in (-.42, .42): M.tube([(x, y + .02, z), (x, y - .02, z + s * .08), (x * .96, y - .34, z + s * .10), (x * .70, y - .46, z + s * .11), (x * .5, y - .36, z + s * .12)], .022, 6, 'rubber'); M.cyl((x, y + .02, z), (x, y + .02, z + s * .05), .035, 6, 'steel', '#a03020')
def under(M, h=5.9, y=1.0, pat=0):  # frame, truss rods, brake gear. a dark keel plate keeps the far side out of sight
    M.b2((-.17, y - .34, -h - .2), (.17, y, h + .2), 'steel', IRON, .015); M.b2((-.02, .09, -h + .2), (.02, y - .2, h - .2), 'rubber', '#3a3a3a', 0)
    for z in (-h - .32, h + .32): M.b2((-1.38, y - .22, z - .06), (1.38, y + .02, z + .06), 'steel', IRON, .015); coupler(M, z, np.sign(z), y - .12)
    for z in np.linspace(-2.4, 2.4, 5): M.b2((-1.3, y - .14, z - .04), (1.3, y - .02, z + .04), 'steel', IRON, 0)
    r = np.random.default_rng(pat); M.cyl((.55, .62, -1.1), (.55, .62, .5), .19, 12, 'steel', '#4b4f52', bev=.03); M.b2((-.95, .42, -.5), (-.45, .88, .3), 'steel', '#4b4f52', .02); M.cyl((-.70, .62, .7), (-.70, .62, 1.3), .16, 10, 'steel', '#4b4f52', bev=.02); M.tube([(.4, .72, .5), (.2, .74, 1.2), (.25, .70, 2.6)], .018, 5, 'steel'); M.tube([(-.6, .55, .3), (-.58, .52, .7)], .02, 5, 'steel')
    for s in (-1, 1): M.b2((s * 1.02, .30, -1.9), (s * 1.10, .88, 1.9), 'steel', '#4a4541', .012); [M.b2((s * 1.10, .34 + k * .17, -1.85), (s * 1.115, .37 + k * .17, 1.85), 'steel', '#6b625a', 0) for k in range(3)]
    for z in (-4.35, 4.35): bogie(M, z)
def grab(M, x, z, y0, y1, s, w=.42):  # corner ladder on a side wall
    for q in (-w / 2, w / 2): M.b2((x + s * .02, y0, z + q - .012), (x + s * .045, y1, z + q + .012), 'steel', '#8d8a86', 0)
    for y in np.arange(y0 + .1, y1, .34): M.cyl((x + s * .04, y, z - w / 2), (x + s * .04, y, z + w / 2), .011, 5, 'steel', '#8d8a86', capb=False, capt=False)
def boxcar():
    M = Mesh('boxcar'); h = 6.18; W = 1.355; under(M)
    M.b2((-W, 1.02, -h), (W, 3.52, h), 'paint', '#efefef', .02); M.extrude([(-W - .02, 3.50), (W + .02, 3.50), (W + .02, 3.56), (.8, 3.76), (0, 3.83), (-.8, 3.76), (-W - .02, 3.56)], 2 * h + .10, 'paint', '#9a9a96', n=1, ang=30)
    for z in np.linspace(-h + .1, h - .1, 15): M.extrude([(-W - .03, 3.50), (W + .03, 3.50), (W + .03, 3.575), (.8, 3.785), (0, 3.855), (-.8, 3.785), (-W - .03, 3.575)], .06, 'paint', '#8f8f8b', (0, 0, z))
    for x in (-.24, 0, .24): M.b2((x - .10, 3.875, -h), (x + .10, 3.90, h), 'steel', '#8c8880', 0)
    for z in np.linspace(-h + .3, h - .3, 8): M.b2((-.36, 3.80, z - .025), (.36, 3.876, z + .025), 'steel', IRON, 0)
    for s in (-1, 1):
        M.b2((s * (W - .01), 1.0, -h - .02), (s * (W + .045), 1.16, h + .02), 'paint', '#c9c9c9', .008); M.b2((s * (W - .01), 3.40, -h - .02), (s * (W + .045), 3.52, h + .02), 'paint', '#c9c9c9', .008)
        for z in [q * a for a in (1.62, 2.36, 3.12, 3.88, 4.64, 5.40, 6.12) for q in (-1, 1)]: M.b2((s * W, 1.14, z - .035), (s * (W + .04), 3.42, z + .035), 'paint', '#e2e2e2', .010)
        for z in [q * a for a in (1.99, 2.74, 3.5, 4.26, 5.02, 5.76) for q in (-1, 1)]: M.b2((s * W, 1.16, z - .33), (s * (W + .012), 3.40, z + .33), 'paint', '#f4f4f4', .008)
        # plug door on rails, corrugated, with a long lock bar
        for y in (1.10, 3.36): M.b2((s * W, y - .035, -1.5), (s * (W + .055), y + .035, 3.4), 'steel', '#7d7872', .006)
        S = corr(1.22, 3.28, .34, .028, .30, .20); V = [(s * (W + .042 - d - .0) if 0 else s * (W + .014 + (.028 + d)), y, z) for y, d in S for z in (-1.42, 1.42)]; M.add(V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1][::1 if s > 0 else -1] for i in range(len(S) - 1)], 'paint', '#d2d2d2', ang=20)
        for z in (-1.44, 1.44): M.b2((s * W, 1.16, z - .05), (s * (W + .05), 3.32, z + .05), 'paint', '#c4c4c4', .008)
        for z in (-.95, .95): M.cyl((s * (W + .055), 1.10, z), (s * (W + .055), 3.36, z), .017, 6, 'steel', '#a39e96'); [M.b2((s * (W + .02), y - .04, z - .05), (s * (W + .07), y + .04, z + .05), 'steel', '#8a857e', 0) for y in (1.4, 2.2, 3.05)]; M.b2((s * (W + .05), 2.05, z), (s * (W + .066), 2.09, z - np.sign(z) * .5), 'steel', '#b5b0a8', .004)
        grab(M, s * (W + .0), 5.76, 1.05, 3.5, s); grab(M, s * (W + .0), -5.76, 1.05, 2.1, s)
        M.quad((s * (W + .0135), 2.4, 5.02), .62, 1.6, 'decal', 'st_rust', side(s)); M.quad((s * (W + .0135), 2.6, -3.5), .62, 1.5, 'decal', 'st_grime', side(s)); M.quad((s * (W + .0135), 2.7, -5.76), .6, 1.3, 'decal', 'st_rust', side(s)); M.quad((s * (W + .0135), 2.75, 1.99), .6, 1.2, 'decal', 'st_grime', side(s))
        M.quad((s * (W + .0145), 1.52, -5.02 * s), .60, .225, 'decal', 'raildata', side(s))
    for e in (-1, 1):
        S = corr(1.2, 3.42, .37, .05, .22, .22); V = [(x, y, e * (h + .012 + .05 + d)) for y, d in S for x in (-W + .06, W - .06)]; M.add(V, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2][::1 if e > 0 else -1] for i in range(len(S) - 1)], 'paint', '#e6e6e6', ang=24)
        for x in (-W + .03, W - .03): M.b2((x - .05, 1.02, e * h), (x + .05, 3.52, e * (h + .08)), 'paint', '#cfcfcf', .01)
        M.b2((-W, 1.02, e * h), (W, 1.2, e * (h + .08)), 'paint', '#cfcfcf', .01); [M.cyl((-.98 - .0, y, e * (h + .12)), (-.56, y, e * (h + .12)), .011, 5, 'steel', '#8d8a86') for y in np.arange(1.3, 3.6, .34)]; [M.b2((x - .012, 1.2, e * (h + .06)), (x + .012, 3.6, e * (h + .13)), 'steel', '#8d8a86', 0) for x in (-.98, -.56)]
        M.quad((.55, 2.9, e * (h + .068)), .3, .3, 'decal', 'load', (0, 0 if e > 0 else pi, 0), off=.002)
    M.lathe([(.20, -.012), (.225, 0), (.20, .012)], 14, 'steel', '#a03020', (.62, 2.35, h + .16), (pi / 2, 0, 0), capb=False, capt=False); [M.cyl((.62 - .2 * np.cos(a), 2.35 - .2 * np.sin(a), h + .16), (.62 + .2 * np.cos(a), 2.35 + .2 * np.sin(a), h + .16), .010, 4, 'steel') for a in (.3, 1.35, 2.4)]; M.cyl((.62, 2.35, h + .05), (.62, 2.35, h + .17), .02, 6, 'steel'); return M.bake(30, 1.3)
def marks():  # livery decals, one set per wagon
    out = []; X = 1.4015
    for k, (big, w, hh, y, extra) in enumerate((('rk_orlock', 4.3, .645, 2.85, 'graf0'), ('rk_corrow', 4.3, .48, 2.95, None), ('rk_orlock', 4.3, .645, 2.85, 'graf1'), ('marrowtxt', 4.0, .79, 2.8, None), ('rk_corrow', 4.3, .48, 2.95, 'graf0'))):
        M = Mesh(f'bcm{k}')
        for s in (-1, 1):
            M.quad((s * X, y, -s * 3.8), w, hh, 'decal', big, side(s)); M.quad((s * X, 2.1, s * 3.88), 1.05, 1.05, 'decal', ['em6', 'em2', 'em6', 'em0', 'em2'][k], side(s))
            if extra and s == (1 if k % 2 == 0 else -1): M.quad((s * (X + .001), 1.78, -s * 3.7), 3.1, 1.55, 'decal', extra, side(s))
        out.append(M.bake(4, .1))
    M = Mesh('tcm0')
    for s in (-1, 1): M.quad((s * 1.327, 2.42, 0), 5.6, .627, 'decal', 'rk_sunder', side(s)); M.quad((s * 1.31, 2.40, s * 4.4), .52, .52, 'decal', 'hazmat', side(s))
    out.append(M.bake(4, .1)); return out
def flatcar(name='flatcar', half=6.5):
    M = Mesh(name); h = half - .32; d = h / 6.18; under(M, h - .28) if d > .99 else under(M, h - .28)
    for s in (-1, 1):
        M.extrude([(-h, .96), (-h, 1.16), (h, 1.16), (h, .96), (3.2, .92), (2.3, .62), (-2.3, .62), (-3.2, .92)][::-1], .08, 'paint', '#efefef', (s * 1.31, 0, 0), BX, b=.01)
        M.b2((s * 1.26, 1.13, -h), (s * 1.385, 1.18, h), 'paint', '#d9d9d9', .008)
        for z in np.linspace(-h + .45, h - .45, 9): M.b2((s * 1.34, .93, z - .08), (s * 1.40, 1.17, z + .08), 'steel', '#8a837a', .01); M.box((s * 1.372, 1.183, z), (.045, .006, .09), 'rubber', '#222222', 0)
        M.quad((s * 1.352, .80, -s * 1.2), 1.7, .19, 'decal', 'rk_corrow', side(s)); M.quad((s * 1.352, .80, s * 1.6), .5, .188, 'decal', 'raildata', side(s)); M.quad((s * 1.353, .8, .2), .9, .30, 'decal', 'st_rust', side(s))
    n = int(2 * h / .30)
    for i in range(n): z = -h + (i + .5) * 2 * h / n; M.box((0, 1.175, z), (2.50, .05, 2 * h / n - .012), 'wood', ['#a2937c', '#8b7d69', '#b3a184'][i * 7 % 3], 0)
    for z in (-h + .06, h - .06): M.b2((-1.385, .98, z - .06), (1.385, 1.2, z + .06), 'paint', '#d9d9d9', .012); M.quad((0, 1.08, z + .063 * np.sign(z)), 2.4, .15, 'decal', 'hazardr', (0, 0 if z > 0 else pi, 0))
    for z in (-3.4, 1.8): M.b2((-1.2, 1.2, z - .035), (1.2, 1.212, z + .035), 'rubber', '#c98a22', 0); [M.b2((x - .06, 1.2, z - .08), (x + .06, 1.235, z + .08), 'steel', '#a39e96', .008) for x in (-.7, .9)]
    M.tube([(-.9, 1.215, 3.2), (-.5, 1.215, 3.5), (-.1, 1.215, 3.3), (.3, 1.215, 3.7), (.8, 1.215, 3.6), (.6, 1.215, 4.1)], .017, 5, 'steel', '#8c7a68'); return M.bake(28, 1.2)
def tankcar():
    M = Mesh('tankcar'); under(M); R = 1.30; c = 2.36; h = 5.75; pr = [(.001, -h - .34), (.45, -h - .31), (.85, -h - .20), (1.12, -h - .03), (R, -h + .25)]; body = pr + [(R, -3.6), (R, -1.2), (R, 1.2), (R, 3.6)] + [(r, -y) for r, y in pr[::-1]]
    V, F = lathe_x(body, 28); M.add(V, F, 'paint', '#f0f0f0', (0, c, 0), BX, ang=40)  # box mapped: a lathe map pinches at the ends
    for z in (-5.4, -3.6, -1.2, 1.2, 3.6, 5.4): M.lathe([(R + .002, -.05), (R + .022, -.045), (R + .022, .045), (R + .002, .05)], 28, 'paint', '#cfcfcf', (0, c, z), (pi / 2, 0, 0), capb=False, capt=False, ang=30)
    for z in (-4.35, 4.35):  # saddles
        M.extrude([(-1.18, 1.02), (1.18, 1.02), (1.22, 1.75), (.95, 1.42), (.5, 1.16), (0, 1.07), (-.5, 1.16), (-.95, 1.42), (-1.22, 1.75)], .5, 'steel', IRON, (0, 0, z), b=.0)
    for s in (-1, 1):
        M.b2((s * 1.26, .98, -6.1), (s * 1.39, 1.13, 6.1), 'paint', '#c9c9c9', .012); M.b2((s * .9, 1.10, -2.6), (s * 1.38, 1.14, 2.6), 'steel', '#8c8880', .004); M.quad((s * 1.18, 1.142, 0), .4, 5.0, 'decal', 'grate', (-pi / 2, 0, 0))
        for z in (-2.5, 2.5): M.b2((s * 1.30, .5, z - .2), (s * 1.38, .54, z + .2), 'steel', '#8c8880', .006); [M.b2((s * 1.33, .5, z + q * .2 - .012), (s * 1.36, 1.0, z + q * .2 + .012), 'steel', '#8c8880', 0) for q in (-1, 1)]
        q = np.linspace(-.35, 1.25, 9); [M.tube([(s * (R + .06) * np.cos(a), c + (R + .06) * np.sin(a), z) for a in q], .016, 5, 'steel', '#a39e96') for z in (-.24, .24)]; [M.cyl((s * (R + .06) * np.cos(a), c + (R + .06) * np.sin(a), -.24), (s * (R + .06) * np.cos(a), c + (R + .06) * np.sin(a), .24), .012, 5, 'steel', '#a39e96') for a in np.linspace(-.3, 1.2, 7)]
        for z in (-3.1, 1.7, 5.0): M.quad((s * (R + .003), c - .05, z), .75, 1.2, 'decal', 'st_rust' if z > 0 else 'st_grime', side(s))
    M.lathe([(.44, 0), (.44, .16), (.50, .17), (.50, .22), (.40, .27), (.001, .29)], 18, 'paint', '#d5d5d5', (0, c + R - .04, 0), capb=False); [M.cyl((.45 * np.cos(a), c + R + .12, .45 * np.sin(a)), (.45 * np.cos(a), c + R + .22, .45 * np.sin(a)), .022, 6, 'steel') for a in np.arange(8) * pi / 4]
    M.b2((-.62, c + R + .02, -1.5), (-.46, c + R + .05, 1.5), 'steel', '#8c8880', 0); M.b2((.46, c + R + .02, -1.5), (.62, c + R + .05, 1.5), 'steel', '#8c8880', 0); M.rail([(-.72, c + 1.08, -1.5), (-.72, c + 1.08, 1.5)], h=.75, step=1.5, kick=False, tint='#c9a227', r=.016, seg=5); M.rail([(.72, c + 1.08, -1.5), (.72, c + 1.08, 1.5)], h=.75, step=1.5, kick=False, tint='#c9a227', r=.016, seg=5)
    M.cyl((0, c + R - .02, .85), (0, c + R + .22, .85), .07, 8, 'steel', '#a03020'); M.cyl((-.12, c + R + .16, .85), (.12, c + R + .16, .85), .016, 5, 'steel'); M.cyl((0, .55, 0), (0, 1.1, 0), .12, 10, 'steel', IRON); return M.bake(28, 1.3)
def loco():  # 4417 "Bracken": dual power shunter, full width body, raked nose to +z, pantograph up
    M = Mesh('loco'); RD, DR, W = '#b5401f', '#8d2f18', 1.355
    M.b2((-.2, .55, -7.5), (.2, 1.05, 7.3), 'steel', IRON, .02); M.b2((-.02, .1, -7), (.02, .8, 7), 'rubber', '#333333', 0); [bogie(M, z, 3, 1.5, .52) for z in (-4.85, 4.75)]
    M.b2((-1.34, .98, -7.62), (1.34, 1.20, 7.35), 'steel', '#4a4846', .02)
    # body shell: rounded cantrail, flat roof
    prof = [(-W, 1.16), (W, 1.16), (W, 3.28), (W - .06, 3.52), (W - .24, 3.70), (W - .55, 3.78), (-W + .55, 3.78), (-W + .24, 3.70), (-W + .06, 3.52), (-W, 3.28)]; M.extrude(prof, 12.4, 'paint', RD, (0, 0, -1.4), ang=40, n=4)
    N = [(4.75, 1.16), (7.40, 1.16), (7.56, 1.42), (7.44, 2.28), (7.12, 2.52), (6.30, 3.50), (5.95, 3.74), (4.75, 3.79)]; M.extrude(N, 2 * W, 'paint', RD, (0, 0, 0), BX, b=.05, ang=35)
    # nose: cream chevrons, lamp pods, windscreen, plough
    sl = lambda t, o=0.: (7.12 - .82 * t + o * .77, 2.52 + .98 * t + o * .64)  # along the windscreen
    a = np.arctan2(.98, .82); th = -(pi / 2 - a)
    for x in (-.655, .655): z, y = sl(.47, .012); M.box((x, y, z), (1.20, 1.06, .03), 'paint', '#15191b', .03, (th, 0, 0)); z, y = sl(.47, .030); M.box((x, y, z), (1.06, .92, .02), 'dglass', b=.0, rot=(th, 0, 0)); z, y = sl(.12, .055); z2, y2 = sl(.72, .055); M.strut((x - .30, y, z), (x + .18, y2, z2), .018, .018, 'rubber'); z, y = sl(1.02, .05); M.box((x, y, z + .04), (1.22, .035, .24), 'paint', '#15191b', .01, (th + .9, 0, 0))
    for s in (-1, 1):
        V = [(0, 1.62), (0, 1.98), (s * W * .985, 2.36), (s * W * .985, 2.00)]; zf = lambda y: 7.56 - (y - 1.42) * .1395 + .008; M.add([(x, y, zf(y)) for x, y in V], [[0, 1, 2, 3] if s < 0 else [3, 2, 1, 0]], 'paint', CREAM)
        M.b2((s * .60, 1.30, 7.42), (s * 1.20, 1.60, 7.60), 'paint', '#101416', .03); [(M.cyl((s * q, 1.45, 7.59), (s * q, 1.45, 7.635), .105, 14, 'steel', '#d8dcde'), M.lathe([(.001, 0), (.078, 0)][::-1], 14, 'lamp', at=(s * q, 1.45, 7.640), rot=(pi / 2, 0, 0)) if 0 else M.sw((s * q, 1.45, 7.632), (.13, .13, .012), 'warm', 'lamp')) for q in (.76,)]; M.cyl((s * 1.03, 1.45, 7.59), (s * 1.03, 1.45, 7.63), .085, 12, 'steel', '#d8dcde'); M.sw((s * 1.03, 1.45, 7.632), (.09, .09, .01), 'red', 'sign')
        M.tube([(s * 1.28, 1.25, 7.52), (s * 1.33, 1.3, 7.62), (s * 1.33, 2.2, 7.52), (s * 1.28, 2.3, 7.42)], .018, 6, 'steel', '#d8d2be')
        # plough and steps
        M.add([(0, .16, 7.76), (0, .86, 7.58), (s * 1.34, .86, 7.40), (s * 1.34, .16, 7.60)], [[0, 1, 2, 3][::-1 if s > 0 else 1], [0, 1, 2, 3][::1 if s > 0 else -1]], 'paint', '#4b4f52'); ang_ = np.arctan2(.32, 1.34); M.quad((s * .67, .50, 7.655), 1.34, .28, 'decal', 'hazard', (-.40, s * .235, 0), off=.012)
    M.b2((-1.34, .84, 7.28), (1.34, 1.18, 7.50), 'steel', '#4a4846', .03); coupler(M, 7.5, 1, .98); M.b2((-.42, 2.10, 7.40), (.42, 2.36, 7.478), 'paint', '#101416', .02); M.quad((0, 2.235, 7.482), .62, .233, 'decal', 'n4417'); M.sw((0, 3.62, 6.22), (.46, .10, .10), 'warm', 'lamp'); M.b2((-.34, 3.55, 6.0), (.34, 3.74, 6.2), 'paint', '#101416', .02)
    for s in (-1, 1):
        X = lambda o: s * (W + o)
        M.b2((X(-.01), 1.14, -7.55), (X(.045), 1.24, 7.2), 'paint', '#3b3835', .012); M.b2((X(-.01), 2.02, -7.56), (X(.010), 2.30, 6.98), 'paint', CREAM, 0); M.b2((X(-.01), 1.94, -7.56), (X(.012), 1.975, 6.98), 'paint', CREAM, 0); M.b2((X(-.01), 3.26, -7.58), (X(.03), 3.32, 5.6), 'paint', DR, .01)
        for z in np.arange(-7.3, 4.4, 1.17): M.b2((X(-.01), 1.24, z - .012), (X(.008), 1.94, z + .012), 'paint', DR, 0)
        for i in range(6):  # radiator and filter grilles
            z = -6.55 + i * 1.17; M.b2((X(-.03), 2.42, z - .50), (X(.004), 3.18, z + .50), 'rubber', '#2d2d2d', 0); M.b2((X(-.01), 2.38, z - .55), (X(.03), 2.44, z + .55), 'paint', DR, .006); M.b2((X(-.01), 3.16, z - .55), (X(.03), 3.22, z + .55), 'paint', DR, .006); [M.b2((X(-.01), 2.38, z + q - .025), (X(.03), 3.22, z + q + .025), 'paint', DR, .006) for q in (-.53, .53)]
            [M.box((X(.012), 2.50 + k * .085, z), (.045, .012, 1.0), 'steel', '#8d8a86', 0, (0, 0, -s * .6)) for k in range(8)]
        for z in (.95, 1.75, 2.55): M.lathe([(.25, -.03), (.25, .02), (.22, .045), (.17, .04), (.165, .0)], 16, 'steel', '#c9b98e', (X(0), 2.80, z), (0, 0, -s * pi / 2), capb=False, capt=False); M.cyl((X(-.02), 2.80, z), (X(.010), 2.80, z), .168, 14, 'sign' if 0 else 'dglass')
        # cab: door, window with sunshade, steps, rails
        M.b2((X(-.01), 1.26, 3.28), (X(.012), 3.24, 4.02), 'paint', '#a83a1b', .01); [M.b2((X(-.01), 1.24, z - .01), (X(.014), 3.26, z + .01), 'rubber', '#222222', 0) for z in (3.27, 4.03)]; M.b2((X(-.01), 2.40, 3.42), (X(.016), 3.04, 3.88), 'dglass', b=0); M.box((X(.03), 2.18, 3.92), (.04, .06, .14), 'steel', '#c8cccf', .008); [M.tube([(X(0), 1.5, z), (X(.045), 1.55, z), (X(.045), 2.9, z), (X(0), 2.95, z)], .017, 6, 'steel', '#d8d2be') for z in (3.16, 4.14)]
        M.b2((X(-.01), 2.42, 4.34), (X(.014), 3.16, 5.62), 'paint', '#15191b', .01); M.b2((X(0), 2.48, 4.40), (X(.020), 3.10, 4.96), 'dglass', b=0); M.b2((X(0), 2.48, 5.0), (X(.020), 3.10, 5.56), 'dglass', b=0); M.box((X(.05), 3.20, 4.98), (.10, .025, 1.36), 'paint', '#15191b', .006, (0, 0, -s * .25))
        for y in (.42, .72): M.b2((X(-.16), y - .02, 3.32), (X(.035), y + .02, 3.98), 'steel', '#b0aca4', .006); [M.b2((X(-.06), .42, z - .015), (X(.0), 1.1, z + .015), 'steel', '#6b6560', 0) for z in (3.34, 3.96)]
        M.quad((X(.0125), 2.16, -2.6), 2.6, .29, 'decal', 'rk_corrow', side(s), tint='#6b2414'); M.quad((X(.009), 1.58, 5.45), 1.25, .47, 'decal', 'n4417', side(s)); M.b2((X(0), 1.46, .05), (X(.02), 1.78, 1.05), 'steel', '#6e5a2c', .006); M.quad((X(.022), 1.62, .55), .86, .323, 'decal', 'bracken', side(s)); M.quad((X(.009), 1.62, -6.0), .34, .34, 'decal', 'volt', side(s)); M.quad((X(.009), 1.60, 2.4), .5, .5, 'decal', 'em2', side(s))
        for z, k in ((-6.9, 'st_grime'), (-4.4, 'st_rust'), (-1.0, 'st_grime'), (3.0, 'st_rust'), (6.2, 'st_grime')): M.quad((X(.0135), 1.62, z), .9, .72, 'decal', k, side(s))
        # fuel tank and boxes between the bogies
        M.b2((s * .95, .34, -2.0), (s * 1.36, 1.0, 1.9), 'paint', '#43474a', .06, seg=2); M.quad((s * 1.363, .52, 0), 2.6, .20, 'decal', 'hazard', side(s)); M.cyl((s * 1.35, .82, 1.3), (s * 1.40, .82, 1.3), .07, 10, 'steel', '#c9971f'); M.b2((s * 1.34, .60, -1.6), (s * 1.38, .92, -1.0), 'steel', '#8a857e', .01)
    M.b2((-1.0, .36, -1.95), (1.0, .9, 1.85), 'rubber', '#444444', 0)
    # rear end
    M.b2((-1.34, .84, -7.66), (1.34, 1.18, -7.5), 'steel', '#4a4846', .03); coupler(M, -7.66, -1, .98); M.b2((-.40, 1.24, -7.64), (.40, 3.2, -7.58), 'paint', '#a83a1b', .012); M.b2((-.24, 2.4, -7.65), (.24, 3.0, -7.63), 'dglass', b=0)
    for s in (-1, 1): M.quad((s * .86, 1.55, -7.605), .84, .5, 'decal', 'hazard', (0, pi, 0)); M.sw((s * 1.1, 3.05, -7.62), (.13, .13, .03), 'red', 'sign'); M.b2((s * 1.1 - .1, 2.94, -7.61), (s * 1.1 + .1, 3.16, -7.59), 'paint', '#101416', .01); M.tube([(s * .5, 1.4, -7.6), (s * .5, 1.45, -7.68), (s * .5, 2.9, -7.68), (s * .5, 2.95, -7.6)], .017, 6, 'steel', '#d8d2be')
    # roof: fans, exhausts, horns, resistor box, pantograph
    for z in (-6.4, -5.0, -3.6):
        M.lathe([(.60, 0), (.60, .14), (.54, .17), (.50, .14), (.50, .02)], 22, 'steel', '#7d7872', (0, 3.77, z), capb=False, capt=False); M.cyl((0, 3.79, z), (0, 3.80, z), .5, 18, 'rubber', '#222222'); M.cyl((0, 3.80, z), (0, 3.88, z), .11, 10, 'steel'); [M.box((.27 * np.cos(a), 3.85, z - .27 * np.sin(a)), (.40, .012, .13), 'steel', '#9a958d', 0, (.45, a, 0)) for a in np.arange(7) * 2 * pi / 7]; [M.cyl((0, 3.93, z), (.56 * np.cos(a), 3.92, z + .56 * np.sin(a)), .009, 4, 'steel') for a in np.arange(6) * pi / 3]
    for x in (-.5, .5): M.b2((x - .14, 3.75, -2.5), (x + .14, 4.05, -1.7), 'steel', '#5b4a3f', .03); M.b2((x - .09, 4.05, -2.42), (x + .09, 4.06, -1.78), 'rubber', '#111111', 0)
    M.b2((-.75, 3.77, -.9), (.75, 4.02, .3), 'paint', '#6b7072', .03); [M.b2((-.76, 3.82 + i * .055, -.8), (.76, 3.835 + i * .055, .2), 'rubber', '#333333', 0) for i in range(3)]
    for x in (-.2, 0, .2): M.lathe([(.03, 0), (.035, .2), (.09, .42)], 10, 'steel', '#c9b98e', (x, 3.86, 5.1), (pi / 2, 0, 0), capb=False); M.b2((x - .02, 3.76, 5.1), (x + .02, 3.88, 5.14), 'steel', b=0)
    for x in (-.55, .55):
        for z in (1.4, 2.8): M.lathe([(.05, 0), (.09, .03), (.05, .06), (.09, .09), (.05, .12), (.09, .15), (.05, .18)], 8, 'paint', '#7a3a22', (x, 3.77, z), ang=20)
    for x in (-.55, .55): M.b2((x - .03, 3.95, 1.3), (x + .03, 4.0, 2.9), 'steel', '#8c8880', 0); M.strut((x, 3.98, 1.5), (x * .8, 4.75, 2.75), .035, .035, 'steel', '#a03020'); M.strut((x * .8, 4.75, 2.75), (x * .72, 5.50, 1.7), .03, .03, 'steel', '#a03020')
    M.cyl((-.45, 4.75, 2.75), (.45, 4.75, 2.75), .018, 5, 'steel'); M.tube([(-.95, 5.40, 1.7), (-.8, 5.52, 1.7), (.8, 5.52, 1.7), (.95, 5.40, 1.7)], .022, 6, 'steel', '#8c8880'); M.cyl((-.6, 5.44, 1.7), (.6, 5.44, 1.7), .014, 5, 'steel'); M.cyl((.9, 3.7, 4.4), (.9, 4.7, 4.4), .008, 4); return M.bake(32, 1.4)
def faraway():  # running gear seen from 25 m: same silhouette, a few hundred triangles
    out = []
    for name, zs, n, r, h in (('wfar', (-4.35, 4.35), 2, .46, 6.22), ('lfar', (-4.85, 4.75), 3, .52, 7.55)):
        M = Mesh(name); M.b2((-.17, .62, -h), (.17, .98, h), 'steel', IRON, 0); [M.b2((-1.36, .78, z - .06), (1.36, 1.02, z + .06), 'steel', IRON, 0) for z in (-h, h)]
        for z in zs:
            p = 1.75 if n == 2 else 1.5; w = (n - 1) / 2 * p
            for s in (-1, 1): M.extrude([(-w - .3, .36), (-w + .4, .3), (w - .4, .3), (w + .3, .36), (w + .3, .7), (.45, .96), (-.45, .96), (-w - .3, .7)], .2, 'steel', '#65605a', (s * 1.12, 0, z), BX, b=0); [M.cyl((s * .66, r + .045, z + (i - (n - 1) / 2) * p), (s * .80, r + .045, z + (i - (n - 1) / 2) * p), r, 10, 'steel', '#7a736c') for i in range(n)]
        out.append(M.bake(20, 1.2))
    return out
def buffer():
    M = Mesh('buffer'); C = '#a02a1c'
    for x in (-.72, .72): M.strut((x, .02, -.42), (x, 1.05, .10), .11, .13, 'paint', C, .01); M.strut((x, .02, .40), (x, 1.0, .16), .11, .11, 'paint', C, .01); M.b2((x - .08, .0, -.45), (x + .08, .10, .45), 'steel', IRON, .008)
    M.b2((-1.2, .72, .10), (1.2, 1.12, .28), 'wood', '#6d5a48', .015); M.quad((0, .92, .283), 2.3, .34, 'decal', 'hazardr'); M.quad((0, .92, .097), 2.3, .34, 'decal', 'hazardr', (0, pi, 0)); M.strut((-.72, .5, -.17), (.72, .5, -.17), .08, .08, 'paint', C)
    for x in (-.86, .86): M.cyl((x, .92, .28), (x, .92, .38), .10, 10, 'steel', IRON); M.lathe([(.001, .07), (.12, .055), (.20, .02), (.20, 0)][::-1], 16, 'steel', '#8c8880', (x, .92, .38), (pi / 2, 0, 0))
    M.b2((-.13, 1.10, .12), (.13, 1.16, .26), 'paint', DK, .01); M.sw((0, 1.215, .19), (.14, .10, .12), 'red', 'offlamp'); return M.bake(30, .8)
def sleepers():  # stack, 2.8 long (x) 1.6 deep (z) 1.1 high
    M = Mesh('sleepers'); r = np.random.default_rng(2); C = ['#6a5340', '#59463a', '#7a6350', '#4d3f36']
    for l in range(7):
        y = .078 + l * .156
        if l % 2 == 0: [M.box((r.normal(0, .025), y, -.66 + i * .264), (2.72, .15, .235), 'wood', C[r.integers(4)], .012, (0, r.normal(0, .012), 0)) for i in range(6)]
        else: [M.box((x, y, r.normal(0, .015)), (.24, .15, 1.52), 'wood', C[r.integers(4)], .012, (0, r.normal(0, .02), 0)) for x in (-1.1, 0, 1.1)]
    for x in (-.62, .62): M.b2((x - .02, .0, -.79), (x + .02, 1.10, -.785), 'steel', '#8c8880', 0); M.b2((x - .02, .0, .785), (x + .02, 1.10, .79), 'steel', '#8c8880', 0); M.b2((x - .02, 1.095, -.79), (x + .02, 1.10, .79), 'steel', '#8c8880', 0)
    return M.bake(32, .8)
def workbench():  # 1.0 x 4.0 x 1.0, long axis z, against the west wall
    M = Mesh('workbench'); M.b2((-.48, .90, -1.98), (.5, .98, 1.98), 'wood', '#b89a72', .008); M.b2((.44, .84, -1.98), (.5, .90, 1.98), 'steel', '#8a8f92', .004)
    for z in (-1.9, -.65, .65, 1.9): [M.b2((x - .035, 0, z - .035), (x + .035, .9, z + .035), 'paint', '#4d6a72', .006) for x in (-.42, .42)]
    M.b2((-.45, .22, -1.9), (.44, .26, 1.9), 'steel', '#8a8f92', .004); M.b2((-.42, .42, .72), (.46, .86, 1.84), 'paint', '#a8391f', .015); [M.b2((.46, .47 + i * .13, .78), (.475, .57 + i * .13, 1.78), 'paint', '#8d2f18', .006) for i in range(3)]; [M.cyl((.49, .53 + i * .13, 1.1), (.49, .53 + i * .13, 1.46), .012, 5, 'steel') for i in range(3)]
    M.b2((.10, .98, -1.35), (.44, 1.04, -1.02), 'steel', IRON, .01); M.b2((.20, 1.04, -1.29), (.36, 1.22, -1.08), 'paint', '#3f6b52', .02); M.b2((.36, 1.10, -1.32), (.48, 1.24, -1.05), 'paint', '#3f6b52', .015); M.cyl((.48, 1.12, -1.185), (.56, 1.12, -1.185), .018, 6); M.cyl((.55, 1.0, -1.185), (.55, 1.24, -1.185), .010, 5)
    M.cyl((-.1, .98, .2), (-.1, 1.10, .2), .16, 14, 'steel', '#8a837a'); M.cyl((-.1, 1.10, .2), (-.1, 1.16, .2), .06, 10, 'steel'); M.b2((-.35, .98, -.5), (.05, 1.18, -.1), 'paint', '#c9971f', .02); M.cyl((-.3, 1.24, -.3), (.0, 1.24, -.3), .014, 5); M.cyl((.2, .98, .75), (.2, 1.20, .75), .055, 10, 'paint', '#24507a'); M.box((-.05, 1.0, 1.4), (.5, .04, .36), 'steel', '#a8a49a', .006, (0, .3, 0)); M.b2((-.3, .26, -1.7), (.3, .62, -.9), 'wood', '#a98f6c', .01); M.cyl((-.05, .26, .1), (-.05, .60, .1), .17, 12, 'paint', '#1f4d63')
    M.quad((-.15, .985, -.75), .21, .29, 'decal', 'paper', (-pi / 2, .4, 0)); return M.bake(30, .8)
def wheelset():  # loco axle on a cradle, 1.5 x 2.6 x 1.1, axle along z
    W = Mesh('w'); axle(W, 0, .52); W.cyl((-1.1, .565, 0), (1.1, .565, 0), .06, 10, 'steel', '#c8c4bc'); W.cyl((.05, .565, 0), (.17, .565, 0), .34, 24, 'steel', '#8f8372', bev=.02); M = Mesh('wheelset'); M.merge(W, (0, 0, 0), pi / 2)
    for z in (-1.02, 1.02): M.b2((-.6, .0, z - .1), (.6, .14, z + .1), 'wood', '#8a7358', .01); M.b2((-.12, .14, z - .07), (.12, .50, z + .07), 'steel', IRON, .012)
    [M.extrude([(-.14, 0), (.14, 0), (-.14, .16)], .22, 'wood', '#a98f6c', (sx * .40, 0, z), (0, 0 if sx > 0 else pi, 0)) for sx in (-1, 1) for z in (-.72, .72)]; return M.bake(30, .8)
def insul(M, p, h=.9, r=.13, n=7, col='#8a4326', d=(0, 1, 0)):  # porcelain bushing with sheds
    pr = [(r * .5, 0)]
    for i in range(n): y = h * (i + .3) / n; pr += [(r * .5, y), (r * (1. - .25 * i / n), y + h * .02), (r * .55, y + h * .07)]
    pr += [(r * .34, h)]; q = Vector((0, 1, 0)).rotation_difference(Vector(d)).to_euler('YXZ'); M.lathe(pr, 12, 'paint', col, p, (q.x, q.y, q.z), ang=28); e = np.array(p, float) + np.array(d, float) / np.linalg.norm(d) * h; M.cyl(e, e + np.array(d, float) / np.linalg.norm(d) * .10, r * .26, 8, 'steel', '#c9c4ba'); return e + np.array(d, float) / np.linalg.norm(d) * .08
def transformer():  # 2.6 (x) x 3.4 (z) x 2.7. radiators on both long sides, conservator and three bushings on top
    M = Mesh('transformer'); G = '#6c7b78'; M.b2((-1.3, 0, -1.7), (1.3, .22, 1.7), 'concrete', '#c2bfb6', .03); M.b2((-.72, .22, -1.25), (.72, 2.32, 1.25), 'paint', G, .03); M.b2((-.82, 2.28, -1.35), (.82, 2.40, 1.35), 'paint', G, .015); M.b2((-.80, .22, -1.33), (.80, .36, 1.33), 'paint', '#5d6b68', .012)
    for z in np.linspace(-1.25, 1.25, 11): [M.cyl((s * .79, 2.40, z), (s * .79, 2.43, z), .022, 6, 'steel') for s in (-1, 1)]
    for s in (-1, 1):
        for b in (-.66, .66):
            for y in (.52, 2.1): M.cyl((s * .7, y, b), (s * 1.0, y, b), .055, 8, 'paint', G); M.cyl((s * .98, y, b - .56), (s * .98, y, b + .56), .06, 8, 'paint', G)
            for i in range(12): z = b - .54 + i * .098; M.b2((s * .76, .42, z - .016), (s * 1.27, 2.2, z + .016), 'paint', G, .008)
            [M.b2((s * 1.272, y, b - .56), (s * 1.285, y + .05, b + .56), 'paint', '#6b7f7b', 0) for y in (.7, 1.3, 1.9)]
    M.lathe([(.001, -1.25), (.26, -1.22), (.32, -1.15), (.32, 1.15), (.26, 1.22), (.001, 1.25)], 18, 'paint', G, (-.42, 2.98, 0), (pi / 2, 0, 0)); [M.b2((-.60, 2.4, z - .04), (-.24, 2.76, z + .04), 'paint', '#6b7f7b', .008) for z in (-.8, .8)]; M.tube([(-.3, 2.7, .2), (0, 2.62, .3), (.1, 2.42, .3)], .04, 7, 'paint', G); M.cyl((-.42, 2.98, 1.25), (-.42, 2.98, 1.29), .11, 12, 'steel', '#c9b98e')
    for z in (-.85, 0, .85): M.cyl((.36, 2.40, z), (.36, 2.52, z), .15, 12, 'paint', G); insul(M, (.36, 2.5, z), .95)
    for z in (-.45, .45): insul(M, (.02, 2.4, z), .4, .09, 4)
    M.b2((-.36, .8, 1.25), (.36, 1.75, 1.42), 'paint', '#96a8a4', .02); M.quad((0, 1.40, 1.424), .34, .34, 'decal', 'volt'); M.quad((.0, 1.02, 1.424), .42, .26, 'decal', 'danger'); M.b2((-.5, .8, -1.42), (.5, 1.6, -1.25), 'paint', '#96a8a4', .02); M.quad((0, 1.2, -1.424), .5, .5, 'decal', 'volt', (0, pi, 0)); M.quad((.55, 1.5, 1.253), .3, 1.3, 'decal', 'st_rust'); M.quad((-.56, 1.4, 1.253), .3, 1.5, 'decal', 'st_grime'); M.quad((.2, 1.4, -1.253), 1.1, 1.6, 'decal', 'st_rust', (0, pi, 0))
    for s in (-1, 1): M.b2((s * .5 - .06, 2.40, 1.18), (s * .5 + .06, 2.46, 1.30), 'paint', DK, .008)
    M.sw((-.5, 2.53, 1.24), (.11, .13, .11), 'red', 'offlamp'); M.sw((.5, 2.53, 1.24), (.11, .13, .11), 'green', 'onlamp'); M.quad((0, .226, 1.5), 1.6, .3, 'decal', 'st_grime', (-pi / 2, 0, 0)); return M.bake(30, 1.1)
def track():  # sleepers sunk in the ballast, rails below 5 cm so nobody floats, plates and clips
    T = Mesh('r_track'); r = np.random.default_rng(8); C = ['#5a4a3e', '#4b3f37', '#6a584a', '#544840']; near = lambda x, z: any(abs(b['x'] - x) < 3 and b['kind'] in ('boxcar', 'tankcar', 'loco', 'flatcar') and abs(b['z'] - z) < b['hz'] - 1.2 for b in L['boxes'])
    for x, z0, z1 in TRACKS:
        shed = x < -60
        for i, z in enumerate(np.arange(z0 - .4, z1 - .1, .62)):
            if shed and 12.4 < z < 32.6: continue
            if x == -40 and (2.9 < z < 8.4): continue
            yaw = r.normal(0, .012); c, s = np.cos(yaw), np.sin(yaw); hx, hz = 1.28 + r.uniform(-.04, .04), .125; y = .012; P = [(x + a * c + b * s, y, z - a * s + b * c) for a, b in ((-hx, -hz), (-hx, hz), (hx, hz), (hx, -hz))]; o = r.integers(8) / 8; T.add(P + [(p[0], -.02, p[2]) for p in P], [[0, 1, 2, 3], [1, 5, 6, 2], [3, 7, 4, 0]], 'wood', C[r.integers(4)], uv=[[(-1.1 + i * .37, o), (-1.1 + i * .37, o + .118), (1.2 + i * .37, o + .118), (1.2 + i * .37, o)]] * 3)
            if not near(x, z): [T.b2((x + q * .7525 - .13, .012, z - .08), (x + q * .7525 + .13, .024, z + .08), 'steel', RUST, 0) for q in (-1, 1)]
        for q in (-1, 1):
            X = x + q * .7525; n = round((z1 - z0) / 5)  # short pieces: slivers as long as the yard lose their depth in the rasteriser and shine through walls
            for i in range(n): a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; T.b2((X - .062, .008, a), (X + .062, .020, b), 'steel', RUST, 0); T.b2((X - .034, .012, a), (X + .034, .046, b), 'steel', '#cfc8c0', 0)
            for z in np.arange(z0 + 6, z1, 12.2): [T.b2((X + e * .036 - .008, .012, z - .3), (X + e * .036 + .008, .038, z + .3), 'steel', '#8a7a6c', 0) for e in (-1, 1)]
    # crossings in the two gateways: concrete planks between and beside the rails
    def plank(x0, x1, z0, z1):
        n = max(1, round((z1 - z0) / 1.8))
        for i in range(n): a = z0 + (z1 - z0) * i / n; T.b2((x0, -.02, a + .008), (x1, .009, z0 + (z1 - z0) * (i + 1) / n - .008), 'concrete', ['#aaa69c', '#9d9a91', '#b5b1a6'][(i + int(x0)) % 3], .006)
    for a, b in ((-38.95, -35.0), (-35.0, -30.7)): plank(a, b, 2.4, 8.6)
    plank(-39.15, -38.95, 2.4, 8.6); plank(-40.65, -39.35, 2.7, 8.4); plank(-44.9, -40.85, 2.7, 8.4)
    for z0, z1 in ((-26.4, -20.6),): plank(-38.0, -34.4, z0, z1); plank(-34.4, -30.7, z0, z1)
    for x0, x1, z in ((-44.9, -30.7, 2.4), (-44.9, -30.7, 8.6), (-38, -30.7, -26.4), (-38, -30.7, -20.6)): [T.quad((x, .0105, z + (.12 if z in (2.4, -26.4) else -.12)), 1.8, .16, 'decal', 'hazard', (-pi / 2, 0, 0)) for x in np.arange(x0 + .95, x1 - .5, 1.9) if not 38.9 < -x < 41.1]
    for x in (-40, -46.5, -53): T.quad((x + 1.35, .02, -34.6), .3, .3, 'decal', 'load', (-pi / 2, 0, 0)) if 0 else None
    for z0, z1 in ((2, 9), (-27, -20)): T.b2((-30.62, -.02, z0), (-29.98, .008, z1), 'steel', '#8a857e', 0); T.quad((-30.3, .0095, (z0 + z1) / 2), z1 - z0, .34, 'decal', 'grate', (-pi / 2, 0, pi / 2))
    # point lever, scattered spikes, cable trough along the old wall, drain gratings, puddle side litter
    for i in range(46): x, z = r.uniform(-65, -31.5), r.uniform(-48, 38); a = r.uniform(0, 6); T.box((x, .012, z), (.16, .022, .022), 'steel', RUST, 0, (0, a, 0)) if i % 3 else T.quad((x, .012, z), .21, .29, 'decal', 'paper', (-pi / 2, a, 0), tint='#9a9384')
    for z in np.arange(-49, 38.5, 1.0):
        if 1.6 < z < 9 or -27.4 < z < -20: continue
        T.b2((-31.16, 0, z + .01), (-30.74, .05, z + .99), 'concrete', ['#aaa79e', '#9b988f'][int(z) % 2], .008)
    return T.bake(10, .35)
def clad(M, axis, c, a0, a1, y0, y1, out, A, I, base=True):  # corrugated both sides round a wall box, brick plinth
    S = corr(a0, a1, .30, .035, .42, .10); f = (lambda s, d, r: (c + out * (.15 + d), r, s)) if axis == 'x' else (lambda s, d, r: (s, r, c + out * (.15 + d))); fl = (out > 0) == (axis == 'x'); yy = [y0] + [y for y in (.5, 2.5) if y0 + .1 < y < y1] + [y1]; sheet(M, f, S, yy, fl, mat='paint', tint=A)
    g = (lambda s, d, r: (c - out * (.10 + d), r, s)) if axis == 'x' else (lambda s, d, r: (s, r, c - out * (.10 + d))); sheet(M, g, S, yy, not fl, mat='paint', tint=I)
    if y0 == 0 and base: k = np.array([.16, 0, 0]) if axis == 'x' else np.array([0, 0, .16]); M.b2(np.array([c if axis == 'x' else a0, 0, a0 if axis == 'x' else c]) - k, np.array([c if axis == 'x' else a1, .55, a1 if axis == 'x' else c]) + k, 'concrete', '#a59b90', .02)
def lit(M, name, p, w, h, yaw=0, mat='sign', d=.10):
    F = Mesh('f'); F.box((0, 0, -d / 2 - .01), (w + .08, h + .08, d), 'paint', DK, .012); F.quad((0, 0, .002), w, h, mat, name)
    for y in (-1, 1): F.box((0, y * (h / 2 + .03), .012), (w + .1, .035, .05), 'steel', '#8f8f8f', .004)
    for x in (-1, 1): F.box((x * (w / 2 + .03), 0, .012), (.035, h + .06, .05), 'steel', '#8f8f8f', .004)
    M.merge(F, p, yaw)
def bulkhead(M, p, yaw, col='warm', mat='onlamp'):  # caged oval lamp on a wall
    F = Mesh('b'); F.box((0, 0, .03), (.20, .34, .06), 'paint', DK, .02); F.sw((0, 0, .085), (.12, .24, .06), col, mat); [F.b2((-.075, y - .006, .06), (.075, y + .006, .125), 'steel', b=0) for y in (-.07, .07)]; F.box((0, .20, .09), (.24, .02, .16), 'paint', DK, .004); M.merge(F, p, yaw)
def shed():
    M, N = Mesh('r_shed'), Mesh('r_shedin'); A, I, B, R = '#7a4a38', '#a7aa9f', '#3f4a50', '#6b3426'; X0, X1, Z0, Z1 = -65.6, -57, 12, 33; mx = (X0 + X1) / 2
    # wall sheets, open gables, big doors folded back on the outside
    for a, b in ((12, 20), (24, 33)): clad(M, 'x', X1, a, b, 0, 6.5, 1, A, I)
    clad(M, 'x', X1, 20, 24, 3.6, 6.5, 1, A, I); clad(M, 'x', X0, 12, 33, 0, 6.5, -1, A, I)
    for z, o in ((Z0, -1), (Z1, 1)):
        clad(M, 'z', z, X0, -62.8, 0, 6.5, o, A, I); clad(M, 'z', z, -59.4, X1, 0, 6.5, o, A, I); clad(M, 'z', z, -62.8, -59.4, 4.1, 6.5, o, A, I)
        for q in (-1, 1): T_ = [(X0 - .2, 6.5, z + q * .16), (X1 + .2, 6.5, z + q * .16), (mx, 8.15, z + q * .16)]; M.add(T_, [[0, 1, 2] if q > 0 else [2, 1, 0]], 'paint', A if q == o else I)
        for x in (-62.8, -59.4): M.b2((x - .13, 0, z - .22), (x + .13, 4.2, z + .22), 'paint', Y, .015); [M.quad((x, 1.0, z + q * .223), .24, 1.7, 'decal', 'hazard', (0, 0 if q > 0 else pi, 0)) for q in (-1, 1)]
        M.b2((-62.9, 4.0, z - .22), (-59.3, 4.24, z + .22), 'paint', Y, .015); M.b2((-65.4, 4.30, z + o * .20), (-57.2, 4.42, z + o * .32), 'steel', '#8a857e', .01)
        for x0, x1 in ((-65.35, -62.95), (-59.25, -57.05)):  # sliding leaves
            M.b2((x0, .06, z + o * .21), (x1, 4.28, z + o * .26), 'paint', '#4f6a70', .01); [M.b2((x0, y, z + o * .25), (x1, y + .14, z + o * .30), 'paint', '#425a60', .008) for y in (.06, 1.4, 2.8, 4.12)]; M.strut((x0 + .1, .2, z + o * .275), (x1 - .1, 1.4, z + o * .275), .04, .12, 'paint', '#425a60'); [M.cyl((x, 4.36, z + o * .24), (x, 4.36, z + o * .31), .07, 10, 'steel') for x in (x0 + .4, x1 - .4)]
        M.quad((-58.2, 2.15, z + o * .262), 1.0, 1.0, 'decal', 'em2', (0, 0 if o > 0 else pi, 0)); lit(M, 'shed', (mx - .0, 5.35, z + o * .30), 3.3, .70, 0 if o > 0 else pi, 'onsign'); bulkhead(M, (-64.0, 5.2, z + o * .2), 0 if o > 0 else pi); bulkhead(M, (-58.2, 5.2, z + o * .2), 0 if o > 0 else pi); M.cyl((mx, 7.2, z + o * .10), (mx, 7.2, z + o * .24), .42, 18, 'paint', B); [M.box((mx, 7.2 + k * .11, z + o * .25), (.78 - abs(k) * .12, .05, .03), 'steel', '#8a857e', 0) for k in (-3, -2, -1, 0, 1, 2, 3)]
    # side door
    for z in (20, 24): M.b2((X1 - .22, 0, z - .11), (X1 + .22, 3.7, z + .11), 'paint', Y, .015); M.quad((X1 + .223, 1., z), .2, 1.7, 'decal', 'hazard', FX)
    M.b2((X1 - .22, 3.55, 20), (X1 + .22, 3.75, 24), 'paint', Y, .015); M.b2((X1 + .16, 3.7, 19.8), (X1 + .7, 4.3, 24.2), 'paint', '#7d878a', .03); [M.b2((X1 - .03, 3.5 - i * .11, 20.1), (X1 + .03, 3.6 - i * .11, 23.9), 'steel', '#b9bfc0', .012) for i in range(5)]; bulkhead(M, (X1 + .19, 4.7, 22), pi / 2)
    M.quad((X1 + .193, 2.0, 26.2), 1.1, .71, 'decal', 'info', FX); M.quad((X1 + .193, 1.9, 18.6), .55, .71, 'decal', 'noaccess', FX); M.quad((X1 + .194, 2.1, 29.9), 3.6, 1.8, 'decal', 'graf1', FX); [M.quad((X1 + .195, 5.2, z), 1.5, 2.3, 'decal', k, FX) for z, k in ((14, 'st_rust'), (17.5, 'st_grime'), (27, 'st_rust'), (31, 'st_grime'))]
    # roof: two slopes with a translucent strip, vents, gutters, downpipes
    for s in (-1, 1):
        S = corr(Z0 - .35, Z1 + .35, .40, .04, .42, .1); e = X1 + .28 if s > 0 else X0 - .28; fn = lambda q, d, r, o=0: (mx + (e - mx) * r, 8.22 - 1.70 * r + d + o, q)
        sheet(M, fn, S, (0, .5, 1.), s < 0, mat='paint', tint='#6e6a64'); sheet(N, lambda q, d, r: fn(q, d, r, -.05), S, (0, 1.), s > 0, mat='paint', tint='#8a8c84')
        M.lathe([(.075, Z0 - .35), (.075, Z1 + .35)], 8, 'paint', B, (e, 6.48, 0), (pi / 2, 0, 0)); [M.cyl((e - s * .06, .1, z), (e - s * .06, 6.45, z), .05, 8, 'paint', B) for z in ((12.5, 32.6) if s > 0 else ())]
        for z in (15.5, 19.5, 25.5, 29.5): a, b = fn(z - .55, .055, .35), fn(z + .55, .055, .75); M.add([(a[0], a[1], a[2]), (b[0], b[1], a[2]), (b[0], b[1], b[2]), (a[0], a[1], b[2])][::-1 if s > 0 else 1], [[0, 1, 2, 3]], 'dglass')
    M.b2((mx - .12, 8.18, Z0 - .4), (mx + .12, 8.30, Z1 + .4), 'paint', B, .02); [(M.cyl((mx, 8.2, z), (mx, 8.75, z), .30, 14, 'steel', '#a39e96'), M.lathe([(.46, 0), (.46, .05), (.001, .30)], 14, 'steel', '#a39e96', (mx, 8.78, z))) for z in (16, 22.5, 29)]
    # inside: frames, trusses, crane beam, pit grating, benches kit on the walls
    for z in (12.4, 17.5, 22.5 if 0 else 24.5, 29, 32.6):
        for x in (X0 + .22, X1 - .22): N.b2((x - .09, 0, z - .012), (x + .09, 6.4, z + .012), 'paint', R, 0); [N.b2((x + q * .09 - .01, 0, z - .09), (x + q * .09 + .01, 6.4, z + .09), 'paint', R, 0) for q in (-1, 1)]
        xs = np.linspace(X0 + .2, X1 - .2, 9); top = lambda x: 6.35 + 1.62 * (1 - abs(x - mx) / 4.3); N.strut((xs[0], 6.3, z), (xs[-1], 6.3, z), .09, .09, 'paint', R); [N.strut((xs[i], top(xs[i]), z), (xs[i + 1], top(xs[i + 1]), z), .09, .09, 'paint', R) for i in range(8)]; [N.strut((xs[i], 6.3 if i % 2 else top(xs[i]), z), (xs[i + 1], top(xs[i + 1]) if i % 2 else 6.3, z), .05, .05, 'paint', R) for i in range(8)]
    for x in (X0 + .42, X1 - .42): N.b2((x - .08, 5.05, 12.4), (x + .08, 5.35, 32.6), 'paint', Y, .01)
    N.b2((X0 + .3, 5.36, 26.2), (X1 - .3, 5.72, 26.55), 'paint', Y, .02); N.b2((-61.6, 4.86, 26.1), (-61.0, 5.34, 26.65), 'paint', '#4b5156', .03); [N.cyl((-61.3 + q, 3.35, 26.38), (-61.3 + q, 4.9, 26.38), .010, 5) for q in (-.05, .05)]; N.b2((-61.42, 3.15, 26.32), (-61.18, 3.4, 26.44), 'paint', Y, .02); N.tube([(-61.34, 3.16, 26.38), (-61.3, 3.02, 26.38), (-61.22, 2.92, 26.38), (-61.3, 2.84, 26.38), (-61.4, 2.92, 26.38)], .028, 7, 'steel'); N.quad((-61.3, 5.54, 26.555), 1.6, .20, 'decal', 'hazard'); N.quad((-61.3, 5.54, 26.195), 1.6, .20, 'decal', 'hazard', (0, pi, 0))
    N.b2((X0 + .15, -.02, Z0 + .1), (X1 - .15, .006, Z1 - .1), 'concrete', '#9a968c', 0); [N.b2((-61.1 + s * .7525 - .035, .006, Z0), (-61.1 + s * .7525 + .035, .046, Z1), 'steel', '#dcdcdc', 0) for s in (-1, 1)]; [N.quad((-61.1, .0105, 14.5 + i * 2.0), 1.36, 1.96, 'decal', 'grate', (-pi / 2, 0, 0)) for i in range(9)]; [N.quad((-61.1 + s * 1.05, .010, 13 + i * 1.6), 1.56, .14, 'decal', 'hazard', (-pi / 2, 0, pi / 2)) for s in (-1, 1) for i in range(13)]
    N.b2((X0 + .16, 1.35, 24.2), (X0 + .20, 2.75, 27.8), 'wood', '#b89a72', .004); r = np.random.default_rng(3)
    for i in range(24): z, y = 24.45 + (i % 8) * .43, 1.6 + (i // 8) * .42; k = i * 7 % 5; N.b2((X0 + .20, y, z - .018), (X0 + .225, y + .16 + .04 * k, z + .018), 'steel' if k else 'paint', '#b5b0a8' if k else '#a02a1c', 0); k > 2 and N.b2((X0 + .20, y + .12 + .04 * k, z - .055), (X0 + .235, y + .18 + .04 * k, z + .055), 'steel', '#8a857e', .004)
    N.sw((X0 + .30, 2.95, 26), (.10, .05, 2.6), 'white', 'lamp'); N.b2((X0 + .16, 2.97, 24.6), (X0 + .38, 3.03, 27.4), 'paint', DK, .008)
    N.cyl((X0 + .5, 4.3, 12.6), (X0 + .5, 4.3, 32.4), .22, 12, 'steel', '#b5b0a8'); [N.lathe([(.225, -.02), (.24, 0), (.225, .02)], 12, 'steel', '#8a857e', (X0 + .5, 4.3, z), (pi / 2, 0, 0), capb=False, capt=False) for z in range(14, 32, 3)]
    for y, c in ((2.2, '#a02a1c'), (2.36, '#24507a'), (2.52, '#8a857e')): N.cyl((X1 - .20, y, 24.3), (X1 - .20, y, 32.4), .035, 7, 'paint', c); N.cyl((X1 - .20, y, 12.4), (X1 - .20, y, 19.7), .035, 7, 'paint', c)
    for k in range(4): N.tube([(X1 - .22, 1.55 + .30 * np.sin(q), 26.4 + .30 * np.cos(q)) for q in np.linspace(0, 2 * pi, 15)] if k == 0 else [(X1 - .22 - k * .035, 1.55 + (.30 - k * .02) * np.sin(q), 26.4 + (.30 - k * .02) * np.cos(q)) for q in np.linspace(0, 2 * pi, 15)], .022, 5, 'rubber', '#b06a3a')
    N.quad((X1 - .172, 1.9, 28.2), .6, .8, 'decal', 'poster', BX); N.quad((X1 - .172, 1.8, 14.6), .9, .58, 'decal', 'info', BX); N.quad((X1 - .172, 1.7, 17.2), .3, .4, 'decal', 'paper', BX); lit(N, 'scrgrid', (X1 - .24, 1.75, 18.4), .8, .48, -pi / 2, 'onsign')
    p = LT['shedIn']['p']; N.box((p[0], p[1] + .07, p[2]), (1.3, .05, .16), 'paint', '#6b7276', .01); [N.cyl((p[0] + q, p[1] + .08, p[2]), (p[0] + q, 7.6, p[2]), .008, 4) for q in (-.5, .5)]
    for z in (15, 18.5, 28.5): N.box((mx, 5.98, z), (1.3, .05, .16), 'paint', '#6b7276', .01); N.sw((mx, 5.94, z), (1.2, .035, .08), 'white', 'onlamp'); [N.cyl((mx + q, 6.0, z), (mx + q, 7.6, z), .008, 4) for q in (-.5, .5)]
    for x, z, w in ((-62.9, 14, .6), (-59.6, 22, .9), (-61.9, 29, .7)): N.quad((x, .012, z), w * 1.6, w * 1.6, 'decal', 'st_grime', (-pi / 2, z, 0)) if 0 else None
    return [M.bake(22, 1.5), N.bake(22, 1.5)]
def signalbox():  # 3.0 x 4.4 x 3.1, concrete base, glazed upper half with lever frame
    M = Mesh('signalbox'); T, F = '#5f7f7a', '#d5cfbd'; hx, hz = 1.5, 2.2; M.b2((-hx, 0, -hz), (hx, .95, hz), 'concrete', '#aaa398', .025); [M.b2((-hx - .012, y, -hz - .012), (hx + .012, y + .02, hz + .012), 'concrete', '#7d776d', 0) for y in (.31, .63)]; M.b2((-hx - .03, .93, -hz - .03), (hx + .03, 1.03, hz + .03), 'paint', F, .01)
    for a, b in (((-hx, 1.03, -hz), (hx, 1.5, -hz + .08)), ((-hx, 1.03, hz - .08), (hx, 1.5, hz)), ((-hx, 1.03, -hz), (-hx + .08, 1.5, hz)), ((hx - .08, 1.03, -hz), (hx, 1.5, hz))): M.b2(a, b, 'paint', T, .008)
    for i in range(11): z = -hz + .2 + i * .4; [M.b2((s * hx, 1.05, z - .012), (s * (hx + .012), 1.48, z + .012), 'paint', '#4f6d68', 0) for s in (-1, 1)]
    for x in np.linspace(-hx + .05, hx - .05, 4): [M.b2((x - .045, 1.5, z - .05), (x + .045, 2.72, z + .05), 'paint', F, .008) for z in (-hz + .05, hz - .05)]
    for z in np.linspace(-hz + .05, hz - .05, 6)[1:-1]: [M.b2((x - .05, 1.5, z - .045), (x + .05, 2.72, z + .045), 'paint', F, .008) for x in (-hx + .05, hx - .05)]
    for y in (1.5, 2.12, 2.68): [M.b2((-hx, y - .03, z - .045), (hx, y + .03, z + .045), 'paint', F, .006) for z in (-hz + .05, hz - .05)]; [M.b2((x - .045, y - .03, -hz), (x + .045, y + .03, hz), 'paint', F, .006) for x in (-hx + .05, hx - .05)]
    for c, d in (((0, 2.1, -hz + .05), (2.9, 1.2, .012)), ((0, 2.1, hz - .05), (2.9, 1.2, .012)), ((-hx + .05, 2.1, 0), (.012, 1.2, 4.3)), ((hx - .05, 2.1, 0), (.012, 1.2, 4.3))): M.box(c, d, 'glass', b=0)
    M.b2((-hx - .28, 2.74, -hz - .28), (hx + .28, 2.86, hz + .28), 'paint', F, .015); M.extrude([(-hx - .32, 2.86), (hx + .32, 2.86), (.35, 3.30), (-.35, 3.30)], 2 * hz + .64, 'paint', '#4a4f52', b=.01); M.b2((-.3, 3.28, -.4), (.3, 3.62, .4), 'paint', '#8d9698', .03); M.cyl((.9, 3.0, 1.6), (.9, 4.9, 1.6), .022, 5); M.lathe([(.20, 0), (.20, .5), (.14, .6)], 10, 'concrete', '#8a5a45', (-.8, 3.05, -1.3))
    M.b2((-1.4, 1.03, -2.1), (1.4, 1.06, 2.1), 'wood', '#a08a6c', 0); M.b2((-.95, 1.06, -1.5), (-.55, 1.42, 1.5), 'paint', '#3b4246', .012)
    for i in range(12): z = -1.35 + i * .245; k = i * 5 % 12 < 3; M.strut((-.75, 1.42, z), (-.75 + (.22 if k else -.12), 2.14, z), .022, .035, 'steel', '#c8c4bc'); M.b2((-.80 + (.24 if k else -.12), 2.0, z - .03), (-.72 + (.24 if k else -.12), 2.2, z + .03), 'paint', ['#a02a1c', '#24507a', '#c9971f', '#2b2e31'][i % 4], .006)
    M.b2((.55, 1.06, -1.6), (1.25, 1.62, .6), 'paint', '#6b7a7d', .015); [M.quad((.70 if 0 else .84, 1.88, z), .56, .35, 'onsign', s, BX) for z, s in ((-1.2, 'scrgrid'), (-.5, 'scr1'), (.2, 'scr3'))]; [M.box((.87, 1.88, z), (.04, .40, .62), 'paint', '#1b1f21', .01) for z in (-1.2, -.5, .2)]; M.sw((0, 2.66, .9), (.10, .04, 1.4), 'warm', 'lamp'); M.sw((0, 2.66, -1.1), (.10, .04, 1.2), 'white', 'onlamp'); M.cyl((.6, 1.06, 1.5), (.6, 1.55, 1.5), .12, 10, 'paint', '#3a3f44')
    # door side north, steps, track diagram plate; the lit sign itself belongs to the lighting
    l = LT['signal']; M.b2((-1.16, 2.24, -hz - .10), (1.16, 2.96, -hz - .012), 'paint', DK, .015); [M.b2((x - .03, 2.24, -hz - .16), (x + .03, 2.96, -hz - .02), 'steel', '#8f8f8f', .004) for x in (-1.16, 1.16)]; M.b2((-1.2, 2.93, -hz - .20), (1.2, 2.97, -hz - .02), 'steel', '#8f8f8f', .004)
    M.quad((-hx - .014, .55, -1.2), .9, .58, 'decal', 'info', BX); M.quad((hx + .014, .5, 1.2), .9, .58, 'decal', 'danger', FX); M.quad((-hx - .015, .52, .9), 1.7, .85, 'decal', 'graf0', BX); [M.quad((s * (hx + .014), .5, z), .8, .85, 'decal', 'st_grime', side(s)) for s, z in ((1, -1.4), (-1, 2.0 - .3))]; bulkhead(M, (0, 1.25, hz), 0); return M.bake(28, 1.2)
def sub():  # substation x -65..-53, z -46..-28: fence, switchgear with the throw switch, bus bars, cable troughs. transformers are placed by level.js
    M = Mesh('r_sub'); FC = '#9aa3a4'
    for b in [b for b in L['boxes'] if b['kind'] == 'fence']:
        ax = 'z' if b['hz'] > b['hx'] else 'x'; n = max(1, round(max(b['hx'], b['hz']) * 2 / 2.4)); h2 = max(b['hx'], b['hz']); P = lambda t: (b['x'], b['z'] + t) if ax == 'z' else (b['x'] + t, b['z'])
        for i in range(n + 1):
            t = -h2 + .04 + i * (2 * h2 - .08) / n; x, z = P(t); M.cyl((x, 0, z), (x, 2.62, z), .034, 7, 'steel', FC); M.b2((x - .13, 0, z - .13), (x + .13, .07, z + .13), 'concrete', '#a8a59c', .015); M.lathe([(.045, 0), (.045, .03), (.001, .05)], 7, 'steel', FC, (x, 2.60, z))
            o = -1 if (b['z'] < -45 or b['x'] > -54) and ax == 'x' and b['z'] < -40 else 1; dx, dz = ((.30 if ax == 'z' else 0), (0 if ax == 'z' else (.30 if b['z'] > -40 else -.30))); M.strut((x, 2.6, z), (x + dx, 2.95, z + dz), .035, .035, 'steel', FC)
        a, e = P(-h2), P(h2); dx, dz = ((.30 if ax == 'z' else 0), (0 if ax == 'z' else (.30 if b['z'] > -40 else -.30)))
        for y in (.10, 1.3, 2.56): M.cyl((a[0], y, a[1]), (e[0], y, e[1]), .018, 6, 'steel', FC, capb=False, capt=False)
        for q in (.34, .68, 1.): M.cyl((a[0] + dx * q, 2.6 + .35 * q, a[1] + dz * q), (e[0] + dx * q, 2.6 + .35 * q, e[1] + dz * q), .007, 4, 'steel', '#c8c8c8', capb=False, capt=False)
        L2 = 2 * h2; yaw = pi / 2 if ax == 'z' else 0; M.add([(-h2, .08, 0), (h2, .08, 0), (h2, 2.56, 0), (-h2, 2.56, 0)], [[0, 1, 2, 3]], 'fence', at=(b['x'], 0, b['z']), rot=(0, yaw, 0), uv=[[(0, 0), (L2 / .22, 0), (L2 / .22, 2.48 / .22), (0, 2.48 / .22)]], ao=1.)
        for q in ((0,) if h2 < 3 else (-h2 * .55, h2 * .45)):
            x, z = P(q); [M.quad((x + (s * .03 if ax == 'z' else 0), 1.65, z + (0 if ax == 'z' else s * .03)), .5, .5, 'decal', 'volt', (0, yaw + (0 if s > 0 else pi), 0)) for s in (-1, 1)]; M.box((x, 1.65, z), (.02, .5, .5) if ax == 'z' else (.5, .5, .02), 'steel', '#8a8f92', 0); [M.quad((x + (s * .03 if ax == 'z' else 0), 1.16, z + (0 if ax == 'z' else s * .03)), .62, .40, 'decal', 'danger', (0, yaw + (0 if s > 0 else pi), 0)) for s in (-1, 1)]; M.box((x, 1.16, z), (.02, .4, .62) if ax == 'z' else (.62, .4, .02), 'steel', '#8a8f92', 0)
    # posts at the openings with beacons: red pulse while dead, green when live
    for x, z in ((-53, -36), (-53, -32), (-61, -28), (-57, -28)):
        M.b2((x - .09, 0, z - .09), (x + .09, 2.95, z + .09), 'paint', Y, .01); M.b2((x - .10, 2.95, z - .10), (x + .10, 3.02, z + .10), 'paint', DK, .008); M.sw((x, 3.10, z), (.13, .16, .13), 'red', 'offlamp'); M.sw((x, 3.27, z), (.13, .16, .13), 'green', 'onlamp'); M.cyl((x, 3.35, z), (x, 3.39, z), .09, 8, 'paint', DK); [M.quad((x + .092 * np.sin(q), 1.2, z + .092 * np.cos(q)), .17, 1.3, 'decal', 'hazard', (0, q, 0)) for q in (0, pi / 2, pi, -pi / 2)]
    lit(M, 'subst', (-53, 3.45, -34 + 0), 3.4, .65, pi / 2, 'onsign'); lit(M, 'subst', (-59, 3.45, -28 - .0), 3.4, .65, 0, 'onsign'); lit(M, 'subst', (-53.12, 3.45, -34), 3.4, .65, -pi / 2, 'onsign'); lit(M, 'subst', (-59, 3.45, -28.12), 3.4, .65, pi, 'onsign');  # same board, other face
    M.b2((-53.05, 3.05, -36), (-52.95, 3.13, -32), 'steel', FC, .005); M.b2((-61, 3.05, -28.05), (-57, 3.13, -27.95), 'steel', FC, .005); M.b2((-61, 3.78, -28.08), (-57, 3.86, -27.98), 'steel', FC, .005); M.b2((-53.08, 3.78, -36), (-52.98, 3.86, -32), 'steel', FC, .005); [M.b2((x - .03, 3.0, z - .03), (x + .03, 3.86, z + .03), 'steel', FC, 0) for x, z in ((-53, -36), (-53, -32), (-61, -28), (-57, -28))]
    # switchgear 3.4 x .9 x 2.1 at (-60, -40.6), front +z at -40.15
    X, Zb, Zf = -60, -41.05, -40.15; G = '#6d7f86'; M.b2((X - 1.7, 0, Zb), (X + 1.7, .12, Zf), 'concrete', '#a8a59c', .02); M.b2((X - 1.68, .12, Zb + .02), (X + 1.68, 2.02, Zf - .05), 'paint', G, .02); M.b2((X - 1.74, 2.0, Zb - .03), (X + 1.74, 2.1, Zf + .04), 'paint', '#4d5a60', .02)
    for i, x0 in enumerate((-1.66, -.62, .62)):
        x1 = (-.66, .58, 1.66)[i]; M.b2((X + x0, .16, Zf - .055), (X + x1, 1.97, Zf - .018), 'paint', '#7b8e95' if i != 1 else '#5a686e', .012)
        if i != 1:
            c = X + (x0 + x1) / 2; [M.box((c, .32 + k * .06, Zf - .012), (.7, .022, .02), 'paint', '#3b464b', 0, (.5, 0, 0)) for k in range(6)]; M.quad((c, 1.62, Zf - .008), .62, .375, 'onsign', 'scrgrid' if i == 0 else 'scr0'); M.b2((c - .35, 1.41, Zf - .03), (c + .35, 1.83, Zf - .012), 'paint', '#15191b', .008); M.box((X + x1 - .1 if i == 0 else X + x0 + .1, .95, Zf + .0), (.03, .22, .04), 'steel', b=.006); M.quad((c, 1.02, Zf - .0165), .34, .34, 'decal', 'volt')
            for k in range(5): M.sw((c - .28 + k * .14, 1.30, Zf - .008), (.05, .05, .025), ['green', 'green', 'amber', 'green', 'cyan'][k], 'onlamp'); M.sw((c - .28 + k * .14, 1.235, Zf - .008), (.035, .02, .02), 'red', 'offlamp') if k % 2 == 0 else None
    # throw switch: hazard plate, quadrant with contacts. the lever itself moves (m_lever)
    M.quad((X - .02, 1.06, Zf - .0165), 1.16, 1.72, 'decal', [.0005, .1345, .30, .195]); M.b2((X - .46, .42, Zf - .02), (X + .42, 1.72, Zf + .012), 'paint', '#2b3236', .015); M.b2((X - .10, 1.0, Zf + .0), (X + .06, 1.16, Zf + .10), 'steel', '#a8a49a', .01); q = np.linspace(-.95, .95, 13); [M.tube([(X - .02 + s * .075, 1.08 + .40 * np.sin(a), Zf + .06 + .05 * np.cos(a)) for a in q], .012, 5, 'steel', '#c9b98e') for s in (-1, 1)]
    for y, c, m in ((1.58, 'green', 'onlamp'), (.56, 'red', 'offlamp')): M.sw((X - .02, y, Zf + .02), (.26, .09, .03), c, m); [M.box((X - .02 + s * .26, y, Zf + .02), (.13, .10, .05), 'steel', '#c98a4a', .008) for s in (-1, 1)]
    M.tube([(X - 1.5, 2.1, Zb + .3), (X - 1.5, 2.35, Zb + .3), (X - 1.55, 2.4, Zb - .2), (X - 1.6, .1, Zb - .3), (X - 1.6, .03, -43.5)], .05, 7, 'rubber')
    p = LT['subst']['p']; [M.b2((p[0] + s * 1.3 - .04, 2.1, Zb + .12), (p[0] + s * 1.3 + .04, 3.7, Zb + .20), 'steel', FC, .006) for s in (-1, 1)]; M.b2((p[0] - 1.34, 3.36, Zb + .10), (p[0] + 1.34, 3.46, Zb + .22), 'steel', FC, .006); M.box((p[0], p[1], p[2] - .12), (.24, .34, .06), 'steel', '#999999', .008); M.b2((p[0] - 1.34, 3.64, Zb + .10), (p[0] + 1.34, 3.72, Zb + .22), 'steel', FC, .006); lit(M, 'nosupply', (p[0] - .82, 2.75, Zb + .26), .9, .24, 0, 'offlamp'); M.b2((p[0] - 1.3, 2.7, Zb + .13), (p[0] + 1.3, 2.78, Zb + .19), 'steel', FC, .004)
    # copper bus on post insulators above the gear, jumpers to both transformers and up to the gantry
    T1, T2 = (-62.4, -33), (-56.4, -42.4); tops1 = [(T1[0] + .36, 3.62, T1[1] + z) for z in (-.85, 0, .85)]; tops2 = [(T2[0] + z, 3.62, T2[1] - .36) for z in (-.85, 0, .85)]
    for k in range(3):
        z = Zb + .16 + (k - 1) * .0; x = p[0] - .9 + k * .9; e = insul(M, (x, 3.72, Zb + .16), .55, .10, 5); M.hang(e, tops1[k], .25, .017, 12, mat='steel', tint='#c98a4a'); M.hang(e, tops2[k], .35, .017, 12, mat='steel', tint='#c98a4a')
    for k in range(3): g = (-60.9 + k * .9, 9.55, -32.25); M.hang(tops1[k], g, .3, .016, 10, mat='steel', tint='#b5a38c'); [M.lathe([(.03, 0), (.09, .02), (.03, .05)], 8, 'paint', '#8a4326', (g[0], g[1] + i * .10, g[2]), ang=20) for i in range(5)]
    # ground kit: troughs, gravel kerb, oil drip trays, extinguisher, cable drum tail
    for x0, x1, z0, z1 in ((-62.6, -62.2, -40.6, -35.0), (-61.9, -57.6, -42.8, -42.4)):
        n = round(max(x1 - x0, z1 - z0) / .6); [M.b2((x0 + (x1 - x0) * i / n + .006, 0, z0) if x1 - x0 > 1 else (x0, 0, z0 + (z1 - z0) * i / n + .006), (x0 + (x1 - x0) * (i + 1) / n - .006, .045, z1) if x1 - x0 > 1 else (x1, .045, z0 + (z1 - z0) * (i + 1) / n - .006), 'concrete', ['#aaa79e', '#9b988f'][i % 2], .006) for i in range(n)]
    M.quad((-60, .012, -39.5), 3.4, .9, 'decal', 'hazard', (-pi / 2, 0, 0)) if 0 else [M.quad((-60, .012, z), 3.4, .16, 'decal', 'hazard', (-pi / 2, 0, 0)) for z in (-40.02, -38.6)]; M.b2((-61.5, .0, -39.9), (-58.5, .010, -38.7), 'rubber', '#6d6d6d', .002); return M.bake(26, 1.1)
def lever():  # pivot at the origin, points along +z when level; level.js swings it from down (off) to up (on)
    M = Mesh('m_lever'); [M.b2((s * .055 - .012, -.03, 0), (s * .055 + .012, .03, .52), 'steel', '#d0cbc2', .006) for s in (-1, 1)]; M.cyl((-.12, 0, 0), (.12, 0, 0), .05, 12, 'steel', '#8a857e'); M.cyl((-.10, 0, .55), (.10, 0, .55), .032, 8, 'steel'); M.lathe([(.034, 0), (.05, .02), (.05, .20), (.034, .22)], 12, 'paint', '#c23a22', (0, 0, .53), (pi / 2, 0, 0)); M.box((0, 0, .40), (.10, .05, .06), 'steel', '#c98a4a', .008); return M.bake(24, .4, None)
def high():  # everything above the walls: three lattice gantries, signals, catenary, gateway portals
    M = Mesh('r_high'); C = '#5f6d74'; ZG = (34, -1, -32); YB, YT = 10.45, 11.55
    for z in ZG:
        M.truss((-66.3, 11.0, z), (-30.3, 11.0, z), .9, 1.1, 18, 'paint', C, .09, .05)
        for x in (-66.3, -30.3): M.truss((x, 4.0, z), (x, 11.6, z), .5, .8, 5, 'paint', C, .09, .045); M.b2((x - .3, 3.98, z - .55), (x + .3, 4.10, z + .55), 'steel', '#8a857e', .01); M.b2((x - .30, 0, z - .45), (x + .30, 4.0, z + .45), 'paint', C, .03) if 0 else None
        for x in np.arange(-64.5, -31, 2.0): M.sw((x, 10.42, z), (.9, .05, .12), 'warm' if z != -32 else 'white', 'onlamp'); M.b2((x - .5, 10.44, z - .09), (x + .5, 10.50, z + .09), 'paint', DK, .006)
        for k, x in enumerate((-40, -46.5, -53)):  # drop post, signal head both ways, registration arm for the wire
            M.b2((x - 1.33, 6.35, z - .05), (x - 1.23, 10.5, z + .05), 'paint', C, .008); M.strut((x - 1.28, 6.55, z), (x + .1, 6.45, z), .05, .05, 'steel', '#8a857e'); insul(M, (x - 1.2, 6.55, z), .34, .07, 4, d=(1, -.05, 0)); M.strut((x - 1.28, 7.6, z), (x, 6.5, z), .03, .03, 'steel', '#8a857e')
            for s in (-1, 1):
                F = Mesh('s'); F.b2((-.20, -.52, 0), (.20, .52, .16), 'paint', '#15191b', .02); [F.lathe([(.10, 0), (.13, .0), (.13, .16)], 12, 'paint', '#15191b', (0, y, .16), (pi / 2, 0, 0), capb=False, capt=False) for y in (.26, -.26)]; F.sw((0, .26, .165), (.15, .15, .02), 'red', 'offlamp'); F.sw((0, -.26, .165), (.15, .15, .02), 'green', 'onlamp'); F.quad((0, .82, .10), .44, .44, 'onsign', f't{k + 1}'); F.b2((-.24, .58, .02), (.24, 1.06, .095), 'paint', DK, .01); M.merge(F, (x - 1.28, 7.95, z + s * .06), 0 if s > 0 else pi)
    for x in (-40, -46.5, -53):  # contact wire at 5.6 m, messenger above, droppers
        for a, b in ((38.9, 34), (34, -1), (-1, -32), (-32, -35.4)):
            L_ = abs(a - b); sag = .55 if L_ > 10 else .02; n = 10 if L_ > 10 else 2; yc = lambda t: 6.45 - 4 * sag * t * (1 - t); M.hang((x, 6.45, a), (x, 6.45, b), sag, .012, n + 1, seg=4, mat='steel', tint='#8a7a68'); M.tube([(x, 5.56, a), (x, 5.56, b)], .012, 4, 'steel', '#a88a68')
            [M.cyl((x, 5.56, a + (b - a) * i / n), (x, yc(i / n), a + (b - a) * i / n), .006, 3, 'steel', '#8a7a68', capb=False, capt=False) for i in range(n + 1)]
        M.b2((x - .05, 3.9, 38.98), (x + .05, 6.7, 39.10), 'paint', C, .008); M.cyl((x, 5.56, -35.4), (x, 1.2, -35.55), .012, 4, 'steel', '#a88a68')
    # portals over the two gaps in the old wall
    for z0, z1, nm in ((2, 9, 'railyard'), (-27, -20, 'railyard')):
        for z in (z0 - .16, z1 + .16): M.b2((-30.66, 0, z - .16), (-29.94, 5.5, z + .16), 'paint', '#48525a', .02); [M.quad((x, 1.2, z), .30, 2.0, 'decal', 'hazard', (0, q, 0)) for x, q in ((-30.663, -pi / 2), (-29.937, pi / 2))]; M.quad((-30.3, 1.2, z + (.163 if z < (z0 + z1) / 2 else -.163)), .7, 2.0, 'decal', 'hazard', (0, 0 if z < (z0 + z1) / 2 else pi, 0)); M.sw((-30.3, 5.62, z), (.14, .16, .14), 'amber', 'lamp')
        M.truss((-30.3, 5.1, z0 - .1), (-30.3, 5.1, z1 + .1), .5, .7, 7, 'paint', '#4d585f', .08, .045); lit(M, nm, (-29.92, 5.1, (z0 + z1) / 2), 4.2, .80, pi / 2); lit(M, 'gate', (-30.70, 5.1, (z0 + z1) / 2), 2.76, .80, -pi / 2, 'onsign'); [M.b2((-30.55, 4.72, z - .1), (-30.05, 4.78, z + .1), 'paint', DK, .01) for z in (z0 + 1.6, z1 - 1.6)]; [M.sw((-30.3, 4.70, z), (.4, .04, .12), 'warm', 'onlamp') for z in (z0 + 1.6, z1 - 1.6)]
    return M.bake(16, .8)
def rwalls():  # west and south perimeter, steel doors where the tracks leave, lamps, posters, quay end
    M = Mesh('r_walls'); C = '#cfccc4'
    def panel(p, yaw, w, h, t, o):
        F = Mesh('p'); F.b2((-w / 2 + .012, .30, -t + .05), (w / 2 - .012, h - .14, -.05), 'concrete', ['#cfccc4', '#c4c2ba', '#d6d2c8'][o % 3], .015); F.b2((-w / 2, 0, -t), (w / 2, .34, 0), 'concrete', '#b9b6ae', .03); F.b2((-w / 2, h - .16, -t), (w / 2, h, 0), 'concrete', C, .025); F.b2((-w / 2 - .17, 0, -t), (-w / 2 + .17, h - .02, 0), 'concrete', C, .03)
        o % 3 == 0 and F.quad((.2, h - .95, -.045), w * .8, 1.6, 'decal', 'st_grime'); o % 4 == 1 and F.quad((-.4, h - .9, -.044), .9, 1.5, 'decal', 'st_rust'); M.merge(F, p, yaw)
    for i in range(30): panel((-66, 0, -49.0 + i * 3.02), pi / 2, 3.02, 4, .6, i)
    for i in range(12): panel((-64.5 + i * 3, 0, 39), pi, 3, 4, .6, i + 1)
    for x in (-40, -46.5, -53):
        for s in (-1, 1): M.b2((x + s * .02, .06, 38.94), (x + s * 1.75, 3.75, 38.99), 'paint', '#4f6a70', .01); [M.b2((x + s * .04, y, 38.91), (x + s * 1.74, y + .13, 38.96), 'paint', '#425a60', .008) for y in (.08, 1.2, 2.4, 3.6)]; M.strut((x + s * .1, .2, 38.93), (x + s * 1.7, 1.2, 38.93), .11, .03, 'paint', '#425a60'); M.quad((x + s * .88, .9, 38.905), 1.6, .3, 'decal', 'hazardr', (0, pi, 0)); M.b2((x + s * 1.75, 0, 38.9), (x + s * 1.95, 3.95, 39.02), 'paint', Y, .012)
        M.b2((x - 1.95, 3.76, 38.88), (x + 1.95, 3.98, 39.02), 'paint', Y, .012); M.quad((x, 2.0, 38.905), .5, .65, 'decal', 'noaccess', (0, pi, 0))
    [bulkhead(M, (-65.99 + .0, 3.3, z), pi / 2) for z in (-46, -37, -28, -19.0, -9, 0, 8, 36)]; [bulkhead(M, (x, 3.3, 39.0), pi) for x in (-63, -57, -49.8, -43.2, -34)]; [bulkhead(M, (-30.61, 3.3, z), -pi / 2) for z in (-45, -36, -16, -6, 13, 24, 34)]
    M.tube([(-65.9, 3.6, z) for z in np.linspace(-48, 38, 30)], .028, 5, 'steel'); M.tube([(-65.9, 3.52, z) for z in np.linspace(-48, 38, 30)], .018, 4, 'rubber'); M.tube([(x, 3.6, 38.9) for x in np.linspace(-65.8, -31, 12)], .028, 5, 'steel')
    M.quad((-65.94, 2.0, -6), 3.8, 1.9, 'decal', 'graf0', FX); M.quad((-30.66, 1.9, -11.0), 3.8, 1.9, 'decal', 'graf1', BX); M.quad((-30.66, 2.1, 19), 1.0, .64, 'decal', 'info', BX); M.quad((-30.66, 2.1, -32), 1.0, .64, 'decal', 'danger', BX); [M.quad((-30.655, 3.0, z), 1.2, 1.6, 'decal', k, BX) for z, k in ((-3, 'st_rust'), (12, 'st_grime'), (28, 'st_rust'), (-39, 'st_grime'), (36, 'st_grime'))]
    return M.bake(20, .5)
if __name__ == '__main__':
    only = sys.argv[2:]; fs = [boxcar, marks, flatcar, tankcar, loco, faraway, buffer, sleepers, workbench, wheelset, transformer, track, shed, signalbox, sub, lever, high, rwalls]; R = []; import time
    for f in fs:
        if only and f.__name__ not in only: continue
        t = time.time(); r = f(); R += r if isinstance(r, list) else [r]; print(f.__name__, round(time.time() - t, 1), 's')
        if f is flatcar: R.append(flatcar('flatcar12', 6.0))
    write_glb(os.path.join(MODELS, 'level_rail.glb.bin') if not only else '/tmp/level_rail_part.glb', R)
