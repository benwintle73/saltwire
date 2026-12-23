# Repeated props -> assets/models/level_props.glb. Origin = centre of the layout box on the ground, sizes match layout.js colliders.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from level_lib import *
Y, DK, GR, RDc, OR, WHc, NV = '#c9971f', '#2b2e31', '#8b9196', '#8e2a1e', '#b4531c', '#c8c9c4', '#27465e'
PX = 168 / 2048
def cont_uv(L, short=False):
    def f(side):
        def g(v, n):
            x, y, z = v
            if side == 'E': u, t = (L / 2 - z) / 12.19, (2.59 - y) * 168
            elif side == 'W': u, t = (z + L / 2) / 12.19, (2.59 - y) * 168 + (0 if short else 435)
            elif side == 'T': u, t = (L / 2 - z) / 12.19, 870 + (x + 1.22) * 168
            elif side == 'D': u, t = (x + 1.22) * PX, 1290 + (2.59 - y) * 168
            else: u, t = 440 / 2048 + (1.22 - x) * PX, 1290 + (2.59 - y) * 168
            return np.array([u, 1 - t / 2048])
        return g
    def auto(v, n): a = int(np.argmax(np.abs(n))); return f('T' if a == 1 else ('E' if n[0] > 0 else 'W') if a == 0 else ('D' if n[2] > 0 else 'F'))(v, n)
    return f, auto
def corr(L0, L1, pitch, dep, flat=.27, slope=.23):  # trapezoid wave: list of (s, depth)
    if LO and pitch in (.30, .4): pitch *= 2  # wall and roof cladding
    n = max(1, round((L1 - L0) / pitch)); p = (L1 - L0) / n; o = []
    for i in range(n): a = L0 + i * p; o += [(a, 0), (a + p * flat, 0), (a + p * (flat + slope), -dep), (a + p * (2 * flat + slope), -dep)]
    return o + [(L1, 0)]
def sheet(M, fn, S, R, flip, **k):  # S = wave points, R = rows. fn(s,d,r)->xyz
    V = [fn(s, d, r) for r in R for s, d in S]; n = len(S); F = []
    for i in range(len(R) - 1):
        for j in range(n - 1): q = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]; F.append(q[::-1] if flip else q)
    return M.add(V, F, at=(0, 0, 0), ang=20, **k)
def doorleaf(M, x0, x1, z, f, sgn=1, mat='cont', tint='#ffffff', hinge=-1):  # closed leaf on +z face between x0,x1. pressed panel, gasket, 2 lock rods
    k = dict(uv=f('D')) if mat == 'cont' else {}; w = x1 - x0; y0, y1 = .17, 2.44
    M.b2((x0, y0, z - .075), (x1, y1, z - .052), 'rubber', '#40444a', 0)
    for a, b in ((x0 + .03, x0 + .15), (x1 - .15, x1 - .03)): M.b2((a, y0 + .03, z - .05), (b, y1 - .03, z), mat, tint, .008, **k)
    for a, b in ((y0 + .03, y0 + .14), (y1 - .14, y1 - .03)): M.b2((x0 + .15, a, z - .05), (x1 - .15, b, z), mat, tint, .008, **k)
    W = corr(y0 + .14, y1 - .14, .52, .032, .36, .06); V = [(x, y, z - .006 + d) for y, d in W for x in (x0 + .15, x1 - .15)]; M.add(V, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(W) - 1)], mat, tint, ang=20, **k)
    for q in (.28, .74):
        x = x0 + w * q; M.cyl((x, .1, z + .03), (x, 2.5, z + .03), .017, 7, 'steel')
        for y in (.13, 2.46): M.box((x, y, z + .025), (.09, .055, .06), 'steel', '#ffffff', 0)
        for y in (.42, 1.05, 1.62, 2.2): M.box((x, y, z + .02), (.075, .05, .05), 'steel', '#dddddd', 0)
        M.box((x + .15 * (1 if q < .5 else -1), 1.02, z + .045), (.36, .032, .016), 'steel', '#ffffff', .005); M.box((x + .30 * (1 if q < .5 else -1), 1.02, z + .02), (.05, .09, .05), 'steel', '#ffffff', 0)
    hx = x0 if hinge < 0 else x1
    for y in (.4, 1.0, 1.65, 2.25): M.box((hx + .02 * -hinge * -1, y, z + .008), (.15, .07, .03), 'steel', '#cccccc', 0); M.cyl((hx, y - .05, z + .02), (hx, y + .05, z + .02), .018, 6, 'steel')
