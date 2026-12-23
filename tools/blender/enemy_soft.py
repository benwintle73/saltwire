# Stage 1: body under the clothes, then storm coat + trousers draped with a cloth solve so the folds are real.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enemy_lib import *
import time

def body(P, arms=True, head=True):
    """Lean athletic man, ~1.83 m. Used as cloth collider and as base for fitted parts."""
    M = mirror(P); j = J
    d = ell(P, (0, .005, 1.33), (.158, .108, .175)); d = smin(d, ell(P, (0, -.03, 1.40), (.165, .088, .13)), .05)   # ribcage, upper back
    d = smin(d, ell(M, (.075, .075, 1.385), (.085, .045, .065)), .035)                                                    # pecs
    d = smin(d, ell(P, (0, -.002, 1.13), (.133, .092, .12)), .06); d = smin(d, ell(P, (0, -.012, .985), (.158, .105, .10)), .06)      # waist, pelvis
    d = smin(d, ell(M, (.075, -.062, .945), (.082, .078, .088)), .04)                                                    # glutes
    d = smin(d, cap(M, (.05, -.03, 1.53), (.165, -.028, 1.485), .045, .045), .05)                                        # trapezius
    d = smin(d, cap(P, (0, -.025, 1.50), (0, -.008, 1.64), .063, .058), .035)                                            # neck
    t, k, a = j['thighR'], j['shinR'], j['footR']
    d = smin(d, ecap(M, t + V(.012, .005, -.03), k + V(0, .0, .05), .088, .058, 1, 1.06), .045); d = smin(d, cap(M, k + V(0, .012, .03), k + V(0, .010, -.04), .054, .05), .03)
    d = smin(d, cap(M, k + V(.004, -.022, -.07), k + V(.002, -.020, -.17), .056, .047), .03); d = smin(d, cap(M, k, a + V(0, 0, .02), .048, .036), .03)
    if arms:
        s, e, w = j['uarmR'], j['farmR'], j['handR']
        d = smin(d, ell(M, s + V(.012, .002, -.012), (.066, .066, .075)), .035); d = smin(d, cap(M, s, e, .053, .043), .03); d = smin(d, cap(M, e, e + (w - e) * .4, .044, .044), .02); d = smin(d, cap(M, e, w, .042, .030), .02)
    if head: d = smin(d, ell(P, (0, .012, 1.725), (.078, .100, .118)), .02); d = smin(d, ell(P, (0, .045, 1.665), (.055, .062, .065)), .025)
    return d
def head_vol(P): return smin(ell(P, (0, .012, 1.728), (.086, .108, .120)), ell(P, (0, .06, 1.672), (.062, .072, .075)), .03)

def shell(P):
    """boxy male torso block the armour is fitted to (superellipse barrel, broad at the chest)"""
    x, y, z = np.abs(P[..., 0]), P[..., 1] + .012, P[..., 2]; t = smooth01(z, 1.08, 1.38); rx = .178 + .014 * t; ry = np.where(y > 0, .118 + .018 * t, .112 + .012 * t); rx = rx - .05 * smooth01(z, 1.42, 1.56); ry = ry - .045 * smooth01(z, 1.42, 1.56)
    d = (((x / rx) ** 2.6 + (np.abs(y) / ry) ** 2.6) ** (1 / 2.6) - 1) * ry; return smax(d, np.maximum(z - 1.50, 1.0 - z), .05)
def coat_core(P): return coat(P, False, False)
def coat(P, arms=True, hood=True):
    """outer volume of the storm coat: torso, sleeves, flared split skirt, hood"""
    M = mirror(P); d = smin(body(P, False, False) - .022, shell(P), .03); x, y, z = P[..., 0], P[..., 1], P[..., 2]
    s, e, w = J['uarmR'], J['farmR'], J['handR']
    d = smin(d, cap(M, (.07, -.018, 1.465), s + V(.012, 0, -.004), .082, .086), .04)
    a = cap(M, s, e, .080, .068); a = smin(a, cap(M, e, w - (w - e) * .10, .066, .054), .02); d = smin(d, a, .045) if arms else d
    t = np.clip((1.06 - z) / .52, 0, 1); rx = .180 + .072 * t ** .9; ry = .130 + .068 * t ** .9                       # skirt cone
    th = np.arctan2(np.abs(x), y); fo = 1 + .11 * t * np.cos(th * 8 + .6 * np.sin(th * 3) + 1.2 * noise(P * V(1, 1, .4), 5, 4)); sk = (np.sqrt((x / rx) ** 2 + ((y + .008) / ry) ** 2) - fo) * ry; sk = smax(sk, np.maximum(z - 1.08, .55 - z), .02); d = smin(d, sk, .05)
    # hood: egg around the head, pulled forward to a brim, cowl falling on to the shoulders
    h = ell(P, (0, .006, 1.735), (.120, .146, .148)); h = smin(h, ell(P, (0, -.055, 1.70), (.108, .105, .12)), .04); h = smin(h, ell(P, (0, .075, 1.785), (.094, .098, .090)), .05)
    h = smin(h, ell(P, (0, -.020, 1.555), (.150, .125, .075)), .06)
    return smin(d, h, .035) if hood else d

