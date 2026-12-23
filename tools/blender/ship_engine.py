# Engine room: one two-stroke giant with open crankcase windows, galleries, pipework, ducts, switchboards.
from ship_lib import *
X, ZA, ZB, H = 13.75, -76.25, -118.85, 10.; CZ = [-88.75 - i * 2.35 for i in range(8)]; E1, E2, E3 = '#6f9684', '#5a7e6e', '#cfd6cf'; LAG = '#c9ccce'; CY = 1.72
def crank():  # one throw, axis z through origin, pin at +y .46
    M = Mesh('m_crank')
    for s in (-1, 1): M.extrude([(-.30, -.62), (.30, -.62), (.40, -.30), (.27, .30), (.20, .62), (-.20, .62), (-.27, .30), (-.40, -.30)], .20, 'steel', '#e2ddd2', (0, 0, s * .40), b=.03)
    M.cyl((0, .46, -.32), (0, .46, .32), .17, 14); M.cyl((0, 0, -1.19), (0, 0, -.48), .24, 14); M.cyl((0, 0, .48), (0, 0, 1.17), .24, 14); return M.bake(16, .5, None)
def conrod():  # origin at the big end, small end 1.35 up
    M = Mesh('m_rod'); M.lathe([(.30, -.15), (.33, -.12), (.33, .12), (.30, .15)], 16, 'steel', '#d9cdb4', (0, 0, 0), (P2, 0, 0)); M.b2((-.13, .28, -.09), (.13, 1.2, .09), 'steel', '#e6e2da', .03); M.lathe([(.20, -.14), (.22, -.11), (.22, .11), (.20, .14)], 14, 'steel', '#d9cdb4', (0, 1.35, 0), (P2, 0, 0)); [M.cyl((x, -.36, z), (x, .34, z), .035, 6) for x in (-.25, .25) for z in (-.07, .07)]; return M.bake(16, .4, None)
def rocker():  # pivot at origin, arm along x: valve end -x, push rod end +x
    M = Mesh('m_rocker'); T = '#c9971f'; M.extrude([(-1.12, -.05), (-1.12, .06), (-.2, .17), (.2, .17), (.72, .06), (.72, -.05), (.2, -.12), (-.2, -.12)], .20, 'paint', T, b=.02); M.cyl((0, .02, -.22), (0, .02, .22), .11, 12); M.cyl((-1.06, -.22, 0), (-1.06, .03, 0), .06, 9); M.cyl((.66, -.2, 0), (.66, .1, 0), .05, 9); return M.bake(16, .3, None)
def pushrod(): M = Mesh('m_push'); M.cyl((0, 0, 0), (0, 1.75, 0), .05, 9); M.lathe([(.05, 1.3), (.13, 1.3), (.13, 1.36), (.05, 1.36)], 10, 'steel', '#d9b84a'); return M.bake(10, .3, None)
def flywheel():
    M = Mesh('m_fly'); R = 1.72; M.lathe([(R - .32, -.17), (R, -.17), (R, .17), (R - .32, .17), (R - .32, -.17)], 48, 'steel', '#d6d2c8', (0, 0, 0), (P2, 0, 0), capb=False, capt=False); M.lathe([(.34, -.24), (.40, -.2), (.40, .2), (.34, .24)], 20, 'paint', RE, (0, 0, 0), (P2, 0, 0))
    for i in range(8): a = i * np.pi / 4; u = np.array((np.cos(a), np.sin(a), 0)); M.strut(u * .36, u * (R - .28), .16, .30, 'paint', RE, .02, up=(0, 0, 1))
    for i in range(72): a = i * np.pi / 36; M.box((R * np.cos(a), R * np.sin(a), 0), (.05, .06, .30), 'steel', '#c9c4b8', 0, rot=(0, 0, a))
    for i in range(4): a = i * P2 + .2; M.quad((np.cos(a) * (R - .15), np.sin(a) * (R - .15), .172), .5, .2, 'decal', 'hazard', (0, 0, a + P2), off=.002)
    return M.bake(20, .5, None)