def container(name, L, lod=0, short=False):
    M = Mesh(name); f, au = cont_uv(L, short); h = L / 2; H = 2.59; W = 1.219; k = dict(mat='cont')
    if lod == 1:
        for sx in (-1, 1):
            sd = 'E' if sx > 0 else 'W'; S = corr(-h + .1, h - .1, 1.1 if LO else .55, .045, .3, .2); sheet(M, lambda s, d, r: (sx * (W - .01 + d), r, s), S, (.12, 2.48), sx < 0 and False or sx > 0, uv=f(sd), **k)
            for y in (.07, 2.53): M.b2((sx * W - sx * .1, y - .07, -h), (sx * W, y + .06, h), 'cont', b=0, uv=au)
            for z in (-1, 1): M.b2((sx * W, 0, z * h), (sx * (W - .15), H, z * (h - .15)), 'cont', b=0, uv=au)
        M.add([(-W, H - .02, -h), (-W, H - .02, h), (W, H - .02, h), (W, H - .02, -h)], [[0, 1, 2, 3]], uv=f('T'), **k)
        for z in (-1, 1): p = [(-W, .02, z * (h - .02)), (W, .02, z * (h - .02)), (W, H, z * (h - .02)), (-W, H, z * (h - .02))]; M.add(p if z > 0 else p[::-1], [[0, 1, 2, 3]], uv=f('D' if z > 0 else 'F'), **k)
        return M.bake(24, 1.2, None)
    for sx in (-1, 1):
        S = corr(-h + .16, h - .16, .277, .036); sheet(M, lambda s, d, r: (sx * (W - .012 + d), r, s), S, (.14, .5, 2.49), sx > 0, uv=f('E' if sx > 0 else 'W'), **k)
        M.b2((sx * (W - .09), .0, -h + .1), (sx * W, .16, h - .1), 'cont', b=0, uv=au); M.b2((sx * (W - .08), 2.47, -h + .1), (sx * W, 2.565, h - .1), 'cont', b=0, uv=au)
        for z in (-1, 1):
            M.b2((sx * (W - .15), .1, z * h), (sx * (W - .002), 2.5, z * (h - .15)), 'cont', b=.014, uv=au)
            for y in (.06, 2.53):  # corner castings with dark apertures
                M.b2((sx * (W - .165), y - .06, z * (h + .004) - z * .178), (sx * (W + .004), y + .062, z * (h + .004)), 'steel', '#b9b4ae', 0)
                M.box((sx * (W + .005), y, z * (h - .09)), (.006, .055, .08), 'rubber', '#222222', 0); M.box((sx * (W - .08), y, z * (h + .005)), (.07, .055, .006), 'rubber', '#222222', 0)
        for z in np.linspace(-h + 1.4, h - 1.4, 2 if short else 4): M.box((sx * (W - .004), 2.40, z), (.02, .03, .14), 'steel', '#aaaaaa', 0)
        if not short:
            for z in (-1.05, 1.05): M.box((sx * W, .07, z), (.012, .10, .32), 'rubber', '#1c1c1c', 0)  # fork pockets
    S = corr(-h + .14, h - .14, .5, .022, .36, .14); V = []
    sheet(M, lambda s, d, r: (r, 2.565 + d, s), S, (-W + .08, 0, W - .08), False, uv=f('T'), **k)
    S = corr(-W + .15, W - .15, .25, .045); sheet(M, lambda s, d, r: (s, r, -h + .02 - d), S, (.14, .5, 1.4, 2.47), True, uv=f('F'), **k)
    for z in (-1, 1): M.b2((-W + .15, 0, z * h), (W - .15, .14, z * (h - .1)), 'cont', b=0, uv=au); M.b2((-W + .15, 2.45, z * h), (W - .15, 2.57, z * (h - .1)), 'cont', b=0, uv=au)
    doorleaf(M, -W + .16, -.004, h - .015, f, hinge=-1); doorleaf(M, .004, W - .16, h - .015, f, hinge=1)
    return M.bake(40, .9)
def openbox():  # walk-through 40ft, long axis z, both ends open
    L = 12.19; h = L / 2; M = Mesh('openbox'); f, au = cont_uv(L); W = 1.219; IN = '#a9ab9f'
    for sx in (-1, 1):
        S = corr(-h + .16, h - .16, .277, .036); sheet(M, lambda s, d, r: (sx * (W - .0 + d), r, s), S, (.14, .42, 1.3, 2.2, 2.49), sx > 0, mat='cont', uv=f('E' if sx > 0 else 'W'))
        sheet(M, lambda s, d, r: (sx * (W - .012 + d), r, s), S, (.03, .3, .9, 1.7, 2.3, 2.5), sx < 0, mat='paint', tint=IN)
        M.b2((sx * (W - .07), 0, -h), (sx * W, .16, h), 'cont', b=.01, uv=au); M.b2((sx * (W - .07), 2.45, -h), (sx * W, 2.59, h), 'cont', b=.01, uv=au)
        for z in np.arange(-h + .6, h, .9): M.box((sx * (W - .075), .42 if round(z * 10) % 2 else 1.5, z), (.02, .03, .12), 'steel', '#ffffff', 0)  # lashing rings
        M.b2((sx * (W - .062), 1.02, -h + .2), (sx * (W - .045), 1.14, h - .2), 'wood', '#cbb79c', .004); M.b2((sx * (W - .062), .50, -h + .2), (sx * (W - .045), .62, h - .2), 'wood', '#cbb79c', .004)
        for z in (-1, 1):
            M.b2((sx * (W - .11), 0, z * h), (sx * W, 2.59, z * (h - .16)), 'cont', b=.014, uv=au)
            for y in (.06, 2.53): M.b2((sx * (W - .165), y - .06, z * (h + .004) - z * .178), (sx * (W + .004), y + .062, z * (h + .004)), 'steel', '#b9b4ae', .01)
    S = corr(-h, h, .5, .022, .36, .14); sheet(M, lambda s, d, r: (r, 2.585 + d, s), S, (-W, W), False, mat='cont', uv=f('T')); sheet(M, lambda s, d, r: (r, 2.53 + d, s), S, (-W + .05, W - .05), True, mat='paint', tint=IN)
    for z in np.arange(-h + 1.2, h - .6, 1.22): M.b2((-W + .05, 2.44, z - .025), (W - .05, 2.50, z + .025), 'paint', '#8f9187', .006)
    for z in (-1, 1): M.b2((-W + .1, 2.44, z * h), (W - .1, 2.59, z * (h - .1)), 'cont', b=.012, uv=au); M.b2((-W + .05, -.02, z * h), (W - .05, .035, z * (h - .12)), 'steel', '#cfcfcf', .006)
    for i in range(8): x = -W + .09 + (i + .5) * (2 * W - .18) / 8; M.box((x, .012, 0), ((2 * W - .18) / 8 - .006, .03, L - .26), 'wood', '#d8c4a8', .004)
    for sx in (-1, 1):  # leaves folded right back along the outside at the +z end
        D = Mesh('d'); g, _ = cont_uv(L); doorleaf(D, 0, 1.19, 0, g, hinge=-1); D2 = Mesh('e').merge(D, (sx * (W + .035), 0, h - .03 if sx > 0 else h - 1.22), sx * np.pi / 2); M.merge(D2)
    rngp = np.random.default_rng(3)
    for i in range(5): M.quad((rngp.uniform(-.8, .8), .03, rngp.uniform(-5, 5)), .21, .29, 'decal', 'paper', (-np.pi / 2, rngp.uniform(0, 6), 0))
    M.quad((-W + .044, 1.75, 1.4), .42, .56, 'decal', 'poster', (0, np.pi / 2, .03)); M.tube([(W - .1, 2.40, z) if abs(z) < 5.6 else (W - .1, 2.36, z) for z in np.linspace(-5.9, 5.9, 25)], .014, 5, 'rubber', '#ffffff')
    return M.bake(40, 1.0)
