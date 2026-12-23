# Ship props -> assets/models/ship_props.glb.bin. Origin = centre of the layout box on the floor, sizes match layout.js.
# run: /opt/bl/v/bin/python tools/blender/ship_props.py /tmp/ship.json
from ship_lib import *
R_ = np.random.default_rng(4)
# ---------------------------------------------------------------- deck and hold
def vent():  # mushroom ventilator, 1.2 x 1.2 x 1.5
    M = Mesh('vent'); M.b2((-.56, 0, -.56), (.56, .16, .56), 'paint', OX, .02); M.lathe([(.44, .16), (.44, .98), (.47, 1.0), (.47, 1.05), (.44, 1.07)], 20, 'paint', WHT, capb=False, capt=False); M.lathe([(.44, 1.05), (.58, 1.08), (.60, 1.14), (.60, 1.30), (.52, 1.42), (.30, 1.49), (.001, 1.5)], 22, 'paint', WHT, capb=False, capt=False); M.lathe([(.60, 1.14), (.585, 1.10), (.45, 1.07)][::-1], 22, 'paint', '#5b6062', capb=False, capt=False)
    for a in np.arange(12) * np.pi / 6: M.cyl((.51 * np.cos(a), .16, .51 * np.sin(a)), (.51 * np.cos(a), .19, .51 * np.sin(a)), .02, 6, 'steel')
    for a in np.arange(8) * np.pi / 4 + .2: M.strut((.445 * np.cos(a), .98, .445 * np.sin(a)), (.58 * np.cos(a), 1.12, .58 * np.sin(a)), .03, .012, 'paint', '#aeb4b4')
    wheel(M, (0, .62, .52), .15, 'z', RE, 4, .013); M.cyl((0, .62, .40), (0, .62, .52), .022, 7); M.quad((0, .34, .445), .30, .11, 'decal', 'p_no3' if 0 else 's_noent', off=.0) if 0 else None; M.b2((-.12, .74, .435), (.12, .86, .45), 'steel', '#dddddd', .003); return M.bake(36, .8)
def lashbin():  # 2.4 x 1.0 x 1.1 bin of lashing rods and turnbuckles
    M = Mesh('lashbin'); T = '#3e6f8a'; M.b2((-1.16, .12, -.46), (1.16, .16, .46), 'paint', T, 0)
    for z in (-1, 1): M.b2((-1.2, .10, z * .50 - z * .03), (1.2, .80, z * .50), 'paint', T, .006); M.b2((-1.2, .78, z * .50 - z * .07), (1.2, .85, z * .50 + 0), 'paint', T, .01); [M.b2((x - .035, .10, z * .47), (x + .035, .80, z * .50 + z * .012), 'paint', T, .004) for x in (-1.1, -.4, .4, 1.1)]
    for x in (-1, 1): M.b2((x * 1.2 - x * .03, .10, -.5), (x * 1.2, .80, .5), 'paint', T, .006); M.b2((x * 1.2 - x * .07, .78, -.5), (x * 1.2, .85, .5), 'paint', T, .01); [M.b2((x * 1.15 - .05, 0, z * .42 - .05), (x * 1.15 + .05, .85 if 1 else 0, z * .42 + .05), 'paint', '#355d74', .008) for z in (-1, 1)]; M.tube([(x * 1.2, .84, -.16), (x * 1.2, .97, -.14), (x * 1.2, .97, .14), (x * 1.2, .84, .16)], .016, 6, 'steel')
    for i in range(26):  # rods
        y = .70 + .30 * R_.random() ** 1.6 * (1 - .5 * abs(i - 13) / 13); z = -.38 + .76 * ((i * .618) % 1); a = R_.normal(0, .035); L = R_.uniform(.98, 1.12); s = R_.normal(0, .06); M.cyl((-L + s, y - a * .4, z - a), (L + s, y + a * .4, z + a), .015, 6, 'steel', '#cfcac2'); M.cyl((L + s - .05, y + a * .4, z + a), (L + s + .03, y + a * .4, z + a), .028, 6, 'steel', '#cfcac2')
    M.b2((-1.13, .3, -.44), (1.13, .72, .44), 'rubber', '#30343a', 0)
    for i in range(7): x = -.95 + i * .31; z = -.2 + .3 * (i % 2); M.cyl((x - .16, 1.0, z - .05), (x + .16, 1.01, z + .06), .034, 8, 'paint', ORr[i % 2]); M.cyl((x - .24, 1.0, z - .08), (x + .24, 1.015, z + .09), .014, 6, 'steel')
    dec(M, (0, .48, .5125), .9, .13, 'p_keep', 's'); dec(M, (0, .48, -.5125), .9, .13, 'p_keep', 'n'); dec(M, (0, .16, .5125), 2.2, .10, 'hazard', 's', off=.001); dec(M, (0, .16, -.5125), 2.2, .10, 'hazard', 'n', off=.001); return M.bake(36, .7)
ORr = [OR, '#c9971f']
def hatch(name, w, d, H=1.15):  # raised hatch: coaming, stiffeners, pontoon lids, dogs
    M = Mesh(name); C, L = '#7d3b2c', '#8a4632'; hw, hd = w / 2, d / 2; M.b2((-hw + .06, 0, -hd + .06), (hw - .06, .78, hd - .06), 'paint', C, .01)
    for s in (-1, 1):
        for x in np.linspace(-hw + .12, hw - .12, max(3, round(w / 1.0))): M.extrude([(0, 0), (.055, 0), (.055, .60), (0, .72)], .05, 'paint', C, (x, 0, s * (hd - .06)), (0, -s * P2, 0))
        for z in np.linspace(-hd + .12, hd - .12, max(3, round(d / 1.0))): M.extrude([(0, 0), (.055, 0), (.055, .60), (0, .72)], .05, 'paint', C, (s * (hw - .06), 0, z), (0, 0 if s > 0 else np.pi, 0))
        M.b2((-hw, .74, s * hd - s * .12), (hw, .80, s * hd), 'paint', C, .01); M.b2((s * hw - s * .12, .74, -hd), (s * hw, .80, hd), 'paint', C, .01)
    n = max(2, round(w / 2.7)); lw = (w - .02) / n
    for i in range(n):
        x = -hw + .01 + lw * (i + .5); M.b2((x - lw / 2 + .012, .82, -hd + .005), (x + lw / 2 - .012, 1.12, hd - .005), 'paint', L, .03)
        for z in np.linspace(-hd + .7, hd - .7, max(2, round(d / 1.6))): M.b2((x - lw / 2 + .10, 1.115, z - .05), (x + lw / 2 - .10, 1.15, z + .05), 'paint', L, .008)
        for sx in (-1, 1):
            for sz in (-1, 1): M.box((x + sx * (lw / 2 - .22), 1.13, sz * (hd - .22)), (.22, .035, .22), 'steel', '#b9b4ae', .006); M.box((x + sx * (lw / 2 - .22), 1.149, sz * (hd - .22)), (.08, .004, .13), 'rubber', '#222222', 0)
        for s in (-1, 1): [M.b2((x + q - .03, .70, s * hd - .0), (x + q + .03, .95, s * hd + s * .03), 'steel', '#cccccc', .006) for q in (-lw * .3, lw * .3)]; dec(M, (x, .97, s * (hd - .004)), min(1.6, lw * .6), .16, 'p_swl', 's' if s > 0 else 'n', off=.004)
    for s in (-1, 1): [M.b2((s * hw, .70, z - .03), (s * hw + s * .03, .95, z + .03), 'steel', '#cccccc', .006) for z in np.linspace(-hd + .8, hd - .8, max(2, round(d / 1.5)))]
    pipe(M, [(-hw + .3, .15, hd + .03), (hw - .3, .15, hd + .03)], .03, GN); return M.bake(30, 1.)
