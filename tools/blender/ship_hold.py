# Cargo hold: plated sides with web frames, cell guides, hatch underside with daylight, gantry, corrugated bulkhead, water door.
from ship_lib import *
Z0, Z1, H, X = -75.75, -20.35, 13., 13.75
WA, WB, CG = '#a3b0a8', '#6e3a2e', '#c8641c'
def corr(a, b, pitch, dep, flat=.30, slope=.20):
    n = max(1, round((b - a) / pitch)); p = (b - a) / n; o = []
    for i in range(n): s = a + i * p; o += [(s, 0), (s + p * flat, 0), (s + p * (flat + slope), dep), (s + p * (2 * flat + slope), dep)]
    return o + [(b, 0)]
def bulk(M, a, b, y0, y1, z, face, t, rows=(0, 1.5, 3, 5.5, 8, 10.5, 13)):  # corrugated plate, crests at z, troughs recessed. face +1 looks south
    S = corr(a, b, 1.15, .24); R = [y for y in rows if y0 < y < y1]; R = [y0] + R + [y1]
    for lo, hi in zip(R[:-1], R[1:]):
        V = [(s, y, z - face * d) for y in (lo, hi) for s, d in S]; n = len(S); F = [[j, j + 1, n + j + 1, n + j] if face > 0 else [j + 1, j, n + j, n + j + 1] for j in range(n - 1)]; M.add(V, F, 'paint', WB if hi <= 1.51 else t, ang=20)
def waterdoor():  # 2.2 x 2.5 x .24, origin bottom centre
    M = Mesh('m_waterdoor'); T = '#c9971f'; M.b2((-1.1, 0, -.08), (1.1, 2.5, .08), 'paint', T, .015)
    for e in (-1, 1):
        for y in (.06, .85, 1.62, 2.30): M.b2((-1.08, y, e * .07), (1.08, y + .13, e * .12), 'paint', T, .01)
        for x in (-1.0, -.36, .36, 1.0): M.b2((x - .06, .02, e * .07), (x + .06, 2.48, e * .118), 'paint', T, .01)
        M.quad((0, .52, e * .083), 2.0, .24, 'decal', 'hazard', (0, 0 if e > 0 else np.pi, 0), off=.0); M.quad((0, 2.0, e * .083), .52, .52, 'decal', 'p_no3', (0, 0 if e > 0 else np.pi, 0), off=.0, tint='#222222'); M.cyl((0, 1.235, e * .07), (0, 1.235, e * .115), .24, 20, 'steel', '#9a9a9a', .008)
        for x in (-.68, .68): dec(M, (x, 1.24, e * .083), .5, .62, 'st_rust', 's' if e > 0 else 'n', off=0)
    return M.bake(24, .4, None)
def doorwheel():
    M = Mesh('m_doorwheel'); wheel(M, (0, 0, .165), .26, 'z', RE, 6, .02); wheel(M, (0, 0, -.165), .26, 'z', RE, 6, .02); M.cyl((0, 0, -.17), (0, 0, .17), .04, 10); return M.bake(16, .3, None)