def barrier():
    M = Mesh('barrier'); P = [(-.30, 0), (.30, 0), (.30, .09), (.175, .36), (.095, 1.05), (-.095, 1.05), (-.175, .36), (-.30, .09)]; M.extrude(P, 2.98, 'concrete', '#d6d3cb', rot=(0, np.pi / 2, 0), b=.014, n=6)
    for x in (-.8, .8): M.b2((x - .16, 0, -.31), (x + .16, .085, .31), 'rubber', '#5b5b58', .006); M.tube([(x - .07, 1.04, 0), (x - .06, 1.12, 0), (x + .06, 1.12, 0), (x + .07, 1.04, 0)], .011, 5, 'steel')
    for x in (-1, 1): M.tube([(x * 1.47, .85, 0), (x * 1.535, .83, 0), (x * 1.535, .72, 0), (x * 1.47, .70, 0)], .011, 5, 'steel')
    a = np.arctan2(.08, .69)
    for s in (-1, 1): M.quad((0, .70, s * .1385), 2.7, .27, 'decal', 'hazardr', (-a if s > 0 else -a, 0 if s > 0 else np.pi, 0), off=.004); M.quad((-1.1 * s, .50, s * .160), .34, .25, 'decal', 'nT9', (-a, 0 if s > 0 else np.pi, 0), off=.005)
    return M.bake(48, 1.0)
def crate(name, v):
    M = Mesh(name); s = .8; H = 1.3; T = ['#d9c3a0', '#b9b39c', '#c7ab86'][v]
    M.box((0, .66, 0), (1.52, 1.12, 1.52), 'wood', '#6b5a48', 0)
    for x in (-.55, 0, .55): M.b2((x - .06, 0, -.78), (x + .06, .10, .78), 'wood', T, .008)
    n = 9; w = 1.1 / n
    for f in range(4):
        F = Mesh('f')
        for i in range(n): y = .12 + (i + .5) * 1.12 / n; F.box((0, y, .757), (1.53, 1.12 / n - .012, .022), 'wood', T, 0)
        for x in (-.72, 0, .72) if v != 2 else (-.72, .72): F.box((x, .68, .784), (.12, 1.16, .032), 'wood', T, .006)
        for y in (.17, 1.19): F.box((0, y, .784), (1.32, .12, .032), 'wood', T, .006)
        if v == 2: F.strut((-.62, .26, .784), (.62, 1.10, .784), .03, .12, 'wood', T, .005, up=(0, 1, .0))
        for x in (-.72, .72):
            for y in (.17, 1.19): F.box((x, y, .802), (.15, .14, .006), 'steel', '#d8d8d8', 0)
        F.quad((.3 if v else -.32, .72, .7705 if v != 2 else .772), .34, .34, 'decal', f'em{[0, 1, 4][v]}' if f % 2 == 0 else 'load'); M.merge(F, yaw=f * np.pi / 2)
    for i in range(10): M.box((0, 1.275, -.72 + i * .16), (1.58, .03, .152), 'wood', T, 0)
    if v == 1:  # draped tarp with strap
        n = 15; g = np.linspace(-.83, .83, n); V, F = [], []; r = np.random.default_rng(2)
        for i in range(n):
            for j in range(n): ed = max(abs(g[i]), abs(g[j])); V.append((g[i], 1.302 + .012 * r.random() + .015 * np.sin(g[i] * 9 + g[j] * 4), g[j]))
        F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(n - 1) for j in range(n - 1)]; M.add(V, F, 'tarp', '#3f6a78', ang=80)
        for f in range(4):
            U = np.linspace(-.83, .83, 24); V = []; 
            for k, y in enumerate((1.31, 1.18, .98, .74 - .1 * (f % 2))): V += [(x, y + (.05 * np.sin(x * 7 + f) if k == 3 else 0), .815 + (.012 + .02 * k) * (.5 + .5 * np.sin(x * 14 + f * 2 + k * .4)) - (0.0 if k else .0)) for x in U]
            M.add(V, [[k * 24 + i, k * 24 + i + 1, (k - 1) * 24 + i + 1, (k - 1) * 24 + i] for k in range(1, 4) for i in range(23)], 'tarp', '#3f6a78', rot=(0, f * np.pi / 2, 0), ang=80)
        for x in (-.35, .4): M.b2((x - .025, 1.318, -.845), (x + .025, 1.33, .845), 'rubber', '#c96a22', 0)
    return M.bake(40, .9)
