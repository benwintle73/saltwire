"""Shrinks an exported enemy GLB: 16-bit normals and UVs, 8-bit tangents and weights, embedded textures moved out to webp files (phones then get the half-size copies).
usage: python enemy_pack.py enemy.glb   (in assets/models; safe to run twice)"""
import json, struct, sys, os
import numpy as np
f = os.path.abspath(sys.argv[1]); raw = open(f, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; j = json.loads(raw[20:20 + n]); b = raw[20 + n + 8:]; T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}; base = os.path.splitext(f)[0]
def read(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(T[a['componentType']]); k = C[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or t.itemsize * k
    return np.frombuffer(b, np.uint8)[o + np.arange(a['count'])[:, None] * st + np.arange(t.itemsize * k)].copy().view(t).reshape(-1, k), a
out, views, acc = bytearray(), [], []
def put(a, src, comp, norm=False, stride=0, target=None):
    while len(out) % 4: out.append(0)
    v = dict(buffer=0, byteOffset=len(out), byteLength=a.nbytes); out.extend(a.tobytes()); v.update({'byteStride': stride} if stride else {}); v.update({'target': target} if target else {}); views.append(v)
    q = {k: x for k, x in src.items() if k in ('count', 'type', 'min', 'max')}; q.update(bufferView=len(views) - 1, componentType=comp); q.update({'normalized': True} if norm else {}); acc.append(q); return len(acc) - 1
pad = lambda a: np.concatenate([a, np.zeros((len(a), 4 - a.shape[1]), a.dtype)], 1) if a.shape[1] % 4 else a
done = {}
def conv(i, kind):
    if (i, kind) in done: return done[i, kind]
    a, s = read(i); fl = a.dtype == np.float32
    if kind == 'NORMAL': r = put(pad(np.round(np.clip(a, -1, 1) * 32767).astype(np.int16)), s, 5122, True, 8, 34962) if fl else put(pad(a), s, s['componentType'], True, 8, 34962)
    elif kind == 'TANGENT': r = put(np.round(np.clip(a, -1, 1) * 127).astype(np.int8), s, 5120, True, 0, 34962) if fl else put(a, s, 5120, True, 0, 34962)
    elif kind == 'TEXCOORD_0': r = put(np.round(np.clip(a, 0, 1) * 65535).astype(np.uint16), {**s, 'min': None}, 5123, True, 0, 34962) if fl else put(a, s, 5123, True, 0, 34962); acc[r].pop('min', 0); acc[r].pop('max', 0)
    elif kind == 'WEIGHTS_0' and fl: w = np.round(a / a.sum(1, keepdims=True) * 255).astype(int); w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1); r = put(w.astype(np.uint8), s, 5121, True, 0, 34962)
    elif kind == 'JOINTS_0': r = put(a.astype(np.uint8), s, 5121, False, 0, 34962)
    elif kind == 'index': r = put(a.astype(np.uint16 if a.max() < 65535 else np.uint32), s, 5123 if a.max() < 65535 else 5125, False, 0, 34963)
    else: r = put(a, s, s['componentType'], s.get('normalized', False), 0, 34962 if kind != 'ibm' else None)
    done[i, kind] = r; return r
for m in j['meshes']:
    for p in m['primitives']: p['attributes'] = {k: conv(i, k) for k, i in p['attributes'].items() if k in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')}; p['indices'] = conv(p['indices'], 'index')
for s in j['skins']: s['inverseBindMatrices'] = conv(s['inverseBindMatrices'], 'ibm')
role = {}
for m in j['materials']:
    q = m.get('pbrMetallicRoughness', {})
    for k, t in (('col', q.get('baseColorTexture')), ('orm', q.get('metallicRoughnessTexture')), ('nrm', m.get('normalTexture'))):
        if t: x = j['textures'][t['index']]; role[x.get('source', x.get('extensions', {}).get('EXT_texture_webp', {}).get('source'))] = k
for i, im in enumerate(j.get('images', [])):
    if 'bufferView' in im: v = j['bufferViews'][im.pop('bufferView')]; o = v.get('byteOffset', 0); u = f'{base}_{role[i]}.webp'; open(u, 'wb').write(b[o:o + v['byteLength']]); im['uri'] = os.path.basename(u)
j['bufferViews'] = views; j['accessors'] = acc; j['buffers'] = [{'byteLength': len(out)}]; ex = set(j.get('extensionsUsed', [])) | {'KHR_mesh_quantization'}; j['extensionsUsed'] = sorted(ex); j['extensionsRequired'] = sorted(set(j.get('extensionsRequired', [])) | {'KHR_mesh_quantization'})
s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
while len(out) % 4: out.append(0)
open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(s) + len(out)) + struct.pack('<II', len(s), 0x4E4F534A) + s + struct.pack('<II', len(out), 0x004E4942) + bytes(out)); print(os.path.basename(f), len(raw) / 1e6, '->', os.path.getsize(f) / 1e6, 'MB')
