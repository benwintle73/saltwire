# python weapons_pack.py : assets/models/weapons.glb -> weapons_glb.bin. Snaps vertex data to fine fixed steps (15 um, 1/8 texel) then gzips (loader sniffs the magic bytes), and removes the raw file.
import json, struct, gzip, os, numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[2] / 'assets/models'; b = bytearray((D / 'weapons.glb').read_bytes()); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); base = 20 + n + 8; step = {'POSITION': 2 ** -16, 'NORMAL': 2 ** -9, 'TEXCOORD_0': 2 ** -14, 'TEXCOORD_1': 2 ** -12, 'WEIGHTS_0': 2 ** -8}; seen = set()
for m in J['meshes']:
    for p in m['primitives']:
        for k, i in p['attributes'].items():
            a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
            if k not in step or i in seen or a['componentType'] != 5126: continue
            seen.add(i); assert 'byteStride' not in v; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']] * a['count']; o = base + v.get('byteOffset', 0) + a.get('byteOffset', 0); x = np.frombuffer(b, '<f4', c, o); y = np.round(x / step[k]) * step[k]; b[o:o + c * 4] = (y + 0.).astype('<f4').tobytes()
(D / 'weapons_glb.bin').write_bytes(gzip.compress(bytes(b), 9, mtime=0)); os.remove(D / 'weapons.glb'); print('packed', len(b) / 1e6, '->', (D / 'weapons_glb.bin').stat().st_size / 1e6, 'MB')