def fan(): M = Mesh('m_fan'); M.cyl((0, 0, -.08), (0, 0, .1), .16, 14, 'paint', DK); [M.box((.52 * np.cos(a), .52 * np.sin(a), 0), (.66, .24, .02), 'steel', '#c9ced2', 0, rot=(.45, 0, a) if 0 else (0, 0, a)) for a in np.arange(7) * 2 * np.pi / 7]; return M.bake(10, .3, None)
def needle(): M = Mesh('m_needle'); M.b2((-.006, -.018, 0), (.006, .062, .003), 'paint', '#b0201a', 0); M.cyl((0, 0, 0), (0, 0, .006), .010, 8, 'paint', DK); return M.bake(4, .1, None)
def vlamp(n, c): M = Mesh(n); M.sw((0, 0, 0), (.05, .05, .02), c); return M.bake(4, .1, None)
def gauge_at(M, D, c, r, yaw):  # dial on a wall, needle animated
    G = Mesh('g'); G.cyl((0, 0, 0), (0, 0, .05), r * 1.12, 18, 'steel'); G.quad((0, 0, .051), r * 2, r * 2, 'decal', 'gauge', off=.001); on(M, G, c, yaw); n = np.array((np.sin(yaw), 0, np.cos(yaw))); q = np.array(c) + n * .054; D['needles'].append([round(float(v), 3) for v in (*q, yaw, r / .07)])
