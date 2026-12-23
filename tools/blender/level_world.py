# One-off structures in world coordinates (gate, crane, hut, warehouse, quay, ship, backdrop) -> assets/models/level_world.glb. argv[1] = layout json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from level_lib import *
from level_props import corr, sheet, wheel, lathe_x, Y, DK
L = json.load(open(sys.argv[1])); LT = {l['id']: l for l in L['lights']}; pi = np.pi; GL = '#8fa9ad'; WHT = '#c4c8c6'
def grate(M, x, z, w, d): M.quad((x, .006, z), w, d, 'decal', 'grate', (-pi / 2, 0, 0))
def strip(M, p, L_, ax='x', col='#6b7276'):  # tube fixture housing, tube itself is drawn by the lighting module
    x, y, z = p; d = (L_, .05, .16) if ax == 'x' else (.16, .05, L_); M.box((x, y + .07, z), d, 'paint', col, .01)
    for s in (-1, 1): M.box((x + s * (L_ / 2 - .03) * (ax == 'x'), y + .01, z + s * (L_ / 2 - .03) * (ax == 'z')), (.05, .10, .10), 'paint', DK, .008)
def signframe(M, l, depth=.12):
    p, t = np.array(l['p'], float), np.array(l['t'], float); yaw = np.arctan2(t[0] - p[0], t[2] - p[2]); w, h = l['w'], l['h']; F = Mesh('f')
    F.box((0, 0, -depth / 2 - .012), (w + .10, h + .10, depth), 'paint', DK, .015)
    for y in (-1, 1): F.box((0, y * (h / 2 + .045), .02), (w + .16, .05, .10), 'steel', '#9a9a9a', .008)
    for x in (-1, 1): F.box((x * (w / 2 + .055), 0, .02), (.05, h + .1, .10), 'steel', '#9a9a9a', .008)
    F.box((0, h / 2 + .10, .06), (w + .2, .025, .24), 'steel', '#8a8a8a', .004); M.merge(F, p, yaw)
def lit(M, name, p, w, h, yaw=0, col=DK, d=.10, pole=False):  # own lit sign with housing
    F = Mesh('f'); F.box((0, 0, -d / 2 - .01), (w + .08, h + .08, d), 'paint', col, .012); F.quad((0, 0, .002), w, h, 'sign', name)
    for y in (-1, 1): F.box((0, y * (h / 2 + .03), .012), (w + .1, .035, .05), 'steel', '#8f8f8f', .004)
    for x in (-1, 1): F.box((x * (w / 2 + .03), 0, .012), (.035, h + .06, .05), 'steel', '#8f8f8f', .004)
    M.merge(F, p, yaw); EM.append(dict(id=name, pos=[round(float(v), 3) for v in p], normal=[round(float(np.sin(yaw)), 3), 0, round(float(np.cos(yaw)), 3)], size=[w, h]))
EM = []
def disc(M, x, y, z, r, sw, n=14):  # flat emissive disc facing +z, all uvs on one swatch
    u = ATLAS['signs'][sw]; c = [(u[0] + u[2]) / 2, (u[1] + u[3]) / 2]; M.add([(x + r * np.cos(q), y + r * np.sin(q), z) for q in np.arange(n) * 2 * pi / n], [list(range(n))], 'sign', uv=[[c] * n])
def clad(M, ax, pos, sg, a0, a1, y0, y1, n, tint, t=.035, bolts=True):  # n insulated panels on a wall face. ax: normal axis, pos: wall face, sg: outward sign. dark core shows in the joints
    w = (a1 - a0) / n
    for i in range(n):
        u0, u1 = a0 + i * w + .006, a0 + (i + 1) * w - .006; lo, hi = sorted((pos, pos + sg * t)); M.b2(*(((lo, y0, u0), (hi, y1, u1)) if ax == 'x' else ((u0, y0, lo), (u1, y1, hi))), 'panel', tint, min(.012, t * .4))
        if bolts:
            for a in (u0 + .06, u1 - .06):
                for y in (y0 + .07, y1 - .07): M.box((pos + sg * (t + .003), y, a) if ax == 'x' else (a, y, pos + sg * (t + .003)), (.010, .026, .026) if ax == 'x' else (.026, .026, .010), 'steel', '#a8adb0', 0)
def walls():
    M = Mesh('w_walls'); C = '#cfccc4'
    def panel(p, yaw, w, h, t, o):  # inner face at local z=0
        F = Mesh('p'); F.b2((-w / 2 + .012, .30, -t + .05), (w / 2 - .012, h - .14, -.05), 'concrete', ['#cfccc4', '#c4c2ba', '#d6d2c8'][o % 3], .015); F.b2((-w / 2, 0, -t), (w / 2, .34, 0), 'concrete', '#b9b6ae', .03); F.b2((-w / 2, h - .16, -t), (w / 2, h, 0), 'concrete', C, .025); F.b2((-w / 2 - .17, 0, -t - .0), (-w / 2 + .17, h - .02, .0), 'concrete', C, .03)
        for x in (-.6, .6):
            for y in (1.0, 2.6): F.lathe([(.028, 0)] * 1 + [(.001, .004)], 6, 'rubber', '#777777', (x, y, -.051), (pi / 2, 0, 0), capb=False, capt=False)
        if o % 3 == 0: F.quad((.2, h - .95, -.045), w * .8, 1.6, 'decal', 'st_grime')
        if o % 4 == 1: F.quad((-.4, h - .9, -.044), .9, 1.5, 'decal', 'st_rust')
        for x in (-w / 2, 0): F.strut((x, h, -t / 2), (x, h + .30, -t / 2 + .0), .04, .04, 'steel'); F.strut((x, h + .28, -t / 2), (x, h + .62, .12), .035, .035, 'steel')
        for q in (.36, .60): F.strut((-w / 2, h + q, -t / 2 + (.02 if q < .5 else .32)), (w / 2, h + q, -t / 2 + (.02 if q < .5 else .32)), .008, .008, 'steel', '#aaaaaa')
        M.merge(F, p, yaw)
    for i in range(35): z = -49.5 + i * 3.03; panel((30, 0, z), -pi / 2, 3.03, 4, .6, i + 1)
    for z0, z1 in ((-51, -27), (-20, 2), (9, 54.6)):  # two gateways to the rail yard
        n = round((z1 - z0) / 3.03); [panel((-30, 0, z0 + (i + .5) * (z1 - z0) / n), pi / 2, (z1 - z0) / n, 4, .6, i + int(z1)) for i in range(n)]
    for i in range(20): panel((-28.5 + i * 3, 0, 54), pi, 3, 4, .6, i)
    for x0, n, w in ((-30, 8, 2.5), (5, 10, 2.5)):
        for i in range(n):
            x = x0 + (i + .5) * w; F = Mesh('q'); c = ['#cfccc4', '#c4c2ba'][i % 2]; F.b2((-w / 2 + .01, .3, -.2), (w / 2 - .01, 3.06, .2), 'concrete', c, .02); F.b2((-w / 2, 0, -.25), (w / 2, .34, .25), 'concrete', '#b9b6ae', .03); F.b2((-w / 2, 3.04, -.25), (w / 2, 3.2, .25), 'concrete', C, .02); F.b2((-w / 2 - .12, 0, -.24), (-w / 2 + .12, 3.18, .24), 'concrete', C, .02)
            if i % 2: F.quad((0, 2.2, .205), 1.8, 1.6, 'decal', 'st_grime'); F.quad((.3, 2.2, -.205), 1.8, 1.6, 'decal', 'st_rust', (0, pi, 0))
            M.merge(F, (x, 0, 37.5))
    for x, r, z, yaw in ((-17, 'danger', 37.75, 0), (7.4, 'info', 37.75, 0), (-13, 'noaccess', 37.75, 0), (12, 'danger', 37.25, pi)): M.quad((x, 1.9, z - .045 * np.cos(yaw)), .8 if r != 'noaccess' else .5, .52 if r != 'noaccess' else .65, 'decal', r, (0, yaw, 0))
    for z, r in ((40, 'info'), (22, 'danger'), (4, 'noaccess')): M.quad((-29.94, 1.9, z if z > 9 else 11.4), .9, .58, 'decal', r, (0, pi / 2, 0)); M.quad((29.94, 1.9, z + 3), .9, .58, 'decal', r, (0, -pi / 2, 0))
    for s in (-1, 1):  # conduits along the walls
        zz = np.linspace(-1 if s > 0 else 9.5, 53, 28); M.tube([(s * 29.90, 3.45, z) for z in zz], .03, 6, 'steel'); M.tube([(s * 29.90, 3.36, z) for z in zz], .02, 5, 'rubber')
        for z in (15, 20, 33): M.box((s * 29.86, 1.5, z), (.22, .7, .5), 'paint', '#5a6a6e', .02); M.tube([(s * 29.88, 1.85, z), (s * 29.88, 3.4, z)], .022, 5, 'steel'); M.quad((s * 29.745, 1.55, z), .22, .22, 'decal', 'volt', (0, -s * pi / 2, 0))
    for i in ('farW', 'farE'): p = LT[i]['p']; M.box((p[0] + (-.06 if p[0] < 0 else .06), p[1] - .02, p[2]), (.12, .30, .4), 'steel', '#999999', .01)
    return M.bake(26, .45)  # short radius: panels are quads with corner AO only, a long one blackens whole panels
