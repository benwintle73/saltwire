# Crew deck: panelled corridors, six lived-in cabins, mess hall, galley, lounge. Walls are generated from the layout boxes.
from ship_lib import *
H = 2.7; WC, WD = '#f0ead9', '#86ada2'; CAB = ['#dfe8e2', '#ecdfc4', '#d6e0ea']
def panel_wall(M, b, hd=None):  # one layout wall box -> plated wall, both sides
    x, z, hx, hz, y0, y1 = b['x'], b['z'], b['hx'], b['hz'], b['y'] - b['hy'], b['y'] + b['hy']; al = 'z' if hz > hx else 'x'; L, t = (hz, hx) if al == 'z' else (hx, hz); c = z if al == 'z' else x; n = max(1, round(2 * L / 1.2))
    B = lambda a0, a1, ya, yb, d0, d1, mat, tint, bv=0: M.b2(*(((x + d0, ya, a0), (x + d1, yb, a1)) if al == 'z' else ((a0, ya, z + d0), (a1, yb, z + d1))), mat, tint, bv)
    lint = y0 > .1
    for i in range(n):
        a0, a1 = c - L + 2 * L * i / n, c - L + 2 * L * (i + 1) / n
        if lint: B(a0, a1, y0, y1, -t, t, 'panel', WC, .005); continue
        for s in (-1, 1):
            pos = x + s * t if al == 'z' else z + s * t; cabin = abs(x) > 7.5 and not (al == 'z' and s * np.sign(x) < 0 and abs(x) < 8); up = CAB[int(abs(z) // 6 + (x > 0)) % 3] if cabin and -159 < z < -141 else WC
            B(a0 + .004, a1 - .004, .10, .95, *sorted((0, s * t)), 'panel', WD if not cabin else up, .006); B(a0 + .004, a1 - .004, 1.0, y1, *sorted((0, s * t)), 'panel', up, .006)
    if not lint: B(c - L, c + L, 0, .11, -t - .012, t + .012, 'rubber', '#3a3f42', .004); B(c - L, c + L, .94, 1.01, -t - .008, t + .008, 'wood', '#8a5a34', .004)
def rail(M, x, z0, z1, s):  # storm rail on a wall facing s along x
    M.cyl((x + s * .06, .98, z0), (x + s * .06, .98, z1), .018, 7, 'steel', '#e8e4da'); [M.box((x + s * .03, .98, z), (.06, .03, .03), 'steel', '#cccccc', 0) for z in np.arange(z0 + .2, z1, 1.1)]
def frame(M, x, z, w, al, h=2.14, card=None, face=1):  # door frame trim round an opening
    t = .10
    for s in (-1, 1): M.b2(*(((x - t, 0, z + s * w), (x + t, h, z + s * (w + .07))) if al == 'z' else ((x + s * w, 0, z - t), (x + s * (w + .07), h, z + t))), 'steel', '#c9cdcc', .006)
    M.b2(*(((x - t, h, z - w - .07), (x + t, h + .07, z + w + .07)) if al == 'z' else ((x - w - .07, h, z - t), (x + w + .07, h + .07, z + t))), 'steel', '#c9cdcc', .006); M.b2(*(((x - t, 0, z - w), (x + t, .014, z + w)) if al == 'z' else ((x - w, 0, z - t), (x + w, .014, z + t))), 'steel', '#b9b9b4', .004)
def build(P):
    M, D = Mesh('w_crew'), Mesh('w_crewfit')
    for b in boxes('crewWall'): panel_wall(M, b)
    # ceiling: tiles on a visible grid, vents, sprinklers, cable tray in corridors
    M.quad((0, H, -151), 28, 30.2, 'panel', [0, 0, 23, 25], (P2, 0, 0), tint='#f4f3ec')
    for x in np.arange(-13.2, 13.3, 1.2): M.b2((x - .012, H - .008, -166), (x + .012, H, -136), 'panel', '#bdbdb4', 0)
    for z in np.arange(-165.4, -136, 1.2): M.b2((-13.8, H - .008, z - .012), (13.8, H, z + .012), 'panel', '#bdbdb4', 0)
    for s in (-1, 1):
        x = s * 5.35; M.b2((x - .16, 2.52, -159), (x + .16, 2.54, -141), 'steel', '#9a9a96', 0); [M.cyl((x - .12 + .06 * i, 2.565, -159), (x - .12 + .06 * i, 2.565, -141), .02, 5, 'rubber', c, capb=False, capt=False) for i, c in enumerate(('#666666', '#a05a2a', '#777777', '#3f6a8a'))]; [M.cyl((x, 2.53, z), (x, 2.7, z), .01, 4, 'steel') for z in np.arange(-158, -141, 2.2)]
        pipe(M, [(s * 7.12, 2.58, -159.5), (s * 7.12, 2.58, -136.4)], .035, RE, clip=2.4); pipe(M, [(s * 7.02, 2.60, -159.5), (s * 7.02, 2.60, -136.4)], .022, '#3f6a8a', clip=2.4)
        for z in np.arange(-158, -137, 4.2): M.cyl((s * 7.12, 2.58, z), (s * 7.12, 2.46, z), .016, 6, 'steel', '#d9b84a'); M.lathe([(.001, 0), (.035, .004), (.035, .01), (.001, .012)], 8, 'steel', '#d9b84a', (s * 7.12, 2.45, z))
        for z in (-148.6, -157.2, -139.6): M.b2((s * 6.1 - .28, H - .03, z - .28), (s * 6.1 + .28, H - .004, z + .28), 'paint', '#cfcfc8', .006); [M.box((s * 6.1, H - .034, z - .2 + k * .1), (.48, .012, .03), 'paint', '#555555', 0) for k in range(5)]
        rail(D, s * 4.88, -157.5, -151.4, s); rail(D, s * 4.88, -148.6, -142.6, s); [rail(D, s * 7.32, a, b, -s) for a, b in ((-155.5, -151.0), (-149.2, -145.0))]
        # wayfinding stripe and corridor signs
        for z in (-154.4, -145.6): M.quad((s * 4.882, 1.36, z), 6.2, .07, 'sign' if 0 else 'decal', 'hazard', (0, s * P2, 0), tint='#5a8f86', off=0) if 0 else None
        for z, w, c in ((-153.2, .55, 'plan'), (-147.4, .55, 's_fire')): dec(D, (s * 7.32, 1.62, z), .72 if c == 'plan' else .30, .50 if c == 'plan' else .375, c, 'w' if s > 0 else 'e')
    lit(D, (0, 2.42, -142.30), 1.15, .36, 'mess'); lit(D, (0, 2.42, -157.70), 1.15, .36, 'mess', 'n')
    for s, f in ((-1, 'e'), (1, 'w')): lit(D, (s * 4.9, 2.42, -150), 1.0, .32, 'mess', 'w' if s < 0 else 'e')
    lit(D, (0, 2.66 if 0 else 2.62, -165.80), 1.7, .30, 'bridge') if 0 else None
    # openings
    for s in (-1, 1): [frame(D, s * 7.4, z, .7, 'z') for z in (-144.1, -150.1, -156.3)]; frame(D, s * 4.8, -150, 1.2, 'z')
    for z in (-142.4, -157.6): frame(D, 0, z, 1.2, 'x')
    # lift surround
    F = -136
    M.b2((-1.95, 0, F - .02), (-.86, 2.7, F + .3), 'panel', WC, 0) if 0 else None
    for s in (-1, 1): D.b2((s * .86, 0, F - .045), (s * 1.0, 2.5, F + .2), 'steel', '#d2d6d6', .008); M.b2((s * 1.0, 0, F + .0), (s * 1.95, H, F + .1), 'panel', WD, .006)
    D.b2((-1.0, 2.4, F - .045), (1.0, 2.55, F + .2), 'steel', '#d2d6d6', .008); M.b2((-1.95, 2.5, F + .02), (1.95, H, F + .1), 'panel', WC, 0); lit(D, (0, 2.62, F - .05), .60, .15, 'crewlift', 'n'); D.b2((1.12, 1.0, F - .02), (1.28, 1.4, F + .01), 'steel', '#e6e6e6', .008); D.sw((1.2, 1.26, F - .024), (.05, .05, .012), 'cyan'); D.sw((1.2, 1.14, F - .024), (.05, .05, .012), 'white')
    # south lobby: notice board, muster sign, boots, umbrella of coats, vending machine
    D.b2((-5.4, 1.0, F - .19), (-3.4, 2.1, F - .15), 'wood', '#9a7a4a', .006); D.quad((-4.4, 1.55, F - .195), 1.9, 1.0, 'decal', 'board', (0, np.pi, 0), off=.002); lit(D, (3.0, 1.9, F - .19), .8, .6, 'muster', 'n'); lit(D, (4.6, 1.9, F - .19), 1.3, .8, 'duty', 'n'); dec(D, (-2.5, 1.7, F - .15), .3, .375, 's_first', 'n')
    D.b2((12.0, 0, -138.2), (13.72, 1.9, -137.2 + .9), 'paint', '#27465e', .02) if 0 else None
    for i in range(5): x = -13.2 + i * .42; D.b2((x - .02, 1.55, F - .22), (x + .02, 1.6, F - .15), 'steel', '#cccccc', 0); D.lathe([(.05, 0), (.15, -.08), (.19, -.5), (.23, -1.0), (.18, -1.02)], 9, 'tarp', ['#c4561c', '#c9971f', '#c4561c', '#33454f', '#c9971f'][i], (x, 1.56, F - .30), capb=False) if i != 2 else None
    P('crew', 'extinguisher', -1.55, 0, -136.04, np.pi); P('crew', 'extinguisher', 4.88, 0, -158, P2); P('crew', 'extinguisher', -7.32, 0, -158.7, P2); P('crew', 'camera', 6.4, 2.45, F - .16, np.pi)
    D.b2((13.0, 0, -141), (13.72, 2.05, -139.9), 'paint', '#1d3b52', .02); D.quad((12.995, 1.12, -140.45), .98, 1.75, 'sign', 'vend', (0, -P2, 0), off=.002)
    # galley corner behind counter G / lobby counter: shelf with coffee
    # cabins
    for s in (-1, 1):
        for i, z in enumerate((-144, -150, -156)):
            k = i + (3 if s > 0 else 0); xw = s * 13.74; f = 'w' if s > 0 else 'e'; Y = -s * P2
            on(D, porthole(.24, 'dawn'), (xw, 1.62, z + 1.4), Y)
            for q in (-1, 1): D.lathe([(.06, 0), (.10, -.02), (.12, -.62), (.02, -.63)], 7, 'tarp', ['#7a4a3a', '#3f5a6a', '#6a6a4a'][k % 3], (xw - s * .10, 1.98, z + 1.4 + q * .44), capb=False)
            D.cyl((xw - s * .10, 1.98, z + .8), (xw - s * .10, 1.98, z + 2.0), .012, 6, 'steel')
            # shelf with books, posters, coat, rug, name plate, wash basin with mirror
            D.b2((s * 10.2 - .5, 1.62, z + 2.68), (s * 10.2 + .5, 1.65, z + 2.92), 'wood', '#8a5a34', .004); D.quad((s * 10.2 - .1, 1.75, z + 2.80), .7, .20, 'decal', 'books', (0, np.pi, 0), off=0); D.b2((s * 10.2 - .45, 1.65, z + 2.805), (s * 10.2 + .25, 1.85, z + 2.90), 'paint', '#3a3f45', 0); D.b2((s * 10.2 - .5, 1.65, z + 2.69), (s * 10.2 + .5, 1.67, z + 2.70), 'steel', '#cccccc', 0)
            dec(D, (s * 10.9, 1.62, z - 2.92 + 0), .62, .86, f'po{k % 4}', 's'); dec(D, (s * 11.9, 1.7, z + 2.92), .58, .80, f'po{(k + 2) % 4}', 'n', .03 * (k - 2)); dec(D, (s * 10.4, .003, z + .3), 1.9, 1.25, 'rug', 'u', tint=['#ffffff', '#b8c8e0', '#e0c8a8'][k % 3])
            cx = s * 8.05; D.b2((cx - .22, .78, z + 2.42), (cx + .22, .9, z + 2.92), 'paint', '#e6e8e6', .04); D.b2((cx - .15, .84, z + 2.48), (cx + .15, .905, z + 2.80), 'steel', '#eeeeee', .02); D.tube([(cx, .9, z + 2.86), (cx, 1.08, z + 2.86), (cx, 1.1, z + 2.74), (cx, 1.04, z + 2.70)], .012, 6, 'steel'); D.b2((cx - .21, 1.3, z + 2.905), (cx + .21, 1.85, z + 2.92), 'dglass', '#ffffff', 0); D.sw((cx, 1.92, z + 2.90), (.40, .04, .03), 'warm'); D.cyl((cx, .78, z + 2.75), (cx, .1, z + 2.85), .03, 7, 'steel')
            D.b2((s * 7.31 - .008, 1.45, z - .1 - .9), (s * 7.31 + .008, 1.62, z - .1 - .6), 'steel', '#e6e6e6', .003); dec(D, (s * 7.30, 1.535, z - .1 - .75 - (.2 if i == 2 else 0)), .28, .17, f'door{k}', 'e' if s < 0 else 'w'); D.b2((s * 9.6 - .02, 1.7, z + 2.86), (s * 9.6 + .02, 1.74, z + 2.92), 'steel', '#cccccc', 0)
            if k % 2: D.lathe([(.04, 0), (.13, -.08), (.17, -.5), (.20, -.82), (.16, -.84)], 9, 'tarp', ['#33454f', '#c4561c', '#4a5a3a'][i], (s * 9.55, 1.7, z + 2.80), capb=False)
            else: D.b2((s * 9.4 - .32, .0, z - 2.75), (s * 9.4 + .32, .30, z - 2.35), 'tarp', '#4a5a3a', .1, seg=2) if 0 else None
            # open cabin door folded back flat against the inside wall
            zc = z - .1 - (.2 if i == 2 else 0); D.b2((s * 7.50, .03, zc - 1.42 - 0), (s * 7.545, 2.1, zc - .74), 'panel', '#b4553a', .008) if i != 2 else D.b2((s * 7.50, .03, zc + .74), (s * 7.545, 2.1, zc + 1.42), 'panel', '#b4553a', .008); q = zc - .82 if i != 2 else zc + .82; D.cyl((s * 7.55, 1.02, q - (.02)), (s * 7.55, 1.02, q + .02), .03, 8, 'steel') ; D.box((s * 7.575, 1.02, q - (.05 if i != 2 else -.05)), (.02, .025, .12), 'steel', '#dddddd', .004)
    # ---- mess hall
    W_ = lambda x, y, z, w, h, c, f, **k: dec(D, (x, y, z), w, h, c, f, **k)
    lit(D, (-4.70, 1.72, -154.0), 1.9, 1.07, 'tv', 'e', d=.06); D.b2((-4.74, 1.0, -156.9), (-4.64, 2.0, -156.0), 'wood', '#9a7a4a', .004) if 0 else None; W_(-4.72, 1.65, -145.6, 1.5, .85, 'chart', 'e'); D.b2((-4.725, 1.20, -146.38), (-4.715, 2.10, -144.82), 'wood', '#7a4a2a', 0); W_(4.72, 1.66, -145.4, 1.4, .80, 'board', 'w'); W_(4.72, 1.7, -147.2, .5, .7, 'po3', 'w'); W_(-2.6, 1.7, -142.48, .9, .5, 'plan', 'n'); lit(D, (3.0, 1.78, -142.50), 1.1, .66, 'coffee', 'n', d=.05)
    # signal flags strung across the mess, framed pictures in the corridors
    for z0, z1, s in ((-143.2, -156.6, 1), (-156.6, -143.2, 1)):
        a, b = np.array((-4.6, 2.62, z0)), np.array((4.6, 2.62, z1)); Q = lambda t: a + (b - a) * t - np.array((0, .30 * (1 - (2 * ((t * 2) % 1) - 1) ** 2), 0)); D.tube([Q(t) for t in np.linspace(0, .999, 21)], .004, 4, 'rubber', '#d8d2c0', caps=False)
        for i in range(26): t = (i + .5) / 26; p, q = Q(t - .011), Q(t + .011); c = ['#c23a2a', '#e8c23a', '#2f6aa8', '#e9e6da', '#3a8a5a'][i % 5]; m = (p + q) / 2 - (0, .24, 0); D.add([p, q, m], [[0, 1, 2], [2, 1, 0]], 'tarp', c)
    for s in (-1, 1):
        for z, k in ((-156.4, 0), (-143.6, 1), (-152.0, 2)): D.b2((s * 4.88, 1.32, z - .36), (s * 4.905, 1.98, z + .36), 'wood', '#5f432b', .005); M.quad((s * 4.907, 1.65, z), .64, .58, 'sign' if 0 else 'decal', ['chart', 'plan', 'board'][k], (0, s * P2, 0), off=.002)
    # galley units: back wall shelves, hob, urn, hanging pans, serving hatch light
    D.b2((3.98, 0, -157.4), (4.72, .92, -154.6), 'steel', '#d2d6d8', .012); D.b2((3.94, .92, -157.4), (4.72, .96, -154.6), 'steel', '#e8ebec', .008); [D.lathe([(.11, 0), (.13, .006), (.11, .014)], 14, 'rubber', '#222222', (4.32, .96, z)) for z in (-157, -156.6)]; D.lathe([(.14, .0), (.15, .02), (.15, .20), (.14, .22)], 16, 'steel', '#e6e6e6', (4.32, .975, -156.6), capt=False); D.lathe([(.12, 0), (.13, .02), (.13, .40), (.10, .47), (.02, .5)], 16, 'steel', '#eeeeee', (4.4, .96, -155.6)); D.sw((4.27, 1.05, -155.6), (.02, .02, .05), 'red')
    for y in (1.5, 1.95): D.b2((4.42, y, -157.4), (4.72, y + .025, -154.4), 'steel', '#d2d6d8', .004)
    for z in np.arange(-157.2, -154.5, .16): y = 1.525 if rng.random() < .55 else 1.975; r = rng.uniform(.045, .06); h = rng.uniform(.09, .2); D.cyl((4.56, y, z), (4.56, y + h, z), r, 9, ['paint', 'steel', 'paint'][rng.integers(3)], ['#c4b48a', '#7a2a1e', '#3f6b52', '#d9dcda', '#c9971f'][rng.integers(5)], .006)
    D.cyl((3.2, 2.1, -156.8), (3.2, 2.1, -154.8), .015, 6, 'steel'); [D.cyl((3.2, 2.1, z), (3.2, 2.7, z), .01, 5, 'steel') for z in (-156.7, -154.9)]; [(D.lathe([(.001, 0), (r, .0), (r * 1.12, .07)], 14, 'steel', '#c8a07a' if k % 2 else '#777777', (3.2, 1.60, z), (P2, 0, 0) if 0 else (0, 0, P2), capb=False, capt=False), D.box((3.2, 1.90 - 0, z), (.012, .36, .02), 'steel', '#bbbbbb', 0)) for k, (z, r) in enumerate(((-156.5, .13), (-156.1, .16), (-155.7, .12), (-155.25, .15)))]
    D.b2((3.3, 2.45, -157.4), (4.72, 2.7, -155.9), 'steel', '#dfe2e2', .02); D.sw((4.0, 2.446, -156.6), (.7, .012, .12), 'warm')
    # ---- lounge at the north: rugs, shelves, dartboard, chess table, plants, bridge lobby
    for x, z, w, h in ((-6.4, -162.2, 5.4, 3.0), (8.8, -162, 4.4, 2.6)): W_(x, .003, z, w, h, 'rug', 'u', tint='#c8d0e8')
    W_(-9.4, 1.72, -159.1, 1.8, 1.1, 'chart', 'n'); D.b2((-13.7, 0, -165.8), (-13.35, 2.1, -163.6), 'wood', '#7a4a2a', .008); [D.quad((-13.345, y, -164.7), 2.0, .30, 'decal', 'books', (0, P2, 0), off=.002) for y in (.38, .84, 1.30, 1.76)]; [D.b2((-13.36, y - .2, -165.75), (-13.32, y - .17, -163.65), 'wood', '#8a5a34', .003) for y in (.38, .84, 1.30, 1.76)]
    for x, z in ((13.2, -160), (-13.2, -160)): D.lathe([(.16, 0), (.22, .02), (.26, .42), (.24, .42), (.23, .36), (.001, .36)], 14, 'paint', '#c9cdcc', (x, 0, z)); [D.tube([(x, .36, z), (x + .16 * np.cos(a), .75 + .1 * (i % 3), z + .16 * np.sin(a)), (x + .42 * np.cos(a), .95 + .22 * (i % 3), z + .42 * np.sin(a) * .8)], .012, 4, 'tarp', '#3f7a3a' if i % 2 else '#568a3f') for i, a in enumerate(np.arange(9) * 2.4) if (abs(x + .42 * np.cos(a)) < 13.7)]; [D.add([(x + .10 * np.cos(a), .75 + .1 * (i % 3), z + .10 * np.sin(a)), (x + .28 * np.cos(a + .3), .92 + .18 * (i % 3), z + .28 * np.sin(a + .3)), (x + .5 * np.cos(a), .93 + .2 * (i % 3), z + .46 * np.sin(a)), (x + .28 * np.cos(a - .3), .92 + .18 * (i % 3), z + .28 * np.sin(a - .3))], [[0, 1, 2, 3], [3, 2, 1, 0]], 'tarp', '#4a8a3f' if i % 2 else '#5f9a48') for i, a in enumerate(np.arange(11) * 2.4)]
    lit(D, (12.2, 1.75, -165.8), 1.5, .9, 'scr_wx', 's'); W_(9.6, 1.7, -165.84, .58, .82, 'po1', 's'); W_(8.6, 1.7, -165.84, .58, .82, 'po2', 's'); W_(-5.4, 1.75, -165.84, .9, .9, 'emblem', 's'); [on(D, porthole(.24, 'dawn'), (s * 13.74, 1.62, z), -s * P2) for s in (-1, 1) for z in (-161, -163.6 if s > 0 else -139)]
    # bridge doorway seen from here
    for s in (-1, 1): D.b2((s * 1.2, 0, -166.16), (s * 1.34, 2.5, -165.80), 'steel', '#d2d6d6', .01)
    D.b2((-1.34, 2.4, -166.16), (1.34, 2.52, -165.80), 'steel', '#d2d6d6', .01); D.b2((-13.9, 0, -165.85), (-1.34, .11, -165.83), 'rubber', '#3a3f42', 0); D.b2((1.34, 0, -165.85), (13.9, .11, -165.83), 'rubber', '#3a3f42', 0)
    for a, b in ((-13.75, -1.34), (1.34, 13.75)): n = 10; [M.b2((a + (b - a) * i / n + .004, y0, -166), (a + (b - a) * (i + 1) / n - .004, y1, -165.85), 'panel', t, .006) for i in range(n) for y0, y1, t in ((.10, .95, WD), (1.0, H, WC))]
    M.b2((-1.34, 2.5, -166), (1.34, H, -165.85), 'panel', WC, 0); lit(D, (0, 2.20 if 0 else 2.61, -165.80), .72, .16, 'bridge')
    # things people left lying about
    for x, z, c in ((-6.6, -147.2, '#c4561c'), (7.0, -139.3, '#33454f')): D.lathe([(.10, 0), (.16, .03), (.17, .22), (.10, .40), (.03, .46)], 9, 'tarp', c, (x, 0, z))
    for s, z in ((-1, -152.6), (1, -146.6)): [D.b2((s * 7.18 - .05, 0, z + q - .045), (s * 7.18 + .1 * 1, .09, z + q + .045), 'rubber', '#4a4a42', .02) for q in (0, .14)]; 
    occ = [b for b in boxes(z=(-166, -136)) if b['kind'] in ('bunk', 'desk', 'locker', 'table', 'counter', 'sofa', 'crate')]
    bakez(M, occ, 24, 1.3, 0., .3); bakez(D, occ, 14, .5); return [M, D]
if __name__ == '__main__':
    P = Place(); S = build(P); write_glb(os.path.join(MODELS, 'ship_crew.glb.bin'), S); json.dump(P, open(os.path.join(MODELS, 'ship_crew.json'), 'w'), separators=(',', ':'))