def build_garment(name, f, lo, hi, h, keep, target=None):
    v, q = mesh_sdf(f, lo, hi, h); o = obj('t', v, q); A = edges_adj(o); bpy.data.objects.remove(o)
    for _ in range(14):  # even out the grid stair pattern, stay on the surface
        v = v + .6 * (A @ v - v); e = h * .3
        for _ in range(2): d = f(v); g = np.stack([f(v + np.eye(3, dtype=F)[i] * e) - f(v - np.eye(3, dtype=F)[i] * e) for i in range(3)], -1) / (2 * e); v = (v - (d / np.maximum((g * g).sum(-1), .4))[:, None] * g).astype(F)
    c = v[q].mean(1); q = q[keep(c) < 0]; used = np.unique(q); m = -np.ones(len(v), int); m[used] = np.arange(len(used)); o = obj(name, v[used], m[q])
    # keep the largest connected shell
    active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [x for x in bpy.context.selected_objects]; parts.sort(key=lambda x: -len(x.data.vertices)); [bpy.data.objects.remove(x) for x in parts[1:]]; o = parts[0]; o.name = name
    # slide ragged border vertices on to the exact cut line, then relax along the border
    e = np.array([x.vertices[:] for x in o.data.edges]); from collections import Counter; cnt = Counter(k for pl in o.data.polygons for k in pl.edge_keys); be = np.array([k for k, c in cnt.items() if c == 1]); b = np.unique(be); v = verts(o).copy(); nb = {i: [] for i in b}; [(nb[i].append(j), nb[j].append(i)) for i, j in be]; NB = np.array([(nb[i] * 2)[:2] for i in b]); st = h * .3
    def onto(fn, p): d = fn(p); g = np.stack([fn(p + np.eye(3, dtype=F)[i] * st) - fn(p - np.eye(3, dtype=F)[i] * st) for i in range(3)], -1) / (2 * st); return (p - (np.clip(d, -h, h) / np.maximum((g * g).sum(-1), .4))[:, None] * g).astype(F)
    for _ in range(8): p = v[b] * .5 + .25 * (v[NB[:, 0]] + v[NB[:, 1]]); p = onto(keep, p); v[b] = onto(f, p)
    A = edges_adj(o); inn = np.ones(len(v), bool); inn[b] = False
    for _ in range(4): w = v + .5 * (A @ v - v); v[inn] = w[inn]; v[inn] = onto(f, v[inn])
    setverts(o, v); return o