def ballast():  # 3.0 x .6 x 1.05 portable flood barrier, water-filled (concrete-weight)
    M = Mesh('ballast'); P = [(-.30, 0), (.30, 0), (.30, .22), (.20, .42), (.16, 1.0), (.12, 1.05), (-.12, 1.05), (-.16, 1.0), (-.20, .42), (-.30, .22)]
    for s in (-1, 1):
        M.extrude(P, 1.47, 'concrete', '#c9c6bc', (s * .75, 0, 0), (0, P2, 0), b=.018); M.b2((s * .75 - .3, 0, -.305), (s * .75 + .3, .09, .305), 'rubber', '#5b5b58', 0)
        for z in (-1, 1): dec(M, (s * .75, .72, z * .182), 1.3, .17, 'hazard', 's' if z > 0 else 'n', off=.004) if 0 else M.quad((s * .75, .70, z * .1815), 1.36, .18, 'decal', 'hazard', (-.069, 0 if z > 0 else np.pi, 0), off=.005); M.box((s * .75, .30, z * .262), (1.0, .03, .03), 'steel', '#bbbbbb', .004, rot=(-z * .46, 0, 0))
        for x in (-.5, .5): M.tube([(s * .75 + x - .06, 1.04, 0), (s * .75 + x - .05, 1.10, 0), (s * .75 + x + .05, 1.10, 0), (s * .75 + x + .06, 1.04, 0)], .012, 5, 'steel')
    return M.bake(40, .8)
def armcase():  # open rifle case on a trestle, lit. 1.5 x .7, base at .74. the rifle itself is separate
    M = Mesh('armcase'); K = '#3b443c'
    for x in (-.55, .55):
        for z in (-1, 1): M.strut((x, .70, z * .10), (x * 1.08, 0, z * .30), .05, .035, 'paint', '#59626a', .004)
        M.strut((x, .68, -.26), (x, .68, .26), .05, .06, 'paint', '#59626a', .006); M.strut((x * 1.05, .25, -.22), (x * 1.05, .25, .22), .03, .03, 'paint', '#59626a')
    M.strut((-.57, .3, 0), (.57, .3, 0), .03, .03, 'paint', '#59626a')
    M.b2((-.75, .70, -.28), (.75, .745, .28), 'paint', K, .012); [M.b2((-.75, .73, z * .28 - z * .035), (.75, .86, z * .28), 'paint', K, .012) for z in (-1, 1)]; [M.b2((x * .75 - x * .035, .73, -.28), (x * .75, .86, .28), 'paint', K, .012) for x in (-1, 1)]
    M.b2((-.715, .74, -.245), (.715, .80, .245), 'caseglow', '#c3ccd2', .01); [M.b2((x - .07, .79, -.24), (x + .07, .835, .24), 'rubber', '#4a4f56', .012) for x in (-.62, -.22, .38, .66)]
    L = Mesh('l'); L.b2((-.75, 0, -.02), (.75, .54, .055), 'paint', K, .014); L.b2((-.69, .05, .05), (.69, .49, .062), 'caseglow', '#c3ccd2', .004); [L.b2((x - .05, .12, .055), (x + .05, .42, .09), 'rubber', '#4a4f56', .01) for x in (-.4, .4)]; L.sw((0, .515, .066), (1.3, .03, .014), 'white'); [L.box((x, .27, -.035), (.1, .08, .03), 'steel', '#cccccc', .006) for x in (-.5, .5)]
    c, s = np.cos(.35), np.sin(.35); RX = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    for m, q in L.parts.items(): M.parts.setdefault(m, []).extend((P @ RX.T + (0, .85, -.29), N @ RX.T, U, C, RX @ cc + (0, .85, -.29), o) for P, N, U, C, cc, o in q)
    for x in (-.5, .5): M.box((x, .82, .292), (.09, .07, .02), 'steel', '#dddddd', .005)
    dec(M, (0, .805, .2805), .16, .10, 'crateB', 's', off=.002); M.sw((0, .848, .262), (1.36, .008, .012), 'cyan'); return M.bake(40, .7)
def riflebody():  # stand-in silhouette of the long rifle lying in the case, muzzle toward +x
    M = Mesh('casegun'); B, D_ = '#4c5157', '#2a2d31'
    M.box((-.05, .862, 0), (.46, .05, .10), 'paint', B, .012); M.box((-.02, .868, .055), (.30, .044, .03), 'paint', D_, .008); M.extrude([(-.62, -.05), (-.28, -.035), (-.26, .045), (-.62, .06)], .05, 'paint', D_, (0, .862, 0), (-P2, 0, 0), b=.01); M.cyl((.18, .866, -.005), (.70, .866, -.005), .016, 10, 'steel', '#8f949a'); M.cyl((.60, .866, -.005), (.70, .866, -.005), .026, 10, 'steel', '#6f747a'); M.b2((.16, .85, -.035), (.44, .88, .03), 'paint', D_, .008)
    M.cyl((-.16, .874, -.075), (.16, .874, -.075), .028, 12, 'paint', D_); M.cyl((.12, .874, -.075), (.18, .874, -.075), .036, 12, 'paint', D_); M.box((-.02, .858, .115), (.09, .04, .13), 'paint', D_, .008, rot=(0, .15, 0)); M.box((-.20, .856, .10), (.055, .04, .12), 'rubber', '#777777', .012, rot=(0, -.3, 0)); M.sw((.0, .886, .02), (.10, .004, .012), 'cyan'); return M.bake(24, .3, None)
def craneblock():  # hook block, origin at the rope end
    M = Mesh('m_hook'); [M.cyl((x, 0, 0), (x, .3, 0), .012, 6) for x in (-.12, .12)]; M.b2((-.17, -.62, -.09), (.17, .02, .09), 'paint', YE, .03); M.b2((-.19, -.50, -.11), (.19, -.10, .11), 'paint', DK, .02); [M.quad((0, -.3, z * .112), .34, .14, 'decal', 'p_swl', (0, 0 if z > 0 else np.pi, 0)) for z in (-1, 1)]; M.cyl((0, -.62, 0), (0, -.76, 0), .045, 9)
    M.tube([(0, -.72, 0), (0, -.84, 0), (.02, -.90, 0), (.11, -.98, 0), (.12, -1.10, 0), (.03, -1.19, 0), (-.08, -1.17, 0), (-.13, -1.08, 0)], .034, 8, 'steel', '#c9a24a'); return M.bake(20, .4, None)
def chain(name, L):  # hanging chain, origin at the top
    M = Mesh(name); g = 1.35 if LO else 1.; n = int(L / (.085 * g))  # phones: fewer, slightly larger links
    for i in range(n):
        y = (-.05 - i * .085) * g; W = .026 * g
        P = [(W * np.cos(t), (.05 * np.sin(t) + np.sign(np.sin(t)) * .012) * g, 0) for t in np.linspace(0, 2 * np.pi, 6 if LO else 8)[:-1]]; P += [P[0]]; M.tube([(p[0], y + p[1], 0) if i % 2 else (0, y + p[1], p[0]) for p in P], .0085 * g, 4, 'steel', '#b9b2a8', caps=False)
    M.tube([(0, -L, 0), (0, -L - .08, 0), (.05, -L - .14, 0), (.05, -L - .20, 0), (0, -L - .24, 0), (-.045, -L - .20, 0)], .015, 6, 'steel', '#c9a24a'); return M.bake(8, .3, None)