def gate():
    M = Mesh('w_gate')
    for x in (-10.3, 5.3): M.b2((x - .22, 0, 37.2), (x + .22, 5.6, 37.8), 'paint', '#48525a', .02); M.b2((x - .32, 0, 37.1), (x + .32, .5, 37.9), 'concrete', '#c9c6be', .03); M.quad((x, 1.5, 37.803), .42, 1.5, 'decal', 'hazard', (0, 0, 0)); 
    M.truss((-10.3, 5.25, 37.5), (5.3, 5.25, 37.5), .55, .75, 13, 'paint', '#4d585f', .08, .045); lit(M, 'corrow', (-5.9, 5.3, 37.95), 4.3, 1.2, 0); lit(M, 'noentry', (3.2, 5.25, 37.92), 1.6, 1.14, 0)
    for x, g in ((-1.8, 'red'), (.2, 'red'), (1.2, 'amber')): M.box((x, 5.25, 37.88), (.5, .5, .14), 'paint', '#1f2326', .02); M.sw((x, 5.25, 37.955), (.30, .06, .01), g, rot=(0, 0, pi / 4)); M.sw((x, 5.25, 37.955), (.30, .06, .01), g, rot=(0, 0, -pi / 4))
    # sliding gate leaf parked behind the west wall segment
    for y in (.25, 1.3, 2.6): M.strut((-19.5, y, 36.95), (-10.6, y, 36.95), .06, .06, 'paint', '#6b757a', .008)
    for i in range(37): x = -19.5 + i * .247; M.cyl((x, .25, 36.95), (x, 2.75, 36.95), .013, 5, 'steel')
    M.b2((-19.6, .0, 36.85), (-10.0, .05, 37.05), 'steel', '#999999', .004)
    # guard booth 3.2 x 4 x 3 at (-5, 43)
    x0, x1, z0, z1 = -6.6, -3.4, 41, 45; T = '#b7bdb9'; M.b2((x0, 0, z0), (x1, .16, z1), 'concrete', '#c9c6be', .02)
    for a, b in (((x0, .16, z0), (x1, 1.05, z0 + .1)), ((x0, .16, z1 - .1), (x1, 1.05, z1)), ((x0, .16, z0 + .1), (x0 + .1, 1.05, z1 - .1)), ((x1 - .1, .16, z0 + .1), (x1, 1.05, z1 - 1.25))): M.b2(a, b, 'paint', T, .012)
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1), (x0, 43), (x1, 43.75), (-5, z0), (-5, z1)): sx = .07; M.b2((max(x0, x - sx), 1.05, max(z0, z - sx)), (min(x1, x + sx), 2.75, min(z1, z + sx)), 'paint', '#3c464c', .01)
    for c, d in (((-5, 1.9, z0 + .05), (3.1, 1.65, .02)), ((-5, 1.9, z1 - .05), (3.1, 1.65, .02)), ((x0 + .05, 1.9, 43), (.02, 1.65, 3.9)), ((x1 - .05, 1.9, 42.4), (.02, 1.65, 2.7))): M.box(c, d, 'glass', '#ffffff', 0)
    M.b2((x0 - .22, 2.75, z0 - .22), (x1 + .22, 2.84, z1 + .22), 'paint', '#3c464c', .02); M.b2((x0 - .1, 2.84, z0 - .1), (x1 + .1, 3.0, z1 + .1), 'paint', T, .03); M.b2((x1 - .06, .16, 43.8), (x1 - .01, 2.7, 44.85), 'paint', '#7d8a8c', .01); M.b2((x1 - .02, 1.3, 44.0), (x1, 2.4, 44.65), 'glass', b=0)
    M.b2((x0 + .12, .88, z0 + .12), (x1 - .2, .93, z0 + .7), 'paint', '#51595c', .01); M.b2((x0 + .12, .88, 41.8), (x0 + .7, .93, 44.6), 'paint', '#51595c', .01); strip(M, LT['booth']['p'], 2.2)
    for i, (x, s) in enumerate(((-5.9, 'scr1'), (-5.2, 'scr0'), (-4.5, 'scr3'))): M.box((x, 1.24, z0 + .34), (.56, .38, .05), 'paint', '#1f2326', .01); M.quad((x, 1.24, z0 + .368), .5, .31, 'sign', s)
    M.box((-5.1, .55, 42.6), (.5, .08, .5), 'rubber', b=.03); M.box((-5.1, .95, 42.86), (.48, .7, .08), 'rubber', b=.03, rot=(-.1, 0, 0)); M.box((-5.6, 3.18, 42.2), (1., .36, .8), 'paint', '#8d9698', .03); M.cyl((-3.9, 3, 44.4), (-3.9, 4.6, 44.4), .02, 5)
    M.quad((-5, .62, z1 + .003), .9, .58, 'decal', 'info'); M.quad((x1 + .003, .6, 42.2), 1.6, .16, 'decal', 'hazard', (0, pi / 2, 0)); M.quad((-5, 2.795, z1 + .222), .0 + 2.4, .08, 'decal', 'hazardr'); M.quad((-5.7, .6, z0 - .003), .5, .65, 'decal', 'noaccess', (0, pi, 0))
    # boom barriers (raised)
    for x, s in ((-3.05, 1), (4.7, -1)): M.b2((x - .17, 0, 39.7), (x + .17, 1.05, 40.05), 'paint', Y, .02); M.box((x, 1.0, 39.65), (.1, .12, .12), 'steel'); M.strut((x, .95, 39.62), (x + s * .55, 5.0, 39.62), .09, .05, 'paint', '#d8d8d2', .008); [M.strut((x + s * .55 * t, .95 + 4.05 * t, 39.62), (x + s * .55 * (t + .1), .95 + 4.05 * (t + .1), 39.62), .094, .054, 'paint', '#a02a1c') for t in (.15, .35, .55, .75)]; M.sw((x + s * .55, 5.03, 39.62), (.06, .06, .06), 'red')
    p = LT['gateFlood']['p']; mast(M, (p[0], 3.2, 37.5), p); signframe(M, LT['signGate'])
    truck(M); M.tube([(-3.5, .02, 44.9), (-3.2, .02, 46.5), (-1.5, .02, 48), (1, .02, 50.5), (4, .02, 52), (9, .02, 53.4)], .022, 5); return M.bake(34, 1.3)
def mast(M, base, head, r=.085, arms=True):  # pole from base to just behind the fixture head
    b, h = np.array(base, float), np.array(head, float); M.box(b + (0, .03, 0), (.4, .06, .4), 'steel', b=.01); M.cyl(b, (b[0], h[1] + .35, b[2]), r, 10, 'paint', '#6a747a', r2=r * .7); M.strut((b[0], h[1] + .1, b[2]), (h[0], h[1] - .30, h[2] - .0), .07, .07, 'paint', '#6a747a', .008); M.cyl((b[0], h[1] + .3, b[2]), (b[0], h[1] + 1.1, b[2]), .012, 4)
    M.box((b[0] + .13, b[1] + 1.3, b[2]), (.14, .5, .26), 'paint', '#5a6a6e', .015)
def truck(M):  # 2.6 x 11.2 x 3.6 at (8, 44.5) yaw .12, cab to the south
    T = Mesh('t'); C = '#8f3d1f'; B = '#aeb3ae'
    T.b2((-1.28, 1.05, -5.55), (1.28, 3.58, 1.9), 'paint', B, .03)
    for x in (-1, 1):
        S = corr(-5.5, 1.85, .42, .03, .4, .08); sheet(T, lambda s, d, r: (x * (1.305 + d), r, s), S, (1.2, 3.45), x > 0, mat='paint', tint=B)
        T.b2((x * 1.24, 3.44, -5.58), (x * 1.31, 3.6, 1.93), 'steel', '#c9c9c9', .01); T.b2((x * 1.24, 1.02, -5.58), (x * 1.31, 1.2, 1.93), 'steel', '#c9c9c9', .01); T.b2((x * 1.22, .42, -2.2), (x * 1.28, .98, .8), 'paint', '#4b5357', .015); T.b2((x * .45, .82, -5.5), (x * .58, 1.05, 2.2), 'steel', '#8a8a8a', .008)
        for z in (-4.6, -3.4, 1.35, 4.35): wheel(T, x * 1.06, .52, z, .52, .42 if z < 3 else .32, 22, side=x)
        for z in (-4.6, -3.4): T.b2((x * .82, 1.0 - .02, z - .55), (x * 1.29, 1.03, z + .55), 'rubber', b=0)
        T.sw((x * 1.05, .92, -5.60), (.30, .12, .02), 'red'); T.sw((x * 1.312, 1.0, -1), (.012, .05, .12), 'amber'); T.sw((x * 1.312, 1.0, -4), (.012, .05, .12), 'amber')
        T.quad((x * 1.312, 2.4, -1.8), 5.2, 1.03, 'decal', 'marrowtxt', (0, x * pi / 2, 0), tint='#8f3d1f')
    for x in (-.64, .64): T.b2((x - .62, 1.2, -5.62), (x + .62, 3.42, -5.57), 'paint', '#b9bdb8', .01); [T.cyl((x + q, 1.1, -5.66), (x + q, 3.5, -5.66), .018, 6) for q in (-.35, .35)]
    T.quad((0, .72, -5.6), 2.3, .16, 'decal', 'hazardr', (0, pi, 0)); T.b2((-1.2, .62, -5.6), (1.2, .82, -5.5), 'steel', b=.01)
    # cab: body over the arch, rear and front lower blocks, open wheel arches
    CC = '#a8401f'; ax_, th = np.array([0, .934, -.357]), -.365; nn = np.array([0, .357, .934]); ws = lambda x, u, o: np.array([x, 2.06, 5.315]) + ax_ * u + nn * o  # windscreen plane
    T.extrude([(2.35, 1.17), (5.50, 1.17), (5.52, 1.52), (5.10, 2.62), (4.72, 3.10), (3.9, 3.33), (2.75, 3.38), (2.35, 3.3)], 2.42, 'panel', CC, rot=(0, -pi / 2, 0), b=.05)
    T.b2((-1.21, .42, 2.35), (1.21, 1.18, 3.66), 'panel', '#59646a', .03); T.b2((-1.23, .36, 5.02), (1.23, 1.18, 5.60), 'panel', '#8b9498', .05, seg=2); T.b2((-.78, .40, 3.6), (.78, 1.18, 5.1), 'rubber', '#4a4a4a', 0); T.b2((-1.0, .30, 5.30), (1.0, .40, 5.63), 'steel', '#8c9194', .01)
    T.box(ws(0, .0, .012), (2.34, 1.18, .05), 'paint', '#15191b', .02, (th, 0, 0)); T.box(ws(0, .0, .034), (2.20, 1.02, .02), 'dglass', '#ffffff', .006, (th, 0, 0)); T.sw(ws(.0, -.40, .046), (1.5, .012, .004), 'cyan', 'sign', (th, 0, 0)); T.b2((-1.215, 1.44, 5.40), (1.215, 1.50, 5.545), 'panel', '#d8d8d2', .01); T.box(ws(0, -.545, .05), (2.2, .07, .05), 'rubber', '#555555', .01, (th, 0, 0))
    for x in (-.78, .12): T.strut(ws(x, -.52, .062), ws(x + .62, .26, .058), .018, .018, 'rubber'); T.strut(ws(x + .32, -.16, .054), ws(x + .72, .38, .054), .012, .022, 'rubber'); T.cyl(ws(x, -.53, .03), ws(x, -.53, .085), .03, 8, 'steel')
    T.box((0, 2.80, 5.13), (2.36, .035, .36), 'paint', '#15191b', .012, (-.25, 0, 0)); [T.box((x, 2.80, 4.98), (.04, .16, .2), 'paint', DK, .008) for x in (-1.0, 0, 1.0)]
    T.b2((-.74, .60, 5.50), (.74, 1.46, 5.605), 'paint', '#101416', .02); [T.box((0, .68 + i * .092, 5.615), (1.40, .05, .05), 'panel', '#aab2b5', .008, (.35, 0, 0)) for i in range(8)]; [T.b2((x - .022, .60, 5.6), (x + .022, 1.46, 5.645), 'panel', CC, .006) for x in (-.74, .74)]; T.quad((0, 1.335, 5.655), .2, .2, 'decal', 'em0'); T.b2((-.13, 1.22, 5.62), (.13, 1.45, 5.65), 'paint', '#15191b', .01)
    T.quad((0, .50, 5.603), .5, .13, 'decal', 'hazardr')
    for x in (-1, 1):
        # lamps: recessed pod, two projectors, daylight strip, indicator, fog
        T.b2((x * .80, .84, 5.50), (x * 1.20, 1.14, 5.615), 'paint', '#0e1214', .015); [(T.cyl((x * q, .96, 5.60), (x * q, .96, 5.635), .062, 14, 'steel', '#d8dcde'), disc(T, x * q, .96, 5.640, .042, 'c_white')) for q in (.90, 1.08)]; T.sw((x * 1.0, 1.095, 5.62), (.36, .022, .012), 'cyan'); T.sw((x * 1.195, 1.0, 5.55), (.03, .16, .06), 'amber', 'sign'); T.cyl((x * .98, .58, 5.58), (x * .98, .58, 5.615), .05, 10, 'steel', '#c8cccf')
        # arch lip and mud flap
        T.tube([(x * 1.215, .50 + .665 * np.sin(q), 4.35 + .665 * np.cos(q)) for q in np.linspace(.0, pi, 13)], .035, 6, 'rubber', '#666666'); T.b2((x * .86, .22, 3.62), (x * 1.22, .8, 3.65), 'rubber', '#444444', 0)
        # door: seams, dark glazing band, handle, grab rail, steps
        X = lambda o: x * (1.21 + o); T.b2((X(-.01), 1.70, 3.52), (X(.006), 2.56, 4.98), 'paint', '#15191b', 0); T.add([(X(.012), 1.76, 3.60), (X(.012), 1.76, 5.12), (X(.012), 2.50, 4.88), (X(.012), 2.50, 3.60)][::1 if x < 0 else -1], [[0, 1, 2, 3]], 'dglass')
        for z in (3.46, 5.0): T.b2((X(-.01), 1.2, z - .008), (X(.004), 2.62 if z < 4 else 1.7, z + .008), 'rubber', '#222222', 0)
        T.b2((X(-.01), 2.60, 3.46), (X(.004), 2.616, 4.96), 'rubber', '#222222', 0); T.box((X(.018), 1.55, 3.66), (.03, .05, .20), 'steel', '#c8cccf', .008); T.tube([(X(.0), 1.35, 3.36), (X(.05), 1.40, 3.36), (X(.05), 2.45, 3.36), (X(.0), 2.5, 3.36)], .016, 7, 'steel', '#d8dcde')
        for y in (.42, .72, 1.0): T.b2((X(-.16), y - .02, 2.98), (X(.035), y + .02, 3.58), 'steel', '#c4c8ca', .006); T.b2((X(-.02), y + .03, 3.0), (X(.004), y + .23, 3.56), 'rubber', '#333333', 0)
        T.lathe([(.001, -.29), (.24, -.29), (.27, -.26), (.27, .26), (.24, .29), (.001, .29)], 18, 'steel', '#c9ced0', (x * .99, .74, 2.64), (pi / 2, 0, 0)); [T.lathe([(.278, z - .02), (.278, z + .02)], 18, 'rubber', '#555555', (x * .99, .74, 2.64), (pi / 2, 0, 0), capb=False, capt=False) for z in (-.16, .16)]
        # mirrors on arms, camera pod
        for y in (2.52, 1.78): T.tube([(X(0), y, 5.0), (X(.05), y, 5.16), (X(.07), y, 5.30)], .016, 6, 'rubber')
        T.box((X(.06), 2.24, 5.33), (.09, .50, .20), 'panel', '#1d2225', .03); T.box((X(.06), 2.26, 5.226), (.07, .42, .006), 'steel', '#eef2f4', 0); T.box((X(.06), 1.86, 5.33), (.08, .18, .18), 'panel', '#1d2225', .025)
        T.quad((X(.006), 2.80, 2.95), .62, .62, 'decal', 'em0', (0, x * pi / 2, 0)); T.quad((X(.006), 1.42, 4.35), .44, .32, 'decal', 'n09', (0, x * pi / 2, 0)); T.b2((X(-.01), 1.26, 2.40), (X(.005), 1.31, 5.46), 'panel', '#d8d8d2', 0); T.sw((X(.008), 1.36, 3.2), (.012, .035, .12), 'amber')
        T.cyl((x * 1.08, 1.2, 2.16), (x * 1.08, 3.52, 2.16), .07, 12, 'steel', '#dddddd'); T.cyl((x * 1.08, 1.7, 2.16), (x * 1.08, 2.9, 2.16), .095, 12, 'steel', '#8c9194'); T.quad((X(.007), 1.05, 2.66), .5, .3, 'decal', 'st_grime', (0, x * pi / 2, 0))
    T.extrude([(2.42, 3.28), (4.1, 3.28), (3.7, 3.40), (2.9, 3.56), (2.42, 3.58)], 2.1, 'panel', CC, rot=(0, -pi / 2, 0), b=.03); [T.sw((x, 3.33, 4.28), (.14, .045, .06), 'amber') for x in (-.85, -.45, 0, .45, .85)]; T.b2((-.4, .3, 2.0), (.4, .6, 5.3), 'steel', '#777777', .01); T.cyl((.9, 3.3, 3.2), (1.0, 3.6, 3.0), .008, 4); M.merge(T, (8, 0, 44.5), .12)