def pallet(M, y0=0, t='#cdb48e', w=.63):
    for x in (-1, 0, 1): M.b2((x * (w - .05) - .05, y0, -w), (x * (w - .05) + .05, y0 + .022, w), 'wood', t, 0); [M.box((x * (w - .05), y0 + .066, z * (w - .06)), (.1, .088, .12), 'wood', t, 0) for z in (-1, 0, 1)]
    for z in (-1, 0, 1): M.box((0, y0 + .12, z * (w - .06)), (2 * w, .02, .1), 'wood', t, 0)
    for i in range(7): M.box((0, y0 + .141, -w + .06 + i * (2 * w - .12) / 6), (2 * w, .022, .12), 'wood', t, 0)
def pallets(name, v):  # H = 1.3, scaled in y by the level to the layout height
    M = Mesh(name); pallet(M); r = np.random.default_rng(v); y0 = .155
    if v == 0:
        for l in range(3):
            for i in range(2):
                for j in range(3): c = Mesh('c'); d = (.60, .355, .395); p = (-.305 + i * .61, y0 + .18 + l * .362, -.405 + j * .405); M.box(p, d, 'wood', '#d2b48e', .008, rot=(0, r.normal(0, .012), 0)); 
                for s in (-1, 1): M.quad((s * .6105, y0 + .18 + l * .362, -.405 + i * .81), .36, .32, 'decal', 'carton', (0, s * np.pi / 2, 0), off=.004)
    else:
        for l in range(6):
            for i in range(3): M.box((0 if l % 2 else -.41 + i * .41, y0 + .085 + l * .17, -.41 + i * .41 if l % 2 else 0), (1.2, .168, .395) if l % 2 else (.395, .168, 1.2), 'tarp', ['#b9b7ae', '#a9b0ac'][i % 2], .06, seg=2, ang=80)
    # film: slightly inflated shell with folds
    H0, H1 = .17, 1.24; n = 44; ring = []; w = .625
    for i in range(n): t = i / n * 4; s_ = int(t); q = (t - s_) * 2 - 1; ring.append([(q, 1), (1, -q), (-q, -1), (-1, q)][s_])
    V, F = [], []; ys = np.linspace(H0, H1, 7)
    for k, y in enumerate(ys):
        for i, (a, b) in enumerate(ring): e = 1 + .012 * r.normal() + .010 * np.sin(i * 1.7 + k * 1.1); c = .06 * max(0, abs(a) + abs(b) - 1.75) * 4; V.append((a * w * e * (1 - c), y, b * w * e * (1 - c)))
    m = len(ys); F = [[k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n] for k in range(m - 1) for i in range(n)]; V.append((0, 1.262, 0)); F += [[(m - 1) * n + i, len(V) - 1, (m - 1) * n + (i + 1) % n] for i in range(n)]
    if v == 0: M.add(V, F, 'wrap', '#cfd6da', ang=60)
    else:
        for x in (-.3, .3): M.b2((x - .02, 1.178, -.63), (x + .02, 1.186, .63), 'rubber', '#c9c02a', 0); [M.b2((x - .02, .16, z * .632 - .004), (x + .02, 1.186, z * .632 + .004), 'rubber', '#c9c02a', 0) for z in (-1, 1)]
        M.box((0, 1.24, 0), (1.26, .10, 1.26), 'tarp', '#7d8a86', .04, seg=2, ang=80)
    M.quad((.1, .86, .640), .30, .22, 'decal', 'paper', off=.012); return M.bake(40, .8)
def drum(M, x, z, t, y=.15, yaw=0., lying=False):
    R, H = .288, .85; p = [(R - .03, 0), (R, .012), (R, .27), (R + .013, .285), (R + .013, .30), (R, .315), (R, .56), (R + .013, .575), (R + .013, .59), (R, .605), (R, H - .012), (R - .012, H), (R - .022, H - .002), (R - .026, H - .024), (0.001, H - .024)]
    M.lathe(p, 20, 'paint', t, (x, y, z), (0, yaw, 0), ang=35, capt=False); M.cyl((x + .16, y + H - .03, z), (x + .16, y + H - .005, z), .035, 8, 'steel'); M.cyl((x - .17, y + H - .03, z + .05), (x - .17, y + H - .01, z + .05), .02, 6, 'steel')
