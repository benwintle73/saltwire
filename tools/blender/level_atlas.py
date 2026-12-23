# Unique (non tiling) level textures: container skins, sign atlas, decal atlas, ground maps.
# argv[1] = layout json from tools/dev/level/dump_layout.mjs, then any of: skins atlas ground
import numpy as np, os, sys, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as N
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/textures'); rng = np.random.default_rng(11)
I = '/usr/share/fonts/opentype/inter/'; FB, FD, FM = I + 'InterDisplay-Black.otf', I + 'InterDisplay-Bold.otf', '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf'
if not os.path.exists(FB): FB = I + 'Inter-ExtraBold.otf'
F = lambda p, s: ImageFont.truetype(p, int(s))
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise(h, w, beta, lo=1, ax=1., ay=1.):
    fx, fy = np.meshgrid(np.fft.rfftfreq(w) * 1024 * ax, np.fft.fftfreq(h) * 1024 * ay); r = np.hypot(fx, fy); r[0, 0] = 1; a = r ** (-beta / 2 - .5) * (r >= lo); a[0, 0] = 0
    return np.fft.irfft2(a * np.exp(2j * np.pi * rng.random(a.shape)), s=(h, w))
def u(n): r = np.empty(n.size, np.float32); r[np.argsort(n.ravel())] = np.linspace(0, 1, n.size); return r.reshape(n.shape)
def mix(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)
def im8(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def text(d, xy, s, f, fill=255, anchor='lm', track=0):
    if not track: d.text(xy, s, font=f, fill=fill, anchor=anchor); return
    w = sum(f.getlength(c) + track for c in s) - track; x = xy[0] - (w / 2 if anchor[0] == 'm' else w if anchor[0] == 'r' else 0)
    for c in s: d.text((x, xy[1]), c, font=f, fill=fill, anchor='l' + anchor[1]); x += f.getlength(c) + track
def emblem(d, k, x, y, r, c=255):  # original marks, one per line
    if k == 0: d.polygon([(x - r, y + r), (x - r, y - r), (x - r * .45, y - r), (x, y), (x + r * .45, y - r), (x + r, y - r), (x + r, y + r), (x + r * .5, y + r), (x + r * .5, y - r * .1), (x, y + r * .75), (x - r * .5, y - r * .1), (x - r * .5, y + r)], fill=c)
    if k == 1:
        for i in range(4): w = r * (1 - i * .22); d.polygon([(x - w, y - r + i * r * .5), (x + w, y - r + i * r * .5), (x + w - r * .12, y - r + i * r * .5 + r * .3), (x - w + r * .12, y - r + i * r * .5 + r * .3)], fill=c)
    if k == 2: d.ellipse([x - r, y - r, x + r, y + r], outline=c, width=max(1, int(r * .2))); d.rectangle([x - r * .1, y - r * .62, x + r * .1, y + r * .62], fill=c); d.arc([x - r * .55, y - r * .35, x + r * .55, y + r * .6], 10, 170, fill=c, width=max(1, int(r * .18)))
    if k == 3: d.polygon([(x - r, y - r * .7), (x, y + r), (x + r, y - r * .7), (x + r * .45, y - r * .7), (x, y + r * .1), (x - r * .45, y - r * .7)], fill=c)
    if k == 4:
        for i in range(3): d.arc([x - r, y - r + i * r * .55, x + r, y + r * .6 + i * r * .55], 200, 340, fill=c, width=max(1, int(r * .22)))
    if k == 5: d.pieslice([x - r, y - r, x + r, y + r], 180, 360, fill=c); [d.rectangle([x - r, y + r * (.12 + .3 * i), x + r, y + r * (.27 + .3 * i)], fill=c) for i in range(3)]
    if k == 6: d.polygon([(x + r * np.cos(a), y + r * np.sin(a)) for a in np.arange(6) * np.pi / 3], outline=c, width=max(1, int(r * .2))); d.polygon([(x + r * .5 * np.cos(a), y + r * .5 * np.sin(a)) for a in np.arange(6) * np.pi / 3 + .5], fill=c)
# (key, body srgb, mark srgb, name, sub, owner code)
BR = [('marrow', (.80, .36, .13), (.93, .90, .84), 'MARROW LINE', 'DEEP WATER FREIGHT', 'MRWU'), ('halvorsen', (.17, .32, .47), (.90, .92, .92), 'HALVORSEN DEEP', 'SUBSEA LOGISTICS', 'HVDU'), ('corrow', (.66, .67, .64), (.10, .24, .34), 'CORROW PORT', 'AUTHORITY', 'CPAU'), ('kestral', (.13, .42, .40), (.94, .84, .55), 'KESTRAL & VANE', 'BONDED CARRIERS', 'KVNU'),
      ('haddock', (.52, .16, .14), (.90, .84, .78), 'HADDOCK REACH', 'COASTAL', 'HDRU'), ('sunderpool', (.78, .57, .17), (.13, .12, .11), 'SUNDERPOOL', 'BULK & BOX', 'SNPU'), ('orlock', (.30, .40, .27), (.88, .87, .76), 'ORLOCK TERMINALS', 'NORTH PIER', 'ORLU')]
# Skin layout, 168 px per metre, 2048 = 12.19 m. rows: side A 0-435, side B 435-870, roof 870-1280, ends 1290-1725 (doors x 0-410, front x 440-850), spare from x 880
def skin(k):
    key, body, ink, name, sub, code = BR[k]; S = 2048; big, mid, fine = u(noise(S, S, 1.8)), u(noise(S, S, 1.1, 6)), u(noise(S, S, .3, 60)); streak = u(noise(S, S, 1.1, 2, ax=.035)); chipf = mid * .55 + fine * .25 + u(noise(S, S, 1.6, 3)) * .2
    m = Image.new('L', (S, S)); d = ImageDraw.Draw(m); num = lambda: f'{rng.integers(100, 999)} {rng.integers(100, 999)}'
    for side in (0, 1):
        o = side * 435; idn = num(); cd = rng.integers(0, 9)
        if side == 0: emblem(d, k, 140, o + 205, 78, 240); text(d, (250, o + 175), name, F(FB, 112 if len(name) < 13 else 92), 240, 'lm', 3); text(d, (254, o + 262), sub, F(FD, 44), 235, 'lm', 12)
        else: emblem(d, k, 520, o + 215, 120, 240); text(d, (700, o + 215), name, F(FB, 150 if len(name) < 13 else 126), 240, 'lm', 4)
        for x in ((1010, 2010) if side == 0 else (2010,)): text(d, (x, o + 62), f'{code} {idn} {cd}', F(FD, 42), 235, 'rm', 2); text(d, (x, o + 104), '45G1' if x > 1500 else '22G1', F(FD, 34), 230, 'rm', 2)
        if side == 0: emblem(d, k, 1400, o + 215, 95, 235); text(d, (1530, o + 215), code[:3], F(FB, 150), 235)
    oy = 1290; text(d, (395, oy + 50), f'{code} {num()} {rng.integers(0, 9)}', F(FD, 29), 240, 'rm', 1); text(d, (395, oy + 84), '45G1', F(FD, 26), 235, 'rm')
    for i, l in enumerate(['MAX.GR 32 500 KG', '       71 650 LB', 'TARE    3 820 KG', '        8 420 LB', 'NET    28 680 KG', 'CU.CAP.  76.4 M3']): text(d, (232, oy + 122 + i * 19), l, F(FM, 15), 230)
    emblem(d, k, 100, oy + 80, 44, 240); text(d, (18, oy + 160), name.split()[0], F(FB, 36 if len(name.split()[0]) < 9 else 28), 235); d.rectangle([24, oy + 300, 84, oy + 340], outline=230, width=3); text(d, (30, oy + 320), 'CSC 2091', F(FD, 11), 230)
    emblem(d, k, 645, oy + 190, 90, 240); text(d, (645, oy + 330), code, F(FB, 60), 235, 'mm', 4)
    mk = np.asarray(m) / 255.; prep = ss(.93, .86, chipf + streak * .08) * (.86 + .14 * mid)
    v = 1 + (big - .5) * .22 + (mid - .5) * .10; a = np.array(body)[None, None] * v[..., None]; g = a.mean(-1, keepdims=True); a = mix(a, g * .5 + .30, .10 + .20 * ss(.4, 1, big))  # chalky fade
    a = mix(a, np.array(ink)[None, None] * (.9 + .1 * mid)[..., None], mk * prep)
    vv = np.zeros((S, 1)); roof = np.zeros((S, 1)); roof[870:1284] = 1  # vv: 0 top .. 1 bottom of each panel
    for y0, h in ((0, 435), (435, 435), (1290, 435)): vv[y0:y0 + h, 0] = np.linspace(0, 1, h)
    rust = ss(.835, .90, chipf + .20 * ss(.90, 1., vv) + .10 * ss(.05, 0, vv) * (vv > 0) + roof * .10); src = N.gaussian_filter(rust, 1.5); run = np.zeros_like(rust); acc = np.zeros(S)
    for y in range(S):
        if y in (435, 870, 1290): acc[:] = 0
        acc = np.maximum(acc * .985, src[y] * (rust[y] > .4)); run[y] = acc
    run = N.gaussian_filter1d(run, 1.2, axis=1) * ss(.35, .8, streak); dirt = ss(.55, 1, streak) * (.25 + .5 * vv + .3 * roof)
    a = mix(a, a * np.array([.55, .50, .44]), dirt * .8); a = mix(a, np.array([.46, .25, .13])[None, None] * (.8 + .4 * mid)[..., None], np.clip(run * .75, 0, 1)); a = mix(a, mix(np.array([.25, .13, .08])[None, None], np.array([.55, .28, .13])[None, None], u(noise(S, S, .8, 6))), rust)
    sc = Image.new('L', (S, S)); ds = ImageDraw.Draw(sc)
    for _ in range(130): x, y = rng.random(2) * S; l = 20 + rng.random() ** 3 * 420; an = rng.normal(0, .05); ds.line([x, y, x + l, y + an * l], fill=int(90 + 160 * rng.random()), width=int(rng.integers(1, 4)))
    sc = np.asarray(sc) / 255. * ss(.3, .6, fine); a = mix(a, np.array([.60, .56, .52])[None, None], sc * .65); im8(a).save(f'{OUT}/level_cont_{k}.webp', quality=72, method=6)
    o = np.stack([np.clip(rust + run * .6, 0, 1), np.clip(.44 + (mid - .5) * .2 + rust * .38 + run * .2 + dirt * .15 - mk * .05, 0, 1), sc * .4 * (1 - rust)], -1); im8(o).resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/level_cont_{k}_o.webp', quality=55, method=6); print(key)
class Atlas:  # shelf packer (tallest first), rects as uv [u0,v0,u1,v1], v up
    def __init__(s, n, mode): s.S = n; s.im = Image.new(mode, (n, n)); s.L = []; s.r = {}
    def add(s, name, im): s.L.append((name, im))
    def pack(s, pad=6):
        x = y = sh = 0
        for name, im in sorted(s.L, key=lambda t: -t[1].size[1]):
            w, h = im.size
            if x + w > s.S: x = 0; y += sh + pad; sh = 0
            assert y + h <= s.S, name; s.im.paste(im, (x, y)); s.r[name] = [round((x + 1) / s.S, 5), round(1 - (y + h - 1) / s.S, 5), round((x + w - 1) / s.S, 5), round(1 - (y + 1) / s.S, 5)]; x += w + pad; sh = max(sh, h)
        print('atlas height', y + sh); return s.im
def panel(w, h, bg, bd=None): im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); bd and d.rectangle([3, 3, w - 4, h - 4], outline=bd, width=4); return im, d
CY, AM, RD, WH, GN = (70, 225, 255), (255, 170, 50), (255, 62, 44), (235, 244, 255), (90, 255, 170)
dim = lambda c, f: tuple(int(v * f) for v in c)
def signs():
    A = Atlas(2048, 'RGB')
    def brand(n, k, t, w, h, bg, fg, sz, bd=None): im, d = panel(w, h, bg, bd); emblem(d, k, h * .55, h * .5, h * .3, fg); text(d, (h * 1.02, h * .5), t, F(FB, sz), fg, 'lm', 2); A.add(n, im)
    brand('gate', 2, 'TERMINAL 9', 1000, 290, (10, 4, 3), RD, 100, (120, 26, 16)); im, d = panel(1000, 290, (4, 14, 20), (20, 80, 100)); text(d, (40, 145), 'LANE B', F(FB, 160), CY); [d.polygon([(690 + i * 85, 75), (745 + i * 85, 75), (800 + i * 85, 145), (745 + i * 85, 215), (690 + i * 85, 215), (745 + i * 85, 145)], fill=CY if i < 2 else (24, 90, 110)) for i in range(3)]; A.add('lane', im)
    brand('plaza', 1, 'HALVORSEN DEEP', 1400, 300, (4, 14, 20), CY, 112); im, d = panel(600, 160, (12, 4, 3), (130, 28, 18)); text(d, (300, 80), 'BERTH 9', F(FB, 112), RD, 'mm', 3); A.add('quay', im)
    brand('marrow', 0, 'MARROW LINE', 1160, 240, (255, 138, 44), (34, 12, 4), 118); im, d = panel(860, 240, (228, 240, 255)); emblem(d, 2, 130, 120, 82, (14, 44, 66)); text(d, (240, 88), 'CORROW PORT', F(FB, 76), (14, 44, 66)); text(d, (243, 168), 'AUTHORITY', F(FD, 50), (14, 44, 66), 'lm', 14); A.add('corrow', im)
    for n, c in [('A1', WH), ('A2', WH), ('B1', AM), ('B2', AM), ('C1', CY), ('C2', CY)]: im, d = panel(200, 200, dim(c, .06), c); text(d, (100, 104), n, F(FB, 118), c, 'mm'); A.add('bay' + n, im)
    for n, c, l in [('stat0', AM, ['CRANE 04   STANDBY', 'WIND  34 KN GUST 41', 'TIDE  -0.4 M FALLING', 'LOCKDOWN    LEVEL 3']), ('stat1', CY, ['BERTH 9  HALVORSEN', 'ETD     04:10 HOLD', 'GANG    2 / 5', 'REEFERS 118 OK'])]:
        im, d = panel(560, 300, dim(c, .05), dim(c, .4)); [text(d, (28, 56 + i * 62), t, F(FM, 41), c if i != 3 else (RD if n == 'stat0' else GN)) for i, t in enumerate(l)]; A.add(n, im)
    im, d = panel(420, 300, (18, 4, 3), RD); text(d, (210, 92), 'NO ENTRY', F(FB, 74), RD, 'mm'); text(d, (210, 170), 'AUTOMATED YARD', F(FD, 40), WH, 'mm'); text(d, (210, 232), 'LIVE LOADS OVERHEAD', F(FD, 32), AM, 'mm'); A.add('noentry', im)
    im, d = panel(480, 160, (4, 14, 20), CY); text(d, (240, 82), 'CONTROL', F(FB, 84), CY, 'mm'); A.add('control', im); im, d = panel(480, 240, (18, 11, 3), AM); text(d, (240, 84), 'GANGWAY', F(FB, 78), AM, 'mm'); text(d, (240, 176), 'CREW ONLY', F(FD, 52), WH, 'mm'); A.add('gangway', im)
    def scr(): return panel(480, 300, (3, 16, 18), (18, 90, 90))
    im, d = scr(); [d.line([20, 60 + i * 28, 460, 60 + i * 28], fill=(10, 50, 52)) for i in range(8)]; d.line([(20 + i * 8, 170 + 60 * np.sin(i * .21) * np.cos(i * .05) + rng.normal(0, 5)) for i in range(55)], fill=CY, width=4); text(d, (22, 34), 'HOIST LOAD  kN', F(FM, 26), CY); A.add('scr0', im)
    im, d = scr(); text(d, (22, 34), 'YARD PLAN  B-C', F(FM, 26), GN)
    for i in range(12):
        for j in range(5): d.rectangle([24 + i * 36, 66 + j * 44, 54 + i * 36, 100 + j * 44], fill=[(12, 60, 48), (30, 150, 100), AM, (20, 90, 100), RD][int(rng.choice(5, p=[.45, .25, .1, .17, .03]))])
    A.add('scr1', im); im, d = scr(); text(d, (22, 34), 'RTG-04', F(FM, 26), AM); d.line([(60, 260), (60, 80), (420, 80), (420, 260)], fill=AM, width=8); d.rectangle([200, 70, 260, 96], fill=WH); d.line([230, 96, 230, 180], fill=WH, width=3); d.rectangle([170, 180, 290, 220], fill=(255, 110, 40)); text(d, (240, 278), 'AWAITING OPERATOR', F(FM, 24), RD, 'mm'); A.add('scr2', im)
    im, d = scr(); [text(d, (20, 28 + i * 25), ' '.join(''.join(rng.choice(list('0123456789ABCDEF'), 4)) for _ in range(6)), F(FM, 19), GN if i % 4 else WH) for i in range(11)]; A.add('scr3', im)
    for n, cw, ch, p, pal in [('winship', 20, 5, .72, [(255, 214, 150), (255, 196, 120), (210, 235, 255)]), ('wincity', 24, 24, .22, [(255, 190, 110), (255, 220, 170), (190, 225, 255), (120, 200, 255)])]:
        s = 18; im = Image.new('RGB', (cw * s, ch * s), (4, 6, 8)); d = ImageDraw.Draw(im)
        for i in range(cw):
            for j in range(ch):
                if rng.random() < p: d.rectangle([i * s + 4, j * s + 4, i * s + s - 5, j * s + s - 6], fill=dim(pal[rng.integers(len(pal))], .35 + .65 * rng.random()))
        A.add(n, im)
    for n, c in dict(cyan=CY, amber=AM, red=RD, white=WH, green=GN, warm=(255, 205, 140), black=(0, 0, 0)).items(): A.add('c_' + n, Image.new('RGB', (40, 40), c))
    A.pack().filter(ImageFilter.GaussianBlur(.6)).save(f'{OUT}/level_signs.webp', quality=88, method=5); return A.r
