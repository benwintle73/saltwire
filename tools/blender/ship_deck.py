# Weather deck and superstructure front, plus the lift cab shared by all four stops.
from ship_lib import *
FZ = -4.3  # face of the superstructure
def cab():  # origin centre of the cab floor. both ends look like doors, so any stop matches any other
    M = Mesh('cab'); S, D_ = '#b9c1c4', '#59646c'
    M.b2((-1.6, -.01, -1.85), (1.6, .006, 1.85), 'rubber', '#8a9094', 0)
    for s in (-1, 1):
        M.b2((s * 1.6, 0, -2), (s * 1.9, 3.18, 2), 'panel', D_, .01)
        for i in range(3): z = -1.17 + i * 1.17; M.b2((s * 1.565, .32, z - .56), (s * 1.605, 1.0, z + .56), 'panel', '#6f8088', .012); M.b2((s * 1.565, 1.12, z - .56), (s * 1.605, 2.55, z + .56), 'panel', S, .012)
        M.b2((s * 1.55, .04, -1.76), (s * 1.605, .28, 1.76), 'rubber', '#777777', .012); M.cyl((s * 1.52, 1.06, -1.6), (s * 1.52, 1.06, 1.6), .022, 9, 'steel'); [M.box((s * 1.56, 1.06, z), (.08, .04, .05), 'steel', '#dddddd', .004) for z in (-1.4, 0, 1.4)]
        M.sw((s * 1.585, 2.66, 0), (.02, .035, 3.3), 'white', 'sign')
        for e in (-1, 1):
            z = e * 1.9
            for k in (-1, 1): M.b2((s * .85, 0, z + k * .10), (s * 1.62, 3.0, z + k * .05), 'panel', D_ if k == e else S, .006)
            M.b2((s * .82, 0, z - .1), (s * .86, 2.4, z - .045), 'steel', '#dfe4e6', .006); M.b2((s * .82, 0, z + .045), (s * .86, 2.4, z + .1), 'steel', '#dfe4e6', .006); M.b2((s * 1.58, 0, z - .1), (s * 1.9, 3.18, z + .1), 'panel', D_, .006)
            M.quad((s * 1.02, 1.5, z - e * .104), 1.6, .10, 'decal', 'hazard', (0, np.pi if e > 0 else 0, P2), off=0.)
    for e in (-1, 1):
        z = e * 1.9
        for k in (-1, 1): M.b2((-.86, 2.4, z + k * .10), (.86, 3.0, z + k * .05), 'panel', D_ if k == e else S, .006)
        M.quad((0, 2.7, z - e * .106), .17, .34, 'sign', 'chevron', (0, np.pi if e > 0 else 0, 0), off=0.); M.b2((-.85, -.01, z - .1), (.85, .012, z + .1), 'steel', '#8f8f8f', .003)
    M.b2((-1.62, 3.0, -1.95), (1.62, 3.18, 1.95), 'panel', S, 0)
    for x in (-.75, .75): M.b2((x - .42, 2.97, -1.4), (x + .42, 3.01, 1.4), 'paint', '#dfe2e0', .008); M.quad((x, 2.966, 0), .66, 2.6, 'sign', 'c_white', (P2, 0, 0), off=0.)
    M.b2((-.22, 2.985, -.6), (.22, 3.0, .6), 'steel', '#777777', 0)
    for e in (-1, 1): M.b2((1.555, .95, e * 1.45 - .13), (1.61, 1.62, e * 1.45 + .13), 'steel', '#dfe4e6', .01); [M.sw((1.553, 1.5 - i * .11, e * 1.45), (.01, .05, .05), c, 'sign') for i, c in enumerate(['cyan', 'white', 'white', 'amber'])]; M.cyl((1.56, 1.03, e * 1.45), (1.535, 1.03, e * 1.45), .035, 12, 'paint', RE)
    for x, z in ((-1.58, 1.5), (-1.58, -1.5)): M.quad((x + .012, 1.9, z), .22, .275, 'decal', 's_head' if z > 0 else 's_fire', (0, P2, 0), off=0)
    return M.bake(30, 1.0)
