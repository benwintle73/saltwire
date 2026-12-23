# Ship modelling helpers on top of level_lib: own atlas, pipes, gratings, doors, zone bake with outside occluders, prop placement list.
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import level_lib as LL
from level_lib import *
LL.ATLAS = json.load(open(os.path.join(TEX, 'ship_atlas.json'))); TILE.update(grate=.32, chrome=1., leather=.8)
YE, OR, RE, DK, GR, WHT, CRM, NV, GN, OX, SEA, CU = '#c9971f', '#c4561c', '#9a2a1e', '#2b2e31', '#8b9196', '#d9dcda', '#cfc9b4', '#27465e', '#3f6b52', '#6a3226', '#7f9a8c', '#b0693a'
GAP = 0 if LO else .004  # joint between wall plates; on a small screen it only flickers
if LO: LL.lo_seg = lambda seg, r: min(seg, 3 if r < .03 else 4 if r < .05 else 5 if r < .08 else 8 if r < .2 else 12 if r < .45 else 18 if r < .9 else 24)  # rounder than level 1: the triangle limit leaves room
P2 = np.pi / 2; LAYOUT = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and sys.argv[1].endswith('.json') else None
def boxes(*kinds, z=None): return [b for b in LAYOUT['boxes'] if (b['kind'] in kinds or not kinds) and (z is None or z[0] <= b['z'] <= z[1])]
def fillet(P, r, n=4):  # round the corners of a polyline
    P = [np.array(p, float) for p in P]; o = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); q = min(r, lu * .45, lv * .45); s, e = b + u / lu * q, b + v / lv * q
        o += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n)]
    return o + [P[-1]]
def pipe(M, P, r, tint=GR, mat='paint', seg=8, bend=2.6, flange=0, ftint=None, clip=0):
    M.tube(fillet(P, r * bend + .02), r, seg, mat, tint, caps=False); P = [np.array(p, float) for p in P]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a); d = (b - a) / L
        if flange and L > .5:
            n = max(1, int(L / flange))
            for i in range(n): c = a + d * L * (i + .5) / n; M.cyl(c - d * .022, c + d * .022, r * 1.7, seg + 2, mat, ftint or tint)
        if clip and L > .6:
            n = max(1, int(L / clip))
            for i in range(n): c = a + d * L * (i + .5) / n; M.box(c, np.where(np.abs(d) > .7, .05, r * 2.3), 'steel', '#999999', 0)
    return M
def wheel(M, c, r, axis='z', tint=RE, spokes=5, t=.016, mat='paint'):  # handwheel
    rot = {'z': (P2, 0, 0), 'x': (0, 0, P2), 'y': (0, 0, 0)}[axis]; W = Mesh('w'); a = np.linspace(0, 2 * np.pi, 21); W.tube([(r * np.cos(t_), 0, r * np.sin(t_)) for t_ in a], t, 6, mat, tint, caps=False)
    for k in range(spokes): q = k * 2 * np.pi / spokes; W.strut((0, 0, 0), (r * np.cos(q), 0, r * np.sin(q)), t * 1.5, t, mat, tint)
    W.cyl((0, -.03, 0), (0, .035, 0), r * .2, 10, 'steel'); R = Rm(rot); c = np.array(c, float)
    for m, q in W.parts.items(): M.parts.setdefault(m, []).extend((P @ R.T + c, N @ R.T, U, C, R @ cc + c, o) for P, N, U, C, cc, o in q)
    return M
def valve(M, c, r=.05, axis='y', wax=(0, 1, 0), tint=GR, wt=RE, wr=None):  # gate valve body with small handwheel standing off along wax
    c = np.array(c, float); w = np.array(wax, float); wr = wr or r * 2.4; M.box(c, (r * 3, r * 3, r * 3), 'paint', tint, r * .4); M.cyl(c, c + w * r * 4.6, r * .55, 7, 'steel'); wheel(M, c + w * r * 4.6, wr, 'xyz'[int(np.argmax(np.abs(w)))], wt, 4, max(.007, wr * .09)); return M
def gwalk(M, x0, x1, z0, z1, y, tint=YE, frame='#59626a', rails='', step=1.5, beam=.14):  # grating walkway, top at y. rails: any of n s e w
    V = [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)]; uv = lambda v, n: np.array([v[0], v[2]]) / .32
    M.add(V, [[0, 1, 2, 3]], 'grate', '#c8ccce', uv=uv, ao=.95); M.add([(a, y - .025, c) for a, _, c in V], [[3, 2, 1, 0]], 'grate', '#8c9092', uv=uv, ao=.7)
    for z in (z0, z1): M.b2((x0, y - beam, z - .03), (x1, y + .004, z + .03), 'paint', frame, 0)
    for x in (x0, x1): M.b2((x - .03, y - beam, z0), (x + .03, y + .004, z1), 'paint', frame, 0)
    long = x1 - x0 > z1 - z0; n = max(1, int((x1 - x0 if long else z1 - z0) / step))
    for i in range(1, n): t = i / n; M.b2(*(((x0 + (x1 - x0) * t - .025, y - beam, z0), (x0 + (x1 - x0) * t + .025, y - .03, z1)) if long else ((x0, y - beam, z0 + (z1 - z0) * t - .025), (x1, y - .03, z0 + (z1 - z0) * t + .025))), 'paint', frame, 0)
    for s in rails: a, b = dict(n=((x0, y, z0), (x1, y, z0)), s=((x0, y, z1), (x1, y, z1)), w=((x0, y, z0), (x0, y, z1)), e=((x1, y, z0), (x1, y, z1)))[s]; M.rail([a, b], 1.05, step, tint, seg=5)
    return M