def pendant():  # caged lamp on a cable, origin at the hook, lamp 1.1 m below
    M = Mesh('m_lamp'); M.cyl((0, -.9, 0), (0, 0, 0), .009, 5, 'rubber'); M.lathe([(.03, -.88), (.06, -.92), (.17, -1.0), (.18, -1.03)][::-1], 14, 'paint', GN, capb=False, capt=False); M.lathe([(.001, -1.16), (.05, -1.14), (.07, -1.08), (.06, -1.0)], 10, 'lamp', '#ffffff', capt=False, ao=1.)
    r = LL.ATLAS['signs']['c_warm']; m = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); M.parts['lamp'] = [(P, N, np.array([m] * 3), C, c, o) for P, N, U, C, c, o in M.parts['lamp']]
    for k in range(6): a = k * np.pi / 3; M.tube([(.16 * np.cos(a), -1.03, .16 * np.sin(a)), (.11 * np.cos(a), -1.16, .11 * np.sin(a)), (0, -1.2, 0)], .005, 4, 'steel')
    return M.bake(12, .3, None)
def striplamp():  # housing for a 1.15 m tube along x, tube centre at origin, body above
    M = Mesh('striplamp'); M.extrude([(-.10, .02), (.10, .02), (.07, .085), (-.07, .085)], 1.3, 'paint', '#dfe2e0', rot=(0, P2, 0), b=.006); [M.b2((x * .62 - .02, -.03, -.03), (x * .62 + .02, .03, .03), 'paint', '#dfe2e0', .006) for x in (-1, 1)]; [M.box((x, -.035, 0), (.008, .012, .20), 'steel', '#cccccc', 0) for x in (-.4, 0, .4)]; return M.bake(20, .3, None)
def beaconlamp():
    M = Mesh('beaconlamp'); M.cyl((0, -.2, 0), (0, -.11, 0), .09, 14, 'paint', DK); M.box((0, -.19, -.1), (.16, .05, .3), 'paint', DK, .01); [M.tube([(.105 * np.cos(a), -.12, .105 * np.sin(a)), (.105 * np.cos(a), .10, .105 * np.sin(a)), (0, .15, 0)], .006, 4, 'steel') for a in np.arange(4) * P2 + .4]; return M.bake(16, .3, None)
def extinguisher():  # on a wall, back at z 0
    M = Mesh('extinguisher'); M.lathe([(.07, 0), (.082, .015), (.082, .42), (.05, .50), (.025, .52)], 14, 'paint', '#a8231a', (0, .55, .095)); M.b2((-.03, 1.06, .07), (.03, 1.12, .14), 'rubber', '#333333', .006); M.tube([(.03, 1.08, .1), (.1, 1.06, .11), (.105, .85, .11)], .011, 5); [M.b2((-.09, y, 0), (.09, y + .03, .1), 'steel', '#cccccc', .004) for y in (.68, .92)]; dec(M, (0, 1.42, .004), .24, .30, 's_fire', 's', off=0); return M.bake(20, .4, None)
def lifering():
    M = Mesh('lifering'); a = np.linspace(0, 2 * np.pi, 25)
    for i in range(8): b = np.linspace(i, i + 1, 5) * np.pi / 4; M.tube([(.29 * np.cos(t), .29 * np.sin(t), .06) for t in b], .062, 8, 'tarp', '#d2541a' if i % 2 else '#e6e4dc', caps=False)
    M.tube([(.37 * np.cos(t), .37 * np.sin(t), .06 + .01 * np.sin(4 * t)) for t in a], .009, 4, 'tarp', '#e6e4dc', caps=False); M.b2((-.06, .2, 0), (.06, .30, .03), 'steel', '#aaaaaa', .004); return M.bake(16, .3, None)
def camera():
    M = Mesh('camera'); M.box((0, 0, .05), (.12, .12, .08), 'paint', WHT, .01); M.strut((0, 0, .08), (0, -.05, .2), .04, .04, 'paint', WHT); M.box((0, -.08, .27), (.10, .10, .24), 'paint', WHT, .015, rot=(.35, 0, 0)); M.cyl((0, -.125, .38), (0, -.13, .40), .035, 10, 'rubber', '#222222'); M.sw((.03, -.09, .385), (.012, .012, .02), 'red'); return M.bake(16, .3, None)
def tag(name, card):  # stencil for the shared wooden crate, all four sides
    M = Mesh(name); [M.quad((.7725 * np.sin(a), .68, .7725 * np.cos(a)), .52, .52, 'decal', card, (0, a, 0), off=0) for a in np.arange(4) * P2]; M.ao = {'decal': np.ones((8, 3))}; return M
def stem():  # 1 m rod, scaled by the level to hang lamps
    M = Mesh('stem'); M.cyl((0, 0, 0), (0, 1, 0), .018, 6, 'steel'); return M.bake(4, .1, None)
def scanner():  # radar bar, turns about y
    M = Mesh('m_radar'); M.b2((-1.9, .3, -.14), (1.9, .62, .14), 'paint', WHT, .05); M.b2((-1.92, .36, .13), (1.92, .56, .16), 'paint', DK, 0); M.cyl((0, 0, 0), (0, .32, 0), .16, 12, 'paint', WHT); return M.bake(12, .4, None)
# ---------------------------------------------------------------- engine room
def genset():  # 2.4 (x) x 5.0 (z) x 2.1
    M = Mesh('gensetE'); G = '#5f8a76'; M.b2((-1.05, 0, -2.45), (1.05, .20, 2.45), 'paint', DK, .02); [M.b2((x * 1.02, .05, -2.4), (x * 1.14, .16, 2.4), 'steel', '#aaaaaa', .006) for x in (-1, 1)]
    M.b2((-.62, .20, -1.5), (.62, .95, 1.1), 'paint', G, .04); M.b2((-.70, .55, -1.45), (.70, 1.25, 1.05), 'paint', G, .06, seg=2)
    for i in range(6):  # heads, covers, manifolds
        z = -1.24 + i * .41
        for s in (-1, 1): M.box((s * .42, 1.40, z), (.44, .30, .34), 'paint', G, .03, rot=(0, 0, -s * .35)); M.box((s * .50, 1.60, z), (.34, .11, .28), 'paint', '#d9dcda', .025, rot=(0, 0, -s * .35)); M.cyl((s * .68, 1.42, z), (s * .86, 1.55, z), .05, 8, 'steel', '#b9a58c'); M.cyl((s * .64, 1.10, z), (s * .74, 1.10, z), .11, 12, 'paint', '#4a6e5e', .01); [M.cyl((s * (.40 + q), 1.655 - q * .36, z), (s * (.40 + q) + s * .01, 1.685 - q * .36, z), .018, 6) for q in (.02, .18)]
    for s in (-1, 1): M.cyl((s * .88, 1.58, -1.45), (s * .88, 1.58, 1.0), .10, 12, 'wrap' if 0 else 'tarp', '#c9ccce'); [M.cyl((s * .88, 1.58, z), (s * .88, 1.58, z + .03), .106, 12, 'steel') for z in np.linspace(-1.4, .9, 7)]
    M.lathe([(.12, -.3), (.24, -.22), (.27, 0), (.20, .12), (.16, .14)], 18, 'steel', '#c2b49a', (0, 1.72, -1.52), (P2, 0, 0)); M.lathe([(.10, 0), (.16, .02), (.23, .10), (.23, .24), (.12, .30)], 18, 'paint', '#d9dcda', (0, 1.72, -1.78), (-P2, 0, 0)); pipe(M, [(-.88, 1.58, -1.4), (-.88, 1.58, -1.55), (-.2, 1.72, -1.55)], .09, '#c9ccce', 'tarp', 10); pipe(M, [(.88, 1.58, -1.4), (.88, 1.58, -1.55), (.2, 1.72, -1.55)], .09, '#c9ccce', 'tarp', 10)
    M.b2((-.75, .30, -2.36), (.75, 1.55, -2.16), 'paint', '#3a4148', .02); [M.b2((-.70, .36 + i * .072, -2.40), (.70, .385 + i * .072, -2.36), 'steel', '#8f9499', 0) for i in range(16)]; M.cyl((0, .95, -2.15), (0, .95, -1.95), .5, 20, 'paint', '#3a4148'); [pipe(M, [(s * .5, 1.45, -2.2), (s * .5, 1.45, -1.9), (s * .4, 1.2, -1.5)], .05, '#2f62a0') for s in (-1, 1)]
    M.lathe([(.50, 0), (.62, .03), (.62, .28), (.55, .34), (.55, 1.02), (.50, 1.10), (.36, 1.16), (.12, 1.18)], 26, 'paint', '#c9971f', (0, .86, 1.14), (P2, 0, 0)); [M.b2((-.60 + i * .06 - .012, .44, 1.52), (-.60 + i * .06 + .012, .50, 2.1), 'paint', '#a87c18', 0) for i in range(0)]; [M.box((.553 * np.cos(a), .86 + .553 * np.sin(a), 1.80), (.03, .05, .52), 'paint', '#a87c18', .004, rot=(0, 0, a)) for a in np.arange(20) * np.pi / 10]; [M.b2((s * .3 - .1, .2, 1.4), (s * .3 + .1, .36, 2.2), 'paint', '#a87c18', .01) for s in (-1, 1)]
    for s in (-1, 1): M.b2((s * .74, 1.02, 1.55), (s * 1.10, 2.02, 2.25), 'paint', '#cdd2cf', .02) if s > 0 else None
    M.b2((.98, .2, 1.62), (1.08, 1.05, 1.70), 'paint', '#59626a', 0); M.b2((.98, .2, 2.10), (1.08, 1.05, 2.18), 'paint', '#59626a', 0); M.quad((1.104, 1.74, 1.9), .50, .32, 'sign', 'scr_power', (0, P2, 0)); [M.sw((1.106, 1.46, 1.68 + i * .11), (.012, .035, .035), c) for i, c in enumerate(['green', 'green', 'amber', 'red'])]; [M.cyl((1.10, 1.26, 1.70 + i * .13), (1.13, 1.26, 1.70 + i * .13), .035, 10, 'rubber' if i else 'paint', '#555555' if i else RE) for i in range(4)]; M.quad((.92, 1.6, 1.546), .20, .25, 'decal', 's_hot', (0, np.pi, 0), off=.002)
    for x in (-1.12, 1.12): M.rail([(x, .1, -2.3), (x, .1, 1.3)], .95, 1.2, '#c9971f', kick=False, r=.016, seg=5)
    pipe(M, [(-.75, .5, -1.2), (-.95, .5, -1.2), (-.95, .5, 1.6), (-.95, .22, 1.6)], .035, '#7a5a2a'); pipe(M, [(.75, .42, -.9), (.92, .42, -.9), (.92, .42, 1.2), (.92, .1, 1.2)], .035, GN); M.b2((-1.02, .20, .35), (-.72, .62, .85), 'paint', RE, .02); M.cyl((-.87, .62, .6), (-.87, .72, .6), .05, 9); return M.bake(28, .9)