def drums():
    M = Mesh('drums'); M.box((0, .075, 0), (1.44, .15, 1.18), 'rubber', '#c9971f', .02); M.box((0, .152, 0), (1.32, .01, 1.06), 'steel', '#888888', .002)
    for (x, z), t in zip(((-.36, -.29), (.33, -.30), (-.33, .30), (.37, .29)), ('#1f4d63', '#8e2a1e', '#1f4d63', '#a97b1b')): drum(M, x, z, t, yaw=x * 9)
    M.quad((-.33, .62, .592), .22, .22, 'decal', 'load', off=.001); M.quad((.37, .62, .582), .22, .22, 'decal', 'volt', off=.001); M.hang((-.6, .74, .60), (.64, .70, .60), .05, .008, mat='steel'); return M.bake(40, .7)
def spool():
    M = Mesh('spool')
    for s in (-1, 1):
        M.cyl((0, .75, s * .60), (0, .75, s * .53), .75, 32, 'wood', '#c9ad84', .008); M.lathe([(.70, 0), (.75, .0), (.75, .075), (.70, .075)], 32, 'steel', '#b8a898', (0, .75, .525 if s > 0 else -.60), (np.pi / 2, 0, 0), capb=False, capt=False); M.cyl((0, .75, s * .60), (0, .75, s * .615), .13, 14, 'steel'); M.cyl((0, .75, s * .616), (0, .75, s * .618), .05, 10, 'rubber', '#222222')
        for a in np.arange(6) * np.pi / 3: M.cyl((.42 * np.cos(a), .75 + .42 * np.sin(a), s * .598), (.42 * np.cos(a), .75 + .42 * np.sin(a), s * .612), .022, 6, 'steel')
        M.quad((0, 1.06, s * .603), .5, .3, 'decal', 'info', (0, 0 if s > 0 else np.pi, 0))
        for x in (-1, 1): M.extrude([(0, 0), (.30, 0), (.30, .06), (.04, .24)][::1], .1, 'wood', '#a98f6c', (x * .92, 0, s * .4), (0, 0 if x < 0 else np.pi, 0), b=.004)
    n = 17
    for i in range(n): z = -.5 + i / (n - 1); M.lathe([(.52, -.03), (.546, -.018), (.552, 0), (.546, .018), (.52, .03)], 26, 'rubber', '#3a3f44' if i % 5 else '#4a5560', (0, .75, z), (np.pi / 2, 0, 0), capb=False, capt=False)
    t = np.linspace(0, 1, 16); M.tube([(.55 * np.cos(-1.2 - u_ * .4) + u_ ** 2 * .7, max(.032, .75 + .55 * np.sin(-1.2 - u_ * .2) - .24 * u_), .3 + .25 * np.sin(u_ * 4) * u_) for u_ in t], .03, 7, 'rubber', '#3a3f44'); return M.bake(40, .8)
def wheel(M, x, y, z, r, w, seg=22, hub='#b8bcc0', side=1):  # axle along x, outer face at +side
    M.add(*lathe_x([(r * .60, -w / 2), (r * .93, -w / 2), (r, -w / 2 + .03), (r, w / 2 - .03), (r * .93, w / 2), (r * .60, w / 2)], seg), 'rubber', '#8f8f8f', (x, y, z), ang=35)
    M.add(*lathe_x([(r * .60, -w / 2 + .01), (r * .60, w / 2 - .01), (r * .52, w / 2 - .05), (r * .30, w / 2 - .06), (r * .24, w / 2 + .01), (.001, w / 2 + .01)] if side > 0 else [(.001, -w / 2 - .01), (r * .24, -w / 2 - .01), (r * .30, -w / 2 + .06), (r * .52, -w / 2 + .05), (r * .60, -w / 2 + .01), (r * .60, w / 2 - .01)], seg), 'steel', hub, (x, y, z), ang=35)
    for a in np.arange(8) * np.pi / 4: M.box((x + side * (w / 2 - .035), y + r * .4 * np.sin(a), z + r * .4 * np.cos(a)), (.03, .03, .03), 'steel', '#999999', 0)
    for a in np.arange(seg) * 2 * np.pi / seg: M.box((x, y + r * np.sin(a), z + r * np.cos(a)), (w * .82, .016, .05), 'rubber', '#666666', 0, rot=(-a - np.pi / 2 if 0 else -a + np.pi / 2, 0, 0))
def lathe_x(p, seg):
    a = np.arange(seg) * 2 * np.pi / seg; V = [(x, r * np.sin(t), r * np.cos(t)) for r, x in p for t in a]; return V, [[i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg] for i in range(len(p) - 1) for j in range(seg)]