def crane():  # RTG gantry, legs and sills match the colliders
    M = Mesh('w_crane'); C = '#c08a1c'; D = '#5c666c'; H = 14
    for x in (-15, 9.6):
        o = 1 if x < 0 else -1
        for z in (-4, -16):
            M.b2((x - .50, 1.35, z - .62), (x + .50, H - .8, z + .62), 'paint', C, .03)
            for s in (-1, 1): M.b2((x - .55, 1.3, z + s * .62 - .03), (x + .55, H, z + s * .62 + .03), 'paint', C, .008); wheel(M, x + s * .28, .53, z, .53, .42, 22, '#c08a1c', s)
            for y in np.arange(2.6, 13, 1.7): M.b2((x - .53, y, z - .66), (x + .53, y + .07, z + .66), 'paint', C, .008)
            M.b2((x - .54, .85, z - .68), (x + .54, 1.4, z + .68), 'paint', D, .04); [M.b2((x - .55, .10, z + s * .60 - .06), (x + .55, .95, z + s * .60 + .08), 'paint', D, .02) for s in (-1, 1)]; [M.quad((x, .55, z + s * .69), 1.0, .3, 'decal', 'hazard', (0, 0 if s > 0 else pi, 0)) for s in (-1, 1)]
            M.quad((x + o * .505, 2.15, z), .62, .45, 'decal', 'danger', (0, o * pi / 2, 0), off=.01)
        M.b2((x - .36, .30, -15.4), (x + .36, 1.12, -4.6), 'paint', C, .03); [M.b2((x - .40, y, -15.3), (x + .40, y + .05, -4.7), 'paint', C, .01) for y in (.25, 1.10)]; M.b2((x - .32, 12.2, -15.4), (x + .32, 13.1, -4.6), 'paint', C, .03); [M.quad((x + s * .362, .72, -10), 3.2, .4, 'decal', 'hazard', (0, s * pi / 2, 0)) for s in (-1, 1)]
        for z in (-7.4, -12.6): M.strut((x, 1.15, z), (x, 12.3, z + (3 if z > -10 else -3) * .9), .16, .16, 'paint', C, .02)
        M.b2((x - .34, 1.17, -12.0), (x + .34, 2.75, -8.6), 'paint', '#8b9396', .03); [M.b2((x + s * .345, 1.3, -11.9 + i * .84), (x + s * .36, 2.62, -11.2 + i * .84), 'paint', '#7b8487', .008) for s in (-1, 1) for i in range(4)]; M.quad((x + o * .365, 2.2, -9.4), .3, .3, 'decal', 'volt', (0, o * pi / 2, 0))
        M.tube([(x - o * .3, .9, -5), (x - o * .5, 1.6, -4.72), (x - o * .54, 3, -4.7), (x - o * .54, 12.8, -4.7)], .035, 6)
    for z in (-4, -16):  # main girders with walkway
        M.b2((-16.6, H, z - .55), (11.2, H + 1.55, z + .55), 'paint', C, .04)
        for x in np.arange(-15.8, 11, 1.95): M.b2((x, H - .02, z - .60), (x + .06, H + 1.57, z + .60), 'paint', C, .006)
        s = 1 if z > -10 else -1; M.b2((-16.6, H + 1.50, z + s * .5), (11.2, H + 1.55, z + s * 1.45), 'steel', '#8c8c8c', .004); M.rail([(-16.6, H + 1.55, z + s * 1.42), (11.2, H + 1.55, z + s * 1.42)], step=1.9, seg=5); M.b2((-16.4, H + 1.55, z - .08), (11.0, H + 1.66, z + .08), 'steel', '#c9c9c9', .01)
        for x in np.arange(-15.5, 10.6, 4.0): M.strut((x, H + .5, z + s * .55), (x, H + 1.48, z + s * 1.35), .06, .06, 'paint', C)
        M.quad((-2.7, H + .8, z + s * .552), 5.4, 1.07, 'decal', 'marrowtxt', (0, 0 if s > 0 else pi, 0), off=.01, tint='#3a2508'); M.quad((5.6, H + .8, z + s * .552), 1.5, 1.1, 'decal', 'n04', (0, 0 if s > 0 else pi, 0), off=.01, tint='#2b2b2b')
    for x in (-16.3, 10.9): M.b2((x - .3, H + .2, -15.5), (x + .3, H + 1.0, -4.5), 'paint', C, .03)
    M.ladder(-14.42, -4, 1.2, H + 1.5, pi / 2, cage=True); M.ladder(9.02, -16, 1.2, H + 1.5, -pi / 2, cage=True)
    for z in (-4, -16):  # work lights under the girders and up the legs: dead until the substation is back
        for x in np.arange(-13.6, 9, 2.2): M.sw((x, H - .05, z), (1.0, .05, .14), 'white', 'onlamp'); M.b2((x - .55, H - .03, z - .11), (x + .55, H + .01, z + .11), 'paint', DK, 0)
        for x in (-15, 9.6): o = 1 if x < 0 else -1; [M.sw((x + o * .53, y, z + (.5 if z > -10 else -.5)), (.05, .5, .07), 'amber', 'onlamp') for y in (3.4, 6.2, 9.0, 11.8)]
    for i in ('craneA', 'craneB'): p = LT[i]['p']; z = -4 if p[2] > -10 else -16; M.b2((p[0] - .06, p[1] + .2, min(p[2], z) - .1), (p[0] + .06, H + .02, max(p[2], z) + .1), 'steel', b=.008)
    M.box((9.0, 2.72, -4), (.16, .06, .3), 'steel', b=.008); M.cyl((8.93, 2.74, -4), (8.93, 2.84, -4), .10, 12, 'paint', DK)
    lit(M, 'stat0', (-14.44, 3.7, -4.0 - 2.4), 2.2, 1.18, pi / 2); M.strut((-14.6, 3.7, -4.7), (-14.6, 3.7, -7.5), .1); return M.bake(30, 1.6)
def movers():
    C, D = '#c08a1c', '#4d565b'; T = Mesh('m_trolley'); H = 15.66  # spans both girders, cantilevers north so the hoist can reach z -17.5
    for x in (-1.5, 1.5): T.b2((x - .18, H + .22, -20.4), (x + .18, H + .80, -2.9), 'paint', C, .02); [T.b2((x - .25, H - .0, z - .5), (x + .25, H + .26, z + .5), 'paint', D, .02) for z in (-4, -16)]; [T.cyl((x - .28, H + .12, z + q), (x + .28, H + .12, z + q), .13, 12, 'steel') for z in (-4, -16) for q in (-.3, .3)]
    for z in (-20.3, -12, -8, -3): T.b2((-1.5, H + .25, z - .12), (1.5, H + .7, z + .12), 'paint', C, .02)
    T.b2((-1.35, H + .8, -7.6), (1.35, H + 2.5, -3.4), 'paint', '#9aa3a4', .05); T.b2((-1.5, H + 2.48, -7.8), (1.5, H + 2.6, -3.2), 'paint', D, .02); [T.box((1.37, H + 1.65, -7 + i * .8), (.03, 1.1, .6), 'paint', '#3b4448', .01) for i in range(4)]
    for q in (-1.75, 1.75): T.rail([(q, H + .8, -20.4), (q, H + .8, -8)], seg=5, step=2)
    # cabin under the trolley, lit
    T.b2((1.0, H - 2.9, -13.4), (2.6, H - 2.75, -11.4), 'paint', D, .02); T.b2((1.0, H - .75, -13.4), (2.6, H - .6, -11.4), 'paint', '#aab0ae', .03); [T.b2((x - .05, H - 2.8, z - .05), (x + .05, H - .7, z + .05), 'paint', '#aab0ae', .01) for x in (1.06, 2.54) for z in (-13.34, -11.46)]; T.b2((1.0, H - 2.8, -11.5), (2.6, H - .7, -11.42), 'paint', '#aab0ae', .01)
    for c, d in (((1.8, H - 1.8, -13.38), (1.5, 2, .02)), ((1.04, H - 1.8, -12.4), (.02, 2, 1.8)), ((2.56, H - 1.8, -12.4), (.02, 2, 1.8))): T.box(c, d, 'glass', b=0)
    T.box((1.8, H - 2.3, -12.2), (.5, .5, .5), 'rubber', b=.06); T.sw((1.8, H - .78, -12.4), (1.0, .03, .10), 'white', 'sign'); T.quad((1.4, H - 2.0, -13.0), .4, .25, 'sign', 'scr2', (-.5, 0, 0)); [T.strut((x, H - .65, z), (x, H + .3, z), .1, .1, 'paint', C) for x in (1.2, 1.6) for z in (-13.2, -11.6)]
    T.bake(30, 1.4, None)
    K = Mesh('m_hoist'); K.b2((-1.3, .85, -1.1), (1.3, 1.2, 1.1), 'paint', D, .03)  # local z = load z, y0 = girder rail height
    for x in (-.65, .65): K.cyl((x, 1.55, -.95), (x, 1.55, .95), .32, 18, 'steel', '#a8a8a8'); [K.cyl((x, 1.55, z), (x, 1.55, z + .06), .46, 20, 'paint', C) for z in (-1, .94)]; [K.lathe([(.32, -.03), (.35, 0), (.32, .03)], 16, 'steel', '#777777', (x, 1.55, -.75 + i * .1), (pi / 2, 0, 0), capb=False, capt=False) for i in range(16)]
    K.b2((-.35, 1.2, -.5), (.35, 1.9, .5), 'paint', '#3e6b74', .04); K.bake(24, .8, None)
    S = Mesh('m_spreader'); h = 3.03  # y0 = top of the container it holds
    S.b2((-.30, .18, -h + .5), (.30, .62, h - .5), 'paint', C, .03); [S.b2((-1.22, .10, z - .16), (1.22, .44, z + .16), 'paint', C, .03) for z in (-h + .18, h - .18)]; S.b2((-.8, .6, -.8), (.8, .85, .8), 'paint', D, .03)
    for x in (-1, 1):
        for z in (-1, 1): S.b2((x * 1.14 - .07, -.03, z * (h - .09) - .07), (x * 1.14 + .07, .12, z * (h - .09) + .07), 'steel', b=.01); S.add([(x * 1.25, .1, z * (h - .5)), (x * 1.25, .1, z * (h - .1)), (x * 1.42, -.0 + .45, z * (h - .1)), (x * 1.42, .45, z * (h - .5))], [[0, 1, 2, 3], [3, 2, 1, 0]], 'paint', C); S.cyl((x * .6, .85, z * .5 - .05), (x * .6, .85, z * .5 + .05), .24, 16, 'steel'); S.quad((0, .27, z * (h - .02)), 2.2, .24, 'decal', 'hazard', (0, 0 if z > 0 else pi, 0), off=.004)
    S.sw((.0, .90, .6), (.1, .1, .1), 'amber'); S.bake(24, .8, None); W = Mesh('m_cable'); W.cyl((0, 0, 0), (0, 1, 0), .017, 5, 'steel', '#8a8a8a', capb=False, capt=False, ao=1.); W.bake(2, .1, None); return [T, K, S, W]
