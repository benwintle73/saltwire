# Tileable PBR sets for the level (albedo / normal / ORM). ORM.r = "bare" mask (where vertex tint must NOT apply: rust, exposed metal, dirt).
# run: /opt/bl/v/bin/python tools/blender/level_textures.py
import numpy as np, os
from scipy import ndimage as N
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '../../assets/textures'); os.makedirs(OUT, exist_ok=True)
S = 1024; rng = np.random.default_rng(7)
def spec(beta, lo=1, hi=1e9, ax=1., ay=1., s=S):  # tileable coloured noise, unit range; ax/ay stretch
    f = np.fft.fftfreq(s) * s; fx, fy = np.meshgrid(f * ax, f * ay); r = np.hypot(fx, fy); r[0, 0] = 1
    a = r ** (-beta / 2 - .5) * (r >= lo) * (r <= hi); a[0, 0] = 0
    n = np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((s, s)))).real; n = (n - n.mean()) / n.std(); return n
def u(n): r = np.argsort(np.argsort(n.ravel()[::1])); return (r / r.size).reshape(n.shape)  # equalise to 0..1
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s): return N.gaussian_filter(a, s, mode='wrap')
def cells(n, s=S):  # tileable worley: F1, F2, id
    from scipy.spatial import cKDTree
    p = rng.random((n, 2)) * s; P = np.concatenate([p + [i * s, j * s] for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.mgrid[:s, :s]
    d, i = cKDTree(P).query(np.stack([x.ravel(), y.ravel()], 1), k=2, workers=2); return d[:, 0].reshape(s, s), d[:, 1].reshape(s, s), (i[:, 0] % n).reshape(s, s)
def mix(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)
def C(*c): return np.array(c, float)[None, None] * np.ones((S, S, 1))
def save(name, alb, h, rough, metal, bare, strength=1.):  # h in pixels of height
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * strength; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * strength
    n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    p = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    p(alb).save(f'{OUT}/level_{name}_a.webp', quality=80, method=5); p(n * .5 + .5).save(f'{OUT}/level_{name}_n.jpg', quality=78, subsampling=0)
    p(np.stack([bare * np.ones((S, S)), rough * np.ones((S, S)), metal * np.ones((S, S))], -1)).save(f'{OUT}/level_{name}_o.webp', quality=65, method=5); print(name)
def scratches(n, lmax, w=1, curve=.3):
    from PIL import ImageDraw
    im = Image.new('L', (S * 2, S * 2)); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rng.random(2) * S * 2; a = rng.normal(0, curve) + (np.pi / 2 if rng.random() < .3 else 0); l = rng.random() ** 2 * lmax * 2; v = int(80 + 175 * rng.random())
        for ox in (-2 * S, 0, 2 * S):
            for oy in (-2 * S, 0, 2 * S): d.line([x + ox, y + oy, x + ox + np.cos(a) * l, y + oy + np.sin(a) * l], fill=v, width=w)
    return np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.
def rustcol(k): return mix(mix(C(.20, .095, .05), C(.44, .20, .085), ss(.2, .6, k)), C(.60, .33, .16), ss(.65, .98, k))
# ---- painted steel: near-white neutral, tinted per vertex. orange-peel, chips with rust bloom, dirt runs, scratches
def paint():
    big, fine, run = u(spec(1.7, 2)), u(spec(.6, 20)), u(spec(1.2, 1, ax=.9, ay=.06)).T; chipf = u(spec(1.1, 3)) * .62 + u(spec(.5, 24)) * .38
    chip = ss(.93, .95, chipf); bloom = ss(.86, .97, blur(chipf, 3)); sc = scratches(240, 160); sc2 = blur(sc, .7)
    v = .84 + (big - .5) * .10 + (fine - .5) * .025; v = v * (1 - .08 * ss(.80, 1, run)); a = mix(C(1, 1, 1) * v[..., None], C(.95, .925, .88) * v[..., None], ss(.75, 1, run) * .7)
    a = mix(a, a * C(.80, .55, .36), bloom * .75); r = rustcol(u(spec(.9, 6))); a = mix(a, r, chip); a = mix(a, C(.86, .86, .87), np.clip(sc2 * .8, 0, 1) * (1 - chip) * .6)
    h = spec(.4, 60, 260) * .12 + big * .8 - chip * 1.6 + (chip * spec(.3, 60)) * .35 - sc2 * .6
    save('paint', a, h, .40 + (fine - .5) * .12 + (big - .5) * .16 + chip * .42 + bloom * .12 + ss(.75, 1, run) * .08, chip * .15 + sc2 * .3 * (1 - chip), np.clip(chip + bloom * .35, 0, 1), 1.1)
def panel():  # clean factory-coated steel sheet: faint orange peel, a little dust, sparse pin-prick rust. used on huts, cabs and ship plate
    big, fine, dust = u(spec(2.0, 1)), u(spec(.4, 90)), u(spec(1.5, 2)); f1, _, idx = cells(260); keep = (rng.random(260) < .05)[idx]; pin = ss(2.2, .8, f1) * keep; halo = ss(7, 1, f1) * keep
    v = .86 + (big - .5) * .045 + (fine - .5) * .012; a = mix(C(1, 1, 1) * v[..., None], C(.93, .915, .87) * v[..., None], ss(.55, 1, dust) * .35); a = mix(a, a * C(.86, .68, .52), halo * .3); a = mix(a, C(.40, .20, .10), pin * .7)
    save('panel', a, spec(.8, 40, 200) * .10 + big * .5, .36 + (dust - .5) * .10 + (fine - .5) * .03 + halo * .1, 0, pin * .8, 1.)
def steel():  # galvanised / worn steel with rust: metal
    f1, f2, idx = cells(900); sp = rng.random(900)[idx]; big, rf = u(spec(1.9, 1)), u(spec(1.3, 2)) * .7 + u(spec(.5, 30)) * .3; br = u(spec(.8, 8, ax=1, ay=.04)).T; sc = scratches(500, 220)
    ru = ss(.76, .90, rf); v = .50 + (sp - .5) * .10 + (big - .5) * .12 + (br - .5) * .10 + sc * .14; a = np.stack([v * .98, v, v * 1.03], -1); a = mix(a, rustcol(u(spec(.8, 5))), ru)
    h = (br - .5) * .5 + ru * (spec(.5, 20) * .55 + .8) - sc * .7; save('steel', a, h, .36 + (big - .5) * .2 + (sp - .5) * .1 + ru * .42 - sc * .06, .92 - ru * .8, ru, 1.1)
def concrete():
    big, mid, fine = u(spec(1.8, 1)), u(spec(1.1, 6)), u(spec(.1, 100)); f1, f2, _ = cells(420); r = rng.random(420)[_] ; pores = ss(1.5 + r * 5, r * 5 - .5, f1) * (r > .35)
    c1, c2, _ = cells(9); w = spec(1.2, 5) * 5; crack = ss(1.6, .2, np.abs(N.map_coordinates(c2 - c1, np.mgrid[:S, :S] + w, order=1, mode='wrap'))) * ss(.5, .72, u(spec(1.6, 1))); st = u(spec(1.1, 1, ax=.8, ay=.08)).T
    v = .50 + (big - .5) * .16 + (mid - .5) * .10 + (fine - .5) * .06 - pores * .16 - crack * .24; v *= 1 - .24 * ss(.55, 1, st); a = mix(C(1.0, .985, .95) * v[..., None], C(.72, .78, .66) * v[..., None], ss(.68, 1, big) * .5)
    save('concrete', a, mid * 1.4 + fine * .7 - pores * 4 - crack * 4, .78 + (fine - .5) * .14 - (big - .5) * .16, 0, np.clip(crack + pores, 0, 1) * .5, 1.)
def asphalt():  # 2.4 m tile: aggregate stones in dark binder
    f1, f2, i = cells(26000); r = rng.random(26000); st = ss(0, 3.2, f2 - f1) * ss(.12, .35, r[i]); big, mid = u(spec(1.8, 1)), u(spec(1.1, 5)); g1, g2, j = cells(8000); q = rng.random(8000); st2 = ss(0, 4, g2 - g1) * (q[j] > .85)
    tone = .15 + r[i] * .15; v = mix(np.full((S, S, 1), .085), tone[..., None], st)[..., 0]; v = np.where(st2 > .2, .15 + .15 * q[j], v) * (.82 + .36 * big) * (.9 + .2 * mid)
    c1, c2, _ = cells(6); w = spec(1.1, 4) * 6; crack = ss(3, .3, np.abs(N.map_coordinates(c2 - c1, np.mgrid[:S, :S] + w, order=1, mode='wrap'))) * ss(.45, .6, u(spec(1.5, 1))); v *= 1 - .6 * crack
    a = np.stack([v * 1.02, v, v * .985], -1); a = mix(a, a * C(1.18, 1.02, .82), ss(.6, 1, mid))
    save('asphalt', a, st * 1.6 + st2 * 1.8 + mid * 3 + big * 3 - crack * 5, .70 + (1 - st) * .16 - r[i] * st * .16, 0, crack, .75)
def wood():  # 8 horizontal planks, grain along x
    P = 8; y = np.arange(S) % (S // P); pl = (np.arange(S) // (S // P)); e = np.minimum(y, S // P - 1 - y)[:, None] * np.ones((1, S)); tone = (.75 + .5 * rng.random(P))[pl][:, None]; warp = spec(2., 1, 14, ax=1, ay=.5) * 9
    g = np.zeros((S, S)); yy, xx = np.mgrid[:S, :S]
    for k in range(P): m = pl == k; n = blur(rng.normal(size=(S, 1)), (3, 0)); n = n / n.std(); q = np.roll(np.repeat(n, S, 1), int(rng.random() * S), 0); g[m] = N.map_coordinates(q, [yy + warp * .8, xx], order=1, mode='wrap')[m]
    fib = u(spec(.4, 12, ax=2.2, ay=.05)); g = u(g); weather = u(spec(1.6, 1)); gap = ss(3.5, 1., e); f1, _, i = cells(26); knot = ss(13, 5, f1 * 1.) ; ring = np.sin(f1 * 1.3) * ss(26, 8, f1)
    v = (.34 + g * .16 + (fib - .5) * .13 + ring * .03) * tone; a = np.stack([v * 1.12, v * .88, v * .62], -1); a = mix(a, np.stack([v] * 3, -1) * C(.98, 1., .98), .25 + .5 * weather); a = mix(a, a * .38, knot * .75); a *= (1 - .85 * gap)[..., None]
    for k in range(P):
        for x in (60, 85, 575, 600):
            for yo in (30, 96): d = np.hypot(xx - x, yy - (k * 128 + yo)); a = mix(a, C(.16, .12, .10), ss(5, 3, d)); a = mix(a, a * C(.6, .5, .42), ss(18, 4, d) * .6 * (yy > k * 128 + yo))
    save('wood', a, fib * 1.7 + g * 1.4 - gap * 5 - knot * 1., .74 + (fib - .5) * .2, 0, .15, 1.)
def wrap():  # stretch film over cartons: folds + faint box print
    w1 = 1 - np.abs(spec(1.7, 3, 60, ax=.55, ay=1.5)); w2 = 1 - np.abs(spec(1.3, 10, 160, ax=1.4, ay=.6)); fold = np.clip(w1, -1, 1) * .65 + np.clip(w2, -1, 1) * .35; hi = ss(.55, .98, fold); big = u(spec(1.7, 1)); band = u(spec(1., 2, ax=60, ay=1))
    v = .52 + big * .1 + hi * .22 + (band - .5) * .1; a = np.stack([v * .97, v * 1., v * 1.03], -1); save('wrap', a, fold * 5, .20 + (1 - hi) * .12 + big * .08, 0, hi * .5, 1.)
def rubber():
    big, f = u(spec(1.5, 2)), u(spec(.2, 60)); sc = scratches(160, 90); v = .105 + big * .05 + (f - .5) * .03 + sc * .08; save('rubber', np.stack([v, v, v * 1.03], -1), f * .9 + big - sc, .66 + (big - .5) * .2 - sc * .1, 0, sc, 1.)
def water():  # normal only, wind chop
    h = spec(1.9, 4, 90, ax=.8) * 5 + spec(1.2, 20, 200) * .8; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f'{OUT}/level_water_n.jpg', quality=82, subsampling=0)
if __name__ == '__main__':
    import sys
    for f in (paint, panel, steel, concrete, asphalt, wood, wrap, rubber, water):
        if len(sys.argv) < 2 or f.__name__ in sys.argv: f()
