"""東京タワーと街のシーンを組み立てて .blend に保存する。既存ファイルは上書きしない。

Blender --background --factory-startup --python scripts/build.py -- [--render] [--draft] [--no-save]
"""
import math, os, random, sys, tempfile, time

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import city, props, tower  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:5.1f}s]", *a, flush=True)


def coll(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def window_group():
    """壁面に階高3.4m・幅2.6mの窓明かりを乱数で灯すノードグループ。写真の暗い部分ほど光りやすい。"""
    g = bpy.data.node_groups.new("NightWindows", 'ShaderNodeTree')
    g.interface.new_socket("Photo", in_out='INPUT', socket_type='NodeSocketColor')
    g.interface.new_socket("Color", in_out='OUTPUT', socket_type='NodeSocketColor')
    g.interface.new_socket("Strength", in_out='OUTPUT', socket_type='NodeSocketFloat')
    N, L = g.nodes, g.links
    gi, go, geo = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("ShaderNodeNewGeometry")

    def vm(op, a, b=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        for i, s in enumerate((a, b)):
            if s is None: continue
            if isinstance(s, tuple): n.inputs[i].default_value = s
            else: L.new(s, n.inputs[i])
        return n.outputs["Value"] if op == 'DOT_PRODUCT' else n.outputs["Vector"]

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, s in enumerate((a, b, c)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: L.new(s, n.inputs[i])
        return n.outputs[0]
    P, Nn = geo.outputs["Position"], geo.outputs["True Normal"]
    u = m('DIVIDE', vm('DOT_PRODUCT', P, vm('NORMALIZE', vm('CROSS_PRODUCT', Nn, (0, 0, 1)))), 2.6)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(P, sep.inputs[0])
    v = m('DIVIDE', m('ADD', sep.outputs["Z"], 100), 3.4)
    w = m('FLOOR', m('DIVIDE', vm('DOT_PRODUCT', P, Nn), 4.0))
    cell = N.new("ShaderNodeCombineXYZ")
    for s, i in ((m('FLOOR', u), 0), (m('FLOOR', v), 1), (w, 2)): L.new(s, cell.inputs[i])
    rnd = N.new("ShaderNodeTexWhiteNoise"); L.new(cell.outputs[0], rnd.inputs["Vector"])
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.03; L.new(P, big.inputs["Vector"])
    lit = m('GREATER_THAN', m('ADD', rnd.outputs["Value"], m('MULTIPLY', m('SUBTRACT', big.outputs[0], .5), .9)), .74)
    fu, fv = m('FRACT', u), m('FRACT', v)
    win = m('MULTIPLY', m('MULTIPLY', m('GREATER_THAN', fu, .14), m('LESS_THAN', fu, .86)), m('MULTIPLY', m('GREATER_THAN', fv, .30), m('LESS_THAN', fv, .80)))
    nz = N.new("ShaderNodeSeparateXYZ"); L.new(Nn, nz.inputs[0])
    wall = m('LESS_THAN', m('ABSOLUTE', nz.outputs["Z"]), .25)
    bw = N.new("ShaderNodeRGBToBW"); L.new(gi.outputs["Photo"], bw.inputs[0])
    dark = m('ADD', .25, m('MULTIPLY', .75, m('SUBTRACT', 1, m('SMOOTHSTEP' if False else 'MINIMUM', m('MULTIPLY', bw.outputs[0], 3.2), 1))))
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (1.0, .38, .10, 1), (.70, .85, 1.0, 1)
    e.new(.70).color = (1.0, .60, .27, 1)
    hue = N.new("ShaderNodeSeparateColor"); L.new(rnd.outputs["Color"], hue.inputs[0]); L.new(hue.outputs[1], ramp.inputs[0])
    st = m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', lit, win), m('MULTIPLY', wall, dark)), m('ADD', .12, m('MULTIPLY', hue.outputs[2], .95)))
    L.new(ramp.outputs[0], go.inputs["Color"]); L.new(st, go.inputs["Strength"])
    return g


def facade(m, grp, tint=None):
    m.use_nodes = True
    b, L = principled(m), m.node_tree.links
    n = m.node_tree.nodes.new("ShaderNodeGroup"); n.node_tree = grp
    src = b.inputs["Base Color"]
    if src.is_linked:
        photo = src.links[0].from_socket
        L.new(photo, n.inputs["Photo"])
        warm = m.node_tree.nodes.new("ShaderNodeVectorMath"); warm.operation = 'MULTIPLY'     # 航空写真の青かぶりと暗さを補正
        warm.inputs[1].default_value = (1.55, 1.36, 1.18)
        L.new(photo, warm.inputs[0]); L.new(warm.outputs[0], src)
    else:
        src.default_value = tint or (.27, .25, .23, 1)
        n.inputs["Photo"].default_value = (.08, .08, .08, 1)
    b.inputs["Roughness"].default_value = .6
    L.new(n.outputs["Color"], b.inputs["Emission Color"]); L.new(n.outputs["Strength"], b.inputs["Emission Strength"])


def noisy(name, c0, c1, scale, rough=.9, glow=None, g=0):
    m = tower.material(name, c0, rough=rough, glow=glow, strength=g)
    N, L = m.node_tree.nodes, m.node_tree.links
    t, r, p = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeNewGeometry")
    t.inputs["Scale"].default_value = scale
    L.new(p.outputs["Position"], t.inputs["Vector"]); L.new(t.outputs[0], r.inputs[0])
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c0, 1), (*c1, 1)
    L.new(r.outputs[0], principled(m).inputs["Base Color"])
    return m


def add_haze():
    """遠いものほど地平線の色に溶かす（空気遠近）。レンダリングのノイズが出ないよう距離だけで計算する。"""
    for m in bpy.data.materials:
        if not m.node_tree: continue
        N, L = m.node_tree.nodes, m.node_tree.links
        out = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if not out or not out.inputs[0].is_linked: continue
        cam, mr, em, mix = N.new("ShaderNodeCameraData"), N.new("ShaderNodeMath"), N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
        ex = N.new("ShaderNodeMath"); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -1 / 7500
        L.new(cam.outputs["View Distance"], ex.inputs[0])
        mr.operation = 'EXPONENT'; L.new(ex.outputs[0], mr.inputs[0])
        em.inputs[0].default_value = (.235, .125, .135, 1)
        src = out.inputs[0].links[0].from_socket
        L.new(mr.outputs[0], mix.inputs[0]); L.new(em.outputs[0], mix.inputs[1]); L.new(src, mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])


def cut_tower(obs):
    """PLATEAU側の東京タワーとフットタウンを取り除き、自作の塔と重ならないようにする。"""
    import bmesh
    c, s = math.cos(-tower_rot), math.sin(-tower_rot)
    n = 0
    for o in obs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            p = f.calc_center_median()
            x, y = p.x - city.TOWER_XY[0], p.y - city.TOWER_XY[1]
            if max(abs(x * c - y * s), abs(x * s + y * c)) < 46: kill.append(f)
        if kill:
            n += len(kill)
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data)
        bm.free()
    log("removed PLATEAU faces at the tower:", n)