def engine(M, D):
    L0, L1 = -86.9, -108.0
    M.b2((-2.8, 0, L1), (2.8, .92, L0), 'paint', E2, .03); M.b2((-2.8, .92, L1), (2.8, 1.02, L0), 'paint', E1, .02); [M.cyl((s * 2.62, 1.02, z), (s * 2.62, 1.10, z), .055, 6) for s in (-1, 1) for z in np.arange(L1 + .5, L0, 1.175)]
    for s in (-1, 1): M.b2((s * 2.80 - s * .02, .12, L1 + .2), (s * 2.83, .24, L0 - .2), 'paint', YE, .006); pipe(M, [(s * 2.72, .62, L1 + .4), (s * 2.72, .62, L0 - .4)], .06, CU, 'steel', flange=2.35) if 0 else pipe(M, [(s * 2.80, .60, L1 + .4), (s * 2.80, .60, L0 - .4)], .05, '#8a5a2a', flange=2.35)
    # crankcase: columns, windows on alternate bays, doors with relief valves on the others
    M.b2((-2.75, 2.92, L1), (2.75, 3.10, L0), 'paint', E1, .02); M.b2((-2.2, 1.0, L1 + .02), (2.2, 2.95, L1 + .12), 'paint', E2, .01)
    for i in range(9):
        z = CZ[0] + 1.175 - i * 2.35
        for s in (-1, 1): M.b2((s * 2.35, 1.0, z - .22), (s * 2.80, 2.95, z + .22), 'paint', E1, .03)
        M.b2((-2.4, 1.0, z - .05), (2.4, 2.95, z + .05), 'paint', '#3e5a4e', 0)
    for i, z in enumerate(CZ):
        for s in (-1, 1):
            win = (i + (s > 0)) % 2 == 0; Q = lambda y0, y1, z0, z1, x0, x1, t=E1, m='paint', b=.012: M.b2((s * x0, y0, z + z0), (s * x1, y1, z + z1), m, t, b)
            Q(1.0, 1.16, -.96, .96, 2.55, 2.76); Q(2.78, 2.95, -.96, .96, 2.55, 2.76)
            if win:
                Q(1.16, 2.78, -.96, -.80, 2.6, 2.74); Q(1.16, 2.78, .80, .96, 2.6, 2.74); [Q(1.16, 2.78, q - .014, q + .014, 2.66, 2.69, '#d8d2c4', 'steel', 0) for q in (-.4, 0, .4)]; Q(1.95, 1.98, -.8, .8, 2.66, 2.69, '#d8d2c4', 'steel', 0); M.sw((s * 2.52, 2.74, z), (.08, .03, 1.4), 'amber', 'engineLamp'); M.quad((-s * 1.6, 1.9, z), 2.0, 1.7, 'engineGlow', [0, 0, 1, 1], (0, s * P2, 0), off=0); M.quad((s * 2.77, 1.08, z), 1.6, .10, 'decal', 'hazard', (0, s * P2, 0), off=0)
            else:
                Q(1.16, 2.78, -.94, .94, 2.62, 2.72); Q(1.24, 2.70, -.82, .82, 2.70, 2.76, E3, 'paint', .02); M.cyl((s * 2.75, 1.98, z), (s * 2.81, 1.98, z), .36, 22, 'paint', E1, .012); M.cyl((s * 2.80, 1.98, z), (s * 2.835, 1.98, z), .22, 18, 'steel', '#d6d2c8'); [M.box((s * 2.77, 1.98 + a, z + b), (.05, .09, .06), 'steel', '#dddddd', .006) for a in (-.6, 0, .6) for b in (-.74, .74)]
                i % 4 == (0 if s < 0 else 1) and M.quad((s * 2.765, 2.45, z + .52), .22, .275, 'decal', 's_hot', (0, s * P2, 0), off=.002)
            gauge_at(M, D, (s * 2.80, 2.42, CZ[i] + 1.175), .085, s * P2) if i in (1, 3, 5, 7) else None; M.quad((s * 2.803, 1.35, z + 1.175), .3, .3, 'decal', 'p_no3', (0, s * P2, 0), off=0.) if 0 else None
    # jackets, heads, exhaust valves
    for i, z in enumerate(CZ):
        M.lathe([(1.12, 3.1), (1.12, 3.2), (.90, 3.26), (.90, 4.78), (1.06, 4.84), (1.06, 5.02)], 22, 'paint', E1, (-.25, 0, z), capb=False, capt=False); M.lathe([(1.06, 5.02), (1.0, 5.06), (.86, 5.10), (.86, 5.42), (.76, 5.50), (.42, 5.54), (.38, 6.0), (.26, 6.04)], 22, 'paint', E3, (-.25, 0, z), capb=False); [M.cyl((-.25 + .93 * np.cos(a), 5.02, z + .93 * np.sin(a)), (-.25 + .93 * np.cos(a), 5.24, z + .93 * np.sin(a)), .055, 6) for a in np.arange(12) * np.pi / 6]
        [M.lathe([(.27, 0), (.30, .02), (.30, .05), (.27, .07)], 12, 'steel', '#d9b84a', (-.25, 6.04 + k * .075, z), capb=False, capt=False) for k in range(4)]
        for y in (3.55, 4.4): M.lathe([(.90, 0), (.95, .02), (.95, .08), (.90, .10)], 22, 'paint', E2, (-.25, y, z), capb=False, capt=False)
        pipe(M, [(-1.05, 5.3, z), (-1.75, 5.3, z), (-1.95, 5.45, z)], .27, LAG, 'tarp', 12); M.lathe([(.36, -.04), (.36, .04)], 14, 'steel', '#b9b4ae', (-1.42, 5.3, z), (0, 0, P2)); pipe(M, [(.62, 5.2, z + .55), (1.15, 5.2, z + .55), (1.15, 4.1, z + .55), (1.62, 4.1, z + .55)], .06, '#2f62a0', flange=.9)
        for q in (-.18, .0, .18): pipe(M, [(1.75, 4.42, z + q), (1.75, 5.1 + abs(q), z + q), (.35, 5.75 + q * .4, z + q)], .022, '#d6d2c8', 'steel', 6, 6)
        M.b2((1.45, 3.1, z - .42), (2.05, 3.72, z + .42), 'paint', E2, .02); M.lathe([(.20, 3.72), (.20, 4.1), (.15, 4.16), (.15, 4.42)], 14, 'paint', '#d9dcda', (1.75, 0, z)); M.b2((.28, 5.5, z - .30), (.52, 6.0, z - .24), 'paint', YE, .01); M.b2((.28, 5.5, z + .24), (.52, 6.0, z + .30), 'paint', YE, .01); D['rock'].append([.40, 6.10, round(z, 3)])
        M.quad((2.07, 3.42, z), .46, .3, 'decal', 'p_no3', (0, P2, 0), off=0) if i == 2 else None
    M.cyl((1.75, 3.42, L1 + .3), (1.75, 3.42, L0 - .3), .16, 12, 'steel'); M.b2((1.5, 3.1, L1 + .3), (2.0, 3.3, L0 - .3), 'paint', E2, .01)
    # receivers and turbochargers on the port side
    M.cyl((-2.15, 5.75, L1 + .5), (-2.15, 5.75, L0 - .5), .52, 20, 'tarp', LAG); [M.lathe([(.53, 0), (.56, .01), (.56, .07), (.53, .08)], 20, 'steel', '#c0bdb6', (-2.15, 5.75, z), (P2, 0, 0), capb=False, capt=False) for z in np.arange(L1 + .8, L0, 1.6)]; M.cyl((-2.05, 3.95, L1 + .5), (-2.05, 3.95, L0 - .5), .62, 20, 'paint', E1); [M.lathe([(.63, 0), (.68, .01), (.68, .08), (.63, .09)], 20, 'paint', E2, (-2.05, 3.95, z), (P2, 0, 0), capb=False, capt=False) for z in np.arange(L1 + 1.0, L0, 2.35)]
    for z in (-92.5, -102.5):
        M.lathe([(.5, -1.0), (.78, -.86), (.86, -.45), (.62, -.1), (.55, .1), (.70, .3), (.92, .6), (.92, .9), (.6, 1.05)], 24, 'paint', '#aeb6b4', (-2.15, 7.05, z), (P2, 0, 0)); M.lathe([(.55, 0), (1.02, .06), (1.02, .75), (.7, .9)], 26, 'paint', DK, (-2.15, 7.05, z + 1.05), (P2, 0, 0)); [M.lathe([(1.025, 0), (1.04, .01), (1.04, .05), (1.025, .06)], 26, 'steel', '#c0bdb6', (-2.15, 7.05, z + 1.18 + k * .13), (P2, 0, 0), capb=False, capt=False) for k in range(5)]; M.cyl((-2.15, 6.2, z - .4), (-2.15, 6.6, z - .4), .36, 14, 'tarp', LAG); pipe(M, [(-2.15, 7.6, z - .55), (-2.15, 8.6, z - .55), (-3.4, 9.2, z - .55), (-3.4, 10.0, z - .55)], .42, LAG, 'tarp', 16, 1.6); M.b2((-2.65, 6.1, z - .1), (-1.65, 6.35, z + .5), 'paint', E2, .02)
    # top platform rails on the ledges
    for s in (-1, 1): M.rail([(s * 2.68, 3.1, L1 + .1), (s * 2.68, 3.1, L0 - .1)], .95, 2.35, YE, seg=5, kick=False)
    M.rail([(-2.68, 3.1, L0 - .1), (2.68, 3.1, L0 - .1)], .95, 1.8, YE, seg=5, kick=False)
    # flywheel guard and turning gear on the south end
    F = lambda *a, **k: M.b2(*a, **k); a = np.linspace(-.35, np.pi + .35, 25); [M.tube([(1.86 * np.cos(t), 1.90 + 1.86 * np.sin(t), z) for t in a], .035, 6, 'paint', YE) for z in (-86.05, -86.72)]; [M.strut((1.86 * np.cos(t), 1.90 + 1.86 * np.sin(t), -86.05), (1.86 * np.cos(t), 1.90 + 1.86 * np.sin(t), -86.72), .03, .03, 'paint', YE) for t in a[::3]]
    F((-2.8, 0, -86.95), (2.8, .16, -86.02), 'paint', E2, .02); M.b2((-2.78, .16, -86.9), (-2.1, 1.25, -86.05), 'paint', '#2f62a0', .03); M.cyl((-2.44, 1.25, -86.45), (-2.44, 1.75, -86.45), .22, 14, 'paint', '#2f62a0', .02); M.b2((2.1, .16, -86.9), (2.78, 1.5, -86.05), 'paint', '#cdd2cf', .02); M.quad((2.44, 1.12, -86.045), .52, .34, 'sign', 'scr_engine', off=.004); M.sw((2.3, .78, -86.04), (.05, .05, .02), 'green'); M.sw((2.44, .78, -86.04), (.05, .05, .02), 'amber'); M.cyl((2.6, .78, -86.05), (2.6, .78, -85.99), .045, 10, 'paint', RE); dec(M, (0, .09, -86.018), 5.4, .13, 'hazard', 's', off=.002); D['fly'] = [0, 1.90, -86.40]
    M.b2((-2.2, 1.0, L0 - .12), (2.2, 2.95, L0 - .02), 'paint', E2, .01); M.cyl((0, 1.9, -86.9), (0, 1.9, -86.1), .2, 16)
    M.b2((-1.6, 3.25, L0 - .02), (1.6, 3.85, L0 + .04), 'paint', '#27465e', .01); dec(M, (0, 3.55, L0 + .04), 2.9, .42, 'shipname', off=.004, tint='#ffffff') if 0 else M.quad((-1.1, 3.55, L0 + .042), .5, .5, 'decal', 'emblemw', off=.002); M.quad((.25, 3.55, L0 + .042), 2.0, .27, 'decal', 'p_eng', off=.002)
    D['crank'] = [[0, CY, round(z, 3)] for z in CZ]