def pumpset(name='pumpset', motor='#2f62a0'):  # 2.6 x 1.2 x 1.1, long axis x
    M = Mesh(name); M.b2((-1.28, 0, -.5), (1.28, .16, .5), 'paint', DK, .015); M.lathe([(.22, 0), (.27, .02), (.27, .74), (.22, .78)], 18, 'paint', motor, (-1.12, .50, 0), (0, 0, -P2)); [M.box((-.74, .50 + .275 * np.sin(a), .275 * np.cos(a)), (.62, .03, .018), 'paint', motor, 0, rot=(-a + P2, 0, 0)) for a in np.arange(18) * np.pi / 9]; M.b2((-.90, .72, -.12), (-.55, .92, .12), 'paint', motor, .015); M.b2((-1.02, .15, -.26), (-.45, .30, .26), 'paint', DK, .01)
    M.cyl((-.34, .5, 0), (.02, .5, 0), .06, 10); M.b2((-.27, .30, -.17), (-.04, .70, .17), 'paint', YE, .02); M.lathe([(.16, 0), (.30, .05), (.34, .14), (.34, .30), (.26, .40), (.12, .44)], 22, 'paint', '#6d8f7d', (.0, .52, 0), (0, 0, -P2)); M.b2((.04, .15, -.2), (.34, .3, .2), 'paint', '#6d8f7d', .01)
    pipe(M, [(.42, .52, 0), (.80, .52, 0), (.80, .10, 0)], .10, '#6d8f7d', seg=12, flange=.7); pipe(M, [(.18, .8, .0), (.18, .97, .0), (.62, .97, .0), (.62, .97, .42), (1.12, .97, .42), (1.12, .12, .42)], .075, '#6d8f7d', seg=10, flange=.8); valve(M, (1.12, .62, .42), .06, 'y', (0, 0, -1), '#6d8f7d', RE, .13); [M.cyl((.55 + i * .16, 1.03, 0), (.55 + i * .16, 1.045, 0), .055, 12) for i in range(0)]
    G = Mesh('g'); G.cyl((0, 0, 0), (0, 0, .035), .065, 14, 'steel'); G.quad((0, 0, .036), .115, .115, 'decal', 'gauge', off=.001); [on(M, G, (x, 1.02, .02)) for x in (.34, .52)]; [M.cyl((x, .95, .02), (x, .99, .02), .012, 5) for x in (.34, .52)]; M.b2((1.0, .16, -.45), (1.24, .95, -.22), 'paint', '#cdd2cf', .015); M.sw((1.12, .84, -.215), (.05, .02, .01), 'green'); M.sw((1.12, .76, -.215), (.05, .02, .01), 'amber'); M.cyl((1.12, .62, -.22), (1.12, .62, -.18), .04, 10, 'paint', RE); return M.bake(32, .8)
def locker(name, w, d, t='#6f8792', n=None, H=2.0, bench=False):  # row of steel lockers, doors face +z
    M = Mesh(name); n = n or round(w / .4); M.b2((-w / 2, .08, -d / 2), (w / 2, H, d / 2 - .025), 'panel', t, .008); M.b2((-w / 2 + .03, 0, -d / 2 + .03), (w / 2 - .03, .09, d / 2 - .06), 'paint', DK, 0); q = w / n
    for i in range(n):
        x = -w / 2 + q * (i + .5); M.b2((x - q / 2 + .008, .11, d / 2 - .03), (x + q / 2 - .008, H - .03, d / 2), 'panel', t, .006); [M.box((x, y + k * .035, d / 2 + .001), (q * .5, .010, .008), 'rubber', '#222222', 0) for y in (1.68, .25) for k in range(4)]; M.b2((x + q * .30, .98, d / 2), (x + q * .36, 1.12, d / 2 + .02), 'steel', '#dddddd', .004)
        if R_.random() < .5: dec(M, (x - q * .08, 1.45 + R_.normal(0, .03), d / 2), .12, .16, ['paper', 'po3', 'emblem', 'po1'][int(R_.integers(4))], 's', R_.normal(0, .06), off=.002)
    return M.bake(28, .8)