def hut():
    M = Mesh('w_hut'); A, B, I = '#a9b8b8', '#38434a', '#c3c7bd'
    wall = lambda x0, x1, z0, z1, y0, y1, nx: M.b2((x0, y0, z0), (x1, y1, z1), 'paint', '#2b3337', 0)  # dark core, clad on both faces below
    wall(-4.7, -.7, -11.3, -11.1, 0, 2.9, 0); wall(-4.7, -4.5, -11.3, -7.5, 0, 2.9, 0); wall(-.9, -.7, -11.3, -7.5, 0, 1.05, 0); wall(-4.7, -3.4, -7.6, -7.4, 0, 2.9, 0); wall(-2.0, -.7, -7.6, -7.4, 0, 2.9, 0)
    for y0, y1 in ((.16, 1.46), (1.475, 2.86)): clad(M, 'x', -4.7, -1, -11.22, -7.48, y0, y1, 3, A); clad(M, 'z', -11.3, -1, -4.62, -.78, y0, y1, 3, A)
    clad(M, 'z', -7.4, 1, -4.62, -3.47, .16, 1.46, 1, A, .02); clad(M, 'z', -7.4, 1, -4.62, -3.47, 1.475, 2.86, 1, A, .02); clad(M, 'z', -7.4, 1, -1.94, -.78, 2.26, 2.86, 1, A, .02); clad(M, 'x', -.7, 1, -11.22, -7.48, .16, 1.0, 3, A, .03)
    M.b2((-4.75, 0, -11.35), (-4.69, .15, -7.40), 'paint', B, .01); M.b2((-4.75, 0, -11.35), (-.66, .15, -11.29), 'paint', B, .01); M.b2((-.71, 0, -11.35), (-.655, .15, -7.40), 'paint', B, .01); M.b2((-4.7, 0, -7.41), (-3.46, .15, -7.365), 'paint', B, .01)
    # west face: wall unit up high, cable trunking, junction box, conduit. a little rust below the fixings
    M.b2((-5.02, 1.98, -9.75), (-4.74, 2.58, -8.85), 'panel', '#d3d6d0', .03); M.cyl((-5.02, 2.28, -9.48), (-5.035, 2.28, -9.48), .22, 18, 'rubber', '#777777'); [M.b2((-5.045, 2.10 + i * .07, -9.70), (-5.034, 2.115 + i * .07, -9.26), 'steel', b=0) for i in range(6)]; [M.b2((-5.03, 2.08 + i * .06, -9.12), (-5.018, 2.11 + i * .06, -8.90), 'rubber', '#555555', 0) for i in range(7)]; [M.b2((-5.0, 1.93, z - .02), (-4.73, 1.98, z + .02), 'steel', b=0) for z in (-9.6, -9.0)]
    M.b2((-4.80, 2.66, -11.2), (-4.735, 2.76, -7.5), 'panel', '#8d989a', .008); M.b2((-4.80, .16, -8.52), (-4.735, 2.66, -8.42), 'panel', '#8d989a', .008); M.b2((-4.86, 1.15, -8.66), (-4.735, 1.55, -8.28), 'paint', '#5a6a6e', .015); M.quad((-4.862, 1.36, -8.47), .16, .16, 'decal', 'volt', (0, -pi / 2, 0)); M.tube([(-4.78, 1.98, -9.0), (-4.78, 1.9, -8.95), (-4.78, 1.6, -8.9), (-4.78, 1.4, -8.66)], .016, 6)
    M.quad((-4.7375, 1.62, -9.6), .22, .6, 'decal', 'st_rust', (0, -pi / 2, 0)); M.quad((-4.7375, 1.62, -9.0), .16, .5, 'decal', 'st_rust', (0, -pi / 2, 0)); M.quad((-4.7375, 1.05, -10.5), .9, .62, 'decal', 'nM1', (0, -pi / 2, 0)); M.quad((-2.0, 1.3, -11.3375), .9, .58, 'decal', 'info', (0, pi, 0))
    for x, z in ((-4.68, -11.28), (-4.68, -7.42), (-.72, -11.28), (-.72, -7.42)): M.b2((x - .05, 0, z - .05), (x + .05, 2.92, z + .05), 'panel', B, .012)
    for x in (-3.4, -2.0): M.b2((x - .05, 0, -7.64), (x + .05, 2.3, -7.36), 'paint', Y, .012)
    M.b2((-3.45, 2.25, -7.64), (-1.95, 2.35, -7.36), 'paint', Y, .012); M.b2((-3.4, 2.35, -7.6), (-2.0, 2.9, -7.4), 'panel', A, .012); lit(M, 'control', (-2.7, 2.62, -7.38), 1.26, .42); M.quad((-4.05, 1.65, -7.39), .5, .65, 'decal', 'noaccess'); 0
    M.b2((-1.96, .02, -7.38), (-.80, 2.24, -7.33), 'panel', '#6f7f84', .012); [M.box((-.84, y, -7.33), (.05, .16, .03), 'steel', b=.004) for y in (.4, 1.2, 2.0)]; M.b2((-1.78, .16, -7.327), (-.98, .5, -7.322), 'steel', '#c4c8c8', 0); M.box((-1.86, 1.05, -7.31), (.03, .16, .05), 'steel'); M.b2((-1.62, 1.35, -7.327), (-1.15, 2.0, -7.32), 'rubber', '#333333', 0)
    # east window band
    for z in (-11.2, -9.95, -8.7, -7.5): M.b2((-.86, 1.05, z - .035), (-.74, 2.4, z + .035), 'paint', B, .008)
    M.b2((-.92, 1.02, -11.2), (-.66, 1.09, -7.5), 'paint', B, .01); M.b2((-.9, 2.35, -11.3), (-.7, 2.9, -7.4), 'panel', A, .01); M.b2((-.90, 2.32, -11.2), (-.68, 2.39, -7.5), 'paint', B, .008); M.box((-.8, 1.7, -9.35), (.012, 1.26, 3.7), 'glass', b=0)
    M.b2((-4.8, 2.9, -11.4), (-.6, 3.1, -7.3), 'paint', B, .02); M.b2((-4.68, 3.1, -11.28), (-.72, 3.14, -7.42), 'steel', '#8c8c8c', 0); M.box((-3.7, 3.42, -10.3), (1.2, .55, .9), 'panel', '#b4bab6', .04); M.cyl((-3.7, 3.70, -10.3), (-3.7, 3.73, -10.3), .34, 18, 'rubber'); M.tube([(-3.1, 3.3, -10.3), (-2.4, 3.2, -10.3), (-2.4, 3.2, -11.0), (-2.4, 3.12, -11.36), (-2.4, 1.2, -11.38)], .05, 7, 'steel'); M.cyl((-1.1, 3.1, -10.9), (-1.1, 5.2, -10.9), .02, 5); M.lathe([(.001, 0), (.22, .06), (.28, .16)], 14, 'paint', '#b9bfbd', (-1.5, 3.6, -8), (.9, .5, 0), capb=False)
    M.sw((-2.7, 2.86, -7.285), (3.9, .03, .02), 'cyan'); M.sw((-.585, 2.98, -9.35), (.02, .03, 3.8), 'cyan'); M.b2((-3.5, .0, -7.35), (-1.9, .035, -6.6), 'steel', '#9a9a9a', .005)
    # inside lining
    M.b2((-4.5, 0, -11.1), (-.9, .012, -7.6), 'rubber', '#6f7a7a', 0); clad(M, 'x', -4.5, 1, -11.08, -7.62, .02, 2.86, 3, I, .025, False); clad(M, 'z', -11.1, 1, -4.47, -.92, .02, 2.86, 3, I, .02, False); clad(M, 'x', -.9, -1, -11.08, -7.62, .02, 1.02, 3, I, .02, False); clad(M, 'z', -7.6, -1, -4.47, -3.46, .02, 2.86, 1, I, .02, False); clad(M, 'z', -7.6, -1, -1.94, -.92, .02, 2.86, 1, I, .02, False); M.b2((-3.45, 2.30, -7.625), (-1.95, 2.86, -7.6), 'panel', I, .008)
    for i in range(3): M.b2((-4.48 + i * 1.187, 2.865, -11.08), (-4.48 + i * 1.187 + 1.175, 2.895, -7.62), 'panel', '#d2d5ce', .008)
    M.b2((-3.2, 2.0, -7.66), (-2.2, 2.0, -7.62), 'steel', b=0) if 0 else None; M.b2((-1.62, 1.15, -7.67), (-1.42, 1.42, -7.62), 'panel', '#d8dad4', .01); M.sw((-1.52, 1.34, -7.672), (.05, .02, .006), 'green', 'sign'); M.b2((-1.55, 1.42, -7.645), (-1.49, 2.86, -7.62), 'panel', '#8d989a', .004); M.cyl((-4.2, .32, -7.78), (-4.2, .82, -7.78), .075, 12, 'paint', '#a02a1c'); M.cyl((-4.2, .82, -7.78), (-4.2, .92, -7.78), .03, 8, 'rubber'); M.box((-4.2, .6, -7.66), (.12, .1, .08), 'steel', b=.004)
    for y, c in ((.06, B), (1.12, '#2f7f8a')): M.b2((-4.475, y, -11.05), (-4.462, y + .10, -7.65), 'paint', c, 0)
    strip(M, LT['hut']['p'], 1.6)
    # console 2.6 x .7 x 1.05
    M.b2((-3.95, .10, -11.0), (-1.45, .86, -10.42), 'panel', '#56626a', .02); [M.b2((-3.95 + i * .833 + .02, .16, -10.424), (-3.95 + (i + 1) * .833 - .02, .82, -10.408), 'panel', '#66737b', .006) for i in range(3)]; M.extrude([(-.33, .84), (.35, .84), (.35, .90), (.05, 1.02), (-.33, 1.05)], 2.58, 'panel', '#30383d', (-2.7, 0, -10.70), (0, -pi / 2, 0), b=.012)
    for i, s in enumerate(('scr1', 'scr2', 'scr0', 'scr3')): x = -3.72 + i * .68; M.box((x, 1.42, -10.93), (.66, .46, .05), 'paint', '#1b1f21', .012); M.quad((x, 1.42, -10.902), .60, .375, 'sign', s); M.box((x, 1.12, -10.95), (.08, .2, .05), 'steel', b=.006)
    M.box((-2.7, 1.96, -11.02), (1.5, .52, .06), 'paint', '#1b1f21', .012); M.quad((-2.7, 1.96, -10.988), 1.38, .46, 'sign', 'stat0')
    for i in range(26): x = -3.75 + (i % 13) * .16; M.sw((x, .985 - (i // 13) * .045, -10.56 + (i // 13) * .11), (.035, .02, .035), ['green', 'amber', 'cyan', 'red', 'white', 'cyan'][i * 7 % 6], 'sign' if i % 3 else 'lamp')
    for x in (-3.1, -2.2): M.box((x, .99, -10.50), (.12, .05, .12), 'rubber', b=.01); M.cyl((x, 1.0, -10.5), (x, 1.13, -10.46), .014, 6); M.lathe([(.001, -.03), (.03, 0), (.001, .035)], 10, 'paint', '#a02a1c', (x, 1.15, -10.455))
    M.quad((-2.7, .32, -10.404), .72, .12, 'decal', 'hazard')
    for x, c in ((-4.2, 0), ): M.b2((-4.46, .0, -9.6), (-4.0, 1.9, -8.8), 'panel', '#5d6b6e', .015); [M.b2((-4.0, .1, -9.58 + i * .39), (-3.985, 1.8, -9.22 + i * .39), 'panel', '#6b7a7d', .006) for i in range(2)]; [M.box((-3.98, .5 + i * .3, -9.3), (.01, .02, .2), 'rubber', b=0) for i in range(4)]; [M.sw((-3.982, 1.5 - i * .06, -9.0 + j * .06), (.008, .018, .018), ['green', 'green', 'amber'][(i + j) % 3], 'sign') for i in range(4) for j in range(3)]
    M.quad((-4.455, 1.9, -10.3), .6, .8, 'decal', 'poster', (0, pi / 2, 0)); M.quad((-4.455, 1.75, -8.3), .30, .4, 'decal', 'paper', (0, pi / 2, .05)); M.quad((-4.455, 1.70, -7.95), .30, .4, 'decal', 'paper', (0, pi / 2, -.04)); M.b2((-1.3, .02, -8.3), (-.95, .55, -7.75), 'paint', '#8a5a2a', .02); M.cyl((-1.1, .55, -8.0), (-1.1, .66, -8.0), .04, 10, 'paint', '#d8d8d2')
    M.tube([(-1.45, .4, -10.7), (-1.2, .3, -10.8), (-1.1, .05, -10.6), (-1.05, .03, -9.6), (-1.0, .03, -8.4)], .02, 5); M.tube([(-4.4, 2.8, z) for z in (-11, -10, -9, -8)], .03, 6, 'steel'); return M.bake(40, 1.1)
def flatbed():
    M = Mesh('w_flatbed'); T = Mesh('t'); C = '#30586b'
    for x in (-.45, .45): T.b2((x - .08, .72, -4.1), (x + .08, 1.12, 4.1), 'paint', C, .012)
    for x in (-1, 1): T.b2((x * 1.18, .95, -4.18), (x * 1.3, 1.2, 4.18), 'paint', C, .015); [T.b2((x * 1.13 - .09, 1.18, z - .09), (x * 1.13 + .09, 1.25, z + .09), 'steel', b=.01) for z in (-3.02, 3.02)]
    for z in np.arange(-4.1, 4.2, 1.02): T.b2((-1.2, .92, z - .06), (1.2, 1.12, z + .06), 'paint', C, .01)
    for z in (-4.12, 4.12): T.b2((-1.3, .92, z - .07), (1.3, 1.24, z + .07), 'paint', C, .015); T.quad((0, 1.08, z + .073 * np.sign(z)), 2.5, .24, 'decal', 'hazardr', (0, 0 if z > 0 else pi, 0), off=.003)
    T.b2((-1.15, 1.12, -4.05), (1.15, 1.165, 4.05), 'steel', '#b4b0a8', .004)
    for x in (-1, 1): [wheel(T, x * .98, .48, z, .48, .5, 22, side=x) for z in (-3.1, -1.95)]; T.b2((x * .5 - .06, 0.02, 2.7), (x * .5 + .06, .9, 2.86), 'steel', b=.008); T.box((x * .5, .02, 2.78), (.3, .04, .3), 'steel', b=.006); T.sw((x * 1.05, .84, -4.2), (.26, .1, .02), 'red')
    T.b2((-.9, .55, -3.6), (.9, .75, -1.5), 'steel', '#777777', .01); T.tube([(0, .9, 4.2), (.1, .6, 4.5), (.4, .1, 4.9), (.8, .03, 5.4)], .025); M.merge(T, (3.2, 0, -14.5)); return M.bake(36, 1.)
def warehouse():
    M = Mesh('w_warehouse'); A, B, I = '#8399a3', '#4d5b63', '#c2c6bd'; bx = [b for b in L['boxes'] if b['kind'] == 'warehouse']
    def clad(axis, c, a0, a1, y0, y1, out):  # wall in plane axis=c, spanning a0..a1; out = outward sign
        S = corr(a0, a1, .30, .035, .42, .10); f = (lambda s, d, r: (c + out * (.15 + d), r, s)) if axis == 'x' else (lambda s, d, r: (s, r, c + out * (.15 + d))); fl = (out > 0) == (axis == 'x'); yy = [y0 + .0] + [y for y in (.5, 2.5) if y0 + .1 < y < y1] + [y1]; sheet(M, f, S, yy, fl, mat='paint', tint=A)
        g = (lambda s, d, r: (c - out * (.10 + d), r, s)) if axis == 'x' else (lambda s, d, r: (s, r, c - out * (.10 + d))); sheet(M, g, S, yy, not fl, mat='paint', tint=I)
        lo, hi = ((c - .14, y0, a0), (c + .14, y1, a1)) if axis == 'x' else ((a0, y0, c - .14), (a1, y1, c + .14))
        if y0 == 0: k = np.array([.16, 0, 0]) if axis == 'x' else np.array([0, 0, .16]); M.b2(np.array([c if axis == 'x' else a0, 0, a0 if axis == 'x' else c]) - k, np.array([c if axis == 'x' else a1, .42, a1 if axis == 'x' else c]) + k, 'concrete', '#c2bfb6', .02)
        for e in (a0, a1): p = (c, e) if axis == 'x' else (e, c); M.b2((p[0] - .15, y0, p[1] - .15) if axis == 'x' or 1 else 0, (p[0] + .15, y1, p[1] + .15), 'paint', B, .01) if y0 == 0 else None
    clad('x', 16, -7, -2, 0, 7, -1); clad('x', 16, -26, -12, 0, 7, -1); clad('x', 16, -12, -7, 4, 7, -1); clad('z', -2, 16, 21, 0, 7, 1); clad('z', -2, 25, 30, 0, 7, 1); clad('z', -2, 21, 25, 4, 7, 1); clad('z', -26, 16, 20, 0, 7, -1); clad('z', -26, 24, 30, 0, 7, -1); clad('z', -26, 20, 24, 4, 7, -1); clad('x', 30.05, -26, -2, 4, 7, 1)
    # doors: frame, hazard jambs, roller drum + part lowered curtain
    def door(axis, c, a0, a1, out, drop):
        D = Mesh('d'); w = a1 - a0
        for s in (-1, 1): D.b2((s * w / 2 - .11, 0, -.20), (s * w / 2 + .11, 4.1, .20), 'paint', Y, .015); D.quad((s * w / 2, 1.0, .203), .2, 1.6, 'decal', 'hazard'); D.quad((s * w / 2, 1.0, -.203), .2, 1.6, 'decal', 'hazard', (0, pi, 0)); D.b2((s * w / 2 + s * .34 - .08, 0, .30), (s * w / 2 + s * .34 + .08, .95, .46), 'paint', Y, .03)
        D.b2((-w / 2, 3.95, -.20), (w / 2, 4.12, .20), 'paint', Y, .015); D.b2((-w / 2 - .1, 4.05, -.75), (w / 2 + .1, 4.75, -.17), 'paint', '#7d878a', .03)
        for i in range(int(drop / .11)): D.b2((-w / 2 + .1, 3.95 - i * .11 - .105, -.055), (w / 2 - .1, 3.95 - i * .11, .0), 'steel', '#b9bfc0', .012)
        D.b2((-w / 2 + .1, 3.95 - drop - .1, -.08), (w / 2 - .1, 3.95 - drop, .03), 'rubber', b=.01); yaw = {('x', -1): -pi / 2, ('z', 1): 0, ('z', -1): pi}[(axis, out)]; m = (a0 + a1) / 2; M.merge(D, (c, 0, m) if axis == 'x' else (m, 0, c), yaw)
    door('x', 16, -12, -7, -1, .7); door('z', -2, 21, 25, 1, .9); door('z', -26, 20, 24, -1, .55)
    # frame + trusses + roof
    for z in (-2.45, -8.4, -14, -19.6, -25.55):
        for x in (16.45, 29.6): 
            if x < 17 and -12.4 < z < -6.6: continue
            for q in (-1, 1): M.b2((x + q * .13 - .012, 0, z - .11), (x + q * .13 + .012, 6.2, z + .11), 'paint', '#7a3220', 0)
            M.b2((x - .12, 0, z - .01), (x + .12, 6.2, z + .01), 'paint', '#7a3220', 0)
        x = np.linspace(16.3, 29.8, 11); lo = [(a, 6.05, z) for a in x]; hi = [(a, 6.85, z) for a in x]; M.strut(lo[0], lo[-1], .1, .08, 'paint', '#7a3220'); M.strut(hi[0], hi[-1], .1, .08, 'paint', '#7a3220'); [M.strut(lo[i] if i % 2 else hi[i], hi[i + 1] if i % 2 else lo[i + 1], .05, .05, 'paint', '#7a3220') for i in range(10)]; [M.strut(lo[i], hi[i], .04, .04, 'paint', '#7a3220') for i in range(11)]
    for x in np.arange(17.4, 30, 2.0): M.b2((x - .03, 6.86, -25.9), (x + .03, 6.99, -2.1), 'steel', '#9a9a9a', 0)
    S = corr(-26.1, -1.9, .4, .04, .42, .1); sheet(M, lambda s, d, r: (r, 7.0 + d, s), S, (16, 23, 30), True, mat='paint', tint='#8d948f'); sheet(M, lambda s, d, r: (r, 7.2 + d, s), S, (15.8, 30.2), False, mat='paint', tint=A)
    M.b2((15.7, 6.95, -26.3), (15.95, 7.15, -1.7), 'paint', B, .02); M.b2((15.8, 6.9, -1.95), (30.2, 7.25, -1.72), 'paint', B, .02); M.b2((15.8, 6.9, -26.28), (30.2, 7.25, -26.05), 'paint', B, .02)
    for z in (-2.3, -12.6, -25.7): M.cyl((15.74, .15, z), (15.74, 7, z), .055, 9, 'paint', B); [M.box((15.76, y, z), (.1, .05, .18), 'steel', b=0) for y in (1.5, 3.8, 6)]; M.tube([(15.74, .2, z), (15.7, .1, z), (15.5, .04, z)], .055, 8, 'paint', B)
    for i in ('whA', 'whB'):
        p = LT[i]['p']; strip(M, p, 2.4)
        for q in (-1, 1): M.cyl((p[0] + q, p[1] + .1, p[2]), (p[0] + q, 6.9, p[2]), .006, 4)
    signframe(M, LT['signPlaza']); lit(M, 'marrow', (18.5, 5.5, -1.78), 4.2, .87, 0); lit(M, 'bayC2', (15.76, 5.3, -9.5), .8, .8, -pi / 2); M.quad((15.805, 2.0, -4.5), 1.2, .77, 'decal', 'info', (0, -pi / 2, 0)); M.quad((15.80, 1.7, -14.2), .6, .77, 'decal', 'noaccess', (0, -pi / 2, 0)); [M.quad((15.80, 5.4, z), 1.6, 2.2, 'decal', 'st_rust', (0, -pi / 2, 0)) for z in (-21, -24, -5.4)]; [M.quad((x, 5.4, -1.805), 1.6, 2.2, 'decal', 'st_grime') for x in (17.5, 27.6, 29)]
    # inside: bench, charger, ducts, floor clutter
    M.b2((16.4, .82, -24.9), (17.2, .88, -21.5), 'wood', '#c0a47c', .006); [M.b2((16.45, 0, z), (17.1, .82, z + .06), 'steel', b=0) for z in (-24.8, -23.2, -21.6)]; M.box((16.7, 1.1, -24), (.4, .42, .5), 'paint', '#a02a1c', .03); M.box((16.6, 1.02, -22.6), (.3, .28, .4), 'paint', '#4b5a60', .02); M.b2((16.3, .1, -16.6), (16.75, 1.6, -15.4), 'paint', '#d0a030', .02); M.sw((16.76, 1.4, -16), (.01, .1, .5), 'green', 'sign'); M.tube([(16.75, .6, -15.6), (17.2, .1, -15.8), (17.8, .03, -16.5), (18.6, .03, -16.4), (19.0, .03, -17.4)], .025)
    M.cyl((19, 5.6, -25.6), (19, 5.6, -2.4), .28, 14, 'steel', '#c9cdd0'); [M.lathe([(.29, -.03), (.30, 0), (.29, .03)], 14, 'steel', '#999999', (19, 5.6, z), (pi / 2, 0, 0), capb=False, capt=False) for z in range(-24, -2, 3)]; return M.bake(26, 1.7)
def quay():
    M = Mesh('w_quay'); C = '#c9c6be'
    for i in range(22): x = -98 + i * 7.0; M.b2((x, -.9, -50.55), (x + 6.97, .0 if 0 else -.002, -49.95), 'concrete', ['#c9c6be', '#bdbab2'][i % 2], .03)
    M.b2((-98, -6, -50.35), (56, -.88, -50.0), 'concrete', '#8f8d84', 0)
    for i in range(18): x = -73 + i * 7; M.box((x, -1.5, -50.75), (1.0, 2.0, .42), 'rubber', '#9a9a9a', .06); M.quad((x + 3, -1.4, -50.565), 1.6, 1.6, 'decal', 'st_rust', (0, pi, 0)); M.cyl((x, -.35, -50.66), (x, -.35, -50.2), .06, 8)
    M.b2((-66, -.0, -49.98), (30, .022, -49.86), 'steel', '#b0aca4', .004)
    for x0, x1 in ((-66, -30), (-30, 2), (16, 30)):  # chain rail with posts
        n = round((x1 - x0) / 2)
        for i in range(n + 1): x = min(x1 - .06, max(x0 + .06, x0 + i * 2)); M.cyl((x, 0, -49.8), (x, 1.1, -49.8), .035, 8, 'paint', Y); M.box((x, .012, -49.8), (.2, .02, .16), 'steel', b=0); M.lathe([(.045, 0), (.045, .03), (.001, .05)], 8, 'paint', Y, (x, 1.08, -49.8))
        M.cyl((x0, 1.05, -49.8), (x1, 1.05, -49.8), .026, 7, 'paint', Y); [M.hang((x0 + i * 2, .6, -49.8), (x0 + i * 2 + 2, .6, -49.8), .07, .013, 7, mat='steel') for i in range(n)]
    for z in (-47.3, -45.9 - .0): M.b2((-30, .0, z - .035), (30, .012, z + .035), 'steel', '#d8d8d8', 0); [M.b2((-30, .0, z + s * .09 - .035), (30, .004, z + s * .09 + .035), 'rubber', '#555555', 0) for s in (-1, 1)]
    for x, x2 in ((-20, -31), (-8, -19), (4, -2), (18, 27), (27, 36)): M.hang((x, .42, -48.6), (x2, 5.0, -53.2), .55, .036, 14, mat='wrap', tint='#a89f84'); M.hang((x + .1, .34, -48.6), (x2 + 1.2, 5.0, -53.2), .75, .036, 14, mat='wrap', tint='#a89f84')
    # gangway 9, -49.6 -> -53 rising 1.6
    a, b = np.array([9, .06, -49.5]), np.array([9, 1.6, -53.0]); [M.strut(a + (s * .62, .02, 0), b + (s * .62, .02, 0), .08, .22, 'paint', '#aeb6b8', .01) for s in (-1, 1)]; [M.strut(a + (b - a) * t + (-.6, .0, 0), a + (b - a) * t + (.6, .0, 0), .10, .03, 'steel') for t in np.linspace(0, 1, 26)]; M.add([(8.4, .07, -49.5), (9.6, .07, -49.5), (9.6, 1.61, -53), (8.4, 1.61, -53)], [[0, 1, 2, 3], [3, 2, 1, 0]], 'steel', '#8c8c8c')
    for s in (-1, 1):
        M.rail([a + (s * .62, .1, 0), b + (s * .62, .1, 0)], h=1.0, step=.9, kick=False); d = (b - a); n = 6
        for i in range(n): p = a + d * (i + .5) / n; M.sw(p + (s * .57, .16, 0), (.02, .03, .34), 'cyan')
    M.quad((9, .02, -49.1), 1.6, .5, 'decal', 'hazard', (-pi / 2, 0, 0))
    M.b2((-14.3, 0, -29.65), (-13.7, .7, -29.05), 'concrete', C, .04); mast(M, (-14, .7, -29.35), LT['quayW']['p'], .11); M.quad((-14, .4, -29.045), .5, .3, 'decal', 'hazard')
    for i, o in (('hullW', .42), ('hullE', -.42)):  # hull wash lights: slim poles standing in the rail line, arm back to the fixture
        p = LT[i]['p']; x = p[0] + o; M.b2((x - .13, 0, -49.93), (x + .13, .03, -49.67), 'steel', b=.004); M.cyl((x, .03, -49.8), (x, p[1] + .22, -49.8), .05, 10, 'paint', '#6a747a'); M.tube([(x, p[1] + .16, -49.8), (x, p[1] + .30, -49.7), (x, p[1] + .32, -49.35), (x - o * .4, p[1] + .30, -49.17), (p[0], p[1] + .24, -49.13), (p[0], p[1] - .06, -49.13)], .026, 7, 'paint', '#6a747a'); M.box((x, 1.45, -49.72), (.14, .30, .09), 'paint', '#5a6a6e', .01); M.box((p[0], p[1], -49.14), (.18, .26, .05), 'steel', '#8c9194', .006)
    r = np.random.default_rng(12)  # flat dressing only: nothing here is taller than a kerb
    def coil(x, z, r0, r1, turns, tail, col='#a89f84', rad=.026): t = np.linspace(0, 1, int(turns * 14)); M.tube([(x + (r0 + (r1 - r0) * q) * np.cos(q * turns * 2 * pi), rad, z + (r0 + (r1 - r0) * q) * np.sin(q * turns * 2 * pi)) for q in t] + [(x + r1 + d, rad, z + e) for d, e in tail], rad, 5, 'wrap', col)
    coil(-6.6, -47.9 + 1.0, .10, .62, 8, [(.5, .3), (1.1, .1), (1.9, .5), (2.6, .2)]); coil(5.6, -40.3, .08, .50, 7, [(.4, -.3), (.9, -.9), (1.8, -1.0)], '#3f6f86'); coil(20.6, -44.6, .10, .66, 8, [(.4, .5), (1.3, .9), (2.4, .7)]); coil(-16.6, -39.4, .08, .44, 6, [(.6, .1), (1.2, -.5)], '#a5562c')
    for x in np.arange(-29, 30, 2.0): [M.box((x, .012, z + q * .075), (.14, .024, .06), 'steel', '#8f8a80', 0) for z in (-47.3, -45.9) for q in (-1, 1)]  # rail clips
    M.b2((-30, .0, -44.72), (30, .012, -44.42), 'steel', '#8f9290', 0); [M.b2((x - .006, .012, -44.72), (x + .006, .014, -44.42), 'rubber', '#222222', 0) for x in np.arange(-28.5, 30, 1.5)]  # crane power slot covers
    for i in range(26): x, z = [(-9.6, -40.6), (3.2, -34.5), (13.8, -39.4), (-3, -42.6)][i % 4]; x += r.normal(0, .8); z += r.normal(0, .8); M.box((x, .035, z), (.15, .07, .09), 'steel', ['#a8a49a', '#b98a3a'][i % 2], .008, (0, r.uniform(0, 6), 0)); M.box((x, .075, z), (.06, .02, .06), 'steel', '#8a8a8a', 0)  # twistlocks
    for i in range(22): M.quad((r.uniform(-13, 24), .010, r.uniform(-45, -30)), *((.34, .34) if i % 4 == 0 else (.19, .26)), 'decal', 'carton' if i % 4 == 0 else 'paper', (-pi / 2, r.uniform(0, 6), 0), tint='#9a9384')
    for i in range(12): x, z, q = r.uniform(-12, 22), r.uniform(-44, -31), r.uniform(0, 6); M.tube([(x + np.cos(q) * t * .9 + .12 * np.sin(t * 5 + i), .008, z + np.sin(q) * t * .9 + .12 * np.cos(t * 4)) for t in np.linspace(0, 1, 9)], .007, 4, 'rubber', ['#d8a22a', '#cfd3d4', '#3a7f9a'][i % 3])  # cut strapping
    signframe(M, LT['signQuay']); lit(M, 'stat1', (25, 1.75, -36.93 + .0), 1.6, .86, 0)
    # hoses, nets, life ring stand
    t = np.linspace(0, 1, 40); M.tube([(12 + 7 * a + .5 * np.sin(a * 14), .04, -46.6 + 1.2 * np.sin(a * 5)) for a in t], .05, 7, 'rubber', '#b06a3a'); [M.tube([(-17.5 + (.32 + .02 * k) * np.cos(q), .05 + k * .075, -46.6 + (.32 + .02 * k) * np.sin(q)) for q in np.linspace(0, 2 * pi, 17)], .038, 6, 'wrap', '#a89f84') for k in range(5)]
    for x in (0.8, 17.2): M.b2((x - .05, 0, -49.45), (x + .05, 1.5, -49.35), 'paint', '#d8d8d2', .01); M.tube([(x + .30 * np.cos(q), 1.35 + .30 * np.sin(q), -49.30) for q in np.linspace(0, 2 * pi, 19)], .06, 8, 'paint', '#d9581e')
    for x in (13.0,): M.ladder(x, -50.62, -4, .1, pi)
    return M.bake(28, 1.3, 0.)
def ship():
    M = Mesh('w_ship'); xs = np.array([-44, -42.5, -40, -36, -31, -25, -15, -5, 0, 5, 7.9, 8.2, 9.8, 10.1, 15, 20, 25, 35, 42, 47, 49.5]); ys = np.array([-5, -2.2, -1.2, 0, 1.55, 1.65, 3.85, 3.95, 5, 6.1])
    def half(x, y): t = np.clip((x + 44 - max(0, (5 - y)) * .55) / 17, 0, 1); fl = (1 - (1 - t) ** (1.7 + .12 * max(0, y))) ; st = 1 - .35 * np.clip((x - 40) / 10, 0, 1) ** 2 * np.clip((4 - y) / 7, 0, 1); return max(.05, 10 * fl * st * (1 if y > -2 else .97))
    col = lambda y: '#7d2b20' if y < -1.2 else '#22384a'
    for s in (1, -1):
        for j in range(len(ys) - 1):
            V, F = [], []
            for x in xs: V += [(x, ys[j], -63 + s * half(x, ys[j])), (x, ys[j + 1], -63 + s * half(x, ys[j + 1]))]
            for i in range(len(xs) - 1):
                if s > 0 and 1.6 < ys[j] < 3.9 and 8.1 < xs[i] < 9.7 and ys[j] < 3.8: continue
                q = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]; F.append(q if s > 0 else q[::-1])
            M.add(V, F, 'paint', col(ys[j]), ang=35)
    M.add([(49.5, -5, -72), (49.5, -5, -54), (49.5, 6.1, -53), (49.5, 6.1, -73)][::-1], [[0, 1, 2, 3]], 'paint', '#22384a'); V = [(x, 5, -63 + s * (half(x, 5) - .05)) for x in xs for s in (1, -1)]; M.add(V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(xs) - 1)], 'paint', '#6e2e22')
    # shell plating: each plate slightly dished between frames, raised weld beads, boot-top, strakes, scuppers, marks
    r = np.random.default_rng(4); Zp = -52.985; NAVY = ['#2b3d4b', '#263643', '#314552', '#293a47']; RED = ['#7a3024', '#6e2a20', '#84372a']
    def plate(x0, x1, y0, y1, tint):
        nx, ny = max(2, int(round((x1 - x0) / .75))), 3; V = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, Zp + (.014 * np.sin(i * pi / 2 + .6) * np.sin(pi * j / ny) if 0 < i < nx else 0)) for j in range(ny + 1) for i in range(nx + 1)]
        M.add(V, [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)], 'panel', tint, ang=80)
    bead = lambda x0, x1, y0, y1, c: M.b2((x0, y0, Zp - .01), (x1, y1, Zp + .016), 'panel', c, 0)
    for k, (y0, y1) in enumerate(((-1.2, .75), (.75, 2.35), (2.35, 4.2), (4.2, 6.05))):
        ed = sorted(set([-26., 45., 7.9, 10.1] + [float(x) for x in np.arange(-26 + (k % 2) * 3, 45, 6.0) if not 7.0 < x < 11.0]))
        for x0, x1 in zip(ed, ed[1:]):
            port = x0 == 7.9; c = (RED if k == 0 else NAVY)[r.integers(3)]
            if port and k in (1, 2): plate(x0, x1, *((.75, 1.5) if k == 1 else (4.05, 4.2)), c); continue
            plate(x0, x1, y0, y1, c); port or bead(x1 - .018, x1 + .018, y0, y1, '#5e2118' if k == 0 else '#1a2c3a')
        k and k != 2 and [bead(a, b_, y0 - .016, y0 + .016, '#1a2c3a') for a, b_ in ((-26, 45),)]
        k == 2 and [bead(a, b_, y0 - .016, y0 + .016, '#1a2c3a') for a, b_ in ((-26, 7.9), (10.1, 45))]
    M.b2((-26, .72, -53.0), (45, .86, -52.966), 'panel', '#c9ccc6', 0); M.b2((-26, .86, -53.0), (45, 1.10, -52.967), 'panel', '#14191c', 0)
    M.b2((-26, 4.13, -53.02), (45, 4.27, -52.86), 'panel', '#1c3040', .03); M.b2((-26, 6.05, -53.12), (47, 6.16, -52.84), 'paint', '#c4c8c6', .02)
    for x in np.arange(-23.5, 45, 5.5):  # scuppers with a lip, each bleeding rust down the side
        if 7 < x < 13.5: continue
        M.b2((x - .24, 5.52, -53), (x + .24, 5.70, -52.945), 'panel', '#1c3040', .01); M.b2((x - .19, 5.56, -52.95), (x + .19, 5.66, -52.940), 'rubber', '#111111', 0); M.b2((x - .26, 5.47, -53), (x + .26, 5.50, -52.90), 'panel', '#1c3040', .005)
        M.quad((x + r.uniform(-.05, .05), 4.86, -52.952), .42, 1.2, 'decal', 'st_rust'); M.quad((x + r.uniform(-.1, .1), 2.55, -52.950), r.uniform(.5, .9), 3.1, 'decal', 'st_rust'); M.quad((x, 2.3, -52.948), .3, 3.6, 'decal', 'st_rust')
    for i in range(18): M.quad((r.uniform(-25, 44), r.choice([.0, 3.2, 1.5]), -52.956 + .001 * (i % 4)), r.uniform(.6, 1.8), 1.7, 'decal', 'st_rust' if i % 3 else 'st_grime')
    M.quad((-17, 3.0, -52.945), 11, 1.5, 'decal', 'shipname'); M.quad((22, 2.75, -52.945), 9, 1.78, 'decal', 'marrowtxt'); [M.quad((x, 1.75, -52.944), .62, 3.95, 'decal', 'draft') for x in (-24, 5.6, 30.5)]; M.quad((-9.5, 3.0, -52.945), 1.8, 1.8, 'decal', 'em1')
    c, z = (2.2, 1.95), -52.95; M.tube([(c[0] + .42 * np.cos(q), c[1] + .42 * np.sin(q), z) for q in np.linspace(0, 2 * pi, 25)], .022, 4, 'panel', '#d8d8d2'); M.b2((c[0] - .68, c[1] - .025, z - .02), (c[0] + .68, c[1] + .025, z + .014), 'panel', '#d8d8d2', 0); M.b2((c[0] + 1.0, c[1] - .6, z - .02), (c[0] + 1.05, c[1] + .6, z + .012), 'panel', '#d8d8d2', 0); [M.b2((c[0] + 1.05, c[1] + y, z - .02), (c[0] + 1.42, c[1] + y + .045, z + .012), 'panel', '#d8d8d2', 0) for y in (-.6, -.3, 0, .28, .555)]  # load line
    ring = lambda x, y, zz, R_, w_, n=16: M.lathe([(R_ - w_, -.12), (R_ - w_ * .3, -.17), (R_, -.10), (R_, .10), (R_ - w_ * .3, .17), (R_ - w_, .12)], n, 'rubber', '#8a8a8a', (x, y, zz), (pi / 2, 0, 0), capb=False, capt=False)
    for x in (-20.6, -11.8, -5.6, 5.0 - 1.2, 13.6, 19.0, 26.2): y = 1.55 + .25 * np.sin(x * 3); ring(x, y, -52.76, .52, .24); [M.tube([(x + o * .3, y + .42, -52.74), (x + o * .12, 4.32, -52.80), (x + o * .05, 6.1, -52.86)], .014, 4, 'steel', '#8c8c8c') for o in (-1, 1)]  # tyre fenders on chain
    for x in (-15.5, -1.8, 22.6):  # floating foam fenders between hull and quay
        M.lathe([(.12, -1.75), (.55, -1.6), (.86, -1.15), (.86, 1.15), (.55, 1.6), (.12, 1.75)], 18, 'rubber', '#9a9a9a', (x, -.42, -51.98), (0, 0, pi / 2)); [M.lathe([(.90, q - .07), (.90, q + .07)], 18, 'rubber', '#4f4f4f', (x, -.42, -51.98), (0, 0, pi / 2)) for q in (-.9, -.3, .3, .9)]; [M.hang((x + q * 1.75, -.42, -51.98), (x + q * 2.2, .02, -50.05), .2, .018, 7, mat='steel', tint='#8c8c8c') for q in (-1, 1)]
    for x in (-31, -29.8, -19, -17.8, -2, -.8, 27, 28.2, 36, 37.2): zz = -63 + half(x, 5) ; M.cyl((x, 5.0, zz - .1), (x, 5.0, zz + .14), .2, 10, 'steel', '#9a9a9a'); 
    # lit side port at the gangway
    for a, b in (((8.0, 1.5, -53.15), (8.2, 4.05, -52.88)), ((9.8, 1.5, -53.15), (10.0, 4.05, -52.88)), ((8.0, 3.85, -53.15), (10.0, 4.05, -52.88)), ((8.0, 1.5, -53.15), (10, 1.65, -52.88))): M.b2(a, b, 'paint', Y, .02)
    M.b2((7.9, 1.55, -57), (10.1, 1.62, -53), 'steel', '#9a9a9a', 0); M.b2((7.7, 1.6, -57), (7.95, 4.1, -53), 'paint', '#b9bcae', 0); M.b2((10.05, 1.6, -57), (10.3, 4.1, -53), 'paint', '#b9bcae', 0); M.b2((7.7, 3.95, -57), (10.3, 4.1, -53), 'paint', '#b9bcae', 0); M.b2((7.7, 1.6, -57.1), (10.3, 4.1, -57), 'paint', '#8f9a8e', 0); M.sw((9, 3.92, -54.6), (1.1, .04, 2.2), 'warm'); M.sw((8.6, 2.6, -56.98), (.9, 1.7, .02), 'warm', 'sign'); [M.sw((x, 2.85, -52.87), (.05, 2.0, .02), 'cyan') for x in (7.94, 10.06)]; EM.append(dict(id='c_warm', pos=[9, 2.8, -53], normal=[0, 0, 1], size=[1.6, 2.2])); lit(M, 'gangway', (11.5, 3.0, -52.86), 1.6, .8)
    for i, x in enumerate(np.arange(-22.5, 45, 1.5)):  # portholes: crew decks aft, a sparse row forward
        if 7 < x < 13.5 or (x < 30 and i % 3): continue
        for y in ((4.95, 3.3) if x > 32 else (4.95,)): M.lathe([(.29, -.02), (.29, .05), (.25, .075), (.20, .06), (.19, .02)], 16, 'steel', '#9aa0a2', (x, y, -52.98), (pi / 2, 0, 0), capb=False, capt=False); disc(M, x, y, -52.945, .195, 'c_warm' if (i * 7 + int(y)) % 5 < 3 else 'c_black')
    M.rail([(-24, 5, -53.3), (31, 5, -53.3)], h=1.9, step=3.2, tint='#b9bcae', seg=4, kick=False)
    for x in (-19.4, -6.5, 6.4, 19.3 - .0, 31.4): M.b2((x - .35, 5, -72), (x + .35, 9.5, -53.6), 'paint', '#7c8a86', .02); [M.b2((x - .5, y, -72), (x + .5, y + .12, -53.5), 'paint', '#7c8a86', 0) for y in (7.6, 9.5)]
    # superstructure x 33..43
    W = WHT; M.b2((33, 5, -72), (43, 20.5, -54.2), 'paint', W, .05)
    for i in range(6): y = 7.6 + i * 2.6; M.b2((32.4, y - .12, -72.4), (43.4, y + .04, -53.7), 'paint', '#aeb4b2', .02); i < 5 and M.rail([(32.5, y, -53.8), (43.3, y, -53.8)], h=1.0, step=2.2, tint='#d8d8d2', seg=4, kick=False)
    for i in range(5): y = 6.4 + i * 2.6; M.quad((38, y + .1, -54.17), 9.4, 1.5, 'sign', 'winship'); M.quad((32.97, y + .1, -63), 16.5, 1.5, 'sign', 'winship', (0, -pi / 2, 0))
    M.b2((32.2, 20.6, -74.5), (40.5, 23.4, -51.8), 'paint', W, .06); M.b2((32.0, 23.35, -74.8), (40.8, 23.6, -51.6), 'paint', '#aeb4b2', .03); M.quad((32.17, 22.3, -63), 21, 1.1, 'sign', 'winship', (0, -pi / 2, 0)); M.quad((36.2, 22.3, -51.77), 7.6, 1.1, 'sign', 'winship'); M.b2((40.5, 20.5, -66), (45.5, 27.5, -60), 'paint', '#22384a', .15); M.b2((40.4, 25.0, -66.1), (45.6, 26.2, -59.9), 'paint', '#b4531c', .1); [M.cyl((42 + i, 27.4, -63), (42 + i, 29, -63.3), .3, 10, 'steel', '#555555') for i in range(3)]
    M.truss((36, 23.6, -63), (36, 32, -63), .9, .9, 7, 'paint', W, .09, .05); M.b2((33.6, 28.5, -63.2), (38.4, 28.75, -62.8), 'paint', W, .02); M.b2((34, 31.9, -63.15), (38, 32.2, -62.85), 'paint', W, .02); [M.sw((36, y, -62.4), (.3, .3, .3), c) for y, c in ((27, 'white'), (30, 'red'), (32.4, 'red'))]; [M.sw((x, 23.0, -51.55), (.5, .12, .12), 'white') for x in (33.5, 36, 38.5)]; [M.sw((32.1, 19.8, z), (.12, .14, .5), 'white') for z in (-70, -64, -57)]
    p = LT['shipFlood']['p']; mast(M, (p[0], 5, p[2] - .35), p, .13); M.truss((-33, 5, -63), (-33, 17, -63), .8, .8, 9, 'paint', W, .09, .05); M.sw((-33, 17.2, -63), (.3, .3, .3), 'red'); M.sw((-33, 14, -62.5), (.4, .2, .2), 'white'); M.b2((-39, 5, -66), (-34.6, 6.4, -60), 'paint', '#7c8a86', .05); return M.bake(20, 2.4, None)