def drape(o, collider, pin, grow, frames, stiff=6., gmax=.0, gmin=-.1, mass=.25, press=0.):
    """pin 0..1 per vertex, grow 1 = cloth has excess (wrinkles), 0 = fitted"""
    vp = o.vertex_groups.new(name='pin'); vg = o.vertex_groups.new(name='fit')
    for i, (a, b) in enumerate(zip(pin, 1 - grow)):
        if a > .004: vp.add([i], float(a), 'REPLACE')
        if b > .004: vg.add([i], float(b), 'REPLACE')
    m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 6; s.mass = mass; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = stiff; s.tension_damping = s.compression_damping = 8; s.bending_damping = 1; s.air_damping = 2
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 8; s.vertex_group_shrink = 'fit'; s.shrink_max = gmax; s.shrink_min = 0; s.keyframe_insert('shrink_min', frame=2); s.shrink_min = gmin; s.keyframe_insert('shrink_min', frame=2 + frames // 2)
    if press: s.use_pressure = True; s.uniform_pressure_force = press
    k = m.collision_settings; k.collision_quality = 3; k.distance_min = .006; k.use_self_collision = True; k.self_distance_min = .006; k.self_friction = 3
    if not collider.modifiers.get('col'): c = collider.modifiers.new('col', 'COLLISION'); collider.collision.thickness_outer = .006; collider.collision.cloth_friction = 12
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; m.point_cache.frame_end = frames
    for fr in range(1, frames + 1): sc.frame_set(fr)
    active(o); bpy.ops.object.modifier_apply(modifier='cloth'); sc.frame_set(1)

def smooth01(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

if __name__ == '__main__':
    t0 = time.time(); reset()
    v, q = mesh_sdf(lambda P: np.minimum(body(P), head_vol(P)), (-.7, -.25, .05), (.7, .3, 1.9), .012); B = obj('body', v, q); print('body', len(v), time.time() - t0)
    # ---- trousers
    def trou(P):
        M = mirror(P); t, k, a = J['thighR'], J['shinR'], J['footR']; d = ell(P, (0, -.012, .985), (.175, .125, .11)); d = smin(d, ell(M, (.075, -.055, .945), (.098, .098, .10)), .04)
        l = ecap(M, t + V(.012, .003, -.03), k + V(.004, 0, .02), .110, .088, 1, 1.05); l = smin(l, cap(M, k + V(.004, -.002, 0), a + V(.002, -.005, .17), .084, .072), .03); return smin(d, l, .03)
    T = build_garment('trousers', trou, (-.35, -.25, .2), (.35, .25, 1.15), .0135, lambda c: np.maximum(c[:, 2] - 1.02, .305 - c[:, 2])); z = verts(T)[:, 2]
    pin = np.maximum(smooth01(z, .97, 1.0), 1 - smooth01(z, .315, .345)); gr = smooth01(z, .30, .38) * (1 - smooth01(z, .80, .98)) * (.55 + .45 * np.exp(-((z - .56) / .1) ** 2) + .5 * np.exp(-((z - .37) / .05) ** 2)); gr = np.clip(gr, 0, 1)
    drape(T, B, pin, gr, 36, stiff=2.5, gmin=-.13); print('trousers', len(z), time.time() - t0)
    # ---- coat
    s, e, w = J['uarmR'], J['farmR'], J['handR']; ax = unit(w - e)
    def keep(c):  # < 0 inside the garment, > 0 cut away
        M = mirror(c); x, y, z = M[:, 0], c[:, 1], c[:, 2]; g = np.maximum(.565 - z, np.where((x > .36) & (z > .9), ((M - w) @ ax) + .034, -9))
        g = np.maximum(g, np.minimum.reduce([(y - .085 - (z - 1.70) * .55) * .85, z - 1.585, .098 - .25 * np.clip(z - 1.76, 0, 1) - x, 1.862 - z]))    # face opening, brim overhangs
        g = np.maximum(g, np.minimum.reduce([.012 + .05 * np.clip((1.02 - z) / .45, 0, 1) - x, y, 1.03 - z])); return np.maximum(g, np.minimum.reduce([.006 + .035 * np.clip((.95 - z) / .4, 0, 1) - x, -y, .93 - z]))
    C = build_garment('coat', coat, (-.65, -.32, .5), (.65, .34, 1.95), .0135, keep); v = verts(C); M = mirror(v); z = v[:, 2]; al = (M - w) @ ax
    ts = np.clip(((M - s) @ (e - s)) / ((e - s) @ (e - s)), 0, 1); arm = smooth01(((M - s) @ unit(e - s)), .02, .09) * (M[:, 0] > .17)
    near_el = np.exp(-(ln(M - e) / .085) ** 2); hood = smooth01(z, 1.60, 1.66)
    rim = hood * np.exp(-(np.maximum(0, .125 + (z - 1.70) * .55 - v[:, 1]) / .05) ** 2)
    belt = np.exp(-((z - 1.075) / .022) ** 2) * (M[:, 0] < .26)
    pin = np.clip(np.maximum.reduce([.9 * belt, smooth01(al, -.065, -.04) * (M[:, 0] > .35) * (z > .9), .85 * rim, .35 * hood * smooth01(z, 1.72, 1.80), .35 * (1 - arm) * smooth01(z, 1.20, 1.26) * (1 - smooth01(z, 1.50, 1.56)), smooth01(1.02 - z, 0, .08) * (.24 + .30 * (1 - smooth01(z, .57, .68)))]), 0, 1)
    grow = np.clip(arm * (.42 + .75 * near_el + .5 * smooth01(al, -.13, -.07) * (z > .9)) + (1 - arm) * (.75 * np.exp(-((z - 1.15) / .05) ** 2) + .05 * smooth01(1.05 - z, 0, .1) + .85 * np.exp(-((z - 1.56) / .05) ** 2) + .22 * hood), 0, 1)
    drape(C, B, pin, grow, 36, stiff=3, gmin=-.13); print('coat', len(z), time.time() - t0)
    for o in (C, T):
        A = edges_adj(o); v = verts(o); v = v + .35 * (A @ v - v); setverts(o, v); apply_mod(o, 'SUBSURF', levels=2, render_levels=2); v = verts(o); nn = normals(o)
        n1 = 1 - np.abs(noise(v * V(1, 1, .55), 17, 1) + .5 * noise(v, 34, 2)); setverts(o, v + nn * (.0022 * (n1 ** 3 - .4) + .0005 * noise(v, 90, 3))[:, None]); o.data.shade_smooth()
    preview('soft', ('front', 'q', 'side', 'back')); bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/soft.blend'); print('done', time.time() - t0)