def leaf():  # lift door leaf .85 x 2.4, origin bottom centre
    M = Mesh('m_leaf'); M.b2((-.425, 0, -.032), (.425, 2.4, .032), 'panel', '#c9a227', .006)
    for e in (-1, 1):
        for y0, y1 in ((.08, .95), (1.02, 2.32)): M.b2((-.38, y0, e * .03), (.08 if y0 > .5 else .38, y1, e * .040), 'panel', '#d2ab2c', .006)
        M.b2((.12, 1.02, e * .030), (.38, 2.32, e * .040), 'rubber', '#222222', .004); M.quad((0, .20, e * .0415), .74, .16, 'decal', 'hazard', (0, 0 if e > 0 else np.pi, 0), off=0.)
    M.b2((.415, 0, -.036), (.43, 2.4, .036), 'rubber', '#555555', 0); return M.bake(16, .3, None)
def superstructure(M, P):
    LV = [0, 3.4, 6.4, 9.4, 12.4, 15.4]; W = '#dfe2df'; XS = np.linspace(-14, 14, 9)
    for l, (y0, y1) in enumerate(zip(LV[:-1], LV[1:])):
        back = FZ - (0 if l < 4 else 1.2)
        for a, b in zip(XS[:-1], XS[1:]):
            if l == 0 and abs((a + b) / 2) < 3.5: q = (2.0, 3.5) if a >= 0 else (-3.5, -2.0); M.b2((q[0], y0, back - .3), (q[1], y1, back), 'panel', W, .008); M.b2((max(a, -2) if a < 0 else 0, 3.2, back - .3), (0 if a < 0 else 2, y1, back), 'panel', W, .008); continue
            M.b2((a + .008, y0 + .01, back - .3), (b - .008, y1 - .01, back), 'panel', W, .010)
        if l: # ledge walkway
            d = .95 if l < 4 else 2.2
            if l > 1: gwalk(M, -14.6, 14.6, back, FZ + .95, y0, W, '#c9cdca', 's', 1.75, .16); [M.strut((x, y0 - .75, back), (x, y0 - .1, FZ + .8), .05, .07, 'paint', '#c9cdca') for x in np.arange(-12.25, 13, 3.5)]
        if l: # windows
            for i, x in enumerate(np.arange(-12.7, 13, 1.695)):
                if (l == 1 and abs(x) < 2.6) or (l == 4 and abs(x) < 8.2): continue
                if (l == 2 and i in (3, 12)) or (l == 3 and i == 7): on(M, wtdoor(.75, 1.8, '#c9cdca', .08), (x, y0, back)); continue
                y = y0 + 1.72; M.b2((x - .46, y - .36, back), (x + .46, y + .36, back + .03), 'paint', '#c3c8c5', .012); k = int(rng.integers(4)); lit_ = rng.random() < .72
                M.quad((x, y, back + .032), .80, .60, 'sign', f'win{k}', off=0, tint='#ffffff') if lit_ else M.quad((x, y, back + .032), .80, .60, 'dglass', [0, 0, 1, 1], off=0); M.b2((x - .43, y + .33, back), (x + .43, y + .36, back + .10), 'paint', '#c3c8c5', 0)
                if rng.random() < .5: dec(M, (x + .1, y - .75, back), .8, .75, 'st_rust', 's', off=.012)
    # bridge level, set back, leaning glass band lit blue from inside
    y0 = 15.4; M.b2((-15.4, y0, -8.5), (15.4, y0 + 1.0, -5.8), 'panel', W, .02); M.b2((-15.6, y0 + 2.5, -8.8), (15.6, y0 + 2.9, -5.2), 'panel', W, .03); n = 18; w = 30.4 / n
    for i in range(n): x = -15.2 + w * (i + .5); M.quad((x, y0 + 1.75, -5.62), w - .12, 1.55, 'dglass', [0, 0, 1, 1], (.16, 0, 0)); M.strut((x - w / 2, y0 + .98, -5.80), (x - w / 2, y0 + 2.55, -5.45), .12, .10, 'panel', W); i % 3 == 1 and M.quad((x, y0 + 1.45, -5.56), .9, .5, 'sign', ['scr_radar', 'scr_chart', 'scr_helm'][i // 3 % 3], (.16, 0, 0))
    gwalk(M, -15.8, 15.8, -5.6, -3.4, 15.4, W, '#c9cdca', 's', 1.75, .2); [M.strut((x, 14.2, FZ), (x, 15.2, -3.5), .07, .1, 'paint', '#c9cdca') for x in np.arange(-14, 14.1, 3.5)]
    # roof: mast, funnels, domes, whips
    y = 18.3; M.truss((0, y, -8), (0, y + 7.5, -8), 1.1, 1.1, 6, 'paint', W, .09, .05); [M.b2((-2.6, y + h, -8.1), (2.6, y + h + .1, -7.9), 'paint', W, 0) for h in (3.6, 5.6)]; [M.sw((x, y + h + .22, -8), (.16, .2, .16), c) for x, h, c in ((-2.5, 3.6, 'red'), (2.5, 3.6, 'green'), (0, 7.5, 'white'), (-2.5, 5.6, 'white'))]
    for x in (-8.4, 8.4): M.b2((x - 1.7, y - .2, -13), (x + 1.7, y + 7.6, -9.6), 'panel', '#27465e', .25, seg=2); M.b2((x - 1.72, y + 5.6, -13.02), (x + 1.72, y + 6.5, -9.58), 'panel', '#d2a63a', .25, seg=2); M.quad((x, y + 3.6, -9.59), 2.6, 2.6, 'decal', 'emblemw', off=.01); [M.cyl((x + q, y + 7.5, -11 - .4 * q), (x + q, y + 8.7, -11.2 - .4 * q), .28, 12, 'steel', '#5b554e') for q in (-.8, 0, .8)]
    for x in (-4.4, 4.8): M.cyl((x, y - .1, -7), (x, y + .5, -7), .3, 12, 'paint', W); M.lathe([(.5, 0), (.72, .35), (.70, .85), (.42, 1.25), (.001, 1.4)], 16, 'paint', '#e6e8e6', (x, y + .45, -7), capb=False)
    for x in (-13, -11.4, 11, 12.6): M.cyl((x, y - .1, -7.5), (x * 1.01, y + 4.4, -7.7), .025, 5, 'paint', W, r2=.01)
    M.rail([(-15.2, 18.3, -5.4), (15.2, 18.3, -5.4)], 1.0, 1.9, W, seg=5)
    # name board
    M.b2((-7.9, 12.9, FZ + .78), (7.9, 14.95, FZ + .86), 'panel', '#eceeec', .02); M.quad((0, 14.12, FZ + .86), 13.6, 1.25, 'decal', 'shipname', off=.012); M.quad((0, 13.25, FZ + .86), 5.4, .43, 'decal', 'shipport', off=.012); [M.strut((x, 14.6, FZ + .78), (x, 13.4, FZ - 1.2), .06, .06, 'paint', W) for x in (-7, -3.5, 0, 3.5, 7)]
    # ground level: lift portal, canopy, doors, pipes, fire station
    for s in (-1, 1): M.b2((s * 1.9, 0, FZ - .28), (s * 2.12, 3.2, FZ + .045), 'paint', YE, .012); dec(M, (s * 2.01, 1.6, FZ + .046), 3.0, .16, 'hazard', 's', P2, off=.002); M.b2((s * 1.62, 0, -4.62), (s * 1.92, 3.2, -4.4), 'panel', '#59646c', 0)
    M.b2((-2.12, 3.0, FZ - .28), (2.12, 3.24, FZ + .045), 'paint', YE, .012); M.b2((-2.6, 3.62, FZ), (2.6, 3.72, FZ + 1.3), 'panel', W, .02); [M.strut((x, 4.6, FZ), (x, 3.72, FZ + 1.2), .04, .04, 'steel') for x in (-2.4, 2.4)]; lit(M, (0, 3.43, FZ + .06), 1.75, .36, 'cargolift') if 0 else lit(M, (0, 4.18, FZ + .08), 3.0, .80, 'cargolift')
    M.b2((-1.62, 3.0, -4.62), (1.62, 3.3, -4.4), 'panel', '#59646c', 0)
    for x in (-8.6, 8.6): on(M, wtdoor(.85, 1.9, '#b9c4c4', win='win1'), (x, 0, FZ)); dec(M, (x + .9, 1.75, FZ), .3, .375, 's_noent' if x < 0 else 's_head'); M.b2((x - .7, 2.45, FZ), (x + .7, 2.52, FZ + .5), 'panel', W, .01)
    for x in (-11.4, -5.6, 5.4, 11.9): on(M, porthole(.2, 'win1', '#c9cdca', 'paint'), (x, 1.75, FZ))
    for i, (y, t, r) in enumerate(((2.72, GN, .055), (2.88, '#2f62a0', .04), (3.0, GR, .03))):
        for s in (-1, 1): pipe(M, [(s * 13.9, y, FZ + .10), (s * 3.0, y, FZ + .10), (s * 3.0, 6.1, FZ + .10)] if i < 2 else [(s * 13.9, y, FZ + .10), (s * 2.7, y, FZ + .10), (s * 2.7, 6.1, FZ + .10)], r, t, clip=2.2)
    P('deck', 'lifering', -6.9, 1.45, FZ); P('deck', 'lifering', 6.9, 1.45, FZ); P('deck', 'extinguisher', -3.1, 0, FZ); P('deck', 'extinguisher', 3.2, 0, FZ); P('deck', 'camera', 2.55, 3.3, FZ); P('deck', 'camera', -12.8, 4.9, FZ)
    dec(M, (-4.6, 1.62, FZ), .32, .40, 's_head'); dec(M, (4.3, 1.62, FZ), .32, .40, 's_noent'); dec(M, (-10.2, 2.0, FZ), 1.5, .42, 'p_deckA'); dec(M, (10.4, 2.0, FZ), 1.3, .42, 'p_aft', tint='#3f6a9a')
    for x in (-13, -9.8, -7.4, 5.9, 7.2, 10, 13.1): dec(M, (x, 2.0 + .4 * rng.random(), FZ), 1.2 + rng.random(), 1.7, 'st_rust' if rng.random() < .7 else 'st_grime', off=.014)
    for l in (3.4, 6.4, 9.4): [dec(M, (x, l - .75, FZ), 1.6, 1.3, 'st_rust', off=.016) for x in rng.uniform(-13, 13, 5)]
    # zigzag stairs between the ledges at both ends
    for s in (-1, 1):
        for y0 in (6.4, 9.4):
            a, b = (s * 13.6, y0, FZ + .62), (s * 10.2, y0 + 3, FZ + .62)
            for z in (-.28, .28): M.strut((a[0], a[1], a[2] + z), (b[0], b[1], b[2] + z), .03, .18, 'paint', '#c9cdca'); M.cyl((a[0], a[1] + .95, a[2] + z), (b[0], b[1] + .95, b[2] + z), .018, 5, 'paint', '#c9cdca')
            for i in range(1, 12): t = i / 12; M.box((a[0] + (b[0] - a[0]) * t, a[1] + 3 * t, a[2]), (.24, .025, .54), 'steel', '#aab0b2', 0)
def lifeboat(M, s):
    H = Mesh('h'); L = 7.4; n = 13; rg = [];
    for i, t in enumerate(np.linspace(-1, 1, n)):
        k = (1 - abs(t) ** 3.2) ** .55 if abs(t) < 1 else .04; w, zb, zt = 1.28 * k + .03, -.95 * k ** .7 + .22 * t * t, 1.30 * (1 - .55 * abs(t) ** 4) * (.4 + .6 * k); rg.append([(w * np.cos(a) if a < np.pi else w * np.cos(a) , (zt if np.sin(a) > 0 else -zb) * np.sin(a), t * L / 2) for a in np.arange(14) * 2 * np.pi / 14 + .11])
    V = [p for r in rg for p in r]; m = 14; F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)]; H.add(V, F, 'paint', '#d2601c', ang=60); H.b2((-1.36, -.06, -3.3), (1.36, .07, 3.3), 'rubber', '#5a5f66', .05); H.b2((-.55, 1.05, 1.0), (.55, 1.75, 2.3), 'paint', '#d2601c', .12, seg=2); [H.b2((x * .56 - .01, 1.35, 1.2), (x * .56 + .01, 1.62, 2.1), 'dglass', b=0) for x in (-1, 1)]; H.b2((-.42, 1.38, .985), (.42, 1.64, 1.0), 'dglass', b=0)
    for x in (-1, 1): [H.b2((x * 1.13 - .02, .42, z - .22), (x * 1.13 + .02, .68, z + .22), 'dglass', b=0) for z in (-1.6, -.6, .4)]; H.quad((x * 1.375, 0, 0), 3.4, .10, 'decal', 'hazardr', (0, x * P2, 0))
    cx = s * 15.7; on(M, H, (cx, 5.3, 1.6))
    for z in (-1.0, 4.2): M.tube(fillet([(s * 14.15, .0, z), (s * 14.15, 6.6, z), (s * 15.0, 8.2, z), (s * 16.4, 8.4, z)], 1.4, 6), .13, 8, 'paint', '#dfe2df'); M.cyl((s * 15.9, 8.35, z), (s * 15.7, 6.5, z), .02, 5, 'steel'); M.box((s * 15.7, 6.5, z), (.22, .3, .22), 'paint', YE, .03); M.box((s * 14.15, .5, z), (.10, 1.0, .5), 'paint', '#dfe2df', .02)