def decals():
    A = Atlas(2048, 'RGBA'); T = (0, 0, 0, 0); Y, K, W, R = (222, 172, 34, 255), (24, 24, 24, 255), (222, 222, 214, 255), (178, 38, 28, 255)
    def wear(im, lo=.80, hi=.92): a = np.asarray(im).astype(float) / 255; h, w = a.shape[:2]; n = u(noise(h, w, 1.1, 4)) * .7 + u(noise(h, w, .3, 40)) * .3; a[..., 3] *= ss(hi, lo, n); a[..., :3] *= (.75 + .3 * u(noise(h, w, 1.4)))[..., None]; return im8(a)
    def new(w, h, c=T): im = Image.new('RGBA', (w, h), c); return im, ImageDraw.Draw(im)
    def stripes(n, bg, fg): im, d = new(1024, 128, bg); [d.polygon([(i * 128 - 64, 128), (i * 128, 128), (i * 128 + 128, 0), (i * 128 + 64, 0)], fill=fg) for i in range(-1, 9)]; A.add(n, wear(im))
    stripes('hazard', (205, 158, 30, 255), K); stripes('hazardr', (200, 196, 186, 255), (158, 34, 26, 255))
    im, d = new(256, 256); d.polygon([(128, 12), (246, 228), (10, 228)], fill=Y, outline=K, width=12); d.polygon([(140, 70), (96, 148), (126, 148), (112, 206), (164, 122), (132, 122)], fill=K); A.add('volt', wear(im))
    im, d = new(256, 256); d.polygon([(128, 12), (246, 228), (10, 228)], fill=Y, outline=K, width=12); d.rectangle([92, 128, 164, 172], fill=K); d.line([128, 74, 128, 130], fill=K, width=8); A.add('load', wear(im))
    im, d = new(256, 330, W); d.ellipse([28, 18, 228, 218], outline=R, width=26); d.line([62, 50, 194, 186], fill=R, width=24); text(d, (128, 250), 'NO ACCESS', F(FB, 38), K, 'mm'); text(d, (128, 292), 'TIDEWATCH ZONE', F(FD, 24), K, 'mm'); A.add('noaccess', wear(im, .9, .98))
    im, d = new(512, 330, W); d.rectangle([0, 0, 512, 90], fill=R); text(d, (256, 46), 'DANGER', F(FB, 72), W, 'mm'); [text(d, (256, 140 + i * 58), t, F(FD, 42), K, 'mm') for i, t in enumerate(['SUSPENDED LOADS', 'KEEP CLEAR OF', 'CRANE RUNWAY'])]; A.add('danger', wear(im, .9, .98))
    im, d = new(512, 330, (24, 66, 92, 255)); emblem(d, 2, 84, 90, 54, W); text(d, (160, 66), 'CORROW PORT', F(FB, 44), W); text(d, (160, 112), 'AUTHORITY', F(FD, 34), W, 'lm', 6); [text(d, (32, 188 + i * 44), t, F(FD, 30), W) for i, t in enumerate(['HI-VIS & HELMETS BEYOND', 'THIS POINT. 15 KM/H.', 'REPORT ALL SPILLS 0-9-9'])]; A.add('info', wear(im, .9, .98))
    for t, c in [('W1', W), ('W2', W), ('M1', W), ('M2', W), ('E1', W), ('E2', W), ('04', Y), ('09', Y), ('T9', W)]: im, d = new(220, 160); text(d, (110, 82), t, F(FB, 118), c, 'mm'); A.add('n' + t, wear(im))
    for k in range(7): im, d = new(200, 200); emblem(d, k, 100, 100, 84, W); A.add(f'em{k}', wear(im))
    im, d = new(1100, 150); text(d, (6, 76), 'HALVORSEN MERIDIAN', F(FB, 88), W, 'lm', 3); A.add('shipname', wear(im, .86, .98)); im, d = new(860, 170); text(d, (6, 86), 'MARROW LINE', F(FB, 116), W, 'lm', 2); A.add('marrowtxt', wear(im, .86, .98))
    im, d = new(110, 700)
    for i in range(12): text(d, (6, 30 + i * 56), str(12 - i), F(FB, 40), W); d.rectangle([68, 26 + i * 56, 102, 34 + i * 56], fill=W)
    A.add('draft', wear(im, .9, .99))
    for n, c in (('rust', (104, 52, 22)), ('grime', (22, 22, 20))):
        h, w = 512, 380; a = np.zeros((h, w, 4)); s = u(noise(h, w, 1., 2, ax=.03)); y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None]; a[..., :3] = np.array(c) / 255 * (.7 + .6 * u(noise(h, w, 1.)))[..., None]; a[..., 3] = ss(.35, .95, s) * (1 - y) ** 1.1 * ss(1, .6, np.abs(x)) * ss(0, .02, y); A.add('st_' + n, im8(a))
    im, d = new(300, 400, (208, 205, 192, 255)); [d.rectangle([30, 40 + i * 24, 30 + int(rng.integers(120, 240)), 48 + i * 24], fill=(70, 70, 68, 255)) for i in range(12)]; emblem(d, 0, 230, 360, 24, (170, 70, 30, 255)); A.add('paper', im)
    im, d = new(300, 400, (46, 88, 96, 255)); text(d, (150, 60), 'LOW TIDE', F(FB, 50), W, 'mm'); [d.arc([40, 120 + i * 40, 260, 260 + i * 40], 200, 340, fill=W, width=10) for i in range(4)]; text(d, (150, 360), 'UNION MEET 21:00', F(FD, 26), W, 'mm'); A.add('poster', wear(im, .9, .98))
    im, d = new(256, 256, (148, 104, 58, 255)); d.line([128, 0, 128, 256], fill=(180, 150, 100, 255), width=36); text(d, (20, 215), 'THIS SIDE UP', F(FD, 22), K); A.add('carton', wear(im, .97, 1)); im, d = new(512, 256, (60, 62, 64, 255)); [d.rectangle([i * 32 + 6, 12, i * 32 + 25, 243], fill=(8, 9, 10, 255)) for i in range(16)]; A.add('grate', im)
    A.pack().save(f'{OUT}/level_decals.webp', quality=86, method=5, exact=True); return A.r
