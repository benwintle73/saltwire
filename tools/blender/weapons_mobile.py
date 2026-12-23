# /opt/bl/v/bin/python tools/blender/weapons_mobile.py  -> assets/mobile/models/weapons*  : the phone copies of all gun textures and meshes. Run after a bake or a pack.
# Textures: half size, stronger compression. Meshes: same triangles, coarser steps, stored as byte planes of differences (src/weapons/assets.js `unpack` turns them back into a GLB).
import gzip, json, struct, numpy as np
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parents[2] / 'assets'; M = D / 'mobile/models'; Q = {'col': 74, 'orm': 68, 'nrm': 80}
STEP = {'POSITION': 2 ** -14, 'NORMAL': 2 ** -6, 'TEXCOORD_0': 2 ** -12, 'TEXCOORD_1': 2 ** -9, 'WEIGHTS_0': 2 ** -6}; INT = {5121: 'u1', 5123: '<u2', 5125: '<u4'}; N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def mesh(name):
    raw = gzip.decompress((D / f'models/{name}_glb.bin').read_bytes()); n = struct.unpack_from('<I', raw, 12)[0]; J = json.loads(raw[20:20 + n]); B = raw[28 + n:]; sem = {}; out = b''; S = []; done = set()
    for m in J['meshes']:
        for p in m['primitives']:
            for k, i in p['attributes'].items(): sem[i] = k
    for i, a in enumerate(J['accessors']):
        v = J['bufferViews'][a['bufferView']]; assert 'byteStride' not in v; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = N[a['type']]; cnt = a['count']
        if o in done: continue
        done.add(o); st = STEP.get(sem.get(i)) if a['componentType'] == 5126 else 0
        if st is None: S.append([o, cnt, c, -1, 0]); out += B[o:o + cnt * c * 4]; continue   # inverse bind matrices stay exact
        x = np.frombuffer(B, '<f4' if st else INT[a['componentType']], cnt * c, o).reshape(cnt, c); x = np.round(x / st).astype(np.int64) if st else x.astype(np.int64)
        d = np.diff(x, axis=0, prepend=0); z = np.where(d < 0, -2 * d - 1, 2 * d).T.reshape(-1); W = 1 if z.max() < 256 else 2 if z.max() < 65536 else 3; assert z.max() < 1 << 24
        S.append([o, cnt, c, W, st or -a['componentType']]); out += b''.join(((z >> 8 * b) & 255).astype('u1').tobytes() for b in range(W))
    for a in J['accessors']: # rounding may step just outside the stored bounds
        if 'min' in a and a['componentType'] == 5126 and a['type'] == 'VEC3': a['min'] = [q - 1e-4 for q in a['min']]; a['max'] = [q + 1e-4 for q in a['max']]
    h = json.dumps({'gltf': J, 'bytes': len(B), 'streams': S}, separators=(',', ':')).encode(); f = M / f'{name}_pack.bin'; f.write_bytes(gzip.compress(struct.pack('<I', len(h)) + h + out, 9, mtime=0)); return f


if __name__ == '__main__':
    tot = 0
    for f in sorted((D / 'models').glob('weapons_*.webp')):
        im = Image.open(f); w, h = im.size; o = M / f.name; im.resize((w // 2, h // 2), Image.LANCZOS).save(o, quality=Q[f.stem.split('_')[-1]], method=6); tot += o.stat().st_size
    print('textures', tot // 1024, 'KB')
    for n in ('weapons', 'weapons_ls'): s = mesh(n).stat().st_size; tot += s; print(n, s // 1024, 'KB')
    print('all', tot // 1024, 'KB')
