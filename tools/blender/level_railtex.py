# Rail yard textures: crushed stone ballast, welded mesh for fences, extra atlas cards (added into free space, so uvs of older models stay valid).
# run: /opt/bl/v/bin/python tools/blender/level_railtex.py [ballast fence atlas]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import level_textures as T, level_atlas as A
OUT = A.OUT
def ballast():  # 2.4 m tile: angular stones 3 to 7 cm over finer chips, brake dust and rust between them
    T.rng = np.random.default_rng(21); S = T.S; u, ss, spec, mix, C = T.u, T.ss, T.spec, T.mix, T.C; h = np.zeros((S, S)); a = np.ones((S, S, 3)) * .06; yy, xx = np.mgrid[:S, :S]; gapm = np.zeros((S, S))
    for k, (n, hi, keep) in enumerate(((9000, 5., 1.), (2600, 13., .80), (1500, 17., .42))):
        w = [spec(1.0, 6) * 3 for _ in range(2)]; f1, f2, i = T.cells(n); r = T.rng.random((n, 8)); from scipy import ndimage as N
        e = ss(0, [3.5, 7, 8][k], f2 - f1); m = (r[i, 0] < keep); th = r[i, 1] * 6.283; sl = (np.cos(th) * (xx % 97 - 48) + np.sin(th) * (yy % 89 - 44)) * 0
        th2 = r[i, 2] * 6.283; f = f1 / np.maximum(1, f2); fac = 1 - .35 * f + .25 * np.sin(th + f * 3); hh = (hi * e * (.55 + .45 * r[i, 3]) * fac + (k and [0, 5, 9][k])) * m
        top = hh > h + .4; tone = (.20 + .17 * r[i, 4] + .10 * (r[i, 5] > .86)) * (.70 + .30 * e); col = np.stack([tone * (1.02 + .10 * r[i, 6]), tone * (1. + .02 * r[i, 6]), tone * (.97 - .06 * r[i, 6] + .05 * r[i, 7])], -1); a = np.where(top[..., None], col, a); h = np.where(top, hh, h)
    big = u(spec(1.9, 1)); cav = ss(9, 1, h); a = mix(a, C(.10, .070, .048), cav * .7); a *= (.80 + .36 * big)[..., None]; a = mix(a, a * C(1.25, .92, .68), ss(.55, 1, u(spec(1.6, 1))) * .55)
    T.save('ballast', a, h * .62 + spec(.3, 80) * .25, .80 - .12 * ss(6, 20, h) + (big - .5) * .06, 0, cav * .3, .85)
