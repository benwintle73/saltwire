"""Phone copies of the ship's textures, smaller files than tools/mobile_textures.py makes. Run after that script:  /opt/bl/v/bin/python tools/blender/ship_mobile.py"""
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parents[2] / 'assets'; tot = 0
for f in sorted((root / 'textures').glob('ship_*.webp')):
    im = Image.open(f); w, h = im.size; k = .5 if max(w, h) > 512 else 1; n = f.stem
    if 'carpet' in n: k *= .5  # fine even noise
    q = 84 if n in ('ship_signs', 'ship_decals') else 72 if n.endswith('_n') else 78
    o = root / 'mobile/textures' / f.name; im.resize((round(w * k), round(h * k)), Image.LANCZOS).save(o, quality=q, method=6); tot += o.stat().st_size
print(f'{tot / 1e6:.2f} MB')