def build(P):
    M = Mesh('w_hold'); T = Mesh('w_holdtop')
    # ---- side plating with frames every 2.46 m, stringer shelves, brackets
    rows = [0, 1.5, 4.4, 7.4, 10.4, 13]; zs = np.linspace(Z0, Z1, 24)
    for s in (-1, 1):
        W = lambda y0, y1, z0, z1, d0, d1, m, t, b=0: (M if y0 < 5 else T).b2((s * (X - d1), y0, z0), (s * (X - d0), y1, z1), m, t, b)
        for a, b in zip(zs[:-1], zs[1:]):
            for i, (y0, y1) in enumerate(zip(rows[:-1], rows[1:])): W(y0, y1, a + .004, b - .004, -.12, 0, 'paint', WB if i == 0 else WA)
            if rng.random() < .8: M.quad((s * (X - .006), 2.6 + rng.random(), (a + b) / 2), 1.7, 2.6, 'decal', 'st_rust' if rng.random() < .75 else 'st_grime', (0, -s * P2, 0), off=0)
            if rng.random() < .6: T.quad((s * (X - .006), 6.2, (a + b) / 2), 1.8, 3.0, 'decal', 'st_rust', (0, -s * P2, 0), off=0)
        for z in zs[1:-1]:
            W(0, 2.7, z - .06, z + .06, 0, .045, 'paint', WA); T.b2((s * (X - .34), 3.2, z - .02), (s * X, 13, z + .02), 'paint', WA, 0); T.b2((s * (X - .38), 3.2, z - .12), (s * (X - .34), 13, z + .12), 'paint', WA, 0); T.extrude([(0, 0), (.34, .62), (0, .62)] if s < 0 else [(0, 0), (0, .62), (-.34, .62)], .04, 'paint', WA, (s * X, 2.6, z))
            T.extrude([(0, 0), (.9, .9), (0, .9)] if s < 0 else [(0, 0), (0, .9), (-.9, .9)], .04, 'paint', WA, (s * (X - .3), 12.1, z))
        for y in (4.4, 7.4, 10.4): T.b2((s * (X - .46), y, Z0), (s * X, y + .03, Z1), 'paint', WA, 0); T.b2((s * (X - .46), y - .10, Z0), (s * (X - .44), y + .03, Z1), 'paint', WA, 0)
        pipe(M, [(s * (X - .10), .22, Z0 + .3), (s * (X - .10), .22, Z1 - .3)], .055, RE, clip=2.46, flange=7); pipe(T, [(s * (X - .18), 3.55, Z0), (s * (X - .18), 3.55, Z1)], .075, GN, clip=2.46, flange=4.9); pipe(T, [(s * (X - .16), 3.80, Z0), (s * (X - .16), 3.80, Z1)], .045, '#2f62a0', clip=2.46); T.b2((s * (X - .42), 4.02, Z0), (s * (X - .12), 4.06, Z1), 'steel', '#9a9a9a', 0); [T.cyl((s * (X - .36 + .06 * i), 4.085, Z0), (s * (X - .36 + .06 * i), 4.085, Z1), .022, 5, 'rubber', '#666666' if i % 2 else '#8a4a2a', capb=False, capt=False) for i in range(4)]
        for z in np.arange(-72, -22, 6.15): T.cyl((s * (X - .18), 3.55, z), (s * (X - .18), 2.95, z), .025, 6, 'paint', GN); T.b2((s * (X - .36), 2.86, z - .09), (s * (X - .06), 2.96, z + .09), 'paint', DK, .01); T.sw((s * (X - .21), 2.85, z), (.24, .02, .12), 'warm')
        for z, yaw in ((-46.8, 0), (-73.2, 0)) if s < 0 else ((-28.6, 0), (-66.6, 0)): (M if 1 else T).ladder(s * (X - .10), z, .1, 12.9, -s * P2, YE, True)
        M.quad((s * (X - .05), 2.05 if 0 else 5.9, -46.5), 5.4, 1.45, 'decal', 'p_hold', (0, -s * P2, 0), off=0.) if 0 else T.quad((s * (X - .012), 5.9, -47.8), 6.4, 1.72, 'decal', 'p_hold', (0, -s * P2, 0), off=0.); [T.quad((s * (X - .012), 5.9, z), 5.2, 1.5, 'decal', c, (0, -s * P2, 0), off=0.) for z, c in ((-29, 'p_bay22'), (-66, 'p_bay26'))]; [M.quad((s * (X - .05), 1.9, z), .30, .375, 'decal', c, (0, -s * P2, 0), off=0) for z, c in ((-25.6, 's_head'), (-45.4, 's_noent'), (-71.2, 's_fire'))]
        P('hold', 'extinguisher', s * (X - .04), 0, -70.6, -s * P2); P('hold', 'extinguisher', s * (X - .04), 0, -26.4, -s * P2)
    # south end wall
    for a, b in zip(np.linspace(-X, X, 9)[:-1], np.linspace(-X, X, 9)[1:]):
        for i, (y0, y1) in enumerate(zip(rows[:-1], rows[1:])): (M if y0 < 4 else T).b2((a + .004, y0, Z1), (b - .004, y1, Z1 + .12), 'paint', WB if i == 0 else WA, 0)
        T.b2((b - .02, 3.4, Z1 - .30), (b + .02, 13, Z1), 'paint', WA, 0); T.b2((b - .11, 3.4, Z1 - .34), (b + .11, 13, Z1 - .30), 'paint', WA, 0)
    for y in (4.4, 7.4, 10.4): T.b2((-X, y, Z1 - .42), (X, y + .03, Z1), 'paint', WA, 0)
    # ---- north bulkhead with the water door trunk
    for a, b in ((-X, -1.72), (1.72, X)): bulk(M, a, b, 0, 4.4, Z0, 1, WA); bulk(T, a, b, 4.4, 13, Z0, 1, WA)
    bulk(T, -1.72, 1.72, 5.35, 13, Z0, 1, WA); F = '#c9971f'
    for s in (-1, 1): M.b2((s * 1.1, 0, Z0 - .25), (s * 1.42, 5.35, Z0 + .045), 'paint', F, .012); M.b2((s * 1.42, 0, Z0 - .25), (s * 1.74, 5.35, Z0 + .01), 'paint', WA, .01); dec(M, (s * 1.26, 1.3, Z0 + .046), 2.5, .24, 'hazard', 's', P2, off=.002); [M.cyl((s * 1.26, y, Z0 + .04), (s * 1.26, y, Z0 + .075), .045, 10) for y in (2.75, 3.4, 4.05, 4.7)]
    M.b2((-1.12, 2.5, Z0 - .06), (1.12, 5.35, Z0 + .02), 'paint', WA, .01); M.b2((-1.42, 2.5, Z0 - .08), (1.42, 2.74, Z0 + .045), 'paint', F, .012); M.b2((-1.42, 5.2, Z0 - .1), (1.42, 5.42, Z0 + .12), 'paint', F, .012); [M.cyl((s * .8, 5.4, Z0 + .10), (s * .8, 6.6, Z0 + .10), .07, 10, 'steel') for s in (-1, 1)]; [M.b2((s * .8 - .16, 6.5, Z0), (s * .8 + .16, 7.0, Z0 + .26), 'paint', '#2f62a0', .02) for s in (-1, 1)]
    lit(M, (0, 3.35, Z0 + .07), 2.2, .53, 'engineroom'); dec(M, (-.62, 4.35, Z0 + .021), .5, .62, 's_ears'); dec(M, (.62, 4.35, Z0 + .021), .5, .62, 's_noent'); M.b2((-2.35, 1.0, Z0 - .02), (-2.0, 1.55, Z0 + .05), 'paint', DK, .012); M.sw((-2.17, 1.42, Z0 + .052), (.16, .05, .01), 'amber'); M.sw((-2.17, 1.15, Z0 + .052), (.09, .09, .02), 'green'); pipe(M, [(-2.17, 1.55, Z0), (-2.17, 5.7, Z0), (-.8, 5.7, Z0 + .1)], .025, DK)
    for z0, zz in ((-74.6, 0),): dec(M, (0, .003, z0 + .1), 2.4, .30, 'hazard', 'u'); [dec(M, (s * 1.35, .003, z0 + .1), 2.0, .24, 'hazard', 'u', P2) for s in (-1, 1)]
    for l in ('hdDoor',): pass
    M.b2((1.62, 2.86, Z0), (1.98, 2.92, Z0 + .5), 'paint', DK, .01)
    # ---- cell guides around every stack, cross frames above head height
    for zc, xs in ((-36, (-11.7, -9.1, -3.9, -1.3, 6.5, 9.1)), (-57, (-7.8, -5.2, 2.6, 5.2, 11.7))):
        edges = sorted({round(x + s * 1.255, 3) for x in xs for s in (-1, 1)}); posts = []
        for e in edges: posts.append(e) if not posts or e - posts[-1] > .2 else None
        for e in (-1, 1):
            z = zc + e * 6.12
            for x in posts:
                wide = 0
                T.b2((x - .012, 2.6, z - e * .16), (x + .012, 12.3, z + e * .06), 'paint', CG, 0); T.b2((x - .11, 2.6, z + e * .05), (x + .11, 12.3, z + e * .075), 'paint', CG, 0); M.b2((x - .012, 0, z - e * .16), (x + .012, 2.6, z + e * .06), 'paint', CG, 0); M.b2((x - .10, 0, z + e * .05), (x + .10, 2.6, z + e * .075), 'paint', CG, 0); M.b2((x - .14, 0, z - e * .02), (x + .14, .05, z + e * .10), 'paint', CG, .006); T.b2((x - .05, 12.2, z - .05), (x + .05, 12.9, z + .10), 'paint', CG, 0)
                M.quad((x, .55, z + e * .0765), .9, .15, 'decal', 'hazard', (0, 0 if e > 0 else np.pi, P2), off=.002)
            for y in (2.72, 5.32, 7.92, 10.52): T.b2((-X + .4, y - .07, z + e * .08), (X - .4, y + .07, z + e * .20), 'paint', CG, 0)
            for a, b in ((-7.8, -5.2), (.1, 5.1)) if zc == -36 else ((-3.8, 1.3), (6.5, 10.4)): T.strut((a, 5.4, z + e * .14), ((a + b) / 2, 7.85, z + e * .14), .07, .07, 'paint', CG); T.strut((b, 5.4, z + e * .14), ((a + b) / 2, 7.85, z + e * .14), .07, .07, 'paint', CG)
        for x, c in ((-6.5, 'p_bay22'), (2.6, 'p_bay22')) if zc == -36 else ((-1.3, 'p_bay26'), (8.4, 'p_bay26')): T.b2((x - .95, 2.95, zc + 6.32), (x + .95, 3.55, zc + 6.36), 'paint', NV, .006); dec(T, (x, 3.25, zc + 6.36), 1.7, .49, c)
        # access gallery along the outer aisle, two levels up
    for y in (5.4, 10.6): gwalk(T, -13.3, 13.3, -47.2, -45.7, y, YE, '#59626a', 'ns', 1.7) if y < 6 else None
    # ---- hatch covers from below: deep beams, panels, open joints with daylight, two part-open sections
    for z in np.linspace(Z0 + 1.4, Z1 - 1.4, 18): T.b2((-X, 12.25, z - .02), (X, 13, z + .02), 'paint', '#8d9a94', 0); T.b2((-X, 12.2, z - .14), (X, 12.25, z + .14), 'paint', '#8d9a94', 0)
    for x in (-9.2, -4.6, 0, 4.6, 9.2): T.b2((x - .015, 12.5, Z0), (x + .015, 13, Z1), 'paint', '#8d9a94', 0); T.b2((x - .09, 12.45, Z0), (x + .09, 12.5, Z1), 'paint', '#8d9a94', 0)
    sky = [(0, -30, 9.0, 1.9), (2, -68, 9.0, 1.9), (-9, -46.3, 4.0, 1.4)]
    T.quad((0, 13.0, (Z0 + Z1) / 2), 2 * X, Z1 - Z0, 'paint', [0, 0, 16, 32], (P2, 0, 0), tint='#737f7a'); r = 'c_sky'
    for x, z, w, d in sky: T.quad((x, 12.98, z), w, d, 'sign', r, (P2, 0, 0), off=.0); [T.b2(*q, 'paint', '#c9971f', .01) for q in (((x - w / 2 - .12, 12.7, z - d / 2 - .12), (x + w / 2 + .12, 13, z - d / 2)), ((x - w / 2 - .12, 12.7, z + d / 2), (x + w / 2 + .12, 13, z + d / 2 + .12)), ((x - w / 2 - .12, 12.7, z - d / 2), (x - w / 2, 13, z + d / 2)), ((x + w / 2, 12.7, z - d / 2), (x + w / 2 + .12, 13, z + d / 2)))]
    for z in (-39.4, -53.6, -61.5, -24.4): T.quad((0, 12.985, z), 26, .05, 'sign', r, (P2, 0, 0), off=0)
    # ---- travelling gantry crane
    for s in (-1, 1): T.b2((s * 13.32, 11.0, Z0), (s * 13.05, 11.22, Z1), 'paint', YE, .01); T.b2((s * 13.4, 11.2, -52.2), (s * 12.7, 11.75, -48.6), 'paint', YE, .03)
    for z in (-51.2, -49.6): T.b2((-13.2, 11.3, z - .16), (13.2, 11.95, z + .16), 'paint', YE, .02); T.quad((0, 11.62, z + (.161 if z > -50 else -.161)), 4.2, .45, 'decal', 'p_swl', (0, 0 if z > -50 else np.pi, 0), off=.003)
    T.b2((-1.9, 11.95, -51.6), (.3, 12.16, -49.2), 'paint', DK, .02); T.cyl((-1.5, 11.75, -50.4), (-.1, 11.75, -50.4), .3, 16, 'paint', '#2f62a0', .02); T.b2((-1.0, 11.2, -50.7), (-.6, 11.6, -50.1), 'paint', DK, .02)
    # ---- lift shaft over the cab, with its machinery and guide rails
    for x in (-1.95, 1.95):
        for z in (-24.25, -20.6): T.b2((x - .09, 3.2, z - .09), (x + .09, 13, z + .09), 'paint', '#59646c', 0)
        for y in np.arange(4.6, 12.6, 1.6): T.b2((x - .05, y - .05, -24.2), (x + .05, y + .05, -20.6), 'paint', '#59646c', 0); T.strut((x, y, -24.2), (x, y + 1.6, -20.6), .05, .05, 'paint', '#59646c')
    for y in np.arange(4.6, 12.6, 1.6): T.b2((-1.95, y - .05, -24.3), (1.95, y + .05, -24.2), 'paint', '#59646c', 0)
    for x in (-.35, .35): T.cyl((x, 3.2, -22.2), (x, 13, -22.2), .02, 5, 'steel')
    M.b2((-1.95, 3.18, -24.28), (1.95, 3.42, -20.4), 'paint', '#59646c', .01); lit(M, (0, 3.75, -24.28), 2.4, .64, 'cargolift', 'n')
    for s in (-1, 1): M.b2((s * 1.66, 0, -24.24), (s * 1.94, 3.2, -24.14), 'paint', YE, .01); dec(M, (s * 1.80, 1.5, -24.245), 2.8, .2, 'hazard', 'n', P2, off=.002); [M.b2((s * 1.9, 0, z - .05), (s * 1.95, 3.2, z + .05), 'paint', '#59646c', .008) for z in (-23.6, -22.2, -20.8)]; M.quad((s * 1.952, 1.6, -22.9), .9, .9, 'decal', 'emblemw', (0, s * P2, 0), off=0.); M.quad((s * 1.952, .3, -22.2), 3.6, .3, 'decal', 'hazard', (0, s * P2, 0), off=0.)
    M.b2((-1.68, 3.0, -24.24), (1.68, 3.2, -24.14), 'paint', YE, .01)
    # ---- floor paint, gutters, sockets
    G = lambda x, z, w, h, c, roll=0, t='#ffffff': dec(M, (x, .002, z), w, h, c, 'u', roll, off=.003, tint=t)
    G(0, -25.6, 3.4, .30, 'hazard'); [G(s * 1.55, -24.9, 1.5, .24, 'hazard', P2) for s in (-1, 1)]; G(-6.5, -30.6, 2.0, .55, 'p_bay22'); G(2.4, -46.4 + 0, 3.4, .60, 'p_keep') if 0 else None; G(-1.3, -50.2, 2.0, .55, 'p_bay26'); G(0, -65.4, .6, 1.0, 'arrow'); G(-6.5, -33.6, .55, .92, 'arrow'); G(2.6, -31, .55, .92, 'arrow'); G(0, -71.6, 3.6, .40, 'p_slow'); G(-9, -26.2, 2.4, .64, 'p_hold')
    for s in (-1, 1): [G(s * 13.35, z, .5, 2.4, 'grate', 0) for z in np.arange(-74, -22, 7.4)]
    for x, z, r in ((-5.4, -44.4, 1.8), (6.8, -44.2, 1.6), (.6, -30.2, 1.4), (-9.4, -72.6, 2.2), (8.4, -65, 1.5), (-1, -62, 1.2)): G(x, z, r, r, 'oil', z)
    for x in np.arange(-13, 14, 2.6):
        for z in (-28.8, -43.2, -49.8, -64.2): M.box((x, .006, z), (.26, .016, .18), 'steel', '#8f8f8f', 0)
    occ = [b for b in boxes(z=(-77, -19)) if b['y'] < 12.5 and not b['kind'].startswith(('hold', 'bulk', 'lift'))] + [dict(x=0, y=13.4, z=-48, hx=14, hy=.2, hz=28), dict(x=0, y=1.6, z=-22.2, hx=1.8, hy=1.5, hz=1.9)]
    bakez(M, occ, 20, 1.6); bakez(T, occ, 16, 1.6); return [M, T, waterdoor(), doorwheel()]
if __name__ == '__main__':
    P = Place(); S = build(P); write_glb(os.path.join(MODELS, 'ship_hold.glb.bin'), S); json.dump(P, open(os.path.join(MODELS, 'ship_hold.json'), 'w'), separators=(',', ':'))