def crane(M, b):
    x, z = b['x'], b['z']; T = '#d9a326'; M.b2((x - 1.2, 0, z - 1.2), (x + 1.2, 11, z + 1.2), 'panel', T, .07, seg=2); M.b2((x - 1.245, 0, z - 1.245), (x + 1.245, .10, z + 1.245), 'paint', OX, .02)
    for y in (3.6, 7.3): M.b2((x - 1.24, y, z - 1.24), (x + 1.24, y + .10, z + 1.24), 'panel', T, .02)
    on(M, wtdoor(.8, 1.8, '#c79420'), (x, 0, z + 1.2)); M.ladder(x - .8, z + 1.27, 2.5, 10.9, 0, '#dfe2df', True); dec(M, (x + .75, 2.6, z + 1.2), .3, .375, 's_head'); dec(M, (x, 5.2, z + 1.2), 1.9, .5, 'p_swl'); M.quad((x - 1.2, 1.2, z), 2.2, .18, 'decal', 'hazard', (0, -P2, 0), off=.006); M.quad((x, 1.2, z - 1.2), 2.2, .18, 'decal', 'hazard', (0, np.pi, 0), off=.006); [dec(M, (x - .6 + i * .8, 2.6, z - 1.2), 1.0, 2.0, 'st_rust', 'n', off=.01) for i in range(2)]; [M.quad((x - 1.2, 9.4 - i * 3.4, z + .3 - i * .5), 1.1, 1.9, 'decal', 'st_rust', (0, -P2, 0), off=.01) for i in range(2)]
    M.b2((x - 1.15, 3.1, z - 1.24), (x - .75, 3.5, z - 1.0), 'paint', DK, .02)
    M.lathe([(1.5, 11), (1.5, 11.25), (1.35, 11.3), (1.35, 11.6), (1.6, 11.65), (1.6, 11.8)], 24, 'paint', '#5b6062', (x, 0, z)); gwalk(M, x - 2.2, x + 2.2, z - 2.1, z + 2.1, 11.0, '#dfe2df', '#8b9196', 'nsew', 1.4)
    M.b2((x - 1.35, 11.8, z - 2.4), (x + 1.35, 14.4, z + 1.5), 'panel', T, .10, seg=2); M.b2((x - 1.37, 12.6, z + .2), (x - 1.33, 13.5, z + 1.2), 'dglass', b=0); M.b2((x + .2, 12.4, z + 1.49), (x + 1.2, 13.7, z + 1.52), 'dglass', b=0); M.quad((x - .55, 13.0, z + 1.5), 1.1, 1.1, 'decal', 'emblem', off=.012)
    a, e = np.array((x, 12.4, z + 1.6)), np.array((1.6, 17.6, 33.5)); M.truss(a, e, 1.1, 1.0, 15, 'paint', T, .10, .05); top = np.array((x, 17.4, z - .8)); [M.strut((x + s * .7, 14.3, z - 1.8 + 1.2 * k), top, .12, .12, 'paint', T) for s in (-1, 1) for k in (0, 2)]
    for s in (-.3, .3): M.cyl(top + (s, 0, 0), e + (s, .4, 0), .022, 5, 'steel')
    M.box(e + (0, .1, .3), (1.2, .7, .9), 'paint', T, .05); return e