# ---- ground maps, row 0 = north. paint x -30..30, z -50..54 = rgb(white, yellow, joints); world x -66..30, z -50..54 = rgb(puddle, AO, tone). The rail yard part comes from rail()
DR = [(-9.8, 26), (-9.8, 10), (6.5, 29), (6.5, 11), (-2.5, 47), (-6.5, -4), (6.5, -11), (-12, -21), (12, -27), (2, -36), (-10, -44), (14, -38), (-26, 27), (25, 14), (24.5, 32)]
def ground(L):
    X0, Z0, WX, WZ = -30, -50, 60, 104; W = 2048; H = int(W * WZ / WX); k = W / WX; px = lambda x, z: ((x - X0) * k, (z - Z0) * k); w_, y_, b_ = (Image.new('L', (W, H)) for _ in range(3)); dw, dy, db = map(ImageDraw.Draw, (w_, y_, b_))
    def ln(d, x0, z0, x1, z1, w, v=255): n = np.hypot(x1 - x0, z1 - z0); nx, nz = -(z1 - z0) / n * w / 2, (x1 - x0) / n * w / 2; d.polygon([px(x0 + nx, z0 + nz), px(x1 + nx, z1 + nz), px(x1 - nx, z1 - nz), px(x0 - nx, z0 - nz)], fill=v)
    def rect(d, x0, z0, x1, z1, w): ln(d, x0, z0, x1, z0, w); ln(d, x0, z1, x1, z1, w); ln(d, x0, z0, x0, z1, w); ln(d, x1, z0, x1, z1, w)
    def dash(d, x, z0, z1, w, on=1.6, off=1.4):
        for z in np.arange(z0, z1, on + off): ln(d, x, z, x, min(z + on, z1), w)
    def gt(img, s, x, z, h, rot=0): fo = F(FB, h * k); bw = int(fo.getlength(s) + 8); t = Image.new('L', (bw, int(h * k * 1.3))); text(ImageDraw.Draw(t), (bw / 2, h * k * .65), s, fo, 255, 'mm'); t = t.rotate(rot, expand=True); c = px(x, z); img.paste(255, (int(c[0] - t.width / 2), int(c[1] - t.height / 2)), t)
    def hatch(d, x0, z0, x1, z1, w=.22, gap=.9):
        rect(d, x0, z0, x1, z1, w)
        for s in np.arange(x0 - (z1 - z0), x1, gap): a = max(s, x0); b = min(s + z1 - z0, x1); b > a + .05 and ln(d, a, z0 + a - s, b, z0 + b - s, w)
    for X in ((-22.6, -14.2), (-5.4, 2.8), (10.1, 18.5)):
        for Z in ((22.1, 35.1), (5.3, 18.3)): rect(dw, X[0], Z[0], X[1], Z[1], .14)
    for x, s in ((-9.8, 'B1'), (6.6, 'C1'), (-26, 'A1'), (24.2, 'D1')): gt(w_, s, x, 33.4, 1.7)
    for x, s in ((-9.8, 'B2'), (6.6, 'C2'), (-26.4, 'A2'), (22, 'D2')): gt(w_, s, x, 16.4 if x < 0 else 11.8, 1.7)
    dash(dy, -9.8, 6, 31, .13); dash(dy, 6.5, 6, 31, .13); [ln(dy, x, 5, x, 35, .12) for x in (-13.3, -6.2, 3.6, 9.4)]
    ln(dw, -10, 40.4, 5, 40.4, .4); gt(w_, 'STOP', .6, 42, 1.5); dash(dy, -2.5, 41, 53.5, .15); ln(dy, -9.6, 41, -9.6, 53.5, .12); ln(dy, 4.8, 41, 4.8, 53.5, .12); hatch(dy, -7.2, 40.8, -2.8, 45.4); [ln(dw, -9.4 + i * 1.1, 36.2, -9.4 + i * 1.1, 39, .5) for i in range(14)]
    for x in (-15, 9.6): [ln(dy, x + o, 4, x + o, -28, .12) for o in (-.95, .95)]; dash(dw, x - 1.6, -27, 4, .1, .5, .5)
    hatch(dy, 1.4, -19.4, 5, -9.8); gt(y_, 'LOAD ZONE', 3.2, -8.8, .75); rect(dw, -5.2, -12, -.2, -6.6, .1); gt(w_, 'KEEP CLEAR', -9.4, -14.6, .8, 90); gt(w_, '15', 7.2, .8, 1.8); dash(dw, -2.6, -27.5, 3, .13)
    ln(dw, 12.6, -13, 15.7, -13, .14); ln(dw, 12.6, -6, 15.7, -6, .14); hatch(dy, 12.6, -11.8, 15.6, -7.2, .16, .8); rect(dy, 25.6, -23.2, 26.9, -4.8, .1); dash(dy, 19, -25, -3, .1)
    ln(dy, -30, -49.35, 30, -49.35, .5); ln(dw, -30, -43.7, 30, -43.7, .12); hatch(dy, 7, -49, 11, -46.6, .16, .7); gt(w_, 'BERTH 9', -13, -39.6, 1.4); [(gt(w_, n, x + 1.45, -48.45, .95), rect(dy, x - .62, -49.02, x + .62, -47.78, .07)) for x, n in ((-20, '31'), (-8, '32'), (4, '33'), (18, '34'), (27, '35'))]
    rect(dy, -5.6, -36.6, 6.4, -30.2, .12); gt(y_, 'LASHING AREA', .4, -35.7, .72); [ln(dy, x, -44.0, x + .9, -43.4, .16) for x in np.arange(-29, 29, 1.8)]; dash(dw, 12.6, -44, -29, .13); rect(dw, 13.4, -44.0, 22.4, -36.2, .1); [ln(dw, x, -44.0, x, -36.2, .1) for x in (16.4, 19.4)]; gt(w_, '15', 7.4, -39.8, 1.5); gt(w_, 'EXIT', 9, -45.2, 1.3)
    for i in range(3): z = -44.1 + i * 3.2; dw.polygon([px(9, z), px(9.8, z + 1), px(9.3, z + 1), px(9.3, z + 2), px(8.7, z + 2), px(8.7, z + 1), px(8.2, z + 1)], fill=255)
    [ln(db, -30, z, 30, z, .035) for z in np.arange(-48, 5, 5.2)]; [ln(db, x, -50, x, 4.8, .035) for x in np.arange(-27, 30, 6.)]; [ln(db, -30, z, 30, z, .06) for z in (4.8, 21, 37.4)]
    patches = Image.new('L', (W, H), 128); dp = ImageDraw.Draw(patches)
    for _ in range(46): x, z = rng.uniform(-29, 27), rng.uniform(-48, 52); w, h = rng.uniform(.8, 4), rng.uniform(.8, 6); dp.rectangle([*px(x, z), *px(x + w, z + h)], fill=int(rng.choice([88, 104, 150, 164]))); rect(db, x, z, x + w, z + h, .03)
    ty = Image.new('L', (W, H)); dt = ImageDraw.Draw(ty)
    for _ in range(70):  # tyre marks
        x, z = [(-9.8, 20), (6.5, 20), (-2.5, 45), (-6, -8), (3, -20), (8, -36), (-8, -36), (13, -9)][rng.integers(8)]; x += rng.normal(0, 1.6); z += rng.normal(0, 5); a = rng.normal(0, .16) + (np.pi / 2 if rng.random() < .2 else 0); c = rng.normal(0, .07); L_ = rng.uniform(4, 16); v = int(rng.uniform(40, 150))
        for o in (-.95, .95): dt.line([px(x + np.cos(a) * o + np.sin(a + c * t) * t, z - np.sin(a) * o + np.cos(a + c * t) * t) for t in np.linspace(0, L_, 14)], fill=v, width=int(.24 * k), joint='curve')
    B = lambda i, s: N.gaussian_filter(np.asarray(i).astype(np.float32) / 255, s); im8(np.stack([B(w_, 1.1), B(y_, 1.1), B(b_, .7)], -1)).save(f'{OUT}/level_ground_paint.webp', quality=78, method=5)
    w, h = 1024, int(1024 * WZ / WX); q = w / WX; zz, xx = np.mgrid[:h, :w]; xx = xx / q + X0; zz = zz / q + Z0; n2 = u(noise(h, w, 1.3, 26)); f = u(noise(h, w, 3.4, 11)) * .90 + n2 * .10
    occ, tall = Image.new('L', (w, h)), Image.new('L', (w, h)); do, dl = ImageDraw.Draw(occ), ImageDraw.Draw(tall)
    for b in L['boxes']:
        if b['y'] - b['hy'] > .35 or b['kind'] in ('quayRail', 'hutGlass'): continue
        c, s = np.cos(b['yaw']), np.sin(b['yaw']); P = [((b['x'] + lx * c + lz * s - X0) * q, (b['z'] - lx * s + lz * c - Z0) * q) for lx, lz in ((-b['hx'], -b['hz']), (b['hx'], -b['hz']), (b['hx'], b['hz']), (-b['hx'], b['hz']))]; do.polygon(P, fill=255); b['hy'] > .8 and dl.polygon(P, fill=255)
    G = lambda i, m: N.gaussian_filter(np.asarray(i).astype(np.float32) / 255, m * q); ao = 1 - np.clip(.95 * G(occ, .13) + .30 * G(tall, .8), 0, .85); rut, low = np.zeros((h, w)), np.zeros((h, w))
    for x0 in (-10.8, -8.8, 5.5, 7.5, -3.4, -1.4): on = (zz > 4) & (zz < 36) if abs(x0) > 4 else ((zz > 37) | (zz < -20)); rut = np.maximum(rut, np.exp(-((xx - x0 - .5 * np.sin(zz * .21 + x0) - .25 * np.sin(zz * .57 + 2 * x0)) / .42) ** 2) * on)
    for x, z in DR: low = np.maximum(low, np.exp(-(((xx - x) / 1.5) ** 2 + ((zz - z) / 2.2) ** 2)))
    depth = f + .20 * rut + .26 * low + .05 * np.exp(-(((zz + 48) % 5.2 - .3) / .4) ** 2) * (zz < 4.8) + .05 * G(occ, 1.2); depth -= .5 * ss(16.4, 17.6, xx) * ss(-25.6, -24.6, zz) * ss(-2.2, -3.4, zz)
    depth[(np.abs(xx + 2.7) < 1.9) & (np.abs(zz + 9.4) < 1.9)] -= .5; depth[(np.abs(xx + 1.3) < 6) & (np.abs(zz - 20.2) < 1.15)] -= .35; pud = N.gaussian_filter(ss(.66, .88, depth), .8)
    sm = lambda i: np.asarray(i.resize((w, h), Image.LANCZOS)) / 255.; tone = sm(patches) + (u(noise(h, w, 1.8)) - .5) * .30 - sm(ty) * .38 * (.4 + .6 * n2) - .22 * ss(.80, .95, u(noise(h, w, 1.7, 14)))
    im8(np.concatenate([rail(L, q, h), np.stack([pud, ao, np.clip(tone, 0, 1)], -1)], 1)).save(f'{OUT}/level_ground_world.webp', quality=80, method=5); print('puddle cover', (pud > .5).mean())