def on(M, S, at, yaw=0): return M.merge(S, at, yaw)
def wtdoor(w=.8, h=1.85, t=WHT, sill=.12, wheel_=True, win=None):  # watertight door, faces +z, back at z 0, 7 cm proud
    D = Mesh('d'); D.b2((-w / 2 - .09, sill - .06, -.01), (w / 2 + .09, sill + h + .08, .022), 'paint', '#aeb4b4', .01)
    D.box((0, sill + h / 2, .035), (w, h, .036), 'paint', t, .016); [D.box((0, sill + h * q, .056), (w * .86, .05, .014), 'paint', t, .004) for q in (.2, .8)]; [D.box((s * w * .4, sill + h / 2, .056), (.05, h * .86, .014), 'paint', t, .004) for s in (-1, 1)]
    for y in (.22, .5, .78): D.cyl((-w / 2 - .02, sill + h * y - .06, .05), (-w / 2 - .02, sill + h * y + .06, .05), .02, 7, 'steel')
    for s in (-1, 1):
        for y in (.12, .5, .88): D.box((s * (w / 2 + .01), sill + h * y, .062), (.10, .03, .022), 'steel', '#dddddd', .004)
    if wheel_: wheel(D, (0, sill + h * .5, .085), .15, 'z', '#8e2a1e', 4, .011)
    if win: D.lathe([(.15, 0), (.15, .02), (.12, .03)], 16, 'steel', '#dddddd', (0, sill + h * .78, .05), (P2, 0, 0), capb=False, capt=False); D.quad((0, sill + h * .78, .062), .23, .23, 'sign', win)
    return D
def porthole(r=.2, card='dawn', t='#c8a24a', mat='steel'):  # faces +z
    D = Mesh('p'); D.lathe([(r * 1.35, 0), (r * 1.35, .02), (r * 1.2, .035), (r, .03), (r, .0)], 18, mat, t, (0, 0, 0), (P2, 0, 0), capb=False, capt=False); a = np.linspace(0, 2 * np.pi, 19)[:-1]; R = LL.ATLAS['signs'][card]; V = [(r * np.cos(q), r * np.sin(q), .006) for q in a]
    D.add(V, [list(range(18))], 'sign', uv=lambda v, n: (R[0] + (R[2] - R[0]) * (.5 + v[0] / r * .5), R[1] + (R[3] - R[1]) * (.5 + v[1] / r * .5)), ao=1.); [D.cyl((r * 1.2 * np.cos(q), r * 1.2 * np.sin(q), .03), (r * 1.2 * np.cos(q), r * 1.2 * np.sin(q), .045), .014, 6, 'steel') for q in np.arange(6) * np.pi / 3]; return D
def screen(M, c, w, h, card, rot=(0, 0, 0), bez='#15181b', d=.05, b=.012):  # monitor facing +z before rot
    R = Rm(rot); c = np.array(c, float); M.box(c, (w + .05, h + .05, d), 'paint', bez, b, rot=rot); M.quad(c + R @ np.array([0, 0, d / 2 + .003]), w, h, 'sign', card, rot); return M
def dec(M, c, w, h, card, face='s', roll=0, off=.004, tint='#ffffff'):  # decal on a wall. face = compass side it looks to (s=+z), 'u' = floor (top of text toward -z), 'd' = ceiling
    rot = dict(s=(0, 0, roll), n=(0, np.pi, roll), e=(0, P2, roll), w=(0, -P2, roll), u=(-P2, 0, roll), d=(P2, 0, roll))[face]
    if face == 'u' and roll: R = np.array(Matrix.Rotation(roll, 3, 'Y')) @ Rm((-P2, 0, 0)); r = LL.ATLAS['decals'][card]; V = [R @ np.array(v) + np.array(c) + (0, off, 0) for v in ((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0))]; return M.add(V, [[0, 1, 2, 3]], 'decal', tint, uv=[[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]], ao=1.)
    return M.quad(c, w, h, 'decal', card, rot, tint, off)
def lit(M, c, w, h, card, face='s', bez='#1a1d20', d=.08):  # boxed lit sign
    rot = dict(s=(0, 0, 0), n=(0, np.pi, 0), e=(0, P2, 0), w=(0, -P2, 0))[face]; return screen(M, c, w, h, card, rot, bez, d, .01)
def bakez(M, occ=(), rays=24, dist=1.6, ground=0., floor=.3):  # bake with extra solid boxes that belong to other meshes
    for b in occ: M.box((b['x'], b['y'], b['z']), (b['hx'] * 2, b['hy'] * 2, b['hz'] * 2), 'occ', b=0, rot=(0, b.get('yaw', 0), 0))
    M.bake(rays, dist, ground, floor); M.parts.pop('occ', None); M.ao.pop('occ', None); return M
class Place(dict):  # prop placements read by level.js: zone -> [name, x, y, z, yaw, sx, sy, sz]
    def __call__(s, zone, name, x, y, z, yaw=0, sx=1, sy=1, sz=1): s.setdefault(zone, []).append([name] + [round(float(v), 3) for v in (x, y, z, yaw, sx, sy, sz)])
def places(zone, P):  # both model sets share one placement list; the phone run only checks that it still agrees
    f, t = os.path.join(MODELS, f'ship_{zone}.json'), json.dumps(P, separators=(',', ':'))
    if LO: print('placements', 'same' if open(f).read() == t else 'DIFFER')
    else: open(f, 'w').write(t)