def consoleE():  # engine control desk, 3.2 x .8 x 1.1, operator on -z... faces +z
    M = Mesh('consoleE'); T = '#7d9690'; M.extrude([(-.40, 0), (.30, 0), (.30, .70), (.40, .78), (.40, .84), (-.08, 1.0), (-.12, 1.10), (-.40, 1.10)], 3.18, 'panel', T, rot=(0, -P2, 0), b=.012)
    a = np.arctan2(.16, .48); 
    for i, c in enumerate(['scr_engine', 'scr_power', 'scr_tank']): M.quad((-1.05 + i * 1.05, .925, .165), .46, .27, 'sign', c, (-P2 + a, 0, 0), off=.004); M.box((-1.05 + i * 1.05, .922, .165), (.52, .012, .33), 'paint', DK, .003, rot=(a, 0, 0))
    for i in range(3): M.quad((-.53 + i * 1.05 - .0, .925, .165), .30, .30, 'sign', 'keys', (-P2 + a, 0, 0), off=.006)
    for x in (-1.44, 1.46): M.cyl((x, .90, .22), (x, 1.02, .24), .018, 7); M.cyl((x, 1.0, .235), (x, 1.05, .245), .035, 10, 'paint', RE)
    for x in np.linspace(-1.35, 1.35, 5): M.b2((x - .26, .08, .30), (x + .26, .66, .312), 'panel', T, .004); M.b2((x + .17, .34, .31), (x + .20, .46, .33), 'steel', '#dddddd', .003); M.b2((x - .26, .10, -.412), (x + .26, 1.0, -.40), 'panel', T, .004); [M.box((x, .7 + k * .05, -.413), (.36, .016, .008), 'rubber', '#222222', 0) for k in range(5)]
    G = Mesh('g'); G.cyl((0, 0, 0), (0, 0, .03), .055, 12, 'steel'); G.quad((0, 0, .031), .10, .10, 'decal', 'gauge', off=.001); [on(M, G, (x, 1.045, -.105)) for x in np.linspace(-1.3, 1.3, 9)] ; M.lathe([(.035, 0), (.04, .09)], 10, 'paint', '#e6e4dc', (.9, 1.10, -.25), capt=False); M.b2((-.9, 1.10, -.36), (-.55, 1.115, -.12), 'paint', '#cfc9b4', .002); return M.bake(36, .8)
def valvestand():  # wall manifold for the quick closing fuel valve. wall at z 0, facing +z. wheel at (0, 1.18, .50)
    M = Mesh('valvestand'); T, F_ = '#7a2f24', '#5b6a72'; M.b2((-.75, .1, 0), (.75, 1.95, .035), 'paint', '#d3d6cf', .01); pipe(M, [(-.42, 3.2, .16), (-.42, 1.18, .16), (.42, 1.18, .16), (.42, .02, .16)], .085, T, seg=12, flange=.75, ftint='#8e3a2c'); M.box((0, 1.18, .17), (.34, .30, .26), 'paint', T, .05, seg=2); M.lathe([(.16, 0), (.16, .03), (.09, .05), (.075, .16), (.045, .18), (.04, .26)], 14, 'paint', T, (0, 1.18, .26), (P2, 0, 0)); [M.cyl((.125 * np.cos(a), 1.18 + .125 * np.sin(a), .28), (.125 * np.cos(a), 1.18 + .125 * np.sin(a), .315), .018, 6) for a in np.arange(6) * np.pi / 3]
    for x, r in ((-.42, .02),): M.b2((x - .15, 2.3, 0), (x + .15, 2.36, .28), 'steel', '#aaaaaa', .006)
    M.b2((.28, .35, 0), (.56, .41, .27), 'steel', '#aaaaaa', .006); G = Mesh('g'); G.cyl((0, 0, 0), (0, 0, .06), .085, 16, 'steel'); G.quad((0, 0, .061), .155, .155, 'decal', 'gauge', off=.001); on(M, G, (.12, 1.62, .06)); on(M, G, (.36, 1.62, .06)); pipe(M, [(.12, 1.56, .1), (.12, 1.32, .12)], .014, CU, 'steel'); pipe(M, [(.36, 1.56, .1), (.36, 1.24, .12)], .014, CU, 'steel')
    dec(M, (-.05, .66, .036), .62, .235, 'v_a', 's', off=.003) if 0 else None; M.b2((.50, 1.46, .02), (.72, 1.80, .12), 'paint', DK, .012); dec(M, (0, .07 + .1, .036), 1.44, .13, 'hazard', 's', off=.002); return M.bake(36, .7, 0.)
def valvewheel():  # rotates about z
    M = Mesh('m_wheel'); wheel(M, (0, 0, 0), .27, 'z', '#c43a22', 5, .021); M.cyl((0, 0, -.06), (0, 0, .06), .035, 9); return M.bake(20, .3, None)
# ---------------------------------------------------------------- crew deck
def bunk(name, c1, c2):  # 2.1 (x) x 1.0 (z) x 1.9, open side +z, pillow at +x
    M = Mesh(name); W = '#c9b28e'
    for x in (-1, 1): M.b2((x * 1.05 - x * .04, 0, -.5), (x * 1.05, 1.9, .5), 'wood', W, .01)
    M.b2((-1.02, 0, -.5), (1.02, 1.9, -.47), 'panel', '#dcdad0', 0)
    for k, (y, c) in enumerate(((.42, c1), (1.28, c2))):
        M.b2((-1.02, y - .12, -.48), (1.02, y, .48), 'wood', W, .008); M.b2((-1.0, y - .1, .47), (1.0, y + .10, .50), 'wood', W, .01); M.b2((-1.0, y, -.46), (1.0, y + .14, .45), 'tarp', '#e4e1d6', .05, seg=2)
        n, m = 16, 8; g = np.linspace(-1.0, .42, n); h = np.linspace(-.46, .475, m); V = [(x, y + .155 + .022 * np.sin(x * 7 + z * 5 + k) * np.sin(z * 9 + k * 2) + .02 * R_.random() - (.07 if j == m - 1 else 0), z) for x in g for j, z in enumerate(h)]; M.add(V, [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)], 'tarp', c, ang=80); M.b2((.38, y + .13, -.45), (.50, y + .19, .46), 'tarp', '#e9e6dc', .025, seg=2)
        M.box((.75, y + .20, -.02), (.40, .13, .62), 'tarp', '#ece9e0', .06, seg=2, ang=80, rot=(0, .06 * (k * 2 - 1), .04)); M.b2((.86, y + .52, -.47), (1.0, y + .56, -.36), 'paint', DK, .01); M.sw((.93, y + .515, -.41), (.10, .008, .06), 'warm'); M.quad((-.2, y + .48, -.468), .20, .28, 'decal', ['po0', 'po2'][k], (0, 0, .03), off=.002)
        M.cyl((-1.0, y + .78 if not k else 1.86, .46), (1.0, y + .78 if not k else 1.86, .46), .008, 5)
        U = np.linspace(-1.0, -.62 if k else -.80, 16); y1 = y + .77 if not k else 1.85; M.add([(x, yy, .455 + .022 * np.sin(i * 2.1)) for yy in (y1, y + .16) for i, x in enumerate(U)], [[i, 16 + i, 17 + i, i + 1] for i in range(15)] + [[i + 1, 17 + i, 16 + i, i] for i in range(15)], 'tarp', '#4c6474', ang=80)
    for x in (-.28, .02): M.strut((x, .02, .488), (x, 1.62, .488), .03, .02, 'steel', '#dddddd')
    for y in np.arange(.3, 1.6, .28): M.cyl((-.28, y, .488), (.02, y, .488), .012, 6)
    M.b2((-.98, .02, .44), (-.35, .28, .485), 'wood', W, .008); M.b2((.10, .02, .44), (.98, .28, .485), 'wood', W, .008); return M.bake(30, .7)