def boat():  # extraction boat, own origin: waterline centre, bow toward -x
    M = Mesh('w_boat'); T = '#39434a'; xs = np.linspace(-3.6, 3.4, 13); hw = lambda x, y: 1.12 * (1 - np.clip((-x - .4) / 3.25, 0, 1) ** 2.2) * (.72 + .28 * np.clip((y + .5) / 1.1, 0, 1)); sh = lambda x: .62 + .22 * np.clip(-x / 3.6, 0, 1) ** 2; ys = (-.5, 0, .32, 1)
    for s in (1, -1):
        for j in range(3):
            Yv = lambda x, k: ys[k] if k < 3 else sh(x); V = []; [V.extend([(x + (.5 * (.6 - Yv(x, j)) * (x < -2.8)), Yv(x, j), s * hw(x, Yv(x, j))), (x + (.5 * (.6 - Yv(x, j + 1)) * (x < -2.8)), Yv(x, j + 1), s * hw(x, Yv(x, j + 1)))]) for x in xs]; M.add(V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1][::s] for i in range(12)], 'paint', T if j else '#7d2b20', ang=60)
    V = [(x, sh(x) - .02, s * hw(x, .6)) for x in xs for s in (1, -1)]; M.add(V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(12)], 'paint', '#59656a'); M.add([(3.4, -.5, -.8), (3.4, -.5, .8), (3.4, .62, 1.12), (3.4, .62, -1.12)][::-1], [[0, 1, 2, 3]], 'paint', T)
    for s in (1, -1): M.tube([(x, sh(x) + .02, s * (hw(x, .6) + .03)) for x in xs], .085, 8, 'rubber')
    M.extrude([(-1.3, .6), (1.2, .6), (1.2, 1.95), (-.45, 2.0), (-1.05, 1.35)], 1.5, 'paint', T, b=.05); M.add([(-1.06, 1.40, .66), (-1.06, 1.40, -.66), (-.5, 1.93, -.64), (-.5, 1.93, .64)], [[0, 1, 2, 3], [3, 2, 1, 0]], 'dglass', at=(-.03, .02, 0)); [M.b2((-.4, 1.4, s * .755), (.9, 1.8, s * .765), 'dglass', b=0) for s in (-1, 1)]; M.sw((0, 1.4, .0), (.1, .1, 1.3), 'cyan', 'sign'); M.sw((.5, 2.06, 0), (.7, .04, .08), 'cyan'); [M.sw((-2.6, .82, s * .35), (.14, .05, .1), c) for s, c in ((1, 'green'), (-1, 'red'))]
    M.b2((3.2, .2, -.45), (3.85, 1.25, .45), 'paint', '#22282b', .08, seg=2); M.rail([(1.3, .62, .95), (3.2, .62, .95)], h=.6, step=.9, kick=False, tint='#aeb6b8'); M.rail([(1.3, .62, -.95), (3.2, .62, -.95)], h=.6, step=.9, kick=False, tint='#aeb6b8'); M.box((2.2, .78, .1), (.7, .32, .5), 'paint', '#6d6a3a', .02); M.cyl((.9, 1.95, .3), (.9, 3.0, .3), .02, 5); M.sw((.9, 3.03, .3), (.07, .07, .07), 'white'); return M.bake(30, 1., None)