def forklift():  # 1.5 x 3.0 x 2.1, forks toward -z
    M = Mesh('forklift'); T = '#c98a16'
    M.extrude([(-.62, .30), (.95, .30), (1.12, .42), (1.18, .75), (1.08, 1.02), (.45, 1.06), (.30, .72), (-.42, .72), (-.62, .60)], 1.12, 'paint', T, rot=(0, -np.pi / 2, 0), at=(0, 0, .22), b=.03); M.b2((-.56, .32, .95), (.56, 1.0, 1.44), 'paint', '#3a3d40', .06, seg=2)
    for x in (-1, 1):
        wheel(M, x * .60, .33, -.50, .33, .24, 18, side=x); wheel(M, x * .58, .27, 1.02, .27, .20, 16, side=x); M.strut((x * .50, 1.02, 1.05), (x * .47, 2.04, .72), .07, .07, 'paint', DK, .01); M.strut((x * .50, .72, -.42), (x * .47, 2.04, -.22), .07, .07, 'paint', DK, .01); M.b2((x * .42, .66, -.86), (x * .64, .72, -.16), 'paint', DK, .012)
        M.b2((x * .40 - .06, .06, -.80), (x * .40 + .06, 2.08, -.67), 'steel', '#8f8a84', .008); M.b2((x * .29 - .04, .06, -.76), (x * .29 + .04, 1.95, -.68), 'steel', '#c9c9c9', .006); M.box((x * .26, .10, -1.17), (.11, .038, .92), 'steel', '#ffffff', .006); M.b2((x * .26 - .055, .10, -.84), (x * .26 + .055, .72, -.80), 'steel', '#ffffff', .006)
        M.sw((x * .42, 1.98, -.30), (.13, .09, .03), 'black', 'lamp'); M.box((x * .42, 1.98, -.27), (.16, .12, .06), 'paint', DK, .01)
    for y in (.28, .66): M.b2((-.48, y - .05, -.83), (.48, y + .05, -.79), 'steel', '#bbbbbb', .006)
    for y in (.14, 1.1, 2.03): M.b2((-.42, y - .04, -.72), (.42, y + .04, -.66), 'steel', '#8f8a84', .006)
    for x in (-.12, .12): M.cyl((x, .2, -.70), (x, 1.75, -.70), .035, 9, 'steel')
    for i in range(6): M.b2((-.47, 2.03, -.20 + i * .165), (.47, 2.085, -.17 + i * .165), 'paint', DK, .006)
    M.b2((-.51, 2.03, -.25), (-.44, 2.09, .76), 'paint', DK, .01); M.b2((.44, 2.03, -.25), (.51, 2.09, .76), 'paint', DK, .01)
    M.box((0, .82, .42), (.50, .14, .48), 'rubber', '#ffffff', .05, seg=2); M.box((0, 1.12, .66), (.48, .52, .12), 'rubber', '#ffffff', .05, rot=(.15, 0, 0), seg=2); M.box((0, .92, -.26), (.80, .40, .12), 'paint', DK, .02); M.cyl((0, .98, -.18), (0, 1.16, -.02), .022, 7, 'steel'); M.lathe([(.15, -.015), (.17, 0), (.15, .015)], 16, 'rubber', '#dddddd', (0, 1.17, -.01), (.75, 0, 0), capb=False, capt=False)
    M.quad((.561, .55, .38), .7, .13, 'decal', 'hazard', (0, np.pi / 2, 0), off=.004); M.quad((-.561, .55, .38), .7, .13, 'decal', 'hazard', (0, -np.pi / 2, 0), off=.004); M.quad((0, .72, 1.4415), .34, .25, 'decal', 'n04', off=.004); M.cyl((0, 2.09, .6), (0, 2.12, .6), .05, 10, 'rubber'); return M.bake(40, .9)
def genset():  # 2.0 x 3.6 x 1.7
    M = Mesh('generator'); T = '#3f6b52'
    M.b2((-.92, .32, -1.55), (.92, 1.60, 1.55), 'paint', T, .05, seg=2); M.b2((-.98, .22, -1.72), (.98, .34, 1.72), 'steel', '#8d8d8d', .012); M.b2((-.95, 1.585, -1.6), (.95, 1.64, 1.6), 'paint', '#57606a', .015)
    for x in (-1, 1):
        for z in (-.98, 0, .98):
            M.b2((x * .905, .42, z - .44), (x * .945, 1.50, z + .44), 'paint', T, .012); M.box((x * .955, .95, z + .34), (.03, .16, .05), 'steel', '#ffffff', .006)
            for i in range(9 if z else 0): M.box((x * .955, .55 + i * .062, z - .04), (.03, .034, .56), 'paint', '#26302b', .004, rot=(0, 0, -x * .45))
        for z in (-.6, .6): wheel(M, x * .84, .30, z, .30, .20, 16, side=x)
        for z in (-1.66, 1.66): M.box((x * .9, .11, z), (.12, .22, .12), 'steel', '#aaaaaa', .01)
    M.b2((-.70, .55, 1.55), (.70, 1.45, 1.585), 'paint', '#22282b', .01)
    for i in range(12): M.box((0, .60 + i * .073, 1.60), (1.34, .04, .03), 'paint', '#4b555a', .003, rot=(.5, 0, 0))
    M.cyl((.5, 1.62, -1.1), (.5, 1.72, -1.1), .07, 12, 'steel', '#8a7a70'); M.box((-.2, .95, -1.575), (.8, .62, .05), 'paint', DK, .01); M.quad((-.36, 1.05, -1.605), .36, .22, 'sign', 'scr0', (0, np.pi, 0)); M.sw((.06, 1.12, -1.602), (.03, .03, .01), 'green'); M.sw((.06, 1.04, -1.602), (.03, .03, .01), 'red')
    for i in range(3): M.cyl((-.02 - i * .15, .76, -1.60), (-.02 - i * .15, .76, -1.66), .045, 10, 'rubber', ['#c93a2a', '#2f62c9', '#c9b52f'][i]); M.tube([(-.02 - i * .15, .76, -1.66), (-.02 - i * .15, .55, -1.78), (.1 - i * .2, .05, -1.79), (.4 - i * .3, .025, -1.95), (1.0 + i * .1, .025, -2.3 - i * .1)], .024, 6)
    M.quad((.947, 1.22, -.0), .30, .30, 'decal', 'volt', (0, np.pi / 2, 0), off=.004); M.quad((-.947, 1.22, 0), .30, .30, 'decal', 'volt', (0, -np.pi / 2, 0), off=.004); M.b2((-.05, .24, 1.7), (.05, .32, 1.8), 'steel'); return M.bake(40, 1.)