def drop_overlap(lod1, bvh):
    """LOD2と同じ場所にあるLOD1の建物を消す。"""
    import bmesh
    kept = dropped = 0
    for o in lod1:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.08)
        seen, kill = set(), []
        for f0 in bm.faces:
            if f0 in seen: continue
            isl, st = [], [f0]; seen.add(f0)
            while st:
                f = st.pop(); isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen: seen.add(g); st.append(g)
            vs = {v for f in isl for v in f.verts}
            c = sum((v.co for v in vs), Vector()) / len(vs)
            z = min(v.co.z for v in vs) + 2.5
            # 外周の点を中心へ寄せた位置から真下を調べ、3割以上がLOD2に当たれば同じ建物とみなす
            q = [c] + [c.lerp(v.co, k) for v in list(vs)[:40] for k in (.35, .8)]
            hit = sum(bvh.ray_cast(Vector((a.x, a.y, 500)), Vector((0, 0, -1)), 500 - z)[0] is not None for a in q)
            if math.hypot(c.x, c.y) > city.RADIUS or hit > .3 * len(q): kill += isl; dropped += 1
            else: kept += 1
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
    log("LOD1 kept", kept, "dropped", dropped)


def bvh_of(obs):
    v, f = [], []
    for o in obs:
        n = len(v)
        v += [x.co[:] for x in o.data.vertices]
        f += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def far_city(c, grp):
    """1km以遠の遠景。実データではなく、地平線を埋めるための簡易な箱。"""
    rnd = random.Random(3)
    v, f = [], []
    for _ in range(9000):
        a, r = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(1.06 ** 2, 6.0 ** 2)) * 1000
        x, y = r * math.cos(a), r * math.sin(a)
        if x > 1700 and y < 600 and rnd.random() < .8: continue            # 東京湾側はまばらに
        w, d, h = rnd.uniform(9, 26), rnd.uniform(9, 26), min(rnd.lognormvariate(3.0, .55), 190)
        t = rnd.uniform(0, 1.57); cs, sn = math.cos(t), math.sin(t)
        n = len(v)
        v += [(x + a_ * w * cs - b_ * d * sn, y + a_ * w * sn + b_ * d * cs, z) for z in (-22, h - 12) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f += [(n + i, n + (i + 1) % 4, n + 4 + (i + 1) % 4, n + 4 + i) for i in range(4)] + [(n + 4, n + 5, n + 6, n + 7)]
    m = bpy.data.materials.new("FAR_building"); facade(m, grp, (.13, .13, .15, 1))
    city.new_mesh("FAR_city_not_real", v, f, m, c)
    R = 9000
    ring = [(q * math.cos(2 * math.pi * i / 64), q * math.sin(2 * math.pi * i / 64), z) for q, z in ((1080, -16), (R, -30)) for i in range(64)]
    city.new_mesh("FAR_ground", ring, [(i, 64 + i, 64 + (i + 1) % 64, (i + 1) % 64) for i in range(64)], tower.material("FAR_ground", (.03, .03, .035), rough=1), c)


def world(sc):
    w = bpy.data.worlds.new("WORLD_dusk"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == 'BACKGROUND')
    tc, sep, ramp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.55, .22, .13, 1)
    e[1].position, e[1].color = 1.0, (.006, .014, .055, 1)
    for p, c in ((.05, (.42, .20, .19, 1)), (.14, (.17, .14, .24, 1)), (.32, (.045, .072, .19, 1)), (.6, (.013, .03, .11, 1))):
        e.new(p).color = c
    # 西の空だけ残照を強くする
    west = N.new("ShaderNodeVectorMath"); west.operation = 'DOT_PRODUCT'; west.inputs[1].default_value = (-.92, -.38, 0)
    L.new(tc.outputs["Generated"], west.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["To Min"].default_value = .45; mr.inputs["To Max"].default_value = 1.35
    L.new(west.outputs["Value"], mr.inputs["Value"]); L.new(ramp.outputs[0], bg.inputs["Color"]); L.new(mr.outputs[0], bg.inputs["Strength"])


CAMS = {  # 名前: (位置, 注視点, 焦点距離, 解像度)
    "hero": ((430, -640, 175), (-10, 0, 132), 38, (1600, 1000)),
    "street": ((250, -95, 4), (0, 0, 118), 21, (1000, 1400)),
    "deck": ((-330, 520, 235), (0, -40, 95), 32, (1600, 1000)),
    "close": ((70, -118, 118), (0, 0, 150), 35, (1000, 1250)),
}


def main():
    global tower_rot
    tower_rot = city.TOWER_ROT
    sc = bpy.context.scene
    if bpy.app.background:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    top = coll("TokyoTower_City", sc.collection)
    cT, cB, cR, cV, cF, cL = (coll(n, top) for n in ("Tower", "Buildings_PLATEAU", "Roads_OSM", "Trees", "FarBackground", "Lights_Cameras"))
    ter = city.Terrain(); log("terrain, tower ground at", round(ter.z0, 1), "m")
    grp = window_group()
    mats = {"asphalt": noisy("MAT_asphalt", (.022, .022, .025), (.045, .045, .05), .3, .75, (1, .55, .25), .045),
            "walk": noisy("MAT_walk", (.10, .095, .09), (.17, .16, .15), .5, .85, (1, .55, .25), .03),
            "line": tower.material("MAT_line", (.65, .65, .62), glow=(1, .85, .7), strength=.12),
            "concrete": tower.material("MAT_concrete", (.27, .27, .27), rough=.9),
            "lamp": tower.material("MAT_lamp", (1, .8, .6), glow=(1, .66, .34), strength=22)}
    city.ground(ter, noisy("MAT_ground", (.070, .070, .064), (.090, .087, .078), .03), coll("Terrain_GSI", top))

    tw = tower.build(cT)
    tw.location, tw.rotation_euler.z = (*city.TOWER_XY, 0), tower_rot
    log("tower")
    with tempfile.TemporaryDirectory() as tmp:
        b2 = city.import_tiles("bldg2", "BLD2_", ter, cB, tmp); log("LOD2 tiles", len(b2))
        b1 = city.import_tiles("bldg1", "BLD1_", ter, cB, tmp); log("LOD1 tiles", len(b1))
        tr = city.import_tiles("tree3", "TREE3_", ter, cV, tmp)
    cut_tower(b2 + b1)
    if b1: drop_overlap(b1, bvh_of(b2)) if b2 else None
    for m in {m for o in b2 + b1 for m in o.data.materials if m}: facade(m, grp)
    leaf, trunk = noisy("MAT_leaf", (.018, .04, .012), (.05, .085, .025), .35), tower.material("MAT_trunk", (.08, .055, .035), rough=.95)
    for o in tr: o.data.materials.clear(); o.data.materials.append(leaf)
    solid = bvh_of(b2 + b1)
    lamps = city.roads(ter, mats, cR); log("roads, lamps", len(lamps))
    dtg = props.load() if props.available() and "--no-dtg" not in ARG else None
    cP, cQ = coll("Props_Road", top), coll("Props_Roof", top)
    arm = 0
    if dtg: n, arm = props.lamps(dtg, lamps, cP)
    city.lamp_posts(lamps, mats, cR, arm)
    road = [o for o in cR.objects if o.name.startswith("ROAD_asphalt")]
    rb = bvh_of(road) if road and road[0].data.polygons else None

    def blocked(p):
        a, d = Vector((p[0], p[1], 500)), Vector((0, 0, -1))
        c, s = math.cos(-tower_rot), math.sin(-tower_rot)
        x, y = p[0] - city.TOWER_XY[0], p[1] - city.TOWER_XY[1]
        if max(abs(x * c - y * s), abs(x * s + y * c)) < 52: return True
        return bool(solid.ray_cast(a, d)[0] or (rb and rb.ray_cast(a, d)[0]))
    if dtg:
        log("cars", props.cars(dtg, rb, solid, cP), "signals", props.signals(dtg, ter, cP), "roof items", props.roofs(dtg, solid, ter, cQ))
    log("trees", city.scatter_trees(ter, props.tree_meshes(dtg) if dtg else city.tree_protos(leaf, trunk, cV), cV, blocked))
    far_city(cF, grp)
    world(sc); add_haze()

    def light(name, kind, loc, e, col, **k):
        d = bpy.data.lights.new(name, kind); d.energy, d.color = e, col
        for a, b in k.items(): setattr(d, a, b)
        o = bpy.data.objects.new(name, d); o.location = loc; cL.objects.link(o); return o
    sky = light("SUN_afterglow", 'SUN', (0, 0, 500), .35, (1, .50, .32), angle=.5)
    sky.rotation_euler = Vector((.92, .38, -.16)).to_track_quat('-Z', 'Y').to_euler()
    for z, e in ((14, 5e4), (45, 9e4), (85, 8e4), (125, 6e4), (175, 3e4), (215, 2e4), (262, 1e4)):      # 塔の投光
        light(f"TT_flood_{z}", 'POINT', (*city.TOWER_XY, z), e, (1, .40, .12), shadow_soft_size=3)

    cams = {}
    for n, (loc, aim, lens, res) in CAMS.items():
        c = bpy.data.cameras.new("CAM_" + n); c.lens, c.clip_end, c.clip_start = lens, 12000, 1
        o = bpy.data.objects.new("CAM_" + n, c); cL.objects.link(o)
        z = loc[2] + (ter.at(loc[0], loc[1]) if n == "street" else 0)
        o.location = (loc[0], loc[1], z)
        o.rotation_euler = (Vector(aim) - o.location).to_track_quat('-Z', 'Y').to_euler(); cams[n] = o
    sc.camera = cams["hero"]
    r = sc.render
    r.engine, sc.view_settings.view_transform = 'BLENDER_EEVEE', 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .55
    r.resolution_x, r.resolution_y = CAMS["hero"][3]
    sc.eevee.taa_render_samples = 24 if "--draft" in ARG else 64
    sc.unit_settings.system = 'METRIC'
    for scr in bpy.data.screens:                    # 開いた直後にカメラからの完成見た目を表示する
        for a in scr.areas:
            for sp in a.spaces:
                if sp.type == 'VIEW_3D':
                    sp.clip_end, sp.shading.type = 12000, 'RENDERED'
                    if sp.region_3d: sp.region_3d.view_perspective = 'CAMERA'
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    log("faces incl. instances", tris, "objects", len(bpy.data.objects))
    ver = 1
    while os.path.exists(f"{ROOT}/blender/tokyo_tower_v{ver:03d}.blend"): ver += 1
    if "--no-save" not in ARG:
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        p = f"{ROOT}/blender/tokyo_tower_v{ver:03d}.blend"
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); log("saved", p, os.path.getsize(p) // 10 ** 6, "MB")
    if "--render" in ARG:
        out = next((a[6:] for a in ARG if a.startswith("--out=")), f"{ROOT}/renders/v{ver:03d}_")
        for n in next((a[7:].split(",") for a in ARG if a.startswith("--cams=")), CAMS):
            sc.camera = cams[n]; k = .6 if "--draft" in ARG else 1
            r.resolution_x, r.resolution_y = (int(q * k) for q in CAMS[n][3])
            r.filepath = f"{out}{n}.png"; bpy.ops.render.render(write_still=True); log("render", n)


if __name__ == "__main__":
    main()