RX = (-66, -30); TRACKS = (-40, -46.5, -53)
def rail(L, q, h):  # x -66..-30: water stands in the walkways between the tracks and in the wheel ruts at the two crossings
    global rng; rng = np.random.default_rng(17); w = int(round((RX[1] - RX[0]) * q)); zz, xx = np.mgrid[:h, :w]; xx = xx / q + RX[0]; zz = zz / q - 50; f = u(noise(h, w, 3.2, 14)) * .86 + u(noise(h, w, 1.3, 26)) * .14
    occ, tall = Image.new('L', (w, h)), Image.new('L', (w, h)); do, dl = ImageDraw.Draw(occ), ImageDraw.Draw(tall)
    for b in L['boxes']:
        if b['y'] - b['hy'] > .35 or b['kind'] in ('quayRail', 'fence'): continue
        c, s = np.cos(b['yaw']), np.sin(b['yaw']); P = [((b['x'] + lx * c + lz * s - RX[0]) * q, (b['z'] - lx * s + lz * c + 50) * q) for lx, lz in ((-b['hx'], -b['hz']), (b['hx'], -b['hz']), (b['hx'], b['hz']), (-b['hx'], b['hz']))]; do.polygon(P, fill=255); b['hy'] > .8 and dl.polygon(P, fill=255)
    G = lambda i, m: N.gaussian_filter(np.asarray(i).astype(np.float32) / 255, m * q); ao = 1 - np.clip(.95 * G(occ, .13) + .30 * G(tall, .8), 0, .85); D = np.min([np.abs(xx - t) for t in TRACKS], 0); D = np.where(zz < -36, 9., D); D = np.where((zz > 8) & (zz < 38), np.minimum(D, np.abs(xx + 61.1)), D)
    aisle = sum(np.exp(-((xx - a - .35 * np.sin(zz * .23 + a)) / .62) ** 2) for a in (-43.25, -49.75, -35.6, -56.2)); depth = f + .17 * aisle; shed = ss(-65.5, -65.2, xx) * ss(-57.1, -57.4, xx) * ss(12, 12.4, zz) * ss(33, 32.6, zz)
    for a, b in ((2, 9), (-27, -20)): cross = ss(a - .3, a + .3, zz) * ss(b + .3, b - .3, zz); depth -= .2 * cross * ss(-55, -54, xx); depth += .13 * cross * np.exp(-((np.abs(zz - (a + b) / 2) - 1.2) / .45) ** 2)
    depth -= .55 * ss(1.75, 1.35, D) + .6 * shed; pud = N.gaussian_filter(ss(.70, .90, depth), .8); oil = np.zeros((h, w))
    for b in L['boxes']:
        if b['kind'] in ('loco', 'boxcar', 'tankcar', 'flatcar', 'transformer', 'generator', 'wheelset', 'workbench'): oil = np.maximum(oil, np.exp(-(((xx - b['x']) / (b['hx'] * .9)) ** 2 + ((zz - b['z']) / (b['hz'] * 1.05)) ** 2) ** 2))
    oil = np.maximum(oil * .8, .7 * shed * np.exp(-((xx + 61.1) / 1.0) ** 2)); tone = .56 + (u(noise(h, w, 1.8)) - .5) * .42 - oil * .34 - .24 * ss(.82, .96, u(noise(h, w, 1.7, 14)))
    print('rail puddles', (pud > .5).mean()); return np.stack([pud, ao, np.clip(tone, 0, 1)], -1)
if __name__ == '__main__':
    L = json.load(open(sys.argv[1])); what = sys.argv[2:] or ['skins', 'atlas', 'ground']
    if 'skins' in what: [skin(k) for k in range(7)]
    if 'atlas' in what: json.dump({'signs': signs(), 'decals': decals(), 'drains': DR}, open(f'{OUT}/level_atlas.json', 'w'))
    if 'ground' in what: ground(L)
