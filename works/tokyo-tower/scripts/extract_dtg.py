"""購入済みの DownTown Generator から小物だけを取り出し、軽量化して assets/dtg/props.blend に保存する（再配布禁止・Git対象外）。"""
import os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.expanduser("~/Library/Application Support/Blender/5.2/extensions/user_default/downtown_generator/dtg_library.blend")
PICK = {  # 種類: {元の名前: 残す面の割合}
    "car": {"Toyota_Corolla": .03, "Nissan_Z_2023_OBJ": .04, "S-Class_OBJ": .022, "Skoda_Octavia_2020_OBJ": .035, "Volkswagen Jetta": .035, "van.002_Material.001_0": 1},
    "tree": {"DT_New Trees.001": 1, "DT_New Trees": 1, "DT_Trees.001": 1, "Trees.001": 1, "Trees.003": 1, "tree _07.003": 1},
    "lamp": {"DT_Light_Pole.003": 1, "DT_Light_Pole.001": 1, "DT_LightPole Mid Island.001": 1},
    "signal": {"DT_TrafficLights.002": .5, "Traffic light big.001": .5, "DT_PublicTraffic": 1},
    "roof": {"roof_element.003": 1, "RoofDoor towers": 1, "DT_Solar panel.000": 1, "Water Container.003": .1, "Big_dish": .5, "DT_Roof_Window": 1, "Tv_antenna": 1}}
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
names = [n for d in PICK.values() for n in d]
with bpy.data.libraries.load(LIB, link=False) as (a, b): b.objects = [n for n in names if n in a.objects]
sc = bpy.context.scene
got = {o.name: o for o in b.objects if o}
for o in got.values(): sc.collection.objects.link(o); o.hide_set(False); o.hide_viewport = o.hide_render = False
x = 0
for kind, d in PICK.items():
    c = bpy.data.collections.new("DTG_" + kind); sc.collection.children.link(c)
    for n, ratio in d.items():
        o = got.get(n)
        if not o: print("MISSING", n); continue
        if ratio < 1: m = o.modifiers.new("dec", 'DECIMATE'); m.ratio = ratio
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(Matrix.LocRotScale(None, o.matrix_world.to_quaternion(), o.matrix_world.to_scale()))
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        lo, hi = v.min(0), v.max(0)
        me.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        if kind == "car" and hi[1] - lo[1] > hi[0] - lo[0]: me.transform(Matrix.Rotation(np.pi / 2, 4, 'Z'))
        me.name = f"DTG_{kind}_{n}"; p = bpy.data.objects.new(me.name, me); c.objects.link(p); p.location.x = x; x += 12
        print("P", me.name, len(me.polygons), (hi - lo).round(1))
for o in got.values(): bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_recursive=True)
for i in bpy.data.images:                       # 遠くから見るので512pxで足りる
    if i.size[0] > 512 or i.size[1] > 512:
        k = 512 / max(i.size); i.scale(max(1, int(i.size[0] * k)), max(1, int(i.size[1] * k)))
        i.pack()
bpy.data.libraries.write(ROOT + "/assets/dtg/props.blend", {c for c in bpy.data.collections if c.name.startswith("DTG_")}, compress=True, fake_user=True)
print("SIZE", os.path.getsize(ROOT + "/assets/dtg/props.blend") // 10 ** 6, "MB images", len(bpy.data.images))
# 確認用の一覧
out = sys.argv[sys.argv.index("--") + 1]
r = sc.render; r.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 8; r.resolution_x, r.resolution_y = 260, 260
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.7, .75, .8, 1)
s = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); s.data.energy = 4; s.rotation_euler = (.7, .3, 0); sc.collection.objects.link(s)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
obs = [o for o in bpy.data.objects if o.name.startswith("DTG_")]
for n, o in enumerate(obs):
    R = max(o.dimensions); a = o.location + Vector((0, 0, o.dimensions.z / 2))
    for q in obs: q.hide_render = q != o
    cam.location = a + Vector((1.1, -1.5, .9)) * R; cam.rotation_euler = (a - cam.location).to_track_quat('-Z', 'Y').to_euler()
    r.filepath = f"{out}/{n:02d}.png"; bpy.ops.render.render(write_still=True)