def fence():  # welded mesh, 4 x 4 cells per tile, alpha in a palette-free webp
    S = 256; im = Image.new('L', (S * 4, S * 4)); d = ImageDraw.Draw(im)
    for i in range(-1, 6): v = i * S; [d.line([v + o, 0, v + o, S * 4], fill=255, width=26) for o in (S // 2,)]; d.line([0, v + S // 2, S * 4, v + S // 2], fill=255, width=26)
    al = np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.; g = np.ones((S, S, 3)) * np.array([.52, .55, .56]); A.im8(np.dstack([g, al])).save(f'{OUT}/level_fence.webp', lossless=True, exact=True)
def atlas():
    J = json.load(open(f'{OUT}/level_atlas.json')); text, F, FB, FD, FM, emblem, ss, u, noise = A.text, A.F, A.FB, A.FD, A.FM, A.emblem, A.ss, A.u, A.noise; A.rng = np.random.default_rng(31); rng = A.rng
    def place(kind, im, name, sheet, x, y): sheet.paste(im, (x, y)); w, h = im.size; J[kind][name] = [round((x + 1) / 2048, 5), round(1 - (y + h - 1) / 2048, 5), round((x + w - 1) / 2048, 5), round(1 - (y + 1) / 2048, 5)]
    # signs
    p = f'{OUT}/level_signs.webp'; S = Image.open(p).convert('RGB'); d0 = ImageDraw.Draw(S); CY, AM, RD, WH, GN = A.CY, A.AM, A.RD, A.WH, A.GN; panel, dim = A.panel, A.dim
    im, d = panel(620, 118, (20, 12, 3), AM); text(d, (30, 60), 'RAIL YARD', F(FB, 78), AM); [d.polygon([(500 + i * 42, 28), (526 + i * 42, 28), (556 + i * 42, 59), (526 + i * 42, 90), (500 + i * 42, 90), (530 + i * 42, 59)], fill=AM if i < 1 else dim(AM, .4)) for i in range(2)]; place('signs', im, 'railyard', S, 442, 307)
    im, d = panel(620, 118, (4, 14, 20), CY); text(d, (310, 60), 'SUBSTATION 3', F(FB, 72), CY, 'mm'); place('signs', im, 'subst', S, 1070, 307)
    im, d = panel(480, 290, (3, 16, 18), (18, 90, 90)); text(d, (22, 34), 'FEEDER 3   11 kV', F(FM, 26), CY); d.line([40, 90, 440, 90], fill=GN, width=6)
    for i, l in enumerate(('RTG', 'RAIL', 'QUAY', 'HUT')): x = 80 + i * 106; d.line([x, 90, x, 210], fill=GN, width=5); d.rectangle([x - 17, 128, x + 17, 164], fill=(3, 16, 18), outline=WH, width=4); d.line([x, 128, x, 164], fill=GN, width=5); text(d, (x, 238), l, F(FM, 24), WH, 'mm')
    place('signs', im, 'scrgrid', S, 1457, 750)
    im, d = panel(500, 106, (20, 12, 3), AM); text(d, (250, 54), 'LOCO SHED 2', F(FB, 66), AM, 'mm'); place('signs', im, 'shed', S, 1096, 1936)
    im, d = panel(400, 106, (20, 4, 3), RD); text(d, (200, 54), 'NO SUPPLY', F(FB, 66), RD, 'mm'); place('signs', im, 'nosupply', S, 1606, 1936)
    for i in range(3): im, d = panel(100, 100, (10, 12, 14), WH); text(d, (50, 52), str(i + 1), F(FB, 74), WH, 'mm'); place('signs', im, f't{i + 1}', S, 1730 + i * 104, 1600)
    S.save(p, quality=92, method=5)
    # decals
    p = f'{OUT}/level_decals.webp'; S = Image.open(p).convert('RGBA'); W, K, Y, C = (226, 220, 202, 255), (24, 24, 24, 255), (222, 172, 34, 255), (0, 0, 0, 0)
    def wear(im, lo=.80, hi=.93): a = np.asarray(im).astype(float) / 255; h, w = a.shape[:2]; n = u(noise(h, w, 1.1, 4)) * .7 + u(noise(h, w, .3, 40)) * .3; a[..., 3] *= ss(hi, lo, n); a[..., :3] *= (.78 + .28 * u(noise(h, w, 1.4)))[..., None]; return A.im8(a)
    def new(w, h, c=C): im = Image.new('RGBA', (w, h), c); return im, ImageDraw.Draw(im)
    im, d = new(1000, 150); emblem(d, 6, 78, 75, 66, W); text(d, (170, 78), 'ORLOCK RAIL', F(FB, 116), W, 'lm', 2); place('decals', wear(im), 'rk_orlock', S, 1036, 1656)
    im, d = new(1000, 112); emblem(d, 5, 60, 56, 48, W); text(d, (132, 58), 'SUNDERPOOL BULK', F(FB, 84), W, 'lm', 2); place('decals', wear(im), 'rk_sunder', S, 1036, 1812)
    im, d = new(1000, 112); emblem(d, 2, 60, 56, 50, W); text(d, (132, 58), 'CORROW PORT RAIL', F(FB, 84), W, 'lm', 1); place('decals', wear(im), 'rk_corrow', S, 1036, 1930)
    im, d = new(330, 124); text(d, (165, 64), '4417', F(FB, 118), W, 'mm', 2); place('decals', wear(im, .86, .97), 'n4417', S, 0, 1916)
    im, d = new(330, 124); text(d, (165, 64), 'BRACKEN', F(FB, 66), Y, 'mm', 2); place('decals', wear(im, .86, .97), 'bracken', S, 336, 1916)
    im, d = new(330, 124); [text(d, (8, 18 + i * 29), l, F(FM, 25), W) for i, l in enumerate(('TARE   24 600 KG', 'LOAD   55 400 KG', 'LGTH     13.0 M', 'REV     11.2093'))]; place('decals', wear(im, .88, .97), 'raildata', S, 672, 1916)
    for k, (s, c1, c2) in enumerate((('LOWTIDE', (92, 214, 214, 255), (20, 44, 70, 255)), ('WE HOLD', (240, 128, 60, 255), (60, 16, 40, 255)))):  # tags in fat outlined letters, each one leaning its own way
        im, d = new(560, 280); x = 14
        for i, ch in enumerate(s):
            fo = F(FB, 104 + int(rng.integers(-8, 26))); t, dt = new(240, 280); dt.text((120, 140), ch, font=fo, fill=c1, anchor='mm', stroke_width=11, stroke_fill=c2); dt.text((116, 132), ch, font=fo, fill=c1, anchor='mm'); [dt.line([(60, y), (180, y - 14)], fill=(255, 255, 255, 34), width=5) for y in range(96, 140, 13)]; t = t.rotate(float(rng.uniform(-13, 13)), resample=Image.BICUBIC); w2 = fo.getlength(ch) * .90 if ch != ' ' else 26; im.alpha_composite(t.crop((max(0, 120 - int(x + w2 / 2)), 0, 240, 280)), (max(0, int(x + w2 / 2) - 120), int(rng.integers(0, 16)))); x += w2
        for _ in range(9): q = int(rng.integers(40, 500)); d.line([q, 176, q, 176 + int(rng.integers(20, 86))], fill=c2, width=5)
        place('decals', wear(im, .90, .99), f'graf{k}', S, 890 + k * 566, 412)
    im, d = new(210, 210); d.polygon([(105, 4), (206, 105), (105, 206), (4, 105)], fill=(206, 84, 30, 255), outline=K, width=7); d.polygon([(105, 38), (134, 84), (124, 100), (142, 112), (105, 146), (70, 112), (84, 74), (94, 92)], fill=K); text(d, (105, 172), '3', F(FB, 40), K, 'mm'); place('decals', wear(im, .9, .98), 'hazmat', S, 1826, 740)
    S.save(p, quality=90, method=5, exact=True); json.dump(J, open(f'{OUT}/level_atlas.json', 'w'))
if __name__ == '__main__':
    for f in (ballast, fence, atlas):
        if len(sys.argv) < 2 or f.__name__ in sys.argv: f()