def build(P):
    M = Mesh('w_deck'); D = Mesh('w_super')
    # ---- bulwark: plate, cap rail, frames, freeing ports, pipes
    T, C = '#cfd3d0', '#b9bfbc'
    for s in (-1, 1):
        for z0 in np.arange(-8.5, 62.4, 3.55): M.b2((s * 14.13, 0, z0 + .005), (s * 14.21, 1.06, z0 + 3.545), 'paint', T, 0); M.extrude([(-.12, 0), (.0, 0), (.0, 1.03), (-.05, 1.03)], .035, 'paint', C, (s * 14.13, 0, z0 + 1.7), (0, 0 if s > 0 else np.pi, 0)); M.extrude([(-.12, 0), (.0, 0), (.0, 1.03), (-.05, 1.03)], .035, 'paint', C, (s * 14.13, 0, z0 + 3.5), (0, 0 if s > 0 else np.pi, 0)); M.b2((s * 14.10, .05, z0 + .7), (s * 14.135, .30, z0 + 1.45), 'rubber', '#161a1c', 0); M.quad((s * 14.128, .55, z0 + 1.0), 1.4, .95, 'decal', 'st_rust', (0, -s * P2, 0), off=.004)
        M.b2((s * 14.0, 1.055, -8.5), (s * 14.26, 1.10, 62.45), 'paint', C, .012); M.b2((s * 14.0, 0, -8.5), (s * 14.16, .05, 62.4), 'paint', OX, 0); pipe(M, [(s * 14.02, .42, -4), (s * 14.02, .42, 61)], .04, RE, clip=3.55); pipe(M, [(s * 14.04, .60, -4), (s * 14.04, .60, 61)], .025, GR, clip=3.55)
        for z in np.arange(-2, 62, 10.5): M.cyl((s * 14.13, 1.1, z), (s * 14.13, 2.35, z), .03, 6, 'paint', C); M.box((s * 14.08, 2.4, z), (.3, .10, .16), 'paint', DK, .01); M.sw((s * 14.0, 2.34, z), (.16, .02, .10), 'warm')
        M.cyl((s * 14.13, 2.22, -4), (s * 14.13, 2.22, 62), .009, 4, 'steel', capb=False, capt=False)
    M.b2((-14.2, 0, 62.32), (14.2, 1.06, 62.42), 'paint', T, 0); M.b2((-14.26, 1.055, 62.2), (14.26, 1.10, 62.46), 'paint', C, .012); [M.extrude([(-.12, 0), (.0, 0), (.0, 1.03), (-.05, 1.03)], .035, 'paint', C, (x, 0, 62.32), (0, -P2, 0)) for x in np.arange(-13, 14, 1.9)]
    for s, z in ((1, 49), (1, 14), (-1, 31), (-1, 12), (1, 32), (-1, 50)): P('deck', 'lifering', s * 14.0, .60, z, -s * P2)
    # ladder head where she climbed aboard: grapples and rope ladder over the rail
    for x in (-.24, .24): M.tube([(11 + x, 1.13, 62.6), (11 + x, 1.15, 62.3), (11 + x, 1.0, 62.16), (11 + x, .88, 62.15)], .018, 6, 'steel', '#dddddd'); M.tube([(11 + x, 1.13, 62.6), (11 + x, -2, 62.75)], .014, 5, 'rubber', '#c96a22')
    [M.cyl((10.76, y, 62.62 + .02 * abs(y)), (11.24, y, 62.62 + .02 * abs(y)), .016, 5, 'rubber', '#c96a22') for y in np.arange(-1.6, 1, .32)]
    # stern light mast, jack staff, aft lights
    for L_ in LAYOUT['lights']:
        if L_['zone'] == 'deck' and L_['type'] == 'flood' and abs(L_['p'][0]) > 11.5 and L_['p'][2] > 40: x, y, z = L_['p']; s = np.sign(x); M.cyl((s * 14.12, 0, z), (s * 14.12, y + .5, z), .10, 10, 'paint', T, r2=.07); M.strut((s * 14.12, y + .3, z), (x, y + .12, z), .07, .07, 'paint', T); M.strut((s * 14.12, y - .6, z), (x + s * .5, y + .1, z), .04, .04, 'paint', T); M.b2((s * 14.0, .9, z - .14), (s * 14.13, 1.4, z + .14), 'paint', GR, .01)
    M.cyl((0, 1.1, 62.35), (0, 5.2, 63.2), .035, 8, 'paint', T, r2=.02); M.sw((0, 1.35, 62.32), (.14, .2, .10), 'white')
    # ---- lashing bridges
    for z in (36, 18):
        F, Y_ = '#c8641c', '#c9971f'
        for x in (-13.2, -4.8, 4.8, 13.2):
            M.b2((x - .22, .0, z - .35), (x + .22, 5.4, z - .27), 'paint', F, .008); M.b2((x - .22, .0, z + .27), (x + .22, 5.4, z + .35), 'paint', F, .008); M.b2((x - .05, 0, z - .28), (x + .05, 5.4, z + .28), 'paint', F, 0); M.b2((x - .25, 0, z - .38), (x + .25, .06, z + .38), 'paint', F, .008)
            for y in (1.2, 2.7, 4.1): M.b2((x - .20, y, z - .28), (x + .20, y + .03, z + .28), 'paint', F, 0)
            for e in (-1, 1): dec(M, (x, .75, z + e * .35), 1.1, .24, 'hazard', 's' if e > 0 else 'n', P2, off=.004)
        for e in (-1, 1): M.b2((-13.7, 5.05, z + e * .30 - .05), (13.7, 5.42, z + e * .30 + .05), 'paint', F, .008)
        for x, s in ((-13.2, 1), (-4.8, -1), (-4.8, 1), (4.8, -1), (4.8, 1), (13.2, -1)): M.strut((x + s * .2, 3.9, z), (x + s * 1.3, 5.1, z), .12, .12, 'paint', F)
        gwalk(M, -13.7, 13.7, z - .62, z + .62, 5.52, Y_, F, 'ns', 1.7)
        for x in (-13.5, -5.4, 5.4, 13.5): M.b2((x - .11, 5.5, z - .18), (x + .11, 9.6, z + .18), 'paint', F, .008)
        for a, b in ((-13.5, -5.4), (5.4, 13.5)): gwalk(M, a, b, z - .5, z + .5, 8.1, Y_, F, 'ns', 1.7); M.b2((a, 9.42, z - .08), (b, 9.6, z + .08), 'paint', F, 0); M.strut((a + .1, 5.6, z), (b - .1, 7.95, z), .07, .07, 'paint', F); M.strut((b - .1, 5.6, z), (a + .1, 7.95, z), .07, .07, 'paint', F)
        M.ladder(-12.6, z + .42, .3, 6.5, 0, Y_); M.ladder(12.6, z - .42, .3, 6.5, np.pi, Y_)
        for x in np.arange(-12, 12.5, .75):  # rods racked on the rail
            if rng.random() < .7: M.cyl((x, 5.6, z + .66), (x + rng.normal(0, .03), 6.75, z + .70), .014, 5, 'steel', '#cfcac2')
        lit(M, (-8.9, 4.72, z + .36), 1.15, .30, 'hold3') if 0 else None; M.b2((-9.9, 4.42, z + .32), (-7.9, 5.02, z + .36), 'paint', NV, .008); dec(M, (-8.9, 4.72, z + .36), 1.7, .49, 'p_bay22' if z > 30 else 'p_bay26'); M.b2((7.9, 4.42, z + .32), (9.9, 5.02, z + .36), 'paint', NV, .008); dec(M, (8.9, 4.72, z + .36), 1.7, .49, 'p_bay22' if z > 30 else 'p_bay26')
        pipe(M, [(-13.6, 4.9, z - .45), (13.6, 4.9, z - .45)], .035, RE, clip=2.5); pipe(M, [(-13.6, 4.82, z + .2), (13.6, 4.82, z + .2)], .02, DK, clip=2.5); P('deck', 'extinguisher', -4.8, .25, z + .36) if z < 20 else P('deck', 'extinguisher', 4.8, .25, z + .36)
    # ---- lashing crosses on the container ends
    for zc, xs in ((45, (-9.1, -6.5, 1.3, 3.9, 6.5)), (27, (-3.9, -1.3, 1.3, 9.1))):
        for x in xs:
            for e in (-1, 1):
                z = zc + e * 6.15
                for k in (-1, 1): M.cyl((x + k * 1.05, .06, z), (x - k * .98, 2.62, z + e * .02), .013, 5, 'steel', '#d6d0c6'); q = np.array((x + k * 1.05, .06, z)); d = np.array((x - k * .98, 2.62, z)) - q; d /= np.linalg.norm(d); M.cyl(q + d * .15, q + d * .75, .027, 7, 'paint', YE); M.box((x + k * 1.05, .03, z), (.14, .06, .10), 'steel', '#aaaaaa', .006)
    # ---- crane, lifeboats, deck gear
    tip = crane(D, next(b for b in LAYOUT['boxes'] if b['kind'] == 'craneBase')); [lifeboat(D, s) for s in (-1, 1)]; superstructure(D, P)
    for x, z in ((-9.6, 12.6), (-3, 6.6), (7.9, 8)): pass
    for x, z in [(-12.6, 57), (12.7, 52), (-11.4, 34.6), (0, 38), (11.6, 30), (-10.8, 16), (1.6, 7.4), (12.6, 12), (-4, 1.6), (6.6, .4)]: M.lathe([(.16, 0), (.15, .012), (.10, .014)], 14, 'steel', '#8f8f8f', (x, 0, z)); M.tube([(x - .06, .012, z), (x - .06, .04, z + .05), (x + .06, .04, z + .05), (x + .06, .012, z)], .009, 5, 'steel')
    # painted deck: walkway edges, keep clear boxes, arrows
    G = lambda x, z, w, h, c, roll=0, t='#ffffff': dec(M, (x, .002, z), w, h, c, 'u', roll, off=.003, tint=t)
    Yl = lambda x0, z0, x1, z1, w=.11: M.add([(x0 - (w / 2 if x0 == x1 else 0), .005, z0 - (w / 2 if z0 == z1 else 0)), (x0 - (w / 2 if x0 == x1 else 0), .005, z1 + (w / 2 if z0 == z1 else 0)), (x1 + (w / 2 if x0 == x1 else 0), .005, z1 + (w / 2 if z0 == z1 else 0)), (x1 + (w / 2 if x0 == x1 else 0), .005, z0 - (w / 2 if z0 == z1 else 0))], [[0, 1, 2, 3]], 'decal', '#ffffff', uv=(lambda r: [[(r[0], r[3]), (r[0], r[1]), (r[2], r[1]), (r[2], r[3])]])((lambda q: (q[0] + .03, q[1] + (q[3] - q[1]) * .44, q[0] + .045, q[1] + (q[3] - q[1]) * .56))(LL.ATLAS['decals']['arrow'])), ao=1.)
    for x in (-13.3, 13.3): [Yl(x - np.sign(x) * o, z0, x - np.sign(x) * o, z0 + 3.4) for z0 in np.arange(-3, 60, 4.2) for o in (1.55,)]
    for z in (52.4, 16.2, 2.6): G(-2.2 if z > 40 else 1.4, z, .55, .92, 'arrow')
    G(0, -2.6, 1.5, .66, 'p_lift'); G(0, -1.2, 3.6, .30, 'hazard'); [G(s * 1.65, -2.6, 2.5, .30, 'hazard', P2) for s in (-1, 1)]; G(-1.2, 34.5, 3.2, .56, 'p_keep'); G(-6.4, 14.4, 3.4, .60, 'p_keep'); G(-5.6, 58.8, 1.8, 1.0, 'p_aft'); G(10.8, 7.6, 2.6, .46, 'p_keep')
    for x, z, s in ((-3, 55.5, 1.6), (9.6, 35.4, 1.3), (-7, 16.6, 1.9), (2.4, 1.2, 1.2), (6.4, 21, 1.5), (-12, 28, 1.7)): G(x, z, s, s, 'oil', x)
    occ = [b for b in boxes(z=(-9, 63)) if b['y'] < 13 and not b['kind'].startswith(('super', 'bulw', 'lashP', 'craneB', 'lift'))]; bakez(M, occ, 20, 1.3); bakez(D, [], 20, 1.3); return [M, D, cab(), leaf()], [round(float(v), 2) for v in tip]
if __name__ == '__main__':
    P = Place(); S, tip = build(P); P['craneTip'] = tip; write_glb(os.path.join(MODELS, 'ship_deck.glb.bin'), S); json.dump(P, open(os.path.join(MODELS, 'ship_deck.json'), 'w'), separators=(',', ':'))