def bollard():
    M = Mesh('bollard'); M.lathe([(.34, 0), (.34, .05), (.24, .09), (.20, .16), (.19, .44), (.24, .50), (.31, .56), (.33, .63), (.30, .70), (.20, .745), (.001, .75)], 20, 'paint', '#c9971f', ang=60, capt=False)
    for a in np.arange(6) * np.pi / 3: M.cyl((.285 * np.cos(a), .05, .285 * np.sin(a)), (.285 * np.cos(a), .085, .285 * np.sin(a)), .028, 6, 'steel')
    for i in range(4): r = .225 + .01 * (i % 2); M.tube([(r * np.cos(t), .20 + i * .06 + .01 * np.sin(t * 2), r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 19)], .03, 6, 'wrap', '#8d8672', caps=False)
    return M.bake(40, .7)
def winch():  # 2.2 x 1.6 x 1.3
    M = Mesh('winch'); T = '#2d6b74'; M.b2((-1.08, 0, -.78), (1.08, .14, .78), 'steel', '#8c8c8c', .012)
    for x in (-.86, .30): M.extrude([(-.62, .14), (.62, .14), (.34, 1.05), (-.34, 1.05)], .09, 'paint', T, (x, 0, 0), (0, np.pi / 2, 0), b=.01)
    M.cyl((-.80, .68, 0), (.24, .68, 0), .26, 20, 'steel'); [M.cyl((x, .68, 0), (x + .05, .68, 0), .50, 26, 'paint', T, .006) for x in (-.80, .19)]
    for i in range(13): M.lathe([(.26, -.034), (.325, -.018), (.33, 0), (.325, .018), (.26, .034)], 20, 'wrap', '#a39a80', (-.70 + i * .068, .68, 0), (0, 0, np.pi / 2), capb=False, capt=False)
    M.box((.68, .60, 0), (.62, .72, .78), 'paint', T, .04, seg=2); M.cyl((.68, .72, .39), (.68, .72, .76), .20, 16, 'paint', '#3a3f44', .02); [M.box((.68, .72, .47 + i * .05), (.44, .44, .014), 'paint', '#3a3f44', .003) for i in range(5)]; M.box((.72, 1.12, -.12), (.42, .32, .34), 'paint', DK, .02); M.quad((.72, 1.16, .056), .3, .19, 'sign', 'scr2', (0, 0, 0)); M.quad((1.0, .62, 0), .4, .4, 'decal', 'volt', (0, np.pi / 2, 0)); M.tube([(-.3, .98, .1), (-.35, .5, -.55), (-.4, .1, -.9), (-.6, .04, -1.6), (-1.6, .04, -2.1), (-2.6, .04, -1.9)], .034, 7, 'wrap', '#a39a80'); return M.bake(40, .9)
def rack():  # 1.2 x 7.2 x 4.4 pallet racking, long axis z, goods inside
    M = Mesh('rack'); r = np.random.default_rng(9); B = '#24507a'
    for z in (-3.52, -1.18, 1.18, 3.52):
        for x in (-.54, .54): M.b2((x - .045, 0, z - .045), (x + .045, 4.4, z + .045), 'paint', B, .006); M.box((x, .02, z), (.16, .02, .16), 'steel')
        for i in range(5): a = -.5 if i % 2 else .5; M.strut((a, .15 + i * .85, z), (-a, 1. + i * .85, z), .03, .03, 'paint', B)
    for y in (1.45, 2.95):
        for x in (-.54, .54): M.b2((x - .025, y - .11, -3.5), (x + .025, y, 3.5), 'paint', '#c8641a', .006)
        for i in range(14): M.box((0, y + .012, -3.3 + i * .508), (1.08, .018, .40), 'steel', '#cfcfcf', 0)
    P = [Mesh('p') for _ in range(3)]
    for lv, y in enumerate((0, 1.47, 2.97)):
        for b in range(3):
            for k in (-.56, .56):
                if r.random() < .12: continue
                z = -2.35 + b * 2.35 + k; t = r.integers(4); Q = Mesh('q'); pallet(Q, 0, w=.5)
                if t == 0: [Q.box((-.24 + i * .48, .16 + .15 + l * .30, -.24 + j * .48), (.46, .29, .46), 'wood', '#c9a77e', .006) for i in (0, 1) for j in (0, 1) for l in range(3 if lv else 3)]
                elif t == 1: Q.box((0, .60, 0), (.98, .88, .98), 'wrap', ['#9fb4bb', '#c9cdc4', '#8aa39b'][r.integers(3)], .03, seg=1)
                elif t == 2: [drum(Q, x, zz, ['#1f4d63', '#8e2a1e', '#a97b1b'][r.integers(3)], .155) for x in (-.24, .25) for zz in (-.24,)]; Q.box((0, .45, .27), (.9, .56, .4), 'paint', '#565d62', .02)
                else: Q.box((0, .52, 0), (.94, .70, .94), 'paint', ['#7a3a1e', '#2a4a5e', '#6b6f70'][r.integers(3)], .02); Q.box((0, .885, 0), (.98, .05, .98), 'paint', DK, .01)
                M.merge(Q, (0, y + .0, z), r.normal(0, .03))
    for z in (-3.52, 3.52): M.quad((-.587, 1.9, z), .09, .7, 'decal', 'hazard', (0, -np.pi / 2, 0), off=.004); M.b2((-.62, 0, z - .06), (-.56, .55, z + .06), 'paint', Y, .01)
    M.quad((-.567, 2.88, -2.3), .42, .10, 'decal', 'nW1', (0, -np.pi / 2, 0), off=.004); return M.bake(28, 1.)
