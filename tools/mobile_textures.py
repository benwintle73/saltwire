"""Half-size copies of every texture for phones. Run after changing any texture:  /opt/bl/v/bin/python tools/mobile_textures.py"""
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parent.parent / 'assets'; n = 0
for d in ('textures', 'models'):
    for f in sorted((root / d).glob('*.*')):
        if f.suffix not in ('.webp', '.jpg'): continue
        im = Image.open(f); w, h = im.size; k = .5 if max(w, h) > 512 else 1
        im = im.resize((round(w * k), round(h * k)), Image.LANCZOS) if k < 1 else im; o = root / 'mobile' / d / f.name; o.parent.mkdir(parents=True, exist_ok=True)
        im.save(o, quality=88, **({'method': 6} if f.suffix == '.webp' else {})); n += im.size[0] * im.size[1] * 4 * 1.33
print(f'{n / 1e6:.0f} MB on the GPU')
