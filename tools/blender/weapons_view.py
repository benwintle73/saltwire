# python weapons_view.py carbine|shotgun name camx,y,z tx,y,z [fov]   modelling preview
import sys, importlib, os
from weapons_lib import *
W = importlib.import_module('weapons_' + sys.argv[1]); reset(); W.build(); obs = build_objects(sys.argv[1], preview_materials()); print('tris', tri_count(list(obs.values())), {k: tri_count([o]) for k, o in obs.items()})
if 'lens' in obs: bpy.data.objects.remove(obs['lens'])
for a in sys.argv[2:]:
    n, c, t, f = a.split('/'); preview(f'{TMP}/pv_{n}.png', [float(v) for v in c.split(',')], [float(v) for v in t.split(',')], float(f))
