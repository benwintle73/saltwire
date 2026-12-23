# Bridge: glazed on three sides, overhead console, screens; outside the wings, the foredeck and the cargo ahead.
from ship_lib import *
H = 3.4; W, DW = '#e6e9e7', '#6d8894'
def build(P):
    M, B, G = Mesh('w_bridge'), Mesh('w_bow'), Mesh('w_glass')
    # sills with cable trunk, instrument shelf
    for a, b, f in ((-13.78, 13.78, 'n'),):
        n = 16
        for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; M.b2((x0 + .004, .1, -186.1), (x1 - .004, .96, -185.88), 'panel', DW, .008); i % 2 or [M.box(((x0 + x1) / 2, .3 + k * .05, -185.877), (1.1, .014, .008), 'rubber', '#222222', 0) for k in range(5)]
        M.b2((-13.8, .94, -186.12), (13.8, 1.0, -185.86), 'steel', '#c9cdcc', .008); M.b2((-13.8, 0, -186.1), (13.8, .11, -185.87), 'rubber', '#33383b', .004)
    for s in (-1, 1):
        for i in range(12): z0, z1 = -186 + 20 * i / 12, -186 + 20 * (i + 1) / 12; M.b2((s * 13.78, .1, z0 + .004), (s * 14.02, .96, z1 - .004), 'panel', DW, .008)
        M.b2((s * 13.76, .94, -186), (s * 14.04, 1.0, -166), 'steel', '#c9cdcc', .008); M.b2((s * 13.77, 0, -186), (s * 14, .11, -166), 'rubber', '#33383b', .004); M.cyl((s * 13.68, .86, -185.6), (s * 13.68, .86, -170), .018, 7, 'steel', '#e8e4da')
    # mullions raked outward, header, wipers, glass
    xs = np.linspace(-13.9, 13.9, 13)
    for x in xs: M.b2((x - .045, 1.0, -186.10), (x + .045, H, -185.93), 'panel', W, .008)
    M.b2((-14, 3.12, -186.12), (14, H, -185.90), 'panel', W, .008); G.quad((0, 2.1, -186.0), 27.8, 2.2, 'glass', [0, 0, 1, 1], off=0)
    for a, b in zip(xs[1:-1:2], xs[2::2]): M.strut((a + .5, 3.05, -186.14), (a + 1.3, 1.5, -186.10), .03, .02, 'rubber', '#222222'); M.strut((a + 1.05, 1.1, -186.10), (a + 1.52, 2.0, -186.10), .025, .015, 'rubber', '#222222')
    for s in (-1, 1):
        for z in np.linspace(-186, -166.1, 10): M.b2((s * 13.86, 1.0, z - .045), (s * 14.0, H, z + .045), 'panel', W, .008)
        M.b2((s * 13.84, 3.12, -186), (s * 14.02, H, -166), 'panel', W, .008); G.quad((s * 13.9, 2.1, -176), 19.8, 2.2, 'glass', [0, 0, 1, 1], (0, P2, 0), off=0)
        M.b2((s * 9.4 - .22, 0, -176.42), (s * 9.4 + .22, H, -175.98), 'panel', W, .02); M.b2((s * 9.4 - .24, 0, -176.44), (s * 9.4 + .24, .12, -175.96), 'rubber', '#33383b', .006); dec(M, (s * 9.4, 1.6, -175.98), .3, .375, 's_first' if s < 0 else 's_fire'); screen(M, (s * 9.4 - s * .24, 1.75, -176.2), .34, .22, 'scr_log', (0, -s * P2, 0), d=.03)
        # wing control stands against the side glass
        M.b2((s * 13.3 - .28, 0, -182.6), (s * 13.3 + .40, 1.05, -181.2), 'panel', DW, .02); M.add([(s * 12.98, 1.05, -181.2), (s * 13.72, 1.28, -181.2), (s * 13.72, 1.28, -182.6), (s * 12.98, 1.05, -182.6)], [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'paint', '#1c2226'); screen(M, (s * 13.5, 1.5, -181.9), .7, .42, 'scr_cctv' if s > 0 else 'scr_radar', (0, -s * P2, 0), d=.04); [M.cyl((s * 13.25, 1.13, z), (s * 13.22, 1.24, z), .025, 8, 'paint', c) for z, c in ((-181.45, RE), (-182.35, YE))]
    # back wall
    for a, b in ((-13.9, -1.2), (1.2, 13.9)):
        n = 10
        for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; M.b2((x0 + .004, .1, -166.15), (x1 - .004, 1.0, -166), 'panel', DW, .006); M.b2((x0 + .004, 1.04, -166.15), (x1 - .004, H, -166), 'panel', W, .006)
        M.b2((a, .99, -166.17), (b, 1.05, -166), 'wood', '#7a4a2a', .004); M.b2((a, 0, -166.165), (b, .11, -166), 'rubber', '#33383b', .004)
    M.b2((-1.2, 2.5, -166.15), (1.2, H, -166), 'panel', W, .006); lit(M, (0, 2.8, -166.18), 1.4, .46, 'crewlift', 'n')
    for s in (-1, 1): M.b2((s * 1.2, 0, -166.2), (s * 1.32, 2.5, -166.0), 'steel', '#d2d6d6', .01)
    M.quad((-3.9, 1.95, -166.155), 2.6, 1.55, 'decal', 'chart', (0, np.pi, 0), off=.0); M.b2((-5.25, 1.14, -166.17), (-2.55, 1.17, -166.14), 'wood', '#7a4a2a', 0); M.b2((-5.25, 2.73, -166.17), (-2.55, 2.76, -166.14), 'wood', '#7a4a2a', 0); lit(M, (3.6, 2.0, -166.18), 2.0, 1.2, 'scr_cctv', 'n'); lit(M, (6.4, 2.0, -166.18), 1.5, .95, 'scr_wx', 'n'); lit(M, (-6.8, 2.0, -166.18), 1.4, .9, 'keys', 'n'); lit(M, (8.4, 2.05, -166.18), 1.1, .7, 'scr_tank', 'n'); P('bridge', 'extinguisher', 1.7, 0, -166.16, np.pi); P('bridge', 'extinguisher', -1.7, 0, -166.16, np.pi); P('bridge', 'lifering', -8.6, 1.4, -166.16, np.pi); M.quad((0, 3.12, -166.155), 1.6, .26, 'decal', 'shipname', (0, np.pi, 0), off=0) if 0 else None
    # ceiling: dark acoustic tiles, light slots, overhead console with screens above the front glass
    M.quad((0, H, -176), 28, 20.2, 'panel', [0, 0, 20, 14], (P2, 0, 0), tint='#8f9ba1')
    for x in np.arange(-13, 13.1, 2.0): M.b2((x - .02, H - .02, -186), (x + .02, H, -166), 'panel', '#707b81', 0)
    for z in np.arange(-184.4, -166, 2.4): M.b2((-13.9, H - .02, z - .02), (13.9, H, z + .02), 'panel', '#707b81', 0)
    M.b2((-10.4, 2.92, -185.6), (10.4, H, -184.75), 'panel', DW, .03)
    for i, c in enumerate(['scr_wx', 'scr_engine', 'scr_helm', 'scr_radar', 'scr_helm', 'scr_tank', 'scr_log']): x = (i - 3) * 2.75; screen(M, (x, 3.05, -184.62), 1.05, .52, c, (.28, 0, 0), d=.05); M.quad((x + 1.25, 3.16, -184.745), 1.0, .24, 'sign', 'leds', off=.002)
    M.b2((-2.2, 3.08, -180.2), (2.2, H, -179.2), 'panel', DW, .02) if 0 else None; M.cyl((-3.4, 2.5, -184.8), (-3.4, 2.95, -184.8), .015, 6, 'steel')
    for s in (-1, 1): M.b2((s * 7.4 - 1.3, H - .10, -178.6), (s * 7.4 + 1.3, H, -178.4), 'steel', '#9aa0a2', .008); M.sw((s * 7.4, H - .104, -178.5), (2.3, .012, .05), 'blue')
    for s in (-1, 1): M.cyl((s * 3.35, 1.02, -180.75), (s * 3.35, 1.02, -183.9), .02, 7, 'steel', '#e8e4da') if 0 else None
    # floor detail: threshold, cable covers, mat round the helm
    dec(M, (0, .003, -180.6), 4.2, 1.7, 'rug', 'u', tint='#7f98c0'); dec(M, (0, .003, -171), 1.7, 1.7, 'emblem', 'u', tint='#b8c4d0'); M.b2((-1.2, 0, -166.2), (1.2, .012, -165.8), 'steel', '#c0c0bc', 0)
    # brow and bridge wings outside
    M.b2((-15.2, 3.42, -187.4), (15.2, 3.62, -165.6), 'panel', W, .03)
    # ---- outside: catwalk under the windows, then the ship ahead, deck 16 m down
    B.b2((-14.4, -.35, -187.3), (14.4, -.2, -186.15), 'panel', '#c9cdca', 0); B.rail([(-14.4, -.2, -187.25), (14.4, -.2, -187.25)], 1.0, 2.2, WHT, seg=5)
    for s in (-1, 1): B.b2((s * 14.1, -.35, -187.3), (s * 20, -.15, -180.5), 'panel', '#c9cdca', .02); B.b2((s * 14.1, -.15, -187.3), (s * 20, .85, -187.18), 'panel', W, .01); B.b2((s * 19.88, -.15, -187.3), (s * 20, .85, -180.5), 'panel', W, .01); B.b2((s * 14.1, -.15, -180.6), (s * 20, .85, -180.5), 'panel', W, .01); B.cyl((s * 19.4, .8, -186.8), (s * 19.4, 1.9, -186.8), .05, 8, 'paint', W); B.lathe([(.001, 0), (.24, .02), (.26, .30), (.2, .38), (.001, .40)], 14, 'steel', '#cccccc', (s * 19.4, 1.9, -186.8)); B.sw((s * 20.02, .3, -184), (.05, .22, .5), 'green' if s > 0 else 'red')
    Y = -17.0; b0, tip = -190, -338; f = lambda t: 15.2 * (1 - max(0, (t - .62) / .38) ** 2.3); T = np.linspace(0, 1, 40)
    for a, b in zip(T[:-1], T[1:]):
        za, zb = b0 + (tip - b0) * a, b0 + (tip - b0) * b; wa, wb = f(a), f(b); ya = Y + 2.2 * max(0, (a - .75) / .25) ** 2; yb = Y + 2.2 * max(0, (b - .75) / .25) ** 2
        B.add([(-wa, ya, za), (wa, ya, za), (wb, yb, zb), (-wb, yb, zb)], [[0, 1, 2, 3]], 'paint', OX, uv=lambda v, n: np.array([v[0], v[2]]) / 6)
        for s in (-1, 1): V = [(s * wa, ya + 1.3, za), (s * wb, yb + 1.3, zb), (s * wb, yb, zb), (s * wa, ya, za)]; B.add(V, [[0, 1, 2, 3], [3, 2, 1, 0]], 'paint', '#c3c8c6'); B.add([(s * wa, ya, za), (s * wb, yb, zb), (s * wb * .96, Y - 14, zb), (s * wa * .96, Y - 14, za)], [[0, 1, 2, 3] if s < 0 else [3, 2, 1, 0]], 'paint', '#27465e')
    for z in np.arange(-206, -322, -14.6):  # hatch coamings and lashing bridges between the bays
        w = f((b0 - z) / (b0 - tip)) - .6
        for y in (3.4, 7.2, 10.6 if z > -270 else 7.2): B.b2((-w, Y + y, z - .5), (w, Y + y + .18, z + .5), 'paint', YE, 0)
        for x in np.arange(-12.5, 12.6, 5): abs(x) < w and B.b2((x - .16, Y, z - .4), (x + .16, Y + (11.8 if z > -270 else 8.2), z + .4), 'paint', '#c8641c', 0)
        B.rail([(-w, Y + (10.78 if z > -270 else 7.38), z + .45), (w, Y + (10.78 if z > -270 else 7.38), z + .45)], 1.0, 2.6, YE, seg=4)
        [B.sw((s * (w - .4), Y + (12 if z > -270 else 8.4), z), (.3, .2, .3), 'warm') for s in (-1, 1)]
    zf = -326.5; B.cyl((0, Y + 1, zf), (0, Y + 17.5, zf), .42, 12, 'paint', WHT, r2=.2); B.b2((-2.2, Y + 11.5, zf - .1), (2.2, Y + 11.7, zf + .1), 'paint', WHT, 0); B.b2((-1, Y + 13.5, zf - .5), (1, Y + 13.6, zf + .5), 'paint', WHT, 0); B.sw((0, Y + 17.7, zf), (.4, .5, .4), 'white'); [B.lathe([(.7, 0), (.9, .1), (.5, .3), (.5, 1.0), (.9, 1.2), (.7, 1.3)], 14, 'paint', DK, (s * 3, Y + 1.8, -324), (0, 0, P2)) for s in (-1, 1)]; [B.strut((s * 6, Y + 1, zf + 5), (0, Y + 11, zf), .10, .10, 'steel') for s in (-1, 1)]
    cargo = []
    for k, z in enumerate(np.arange(-198.7, -320, -14.6)):
        w = f((b0 - z + 6) / (b0 - tip)) - .8
        for x in np.arange(-13.0, 13.1, 2.6):
            if abs(x) + 1.2 > w: continue
            top = (5 if k < 3 else 4 if k < 6 else 3) - (rng.random() < .28) - (rng.random() < .12)
            for l in range(top): 
                if l >= top - 2 or abs(x) > 11 or l > 2: cargo.append([round(float(x), 2), round(Y + .6 + l * 2.6, 2), round(float(z), 2)])
    P['cargo'] = cargo; print(len(cargo), 'cargo boxes')
    occ = [b for b in boxes(z=(-186, -166)) if b['kind'] in ('helm', 'navdesk', 'charttable', 'rackIT', 'captchair')]
    bakez(M, occ, 20, 1.3); M_ = B.bake(8, 3.0, None); G.bake(2, .1, None); return [M, B, G]
if __name__ == '__main__':
    P = Place(); S = build(P); write_glb(os.path.join(MODELS, 'ship_bridge.glb.bin'), S); json.dump(P, open(os.path.join(MODELS, 'ship_bridge.json'), 'w'), separators=(',', ':'))