def build(P, D):
    M, T, E = Mesh('w_engine'), Mesh('w_enginetop'), Mesh('w_main'); engine(E, D); WL, WU = '#46695c', '#cfc9b4'; zs = np.linspace(ZB, ZA, 18)
    rows = [0, 1.4, 4.4, 7.2, 10]
    for s in (-1, 1):
        for a, b in zip(zs[:-1], zs[1:]):
            for i, (y0, y1) in enumerate(zip(rows[:-1], rows[1:])): (M if i < 2 else T).b2((s * X, y0, a + .004), (s * (X + .12), y1, b - .004), 'paint', WL if i == 0 else WU, 0)
            if rng.random() < .55: M.quad((s * (X - .006), 2.7, (a + b) / 2), 1.6, 2.4, 'decal', 'st_grime' if rng.random() < .6 else 'st_rust', (0, -s * P2, 0), off=0)
        for z in zs[1:-1]: M.b2((s * (X - .045), 0, z - .06), (s * X, 2.5, z + .06), 'paint', WU, 0); T.b2((s * (X - .30), 4.6, z - .02), (s * X, 10, z + .02), 'paint', WU, 0); T.b2((s * (X - .33), 4.6, z - .10), (s * (X - .30), 10, z + .10), 'paint', WU, 0); T.extrude([(0, 0), (1.2, 1.0), (0, 1.0)] if s < 0 else [(0, 0), (0, 1.0), (-1.2, 1.0)], .04, 'paint', WU, (s * (X - .28), 9.0, z))
        # pipe bank under the gallery
        for k, (r, t, m) in enumerate(((.11, '#2f62a0', 'paint'), (.09, GN, 'paint'), (.075, LAG, 'tarp'), (.06, '#8a5a2a', 'paint'), (.05, RE, 'paint'), (.035, CU, 'steel'))): pipe(M, [(s * (X - .20), 2.74 + k * .245, ZB + .1), (s * (X - .20), 2.74 + k * .245, ZA - .1)], r, t, m, 9 if r > .08 else 7, clip=2.5, flange=5 if r > .05 else 0)
        for j, z in enumerate((-80, -89.8, -94.6, -101, -111.5) if s < 0 else (-78.6, -89.9 - 1, -95.4, -101.6, -109.8)):  # drops with valves
            k = j % 3; y = 2.74 + k * .245; t = ('#2f62a0', GN, LAG)[k]; pipe(M, [(s * (X - .20), y, z), (s * (X - .09), y - .3, z), (s * (X - .09), .02, z)], .05, t, flange=1.1); valve(M, (s * (X - .09), 1.25, z), .042, 'y', (-s, 0, 0), t, RE if j % 2 else '#2f62a0', .11); gauge_at(M, D, (s * (X - .02), 1.72, z + .22), .075, -s * P2)
        gwalk(T, *((-X, -10.7) if s < 0 else (10.7, X)), ZB, ZA, 4.55, YE, '#59626a', 'e' if s < 0 else 'w', 2.0); [T.strut((s * X, 3.4 if 0 else 4.2 - .0, z), (s * 11.0, 4.42, z), .05, .1, 'paint', '#59626a') for z in zs[1:-1:2]]; [T.cyl((s * 10.8, 4.5, z), (s * 10.8, 10, z), .035, 7, 'paint', '#59626a') for z in zs[1:-1:3]]
        for z in np.arange(-116, -78, 6.2): T.b2((s * 11.9 - .5, 4.30, z - .06), (s * 11.9 + .5, 4.38, z + .06), 'paint', DK, .01); T.sw((s * 11.9, 4.292, z), (.9, .02, .07), 'warm')
        # vent fans high on the wall, supply trunk with outlets
        for z in (-83.5, -98, -112): T.lathe([(.92, 0), (.98, .02), (.98, .30), (.92, .34), (.90, .02)], 26, 'paint', DK, (s * X, 7.0, z), (0, 0, s * P2), capb=False, capt=False); T.cyl((s * (X - .015), 7.0, z), (s * (X - .02), 7.0, z), .90, 26, 'sign' if 0 else 'dglass', '#ffffff'); [T.strut((s * (X - .32), 7.0 - .9, z + q), (s * (X - .32), 7.0 + .9, z + q), .012, .012, 'steel') for q in np.linspace(-.5, .5, 5)]; D['fans'].append([s * (X - .18), 7.0, z, -s])
        T.b2((s * 7.0 - .65, 8.3, ZB + 1), (s * 7.0 + .65, 9.1, ZA - 1), 'steel', '#cfd4d6', .01); [T.b2((s * 7.0 - .69, 8.26, z - .03), (s * 7.0 + .69, 9.14, z + .03), 'steel', '#b9bec0', 0) for z in np.arange(ZB + 2, ZA - 1, 2.45)]; [(T.b2((s * 7.0 - .35, 7.8, z - .35), (s * 7.0 + .35, 8.32, z + .35), 'steel', '#c3c8ca', .01), [T.box((s * 7.0, 7.81, z - .25 + k * .125), (.62, .02, .05), 'paint', DK, 0, rot=(.5, 0, 0)) for k in range(5)]) for z in np.arange(-114, -80, 6.1)]
        T.b2((s * 5.2 - .28, 7.72, ZB), (s * 5.2 + .28, 7.76, ZA), 'steel', '#8f9499', 0); [T.cyl((s * 5.2 - .2 + .1 * i, 7.80, ZB), (s * 5.2 - .2 + .1 * i, 7.80, ZA), .032, 5, 'rubber', ['#666666', '#8a4a2a', '#444444'][i % 3], capb=False, capt=False) for i in range(5)]; [T.cyl((s * 5.2, 7.74, z), (s * 5.2, 10, z), .012, 4, 'steel') for z in np.arange(-117, -77, 4.1)]
    # genset exhausts to the uptake
    for b in boxes('genset'): x, z = b['x'], b['z']; s = np.sign(x); pipe(T, [(x, 1.7, z - 1.52 + .0), (x, 2.3, z - 1.3), (x, 5.8, z - 1.3), (x - s * .8, 6.6, z - 1.3), (x - s * .8, 10, z - 1.3)] if 0 else [(x - .88, 1.62, z + .9), (x - .88, 2.0, z + 1.15), (x - .88, 6.0, z + 1.15), (s * 8.6, 6.8, z + 1.15), (s * 8.6, 10, z + 1.15)], .15, LAG, 'tarp', 12, flange=2.2); T.cyl((x - .88, 4.6, z + 1.15), (x - .88, 5.9, z + 1.15), .28, 16, 'tarp', LAG, .03); pipe(T, [(x + .3, 1.7, z), (x + .3, 2.9, z), (s * 13.5, 2.98, z)], .04, '#2f62a0'); pipe(T, [(x + .6, .3, z - 2.3), (x + .6, 2.6, z - 2.5), (s * 13.5, 3.6, z - 2.5)], .03, DK)
    # ends. south: bulkhead seen from inside
    for a, b in ((-X, -1.45), (1.45, X)):
        n = round((b - a) / 2.05)
        for i in range(n):
            x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            for k, (y0, y1) in enumerate(zip(rows[:-1], rows[1:])): (M if k < 2 else T).b2((x0 + .004, y0, ZA), (x1 - .004, y1, ZA + .1), 'paint', WL if k == 0 else WU, 0)
            i and T.b2((x0 - .02, 3.0, ZA - .22), (x0 + .02, 10, ZA), 'paint', WU, 0)
    T.b2((-1.45, 5.3, ZA), (1.45, 10, ZA + .1), 'paint', WU, 0); M.b2((-1.12, 2.5, ZA - .02), (1.12, 5.35, ZA + .06), 'paint', WU, .01)
    for s in (-1, 1): M.b2((s * 1.1, 0, ZA - .045), (s * 1.45, 5.35, ZA + .25), 'paint', YE, .012); dec(M, (s * 1.27, 1.3, ZA - .046), 2.5, .24, 'hazard', 'n', P2, off=.002)
    M.b2((-1.45, 2.5, ZA - .045), (1.45, 2.74, ZA + .08), 'paint', YE, .012); lit(M, (0, 3.3, ZA - .07), 2.0, .67, 'exit', 'n'); dec(M, (-3.4, 1.8, ZA), .5, .62, 's_ears', 'n'); dec(M, (3.4, 1.8, ZA), .5, .62, 's_hot', 'n')
    # north: switchboards either side of the crew lift
    for a, b in ((-X, -1.95), (1.95, X)):
        n = round((b - a) / 1.97)
        for i in range(n):
            x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; [(M if k < 2 else T).b2((x0 + .004, y0, ZB - .1), (x1 - .004, y1, ZB), 'paint', WL if k == 0 else WU, 0) for k, (y0, y1) in enumerate(zip(rows[:-1], rows[1:]))]
            if .5 < i < n - .5 or 1:
                xc = (x0 + x1) / 2; M.b2((x0 + .03, .10, ZB), (x1 - .03, 2.25, ZB + .05), 'panel', '#b9c2be', .010); M.b2((x0 + .10, .2, ZB + .045), (x1 - .10, .95, ZB + .058), 'panel', '#aab4b0', .006); [M.box((xc, .3 + k * .05, ZB + .06), (1.0, .014, .006), 'rubber', '#222222', 0) for k in range(4)]; M.b2((x1 - .24, 1.1, ZB + .05), (x1 - .20, 1.3, ZB + .075), 'steel', '#dddddd', .004)
                if i % 3 == 1: M.quad((xc - .1, 1.72, ZB + .052), .95, .60, 'sign', ['scr_power', 'scr_tank', 'scr_engine'][i % 3 if a < 0 else (i + 1) % 3], off=.002)
                else: [gauge_at(M, D, (xc - .55 + k * .36, 1.86, ZB + .02), .10, 0) for k in range(3)]; M.quad((xc - .1, 1.40, ZB + .052), .9, .24, 'sign', 'leds', off=.002)
                [M.cyl((xc - .5 + k * .22, 1.12, ZB + .05), (xc - .5 + k * .22, 1.12, ZB + .085), .035, 10, 'paint' if k % 2 else 'rubber', RE if k % 2 else '#444444') for k in range(4)]; M.b2((xc - .05, 2.25, ZB + .01), (xc + .05, 4.5, ZB + .05), 'steel', '#8f9499', 0)
    M.b2((-1.95, 3.2, ZB - .1), (1.95, 4.4, ZB), 'paint', WU, 0); T.b2((-1.95, 4.4, ZB - .1), (1.95, 10, ZB), 'paint', WU, 0); M.b2((2.6, 2.42, ZB), (6.4, 2.62, ZB + .06), 'paint', NV, .01); M.quad((4.5, 2.52, ZB + .062), 1.4, .17, 'decal', 'p_eng')
    for s in (-1, 1): M.b2((s * 1.66, 0, ZB - .3), (s * 1.95, 3.2, ZB + .045), 'paint', YE, .012); dec(M, (s * 1.80, 1.6, ZB + .046), 3.0, .2, 'hazard', 's', P2, off=.002)
    M.b2((-1.68, 3.0, ZB - .3), (1.68, 3.22, ZB + .045), 'paint', YE, .012); lit(M, (0, 3.55, ZB + .06), 2.0, .53, 'crewlift')
    # deckhead: beams, plating, crane rails; cross gallery at both ends
    T.quad((0, 10.0, (ZA + ZB) / 2), 2 * X, ZA - ZB, 'paint', [0, 0, 16, 25], (P2, 0, 0), tint='#8d8a7c')
    for z in np.linspace(ZB + 1.2, ZA - 1.2, 16): T.b2((-X, 9.35, z - .02), (X, 10, z + .02), 'paint', WU, 0); T.b2((-X, 9.3, z - .13), (X, 9.35, z + .13), 'paint', WU, 0)
    for x in (-4.4, 4.4): T.b2((x - .09, 9.0, ZB), (x + .09, 9.3, ZA), 'paint', YE, 0)
    T.b2((-4.6, 8.75, -99.4), (4.6, 9.05, -99.0), 'paint', YE, .01); T.b2((-.5, 8.6, -99.6), (.4, 9.1, -98.8), 'paint', DK, .02)
    for z0, z1, r in ((-77.9, -76.6, 'n'), (-111.6, -110.3, 'ns')): gwalk(T, -10.7, 10.7, z0, z1, 4.55, YE, '#59626a', r, 2.0); [T.cyl((x, 4.5, (z0 + z1) / 2), (x, 10, (z0 + z1) / 2), .03, 6, 'steel') for x in (-7, -3.5, 3.5, 7)]
    for s in (-1, 1): M.ladder(s * (X - .10), -90.9 if s < 0 else -86.6, .1, 5.5, -s * P2, YE)
    P('engine', 'extinguisher', -X, 0, -86, P2); P('engine', 'extinguisher', X, 0, -106, -P2); P('engine', 'camera', 10.6, 5.6, ZB, 0)
    for k, v in enumerate(LAYOUT['objectives']['valves']): s = np.sign(v['p'][0]); z = v['p'][2]; M.quad((s * (X - .042), 2.18, z + s * .20), .95, .36, 'decal', 'v_a' if k == 0 else 'v_b', (0, -s * P2, 0), off=.0); D['needles'] += [[round(float(q), 3) for q in (s * (X - .184), 1.62, z + (-s) * a * -1, -s * P2, 1.1)] for a in (.12, .36)]
    # floor: gratings over the bilge, walkway edges, oil
    G = lambda x, z, w, h, c, roll=0, t='#ffffff': dec(M, (x, .002, z), w, h, c, 'u', roll, off=.003, tint=t)
    for s in (-1, 1): [G(s * 3.35, z, .8, 2.6, 'grate') for z in np.arange(-107, -86, 2.75)]; [G(s * 13.35, z, .5, 2.4, 'grate') for z in np.arange(-116, -78, 5.1)]; [M.b2((s * q - .02, 0, -108.4), (s * q + .02, .012, -85.4), 'steel', '#d9b84a', 0) for q in (2.93, 3.77)]
    G(0, -77.6, 2.2, .30, 'hazard'); G(0, -84.9, 5.6, .30, 'hazard'); G(0, -116.6, 3.6, .30, 'hazard'); G(0, -80.2, .6, 1.0, 'arrow', .9); G(-6.8, -100.6, .55, .92, 'arrow'); G(7, -87, .55, .92, 'arrow'); G(0, -115.2, 1.5, .66, 'p_lift')
    for x, z, r in ((-4.6, -83, 1.4), (6.6, -100.6, 1.9), (-7.2, -90.4, 1.6), (3.2, -111, 1.5), (-10.4, -101.6, 1.4), (4.4, -90, 1.2)): G(x, z, r, r, 'oil', z)
    eb = [b for b in boxes(z=(-119, -76)) if b['kind'] in ('genset', 'pumpset', 'mainEngine', 'console', 'drums', 'crate', 'locker')]; bakez(M, eb, 18, 1.5); bakez(T, [b for b in eb if b['kind'] == 'mainEngine'], 14, 1.4); bakez(E, [], 20, 1.2, 0., .34); return [M, T, E, crank(), conrod(), rocker(), pushrod(), flywheel(), fan(), needle(), vlamp('m_lampG', 'green'), vlamp('m_lampR', 'red')]
if __name__ == '__main__':
    P, D = Place(), dict(needles=[], rock=[], fans=[]); S = build(P, D); P.update(D); write_glb(os.path.join(MODELS, 'ship_engine.glb.bin'), S); json.dump(P, open(os.path.join(MODELS, 'ship_engine.json'), 'w'), separators=(',', ':'))