def desk(name, v):  # 1.8 (x) x 1.0 (z) x .95, back at -z, sits against the hull
    M = Mesh(name); W = '#c9b28e'; M.b2((-.9, .72, -.5), (.9, .77, .44), 'wood', W, .012); M.b2((-.88, .75, -.5), (.88, .95, -.46), 'wood', W, .006); [M.b2((x * .9 - x * .04, 0, -.48), (x * .9, .72, .42), 'wood', W, .008) for x in (-1, 1)]; M.b2((.36, .04, -.45), (.86, .72, .40), 'wood', W, .006); [M.b2((.38, .06 + i * .22, .40), (.84, .26 + i * .22, .42), 'wood', '#d8c4a0', .008) for i in range(3)]; [M.b2((.55, .15 + i * .22, .42), (.67, .17 + i * .22, .445), 'steel', '#dddddd', .003) for i in range(3)]
    M.lathe([(.17, .40), (.18, .42), (.18, .46), (.16, .48)], 14, 'rubber', '#8a5a44', (-.25, 0, .22)); [M.strut((-.25, .42, .22), (-.25 + .2 * np.cos(a), .01, .22 + .2 * np.sin(a)), .022, .022, 'steel', '#bbbbbb') for a in np.arange(4) * P2 + .7]
    M.b2((-.10, .77, -.40), (.10, .79, -.22), 'paint', DK, .004); M.b2((-.015, .78, -.34), (.015, .9, -.31), 'paint', DK); 
    screen(M, (0, .95 + .10, -.33), .46, .29, ['scr_log', 'tv', 'scr_chart'][v], (-.06, .12, 0)); M.quad((-.02, .772, .10), .34, .135, 'decal', 'keyboard', (-P2, 0, .05), off=.004)
    M.lathe([(.034, 0), (.038, .085)], 10, 'paint', ['#b0402e', '#2f6a8a', '#d9d4c4'][v], (-.45, .77, -.05), capt=False); M.quad((-.62, .772, .12), .19, .27, 'decal', 'paper', (-P2, .3, 0), off=.003); M.quad((-.55, .773, .0), .19, .27, 'decal', 'chart', (-P2, -.25, 0), off=.005); M.quad((.55, .772 + .13, -.40), .60, .22, 'decal', 'books', (0, 0, 0), off=.02) ; M.b2((.26, .77, -.44), (.84, .86, -.39), 'paint', '#5a4a40', .004)
    M.lathe([(.07, 0), (.07, .02), (.012, .03), (.010, .32)], 12, 'steel', '#cccccc', (-.74, .77, -.30)); M.lathe([(.10, 0), (.05, .12), (.02, .13)], 12, 'paint', '#d9a441', (-.68, 1.03, -.26), (.3, 0, -.4), capb=False); M.sw((-.665, 1.035, -.255), (.07, .012, .07), 'warm', rot=(.3, 0, -.4)); return M.bake(30, .7)
def table(name, w, d, v):  # standing mess table, w (x) x d (z) x .95 : plank top with fiddle rail, pedestal cabinet, things on top
    M = Mesh(name); W = '#b98f5e'; hw, hd = w / 2, d / 2; n = max(2, round(min(w, d) / .28)); lx = w > d
    for i in range(n): q = -min(hw, hd) + (i + .5) * min(w, d) / n; M.box((0, .845, q) if lx else (q, .845, 0), (w - .02, .05, d / n - .004) if lx else (w / n - .004, .05, d - .02), 'wood', W, .005)
    for s in (-1, 1): M.b2((-hw, .82, s * hd - s * .025), (hw, .90, s * hd), 'wood', '#8f6a42', .008); M.b2((s * hw - s * .025, .82, -hd), (s * hw, .90, hd), 'wood', '#8f6a42', .008)
    M.b2((-hw + .10, .08, -hd + .12), (hw - .10, .82, hd - .12), 'panel', '#51707c', .012); M.b2((-hw + .16, 0, -hd + .18), (hw - .16, .09, hd - .18), 'paint', DK, 0)
    for s in (-1, 1):
        if lx: M.cyl((-hw + .1, .24, s * (hd - .05)), (hw - .1, .24, s * (hd - .05)), .022, 7, 'steel')
        else: M.cyl((s * (hw - .05), .24, -hd + .1), (s * (hw - .05), .24, hd - .1), .022, 7, 'steel')
    def sp(x, z): return (x, .87, z)
    L = hw if lx else hd
    for i, t in enumerate(np.linspace(-L * .78, L * .78, 3 if L < 1.3 else 5)):
        o = .22 * (1 if (i + v) % 2 else -1); x, z = (t, o * .7) if lx else (o, t); k = (i * 2 + v) % 4
        if k == 0: M.b2((x - .19, .872, z - .13), (x + .19, .885, z + .13), 'paint', '#8b9196', .006); M.lathe([(.05, 0), (.10, .018), (.105, .022)], 14, 'paint', '#ece9e0', (x - .04, .885, z)); M.lathe([(.055, .012), (.0, .03)], 8, 'tarp', '#a8562c', (x - .04, .888, z), capb=False, capt=False); M.lathe([(.032, 0), (.036, .08)], 9, 'paint', '#ece9e0', (x + .12, .885, z - .05), capt=False)
        if k == 1: M.lathe([(.03, 0), (.032, .10), (.012, .15), (.012, .19)], 9, 'paint', '#a8231a', sp(x, z)); M.lathe([(.028, 0), (.028, .09), (.012, .13)], 9, 'paint', '#d9a441', sp(x + .09, z + .03)); M.box((x + .02, .91, z + .11), (.13, .08, .06), 'steel', '#dddddd', .006)
        if k == 2: M.lathe([(.034, 0), (.038, .085)], 10, 'paint', ['#b0402e', '#2f6a8a', '#ece9e0'][i % 3], sp(x, z), capt=False); M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#ece9e0', sp(x + .16, z + .06), capt=False); [M.quad((x - .15 + c * .035, .873 + c * .001, z + c * .01), .06, .085, 'decal', 'po1' if c % 2 else 'paper', (-P2, c * .35, 0), off=.002) for c in range(5)]
        if k == 3: M.quad((x, .873, z), .30, .21, 'decal', 'chart', (-P2, .4, 0), off=.002); M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#2f6a8a', sp(x + .2, z), capt=False)
    return M.bake(32, .7)
