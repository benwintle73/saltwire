# Fits the gloved hand to the guns. Voxelises the gun around each contact, then solves finger joints so that every phalanx
# rests on the surface without sinking in. Writes assets/models/weapons.json (poses, anchors, skeleton) in three.js axes.
import sys, json
from weapons_lib import *
import weapons_carbine as KV, weapons_shotgun as DH, weapons_longshore as LS, weapons_hands as H
from mathutils.bvhtree import BVHTree
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize

C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # blender -> three axes
VOX = 1.5


class Field:  # signed distance (mm) of a set of closed solids inside a box
    def __init__(s, obs, c, half):
        s.lo = np.array(c, float) - half; n = (2 * np.array(half) / VOX).astype(int) + 1; occ = np.zeros(n, bool); hi = s.lo + n * VOX; ys = s.lo[1] + np.arange(n[1]) * VOX + .013; zs = s.lo[2] + np.arange(n[2]) * VOX + .017
        for o in obs:
            v = np.array([p.co for p in o.data.vertices]); a, b = v.min(0), v.max(0)
            if (b < s.lo).any() or (a > hi).any() or len(o.data.polygons) < 4: continue
            t = BVHTree.FromPolygons([p.co for p in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
            for j in np.where((ys >= a[1]) & (ys <= b[1]))[0]:
                for k in np.where((zs >= a[2]) & (zs <= b[2]))[0]:
                    x = a[0] - 1; hits = []
                    while len(hits) < 24:
                        h = t.ray_cast(Vector((x, ys[j], zs[k])), Vector((1, 0, 0)))
                        if h[0] is None: break
                        hits.append(h[0].x); x = h[0].x + .01
                    for q in range(0, len(hits) - 1, 2): i0, i1 = [int(np.ceil((v_ - s.lo[0]) / VOX)) for v_ in hits[q:q + 2]]; occ[max(i0, 0):max(i1, 0), j, k] = True
        s.d = ((distance_transform_edt(~occ) - distance_transform_edt(occ)) * VOX).astype(np.float32)
    def __call__(s, P): return map_coordinates(s.d, ((P - s.lo) / VOX).T, order=1, mode='nearest')


def fk(n, a):  # joint positions for [mcp flex, spread, pip, dip] degrees relative to rest
    s = H.SK[n]; J = s['J']; R = H.rot(s['ab'], a[1]) @ H.rot(s['ax'], a[0]); p = J[0]; out = [p]
    for k, f in enumerate((0, a[2], a[3])): R = R @ H.rot(s['ax'], f) if k else R; p = p + R @ (J[k + 1] - J[k]); out.append(p)
    return np.array(out)


def lims(n):
    if n == 'thumb': return [(-28, 34), (-38, 30), (-14, 42), (-22, 58)]
    r = H.REST[H.FING.index(n)]; return [(-r[0] - 12, 88 - r[0]), (-11, 11), (-r[1], 104 - r[1]), (-r[2], 68 - r[2])]


def solve(field, M, tips=None, want=1., fixed=None):
    """M maps canonical hand mm -> gun mm. Returns joint angles and worst penetration."""
    pose, pen = {}, 0
    for n in H.FING + ['thumb']:
        r = H.SK[n]['r']; L = lims(n); ts = np.linspace(0, 1, 5)
        def pts(a): J = fk(n, a) @ M[:3, :3].T + M[:3, 3]; return np.concatenate([J[k] + (J[k + 1] - J[k]) * ts[:, None] for k in range(3)]), np.concatenate([r[k] + (r[k + 1] - r[k]) * ts for k in range(3)])
        tgt = (tips or {}).get(n)
        def cost(a):
            b = np.clip(a, [l[0] for l in L], [l[1] for l in L]); P, R = pts(b); g = field(P) - R * .93; c = 40 * np.sum(np.minimum(g, 0) ** 2) + 60 * np.sum((a - b) ** 2)
            if tgt is not None: c += 4 * np.sum((P[-1] - tgt) ** 2)
            else: c += want * (np.sum(np.clip(g[5:], 0, 60) ** 2) * .12 + np.clip(g[-1], 0, 60) ** 2 * .4)
            return c + .02 * np.sum((b - np.array([0, 0, 0, (b[2] * .5)])) ** 2) + .25 * b[1] ** 2 * (n != 'thumb')
        best = min((minimize(cost, x0, method='Nelder-Mead', options=dict(maxiter=900, xatol=.05, fatol=.01)) for x0 in ((-25, 0, -20, -8), (0, 0, 0, 0), (25, 0, 20, 5), (-10, 0, 40, 20), (5, 15, 5, 5), (5, -15, 5, 5))), key=lambda q: q.fun)
        a = np.clip(best.x, [l[0] for l in L], [l[1] for l in L]); P, R = pts(a); g = field(P) - R; pose[n] = [round(float(v), 2) for v in a]; pen = min(pen, g.min()); print(f'   {n:7s}', pose[n], 'gap tip %.1f min %.1f' % (g[-1], g.min()))
    return pose, pen


PALM = np.array([(20, 70, -16.5), (8, 74, -14), (-6, 72, -14), (-20, 66, -15), (18, 50, -17), (4, 50, -15), (-10, 48, -16), (-22, 40, -20), (22, 34, -24), (0, 30, -17), (-18, 24, -20)], float)
def seat(field, M, dof=(1, 1, 1, .5, .5, .5), press=1.2, wk=.06):
    """Slide / roll the hand a little so the palm lies on the surface."""
    c0 = np.array([0, 60, -14.])
    def mat(q): R = H.rot((1, 0, 0), q[3]) @ H.rot((0, 1, 0), q[4]) @ H.rot((0, 0, 1), q[5]); N_ = np.eye(4); N_[:3, :3] = M[:3, :3] @ R; N_[:3, 3] = M[:3, 3] + M[:3, :3] @ (c0 - R @ c0 + np.array(q[:3])); return N_
    def cost(q): N_ = mat(q); g = field(PALM @ N_[:3, :3].T + N_[:3, 3]) + press; near = np.sort(np.clip(g, 0, 30))[:7]; return 6 * np.sum(np.minimum(g, 0) ** 2) + np.sum(near ** 2) * .5 + np.sum((np.array(q) / np.array(dof)) ** 2) * wk
    r = minimize(cost, np.zeros(6), method='Powell', options=dict(maxiter=60)); print('   seat', np.round(r.x, 1), 'cost %.1f' % r.fun); return mat(r.x)


def basis(f, back, at, canon, right=False):
    """hand frame: f finger direction, back = back-of-hand direction; canonical point `canon` lands on gun point `at`"""
    f = np.array(f, float); f /= np.linalg.norm(f); b = np.array(back, float); b -= f * (b @ f); b /= np.linalg.norm(b); x = np.cross(f, b); M = np.eye(4); M[:3, 0] = -x if right else x; M[:3, 1] = f; M[:3, 2] = b; M[:3, 3] = np.array(at, float) - M[:3, :3] @ np.array(canon, float); return M


def export(M, pose, right=False):
    R = M[:3, :3] @ np.diag([-1, 1, 1]) if right else M[:3, :3]; q = Matrix((C3 @ R @ C3.T).tolist()).to_quaternion(); p = C3 @ M[:3, 3] * S; return dict(p=[round(float(v), 5) for v in p], q=[round(v, 5) for v in (q.x, q.y, q.z, q.w)], f=pose)


def run():
    only = sys.argv[1:]; path = f'{OUT}/weapons.json'; old = json.load(open(path)) if os.path.exists(path) else {}; res = old.get('grasps', {})
    def go(name, field, M, right=False, tips=None, dof=(1, 1, 1, .5, .5, .5), press=1.2, want=1., wk=.06):
        print(name); M = seat(field, M, dof, press, wk) if dof else M; pose, pen = solve(field, M, tips, want)
        res[name] = export(M, pose, right); res[name]['pen'] = round(float(pen), 2)
    ga = np.array([0, -.336, -.942])
    for mod, k in ((KV, 'kv'), (DH, 'dh'), (LS, 'ls')):
        if only and not any(o.startswith(k) for o in only): continue
        reset(); mod.build(); A = mod.ANCHORS; allp = [o for l in parts.values() for o in l]; T = A['trigger']; gy = {'kv': -57, 'dh': -73, 'ls': -58}[k]
        # firing hand: palm on the rear right of the grip, web high under the tang, index on the trigger
        fg = Field(allp, (0, gy + 20, -100), (75, 95, 90)); y_ = math.radians(24); f = (-math.sin(y_), .93 * math.cos(y_), -.30); bk = (math.cos(y_), math.sin(y_), 0)
        go(f'{k}_grip', fg, basis(f, bk, (17, gy - 2, -101), (-6, 62, -15), True), True, tips={'index': (-1, T[1] + 14, -70 if k == 'dh' else -66)}, dof=(3, 3, 2, 2, 3, 2), wk=1.5)
        if k != 'dh': res[f'{k}_grip']['f'].update(middle=[33., 0., 62., 36.], ring=[33., 0., 60., 34.], pinky=[28., 0., 60., 34.])  # solver leaves a gap between the fingers; closed up by eye
        # support hand under / around the fore-end
        fy = {'kv': 308, 'dh': 338, 'ls': 322}[k]; ph, al = math.radians(70 if k == 'dh' else 74), math.radians(50); t = np.array([math.sin(ph), 0, -math.cos(ph)]); f = t * math.cos(al) + np.array([0, math.sin(al), 0]); bk = (-math.cos(ph), 0, -math.sin(ph)); ff = Field(allp, (0, fy, -10), (105, 130, 95))
        go(f'{k}_fore', ff, basis(f, bk, (-14, fy - 4, -47 if k == 'dh' else -49), (0, 66, -14)), dof=(4, 4, 3, 3, 4, 3))
        if k == 'kv':
            mg = Field(parts['mag'], (0, 100, -150), (90, 95, 95)); a = math.radians(14); go('kv_mag', mg, basis((math.sin(a), .97, .16), (-math.cos(a), math.sin(a), -.12), (-16, 102, -168), (2, 66, -14)), dof=(4, 5, 4, 3, 4, 3))
            hd = Field(allp, (-40, 130, 30), (90, 90, 80)); go('kv_rack', hd, basis((.16, .97, -.06), (-.62, .1, .78), (-47, 142, 33), (22, 116, -16)), dof=None, tips={'index': (-46, 156, 24), 'middle': (-58, 156, 20)}, want=.25)
        elif k == 'ls':
            mg = Field(parts['mag'], (0, 110, -130), (90, 95, 80)); a = math.radians(14); go('ls_mag', mg, basis((math.sin(a), .97, .10), (-math.cos(a), math.sin(a), -.12), (-19, 112, -142), (2, 66, -14)), dof=(4, 5, 4, 3, 4, 3))
            hd = Field(allp, (-46, 130, 30), (90, 90, 80)); go('ls_rack', hd, basis((.16, .97, -.06), (-.62, .1, .78), (-51, 138, 34), (22, 116, -16)), dof=None, tips={'index': (-46, 158, 22), 'middle': (-60, 156, 20)}, want=.25)
        else:
            sh = parts['shell']; [move(o, (0, 0, 0)) for o in sh]; sf = Field(sh, (0, 0, 0), (80, 110, 80)); go('dh_shell', sf, basis((.34, .93, .10), (.12, 0, -.99), (0, 6, -11), (8, 122, -33)), dof=None, tips={'thumb': (-8, 0, 19), 'index': (13, 18, -12), 'middle': (13, -2, -14)}, want=.35)
        old.setdefault('anchors', {})[k] = {n: [round(float(v), 5) for v in C3 @ np.array(p) * S] for n, p in A.items()}
    sj = H.skeleton_json()
    for f in sj['fingers'].values():
        f['J'] = [(C3 @ np.array(p)).round(5).tolist() for p in f['J']]; f['ax'] = (C3 @ np.array(f['ax'])).round(5).tolist(); f['ab'] = (C3 @ np.array(f['ab'])).round(5).tolist()
    old['grasps'] = res; old['hand'] = sj; json.dump(old, open(path, 'w'), indent=1); print('saved', path)


if __name__ == '__main__': run()