def dressing():  # stack-mounted light arms, signs, ground clutter
    M = Mesh('w_dress')
    for i, bx in (('canyonW', -15.1), ('canyonE', 11.9)):
        p = LT[i]['p']; M.b2((bx - .5, 7.80, 22.7), (bx + .5, 7.88, 24.6), 'steel', b=.008); M.b2((bx - .35, 7.88, 23.6), (bx + .35, 8.5, 24.3), 'concrete', '#c9c6be', .03); M.truss((bx, 8.15, 24.3), (p[0], p[1] + .28, p[2] + .25), .28, .28, 7, 'paint', '#6a747a', .035, .022); M.tube([(bx + .2, 8.0, 24.4), (bx + .3, 7.9, 22.4), (bx + .3, 5, 22.35), (bx + .32, .1, 22.3), (bx + .8, .03, 21.9)], .022)
    signframe(M, LT['signLane'])
    p = LT['tunnelWork']['p']; [M.strut((p[0] - .1, p[1] - .1, p[2]), (p[0] - .1 + .22 * np.cos(a), 1.31, p[2] + .22 * np.sin(a)), .022, .022, 'paint', Y) for a in (.5, 2.6, 4.7)]; M.box((p[0] - .10, p[1], p[2]), (.12, .26, .34), 'paint', Y, .02); M.tube([(p[0] - .16, p[1] - .1, p[2]), (p[0] - .4, 1.34, p[2] - .1), (p[0] - .75, 1.31, p[2] + .1), (-13.45, .6, 19.8), (-13.6, .03, 20.2), (-14.6, .03, 20.6)], .016)
    for n, x, z, yaw, h in (('bayB1', -13.95, 35.15, 0, 4.4), ('bayB2', -13.95, 18.35, 0, 4.4), ('bayC1', 3.25, 35.15, 0, 4.4), ('bayC2', 3.25, 18.35, 0, 4.4), ('bayA1', -22.6, 35.15, 0, 4.4), ('bayA2', -22.6, 18.4, 0, 4.4)): lit(M, n, (x, h, z), .95, .95, yaw); M.b2((x - .7 if x > 0 or x > -20 else x - .1, h + .5, z - .5), (x + .1, h + .56, z - .04), 'steel', b=.005); M.strut((x, h + .5, z - .06), (x - .3, h + .1, z - .55), .03)
    lit(M, 'noentry', (22.6, 2.0, 22.9 - .0), 1.0, .72, pi / 2 + .0) if 0 else None
    lit(M, 'marrow', (2.66, 3.9, 27.5), 3.6, .745, pi / 2); lit(M, 'stat1', (10.36, 1.75, 14.2), 1.5, .8, -pi / 2); lit(M, 'corrow', (-5.24, 3.7, 12.4), 3.2, .89, -pi / 2); lit(M, 'bayB1', (-14.46, 1.5, 10.2), .8, .8, pi / 2); lit(M, 'noentry', (-23.98, 1.6, -4.0 + 1.0 - 2.31), 1.1, .78, pi) if 0 else None
    for x, z, c in [(x, z, c) for x, c in ((-14.52, 'amber'), (-5.18, 'amber'), (2.58, 'cyan'), (10.42, 'cyan')) for z in (33.5, 30.1, 26.7, 23.6, 16.8, 13.4, 10, 6.8)]: M.box((x, .24, z), (.05, .10, .34), 'paint', DK, 0); s = 1 if x in (-14.52, 2.58) else -1; M.sw((x + s * .028, .24, z), (.012, .035, .26), c)
    for x, z in L_DR: grate(M, x, z, .5, 1.0)
    r = np.random.default_rng(6)
    for i in range(70): x, z = r.uniform(-29, 29), r.uniform(-48, 53); M.quad((x, .008, z), .21, .29, 'decal', 'paper', (-pi / 2, r.uniform(0, 6), 0), tint=['#b9b4a4', '#8a8374'][i % 2])
    for pts in ([(-5.6, .02, 22), (-7, .02, 24), (-7.6, .02, 28), (-6.6, .02, 33)], [(4, .02, 12), (4.6, .02, 14), (5, .02, 19), (4.2, .02, 22)], [(22.2, .025, 24), (20, .025, 22), (19.2, .025, 19), (20, .025, 15)], [(-4.8, .02, -10), (-7, .02, -11), (-11, .02, -11.5), (-14.2, .02, -11)], [(-.6, .02, -10), (1.2, .02, -9.2), (5, .02, -9.6), (9, .02, -10)]):
        P = np.array(pts, float); t = np.linspace(0, 3, 22); Q = np.stack([np.interp(t, range(4), P[:, k]) for k in range(3)], 1); Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4; Q[:, 0] += .12 * np.sin(t * 6); M.tube(Q, .021, 5); 
    for x, z in ((-1.7, -10), (3.4, -9.6)): M.extrude([(-.22, 0), (.22, 0), (.12, .06), (-.12, .06)], .9, 'rubber', '#c9971f', (x - 0, 0, z), (0, .2, 0), b=.004)
    return M.bake(26, 1.)