def counter(name, w, v):  # w x .8 x 1.1, front faces +z
    M = Mesh(name); hw = w / 2; M.b2((-hw + .03, .10, -.36), (hw - .03, 1.02, .34), 'panel', '#d2cfc2', .01); M.b2((-hw + .06, 0, -.33), (hw - .06, .10, .28), 'paint', DK, 0); M.b2((-hw, 1.02, -.40), (hw, 1.065, .40), 'steel' if v else 'wood', '#dfe3e4' if v else '#8f6a42', .012); n = round(w / .6)
    for i in range(n): x = -hw + .05 + (w - .1) * (i + .5) / n; M.b2((x - (w - .1) / n / 2 + .012, .14, .34), (x + (w - .1) / n / 2 - .012, .98, .358), 'wood' if not v else 'panel', '#b98f5e' if not v else '#5a7c88', .008)
    M.cyl((-hw + .05, .22, .385), (hw - .05, .22, .385), .02, 7)
    if v:  # galley: coffee machine, tray rail, warmers
        M.b2((-1.2, 1.065, -.34), (-.72, 1.07, .1), 'steel', '#cccccc', 0); M.b2((-1.22, 1.07, -.36), (-.70, 1.60, -.02), 'steel', '#c9ced2', .02); M.b2((-1.18, 1.30, -.04), (-.74, 1.54, .10), 'paint', DK, .02); M.quad((-.96, 1.44, .101), .30, .14, 'sign', 'leds', off=.003); [M.cyl((x, 1.22, .04), (x, 1.31, .04), .022, 8) for x in (-1.08, -.84)]; [M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#ece9e0', (x, 1.07, .04), capt=False) for x in (-1.08, -.84, -.6)]
        for i in range(3): x = -.18 + i * .42; M.b2((x - .19, 1.065, -.30), (x + .19, 1.10, .22), 'steel', '#dfe3e4', .008); M.lathe([(.17, 0), (.16, .05), (.10, .10), (.02, .12)], 14, 'steel', '#d5dadd', (x, 1.10, -.04)); M.cyl((x - .04, 1.24, -.04), (x + .04, 1.24, -.04), .012, 6, 'rubber')
        [M.b2((1.08 - .15, 1.066 + i * .02, -.24), (1.08 + .19, 1.076 + i * .02, .24), 'paint', '#a8562c' if i % 3 else '#8b9196', .004) for i in range(6)]
    else:
        screen(M, (.7, 1.30, -.05), .50, .31, 'scr_cctv', (-.1, np.pi, 0)); M.b2((.62, 1.065, -.16), (.78, 1.08, .06), 'paint', DK, .004); M.b2((.685, 1.07, -.06), (.715, 1.28, -.02), 'paint', DK); M.quad((.70, 1.067, -.27), .30, .12, 'decal', 'keyboard', (-P2, np.pi, 0), off=.003) ; M.quad((-.5, 1.067, .1), .20, .28, 'decal', 'paper', (-P2, .3, 0), off=.003); M.b2((-1.3, 1.065, -.2), (-1.05, 1.13, .12), 'rubber', '#777777', .012); M.tube([(-1.27, 1.15, -.15), (-1.27, 1.17, .08)], .025, 7, 'rubber', '#777777'); M.lathe([(.03, 0), (.045, .02), (.04, .05), (.01, .06)], 12, 'steel', '#d9b84a', (-.1, 1.065, .25)); M.quad((0, .60, .36), .5, .5, 'decal', 'emblem', off=.003)
    return M.bake(34, .7)
def sofa(name, w, t):  # w x 1.1 x .95, back at -z
    M = Mesh(name); hw = w / 2; M.b2((-hw + .04, .06, -.50), (hw - .04, .30, .48), 'wood', '#6b4a32', .01); M.b2((-hw, .06, -.55), (hw, .95, -.36), 'leather', t, .06, seg=2, ang=80); [M.b2((s * hw - s * .20, .06, -.52), (s * hw, .64, .54), 'leather', t, .06, seg=2, ang=80) for s in (-1, 1)]; n = round((w - .4) / .7); q = (w - .4) / n
    for i in range(n): x = -hw + .2 + q * (i + .5); M.box((x, .37, .08), (q - .012, .17, .86), 'leather', t, .055, seg=2, ang=80); M.box((x, .68, -.30), (q - .02, .46, .18), 'leather', t, .06, rot=(-.16, 0, 0), seg=2, ang=80)
    M.box((-hw + .42, .60, -.10), (.40, .36, .14), 'tarp', '#c9782e', .06, rot=(-.4, .3, .1), seg=2, ang=80); 
    V = [(hw - .24 + .20 * a, y, z) for a in (-1, 1) for y, z in ((.93 + .02, -.58), (.965, -.45), (.955, -.34), (.55, -.20), (.47, .1), (.468, .30))]; M.add(V, [[i, i + 1, i + 7, i + 6] for i in range(5)], 'tarp', '#7a8f6a', at=(-.35, 0, 0), ang=80); return M.bake(34, .7)
# ---------------------------------------------------------------- bridge
def helm():  # 6.0 x 1.0 x 1.15. operator stands at +z looking north (-z), screens face +z
    M = Mesh('helm'); T, K = '#7d919b', '#20272c'
    for x0, x1 in ((-3, -1.02), (-.98, .98), (1.02, 3)): M.extrude([(-.50, 0), (.36, 0), (.36, .62), (.50, .74), (.50, .80), (-.10, .96), (-.22, 1.15), (-.50, 1.15)], x1 - x0, 'panel', T, ((x0 + x1) / 2, 0, 0), (0, -P2, 0), b=.014)
    a = np.arctan2(.16, .60); s2 = np.arctan2(.12, .19)
    def top(x, z, w, h, c, m='sign'): y = .80 + (.50 - z) * np.tan(a); M.quad((x, y, z), w, h, m, c, (-P2 + a, 0, 0), off=.013)
    M.box((-2, .882, .2), (1.86, .012, .52), 'paint', K, .003, rot=(a, 0, 0)); M.box((0, .882, .2), (1.86, .012, .52), 'paint', K, .003, rot=(a, 0, 0)); M.box((2, .882, .2), (1.86, .012, .52), 'paint', K, .003, rot=(a, 0, 0))
    top(-2.45, .2, .62, .40, 'scr_radar'); top(-1.72, .2, .62, .40, 'scr_chart'); top(1.72, .2, .62, .40, 'scr_engine'); top(2.45, .2, .62, .40, 'scr_tank'); top(-.62, .2, .50, .33, 'scr_helm'); top(.62, .2, .50, .33, 'scr_wx'); top(0, .40, .30, .12, 'leds'); [top(x, .22, .20, .20, 'keys') for x in (-2.09, 2.09, -1.28, 1.28)]
    for i, c in enumerate(['scr_helm', 'scr_radar', 'scr_wx', 'scr_power', 'scr_cctv', 'scr_log', 'scr_engine']): M.quad((-2.55 + i * .85, 1.052, -.158), .34, .16, 'sign', c, (-s2 - .0 - (P2 - s2) * .0 - .55, 0, 0), off=.012) if i != 3 else None
    M.cyl((0, .90, .06), (0, 1.02, .20), .04, 10, 'rubber'); W = Mesh('w'); wheel(W, (0, 0, 0), .19, 'z', '#22262a', 4, .018, 'rubber')
    for m, q in W.parts.items(): R = Rm((-.75, 0, 0)); M.parts.setdefault(m, []).extend((P @ R.T + (0, 1.04, .22), N @ R.T, U, C, R @ cc + (0, 1.04, .22), o) for P, N, U, C, cc, o in q)
    for x in (-1.12 + 2.2, 1.2): M.box((x, .93, .36), (.10, .16, .06), 'paint', DK, .01, rot=(.3, 0, 0)); M.cyl((x - .05, 1.02, .39), (x + .05, 1.02, .39), .022, 8, 'paint', RE)
    M.cyl((-3 + .1, .72, .525), (3 - .1, .72, .525), .016, 7, 'steel') ; [M.box((x, .72, .50), (.03, .03, .05), 'steel', '#dddddd', 0) for x in np.linspace(-2.85, 2.85, 7)]
    for x in np.linspace(-2.7, 2.7, 10): M.b2((x - .27, .08, .36), (x + .27, .60, .372), 'panel', '#92a5ae', .004); M.b2((x - .27, .08, -.512), (x + .27, 1.08, -.50), 'panel', '#92a5ae', .004); M.box((x, .9, -.514), (.36, .02, .008), 'rubber', '#222222', 0); M.box((x, .85, -.514), (.36, .02, .008), 'rubber', '#222222', 0)
    M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#ece9e0', (2.86, 1.15, -.38), capt=False); M.box((-2.8, 1.19, -.36), (.20, .07, .13), 'rubber', '#777777', .02); [M.cyl((-2.85 + i * .1, 1.19, -.44), (-2.85 + i * .1, 1.19, -.27), .038, 9, 'rubber', '#777777') for i in range(2)]; M.quad((1.0, 1.152, -.36), .28, .2, 'decal', 'paper', (-P2, .5, 0), off=.002); M.sw((0, .06, .345), (5.7, .015, .012), 'blue'); return M.bake(32, .9)
def navdesk(name, cs):  # 3.4 x 1.0 x 1.15
    M = Mesh(name); T, K = '#7d919b', '#20272c'; M.extrude([(-.50, 0), (.36, 0), (.36, .66), (.50, .76), (.50, .82), (-.06, .90), (-.06, .94), (-.50, .94)], 3.38, 'panel', T, rot=(0, -P2, 0), b=.014); a = np.arctan2(.08, .56)
    for i, c in enumerate(cs): x = -1.12 + i * 1.12; screen(M, (x, 1.03 + .12 * 0, -.20), .86 if 0 else .72, .23, c, (-.12, 0, 0), d=.06); M.quad((x, .862, .22), .40, .16, 'decal', 'keyboard', (-P2 + a, 0, 0), off=.006); M.quad((x + .38, .866, .2), .18, .18, 'sign', 'keys', (-P2 + a, 0, 0), off=.006)
    for x in np.linspace(-1.36, 1.36, 5): M.b2((x - .31, .08, .36), (x + .31, .62, .372), 'panel', '#92a5ae', .004); M.b2((x - .31, .08, -.512), (x + .31, .88, -.50), 'panel', '#92a5ae', .004)
    M.b2((-1.69, .90, -.50), (1.69, 1.15, -.42), 'panel', T, .01); M.cyl((-1.6, .74, .525), (1.6, .74, .525), .016, 7, 'steel'); M.tube([(1.5, .9, -.1), (1.5, 1.05, -.06), (1.42, 1.10, .1)], .01, 5, 'steel'); M.sw((1.42, 1.095, .1), (.05, .012, .05), 'warm'); M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#2f6a8a', (-1.55, .85, .2), capt=False); M.sw((0, .06, .345), (3.2, .015, .012), 'blue'); return M.bake(32, .8)
def charttable():  # 3.0 x 1.6 x 1.0
    M = Mesh('charttable'); W = '#7d5a3a'; M.b2((-1.5, .93, -.8), (1.5, .985, .8), 'wood', W, .014); [M.b2((-1.5, .95, s * .8 - s * .03), (1.5, 1.0, s * .8), 'wood', '#5f432b', .006) for s in (-1, 1)]; M.b2((-1.42, .08, -.72), (1.42, .93, .72), 'panel', '#74868f', .012); M.b2((-1.36, 0, -.66), (1.36, .09, .66), 'paint', DK, 0)
    for s in (-1, 1):
        for c in range(2):
            for i in range(6): x = -.71 + c * 1.42; M.b2((x - .67, .12 + i * .133, s * .72), (x + .67, .24 + i * .133, s * .735), 'wood', '#8f6a42', .005); [M.box((x + q, .19 + i * .133, s * .742), (.12, .018, .016), 'steel', '#d9b84a', .003) for q in (-.35, .35)]
    M.quad((-.2, .986, .02), 1.5, 1.0, 'decal', 'chart', (-P2, 0, .04), off=.003); M.quad((.9, .986, -.2), .75, .5, 'decal', 'chart', (-P2, 0, 1.4), off=.005); M.quad((1.1, .986, .4), .24, .34, 'decal', 'paper', (-P2, .4, 0), off=.006); M.strut((-.7, 1.0, .1), (.25, 1.0, -.3), .05, .008, 'glass' if 0 else 'steel', '#d9b84a'); [M.cyl((x, .99, z), (x, 1.02, z), .035, 12, 'steel', '#d9b84a') for x, z in ((-.88, .42), (.48, .44), (-.85, -.42))]; M.lathe([(.034, 0), (.038, .085)], 10, 'paint', '#b0402e', (1.3, .99, -.55), capt=False)
    M.cyl((-1.3, .98, -.65), (-1.3, 1.45, -.65), .013, 7); M.tube([(-1.3, 1.45, -.65), (-1.2, 1.55, -.55), (-1.0, 1.55, -.35)], .011, 6, 'steel'); M.lathe([(.09, 0), (.05, .09), (.02, .1)], 12, 'paint', '#22262a', (-1.0, 1.46, -.35), capb=False); M.sw((-1.0, 1.462, -.35), (.08, .01, .08), 'warm'); M.lathe([(.11, 0), (.13, .02), (.13, .10), (.11, .13), (.0, .15)], 18, 'steel', '#d9b84a', (.95, .985, .05) if 0 else (-1.28, .985, .2)); return M.bake(32, .8)
def rackIT():  # 2.8 x 1.0 x 2.2, front +z
    M = Mesh('rackIT'); M.b2((-1.4, .04, -.5), (1.4, 2.2, .44), 'panel', '#2f383f', .012)
    for i in range(4):
        x = -1.05 + i * .7; M.b2((x - .33, .08, .44), (x + .33, 2.14, .465), 'paint', DK, .008); M.b2((x + .26, 1.0, .465), (x + .29, 1.25, .49), 'steel', '#dddddd', .004)
        for k in range(9): y = .22 + k * .205; M.b2((x - .28, y, .462), (x + .22, y + .17, .474), 'paint', '#3a4148' if (k + i) % 3 else '#22272b', .004); M.quad((x - .05 + .05 * (k % 2), y + .085, .4745), .34, .13, 'sign', 'leds', off=.002) if (k * 3 + i * 2) % 5 < 3 else [M.box((x - .03, y + .05 + q * .035, .475), (.40, .014, .006), 'rubber', '#222222', 0) for q in range(3)]
    M.quad((-.35, 1.65, .476), .44, .28, 'sign', 'scr_log', off=.004); [M.tube([(x, 2.18, 0), (x, 2.5, 0)], .03, 6) for x in (-1.1, -1.02, .3, .38, .46)]; return M.bake(28, .8)
def captchair():  # 1.0 x 1.0 x 1.25, faces -z
    M = Mesh('captchair'); L = '#6a4a36'; M.lathe([(.30, 0), (.30, .03), (.10, .06), (.06, .10), (.06, .42), (.12, .46)], 18, 'steel', '#c9ced2'); M.box((0, .53, -.02), (.56, .15, .56), 'leather', L, .06, seg=2, ang=80); M.box((0, .90, .28), (.54, .66, .15), 'leather', L, .06, rot=(-.14, 0, 0), seg=2, ang=80); M.box((0, 1.17, .34), (.34, .16, .13), 'leather', L, .05, rot=(-.14, 0, 0), seg=2, ang=80)
    for s in (-1, 1): M.box((s * .37, .72, -.02), (.12, .07, .52), 'leather', DK, .03, seg=2); M.strut((s * .36, .46, .1), (s * .37, .70, .1), .05, .08, 'paint', DK, .01); M.box((s * .37, .78, -.20), (.10, .03, .16), 'paint', DK, .008); M.quad((s * .37, .796, -.20), .08, .13, 'sign', 'keys', (-P2, 0, 0), off=.002)
    M.b2((-.2, .12, -.45), (.2, .15, -.25), 'steel', '#aaaaaa', .006); M.strut((0, .13, -.3), (0, .13, 0), .05, .03, 'steel'); return M.bake(36, .7)
if __name__ == '__main__':
    S = [vent(), lashbin(), hatch('hatchL', 8.4, 7.2), hatch('hatchS', 5.2, 5.2), ballast(), armcase(), tag('tagA', 'crateA'), tag('tagB', 'crateB'), stem(), scanner(), craneblock(), chain('m_chain3', 2.6), chain('m_chain5', 4.6), pendant(), striplamp(), beaconlamp(), extinguisher(), lifering(), camera(), genset(), pumpset(), pumpset('pumpsetB', '#8e5a2a'), locker('locker24', 2.4, .8, '#5f7f74'), locker('locker16', 1.6, .7, '#b7c2c4', 3), locker('locker32', 3.2, .8, '#6f8f9a'), consoleE(), valvestand(), valvewheel(), bunk('bunk0', '#2f5a7a', '#a8562c'), bunk('bunk1', '#6a7f52', '#8a3a34'), bunk('bunk2', '#c08a3a', '#3f4f6a'), desk('desk0', 0), desk('desk1', 1), desk('desk2', 2), table('table0', 1.1, 3.0, 0), table('table1', 1.1, 3.0, 1), table('table2', 2.4, 1.1, 2), counter('counterD', 3.4, 0), counter('counterG', 3.0, 1), sofa('sofa0', 3.2, '#7a4a34'), sofa('sofa1', 3.2, '#3f5f6e'), helm(), navdesk('navdesk0', ['scr_radar', 'scr_wx', 'scr_chart']), navdesk('navdesk1', ['scr_cctv', 'scr_log', 'scr_power']), charttable(), rackIT(), captchair()]
    write_glb(os.path.join(MODELS, 'ship_props.glb.bin'), S)
