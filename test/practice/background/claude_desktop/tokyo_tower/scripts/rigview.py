"""撮影の様子: 本番と同じカメラの動きを、外から見た Blender の作業画面風(Workbench)に書き出す。小窓用。

Blender --background --factory-startup --python scripts/rigview.py -- --no-save --cut=night --climb --range=1-0 --out=<dir> --rig=584-852
"""
import math, os, sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timelapse as T  # noqa: E402

opt = lambda k, d: next((a[len(k) + 3:] for a in sys.argv if a.startswith(f"--{k}=")), d)
T.main()
sc = bpy.context.scene; cam = bpy.data.objects["CAM_reel"]
A, B = 540, T.NIGHT_END + T.SHIFT                                # 軌道を描く範囲
pts = []
for f in range(A, B + 1, 3): sc.frame_set(f); pts.append(cam.matrix_world.translation.copy())

COL = {"Tower": (.85, .20, .08), "Buildings_PLATEAU": (.16, .30, .52), "Roads_OSM": (.52, .43, .27), "Trees": (.12, .36, .15), "Terrain_GSI": (.26, .22, .17), "FarBackground": (.12, .16, .22)}
for n in ("Props_Road", "Props_Roof", "FarBackground", "Overlays"): bpy.data.collections[n].hide_render = True
for n, c in COL.items():
    for o in bpy.data.collections[n].objects: o.color = (*c, 1)
for o in bpy.data.objects:
    if o.name.startswith("TT_white") or o.name.startswith("TT_deck"): o.color = (.85, .83, .78, 1)


def add(n, data, c):
    o = bpy.data.objects.new(n, data); o.color = (*c, 1); sc.collection.objects.link(o); return o


cu = bpy.data.curves.new("RIG_path", 'CURVE'); cu.dimensions, cu.bevel_depth = '3D', 3.2
s = cu.splines.new('POLY'); s.points.add(len(pts) - 1)
for q, p in zip(s.points, pts): q.co = (*p, 1)
add("RIG_path", cu, (1, .62, .05))
w, h, d = 13.5, 24, 40                                               # 縦長の画角をそのまま錐で表す
v = [(0, 0, 0), (-w, -h, -d), (w, -h, -d), (w, h, -d), (-w, h, -d)]
fr = bpy.data.curves.new("RIG_cam", 'CURVE'); fr.dimensions, fr.bevel_depth = '3D', 2.6
for a, b in ((0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (2, 3), (3, 4), (4, 1)):
    s = fr.splines.new('POLY'); s.points.add(1); s.points[0].co, s.points[1].co = (*v[a], 1), (*v[b], 1)
rig = add("RIG_cam", fr, (.10, .95, .45))

vd = bpy.data.cameras.new("CAM_rig"); vd.lens, vd.clip_end = 40, 5000; vc = add("CAM_rig", vd, (1, 1, 1))
vc.location = (700, 150, 300); vc.rotation_euler = (Vector((95, -170, 150)) - vc.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = vc
r = sc.render; r.engine = 'BLENDER_WORKBENCH'; r.resolution_x, r.resolution_y = map(int, opt("rsize", "720x900").split("x"))
sh = sc.display.shading; sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = 'STUDIO', 'OBJECT', True, False
sc.display.render_aa = '8'; sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'Standard', 'None', 0
w_ = bpy.data.worlds.new("RIG"); w_.color = (.035, .036, .040); sc.world = w_
import json, time
R = opt("rig", "650"); R = range(*(int(q) + i for i, q in enumerate(R.split("-")))) if "-" in R else [int(q) for q in R.split(",")]
hgt = {}
for f in R:
    t = time.time(); sc.frame_set(f); rig.matrix_world = cam.matrix_world.copy(); hgt[f] = round(cam.matrix_world.translation.z)
    r.filepath = f"{opt('out', '/tmp')}/{f:04d}.png"; bpy.ops.render.render(write_still=True); print("RIG", f, round(time.time() - t, 1), flush=True)
json.dump(hgt, open(opt("out", "/tmp") + "/height.json", "w"))