def floodmast():  # fixture heads only: origin at the lens centre, facing +z
    M = Mesh('floodhead'); M.box((0, 0, -.13), (.72, .46, .20), 'paint', '#4d5358', .03, seg=2)
    for i in range(7): M.box((-.27 + i * .09, 0, -.27), (.02, .40, .10), 'paint', '#4d5358', .003)
    M.b2((-.37, .22, -.2), (.37, .245, .16), 'paint', '#33383c', .006); [M.b2((s * .355, -.23, -.2), (s * .375, .24, .12), 'paint', '#33383c', .004) for s in (-1, 1)]; [M.b2((s * .41, -.05, -.18), (s * .44, .05, -.1), 'steel') for s in (-1, 1)]; M.b2((-.44, -.36, -.17), (.44, -.32, -.11), 'steel', '#aaaaaa', .006); [M.b2((s * .42 - .015, -.35, -.17), (s * .42 + .015, .03, -.11), 'steel', '#aaaaaa', .004) for s in (-1, 1)]; return M.bake(24, .5, None)
def walllamp():  # caged bulkhead lamp facing +z, lens at origin
    M = Mesh('walllamp'); M.box((0, .02, -.09), (.34, .24, .07), 'paint', '#4d5358', .02); M.box((0, .02, -.155), (.22, .16, .08), 'steel', '#aaaaaa', .006); M.b2((-.2, .13, -.12), (.2, .15, .16), 'paint', '#33383c', .005)
    for x in (-.12, 0, .12): M.tube([(x, .13, -.05), (x, .12, .09), (x, -.08, .09), (x, -.11, -.05)], .008, 4, 'steel')
    M.tube([(-.16, .0, -.05), (-.15, .0, .09), (.15, .0, .09), (.16, .0, -.05)], .008, 4, 'steel'); M.tube([(0, .13, -.11), (0, .8, -.115)], .014, 5, 'steel'); return M.bake(24, .4, None)
def razor():  # 3 m of concertina wire along x, base y=0
    M = Mesh('razor'); n = 9; seg = 5 if LO else 10; P = []
    for i in range(n * seg + 1): t = i / seg; a = t * 2 * np.pi; r = .24; P.append((-1.5 + t * 3 / n + .05 * np.sin(a * 2), .25 + r * np.sin(a), r * np.cos(a)))
    P = np.array(P); V, F = [], []
    for i, p in enumerate(P): c = np.array([p[0], .25, 0]); d = (p - c); d[0] = 0; d /= np.linalg.norm(d); w = .022 if i % 2 else .009; V += [p - d * w, p + d * w]
    F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(P) - 1)]; M.add(V, F, 'razor', '#c9ced2', ang=80, ao=.9); return M.bake(4, .1, None)
def palletstack():
    M = Mesh('palletstack'); [pallet(M, i * .155, ['#cdb48e', '#a99a80', '#b9a27c'][i % 3]) for i in range(4)]; return M.bake(30, .7)
def cone():
    M = Mesh('cone'); M.box((0, .02, 0), (.36, .04, .36), 'rubber', '#ff8a50', .01); M.lathe([(.14, .04), (.115, .18)], 14, 'tarp', '#d9581e', capb=False, capt=False); M.lathe([(.116, .18), (.085, .34)], 14, 'tarp', '#e8e8e4', capb=False, capt=False); M.lathe([(.085, .34), (.03, .62), (.024, .63)], 14, 'tarp', '#d9581e', capb=False); return M.bake(24, .4)
if __name__ == '__main__':
    S = [container('c40', 12.19), container('c20', 6.06, short=True), container('c40l', 12.19, 1), container('c20l', 6.06, 1, True), openbox(), barrier(), crate('crate0', 0), crate('crate1', 1), crate('crate2', 2), pallets('pallets0', 0), pallets('pallets1', 1), drums(), spool(), forklift(), genset(), bollard(), winch(), rack(), floodmast(), walllamp(), razor(), palletstack(), cone()]
    write_glb(os.path.join(MODELS, 'level_props.glb.bin'), S)