def backdrop():
    out = []; C = '#4d6a78'
    S = Mesh('b_sts')  # ship-to-shore crane, 62 m to the apex; boom along +z
    for x in (-9, 9):
        for z in (-8, 8): S.strut((x, 0, z), (x * .82, 38, z), 1.3, 1.3, 'paint', C)
        for y in (9, 24, 37): S.strut((x * (1 - .18 * y / 38), y, -8), (x * (1 - .18 * y / 38), y, 8), .9, 1.1, 'paint', C)
        S.strut((x * .95, 9, -8), (x * .87, 24, 8), .6, .6, 'paint', C); S.strut((x * .87, 24, -8), (x * .82, 37, 8), .6, .6, 'paint', C); S.strut((x * .82, 38, 8), (0, 60, 5), .9, .9, 'paint', C); S.strut((x * .82, 38, -8), (0, 60, 5), .7, .7, 'paint', C)
    for z in (-8, 8): S.strut((-8.6, 10, z), (8.6, 10, z), .9, 1.2, 'paint', C); S.strut((-7.4, 37, z), (7.4, 37, z), .9, 1.2, 'paint', C)
    for x in (-3, 3): S.strut((x, 40, -24), (x, 40, 48), .8, 1.7, 'paint', C)
    for z in np.arange(-24, 49, 6): S.strut((-3, 40, z), (3, 40, z), .4, .5, 'paint', C)
    for z in (22, 44, -22): S.strut((-2.5, 41, z), (-.3, 60, 5), .3, .3, 'paint', C); S.strut((2.5, 41, z), (.3, 60, 5), .3, .3, 'paint', C)
    S.b2((-4, 41, -20), (4, 46, -9), 'paint', '#7c8a90', .1); S.b2((1, 35.5, 20), (3.4, 38.6, 23), 'paint', '#7c8a90', .1); S.sw((2.2, 37, 21.5), (2.5, 1.2, 3.1), 'white', 'sign')
    [S.sw(p, (.9, .9, .9), 'red') for p in ((0, 60.6, 5), (0, 41.8, 48), (0, 41.8, -24))]; [S.sw((x, 38.6, z), (.9, .5, .5), 'white') for x in (-3, 3) for z in (-4, 12, 28)]; [S.sw((x, 9.0, 8.7), (.8, .4, .3), 'amber') for x in (-6, 0, 6)]; out.append(S)
    K = Mesh('b_silo')
    for i in range(4): K.lathe([(5, 0), (5, 26), (4.2, 28), (.6, 30)], 20, 'concrete', '#a9aca6', (i * 10.6, 0, 0)); [K.lathe([(5.04, y), (5.04, y + .4)], 20, 'steel', '#888888', (i * 10.6, 0, 0), capb=False, capt=False) for y in (8, 16, 24)]
    K.b2((-6, 28.5, -2), (38, 33, 2), 'paint', '#6b7a80', .1); K.b2((38, 0, -4), (46, 40, 4), 'paint', '#6b7a80', .1); K.quad((42, 24, 4.05), 6, 26, 'sign', 'wincity'); K.sw((42, 40.5, 0), (.8, .8, .8), 'red'); [K.sw((i * 10.6, 30.4, 0), (.6, .6, .6), 'red') for i in (0, 3)]; out.append(K)
    B = Mesh('b_tower'); B.b2((-9, 0, -9), (9, 60, 9), 'concrete', '#6f7f88', .2); B.b2((-6, 60, -6), (6, 72, 6), 'concrete', '#6f7f88', .2); [B.quad((9.05 * np.sin(a), 30, 9.05 * np.cos(a)), 16, 56, 'sign', 'wincity', (0, a, 0)) for a in np.arange(4) * pi / 2]; B.cyl((0, 72, 0), (0, 90, 0), .3, 6); B.sw((0, 90, 0), (1.4, 1.4, 1.4), 'red'); out.append(B)
    T = Mesh('b_mast'); T.truss((0, 0, 0), (0, 34, 0), 1.2, 1.2, 9, 'steel', '#8a9498', .13, .07); T.b2((-2.4, 34, -.3), (2.4, 34.6, .3), 'steel', b=.02); [T.sw((x, 34.2, .42), (.7, .5, .2), 'white') for x in (-1.9, -.65, .65, 1.9)]; out.append(T)
    G = Mesh('b_shed'); G.b2((-20, 0, -12), (20, 11, 12), 'paint', '#5b6b72', .1); G.extrude([(-12.4, 11), (12.4, 11), (0, 15.5)], 41, 'paint', '#48555b', rot=(0, pi / 2, 0)); [G.sw((x, 8.6, 12.1), (1.2, .4, .2), 'amber') for x in (-15, -5, 5, 15)]; [G.b2((x - 2.5, 0, 12), (x + 2.5, 6, 12.1), 'paint', '#8a9498', 0) for x in (-12, 0, 12)]; out.append(G)
    for m in out: m.bake(12, 6., 0. if m.name != 'b_x' else None)
    return out
L_DR = [tuple(p) for p in ATLAS['drains']]
if __name__ == '__main__':
    only = sys.argv[2:]; fs = [walls, gate, crane, movers, hut, flatbed, warehouse, quay, ship, boat, dressing, backdrop]; R = []
    for f in fs:
        if only and f.__name__ not in only: continue
        r = f(); R += r if isinstance(r, list) else [r]
    write_glb(os.path.join(MODELS, 'level_world.glb.bin') if not only else '/tmp/level_part.glb', R)
    if not only and not LO: json.dump(EM, open(os.path.join(MODELS, 'level_emitters.json'), 'w'))
