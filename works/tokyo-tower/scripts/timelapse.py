"""組み立て映像（縦型）。build.py のシーンに「下から/中心から現れる」効果と昼->夕暮れの変化を付ける。

Blender --background --factory-startup --python scripts/timelapse.py -- --no-save --dir=<出力先> [--frames=1,48] [--range=1-200]
実際の操作の録画ではなく、制作手順を再現した映像。
"""
import math, os, sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, city  # noqa: E402

FPS, END = 24, 600
NIGHT = "--cut=night" in sys.argv                   # 昼->夕->夜 の版
CLIMB = "--climb" in sys.argv                       # 夕暮れに足元へ近づき、てっぺんまで追う間に夜になる版
NIGHT_END, NIGHT_SPAN = 684, (640, 790) if CLIMB else (572, 632)
SHIFT = 226                                         # CLIMBでは、引きの夜景(640〜684コマ)をこの分だけ後ろへずらして再利用する
CUT = 49                                            # ここまでは完成形の先見せ
STEPS = {"ground": (CUT, 100), "tower": (84, 250), "buildings": (236, 372), "roads": (228, 345), "trees": (300, 425), "far": (400, 470)}
DUSK, LIT = (456, 540), (500, 566)
LOOK = (408, 462)                                   # 灰色の形だけの表示 -> 本来の質感 に変わる区間（中心から外へ）
# 作業画面での色分け（種類ごと / タワーは部位ごと）
CLAY = {"ground": (.20, .155, .095), "tower": (.55, .55, .56), "buildings": (.055, .17, .40), "roads": (.52, .43, .27), "trees": (.045, .30, .075), "far": (.07, .12, .20)}
CLAY_MAT = {"TT_orange": (.70, .055, .035), "TT_white": (.72, .70, .64), "TT_deck": (.75, .47, .03), "TT_window": (.03, .42, .62), "TT_shaft": (.26, .08, .52),
            "TT_metal": (.05, .36, .33), "TT_lamp": (.85, .62, .10), "TT_concrete": (.30, .31, .33), "MAT_trunk": (.22, .10, .04)}
CAR, POLE, ROOF = (.80, .03, .06), (.80, .55, .04), (.62, .07, .34)          # 車 / 街灯・信号 / 屋上設備
BG, SEL = (.030, .031, .034, 1), (1, .33, .03, 1)   # 作業画面の背景色 / 選択中の色


def key(sock, frames):
    for f, v in frames:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


def ease(id_, mode='LINEAR'):
    a = id_.animation_data and id_.animation_data.action
    if not a: return
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points: k.interpolation = mode


def reveal_group(name, frames, tall, edge):
    """tall=塔の高さで下から / それ以外=中心から広がりつつ下から伸びる。境目を光らせる。"""
    g = bpy.data.node_groups.new("Reveal_" + name, 'ShaderNodeTree')
    g.interface.new_socket("Shader", in_out='INPUT', socket_type='NodeSocketShader')
    al = g.interface.new_socket("Alpha", in_out='INPUT', socket_type='NodeSocketFloat'); al.default_value = 1
    g.interface.new_socket("Clay", in_out='INPUT', socket_type='NodeSocketColor')
    g.interface.new_socket("Shader", in_out='OUTPUT', socket_type='NodeSocketShader')
    N, L = g.nodes, g.links

    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, s in enumerate((a, b)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: L.new(s, n.inputs[i])
        return n.outputs[0]
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    t = N.new("ShaderNodeValue"); a, b = frames
    rise = 0 if name in ("ground", "roads") else 3 if name == "buildings" else 6      # 1m高い所ほど何m分遅れて現れるか
    full = tall if name == "tower" else (10500 if name in ("far", "ground") else 1250) + (tall + 25) * rise
    if name in ("far", "ground"):                    # 近くはゆっくり、遠くは一気に
        ks = [(1, 1e5), (CUT - 1, 1e5), (CUT, -200), (a, -200), (a + (b - a) * .7, 1300), (b, full + 2000)]
    else:
        ks = [(1, 1e5), (CUT - 1, 1e5), (CUT, -60), (a, -60), (b, full + 60)]
    key(t.outputs[0], ks)
    ease(g)
    for layer in g.animation_data.action.layers:     # 完成形 -> 空 の切り替えはカット
        for bag in layer.strips[0].channelbags:
            for fc in bag.fcurves:
                for k in fc.keyframe_points:
                    if k.co.x < CUT: k.interpolation = 'CONSTANT'
    P = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(P.outputs["Position"], sep.inputs[0])
    if name == "tower":
        d = m('SUBTRACT', t.outputs[0], sep.outputs[2])
        w = edge
    else:
        ln = m('SQRT', m('ADD', m('MULTIPLY', sep.outputs[0], sep.outputs[0]), m('MULTIPLY', sep.outputs[1], sep.outputs[1])))
        d = m('SUBTRACT', m('SUBTRACT', t.outputs[0], ln), m('MULTIPLY', m('ADD', sep.outputs[2], 22), rise))
        w = edge
    # 灰色の作業画面風の表示。照明の影響を受けず、画面に対する面の向きだけで陰影を付ける
    fr = N.new("ShaderNodeValue")
    key(fr.outputs[0], [(1, 1e5), (CUT - 1, 1e5), (CUT, -100), (LOOK[0], -100), (LOOK[0] + 38, 1500), (LOOK[1], 13000)])
    far_ = m('SQRT', m('ADD', m('MULTIPLY', sep.outputs[0], sep.outputs[0]), m('MULTIPLY', sep.outputs[1], sep.outputs[1])))
    clay = m('GREATER_THAN', m('ADD', far_, sep.outputs[2]), fr.outputs[0])
    vt, dt, cd_ = N.new("ShaderNodeVectorTransform"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeCameraData")
    vt.vector_type, vt.convert_from, vt.convert_to = 'NORMAL', 'WORLD', 'CAMERA'
    dt.operation, dt.inputs[1].default_value = 'DOT_PRODUCT', (-.42, .66, -.62)
    L.new(P.outputs["Normal"], vt.inputs[0]); L.new(vt.outputs[0], dt.inputs[0])
    sh = m('ADD', m('MULTIPLY', m('MAXIMUM', dt.outputs["Value"], 0), .85), .22)
    fog = m('SUBTRACT', 1, m('EXPONENT', m('MULTIPLY', cd_.outputs["View Distance"], -1 / 3200)))
    sel = m('MULTIPLY', m('LESS_THAN', d, {"tower": 16, "buildings": 70, "trees": 45, "roads": 60}.get(name, 0)), .62)   # いま追加中の部分を選択色に
    c1, c2, c3 = (N.new("ShaderNodeMix") for _ in range(3))
    for c in (c1, c2, c3): c.data_type = 'RGBA'
    base = gi.outputs["Clay"]
    if name == "buildings":                              # 高い建物ほど青から紫へ
        hz = N.new("ShaderNodeMix"); hz.data_type = 'RGBA'; L.new(base, hz.inputs[6]); hz.inputs[7].default_value = (.36, .07, .52, 1)
        L.new(m('MINIMUM', m('MULTIPLY', m('MAXIMUM', m('SUBTRACT', sep.outputs[2], 15), 0), 1 / 190), 1), hz.inputs[0]); base = hz.outputs[2]
    L.new(base, c1.inputs[6]); c1.inputs[7].default_value = SEL; L.new(sel, c1.inputs[0])
    c2.blend_type, c2.inputs[0].default_value = 'MULTIPLY', 1
    cc = N.new("ShaderNodeCombineColor"); [L.new(sh, cc.inputs[i]) for i in range(3)]
    L.new(c1.outputs[2], c2.inputs[6]); L.new(cc.outputs[0], c2.inputs[7])
    key(c3.inputs[7], [(LOOK[0] + 10, BG), (LOOK[0] + 40, (.31, .39, .48, 1))]); L.new(fog, c3.inputs[0]); L.new(c2.outputs[2], c3.inputs[6])
    ce, ct, ca, cm = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeMixShader")
    L.new(c3.outputs[2], ce.inputs[0]); L.new(gi.outputs["Alpha"], ca.inputs[0]); L.new(ct.outputs[0], ca.inputs[1]); L.new(ce.outputs[0], ca.inputs[2])
    L.new(clay, cm.inputs[0]); L.new(gi.outputs[0], cm.inputs[1]); L.new(ca.outputs[0], cm.inputs[2])
    ease(g)
    vis = m('GREATER_THAN', d, 0)
    hot = m('MULTIPLY', vis, m('LESS_THAN', d, w))
    em, tr, m1, m2 = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeMixShader")
    em.inputs[0].default_value, em.inputs[1].default_value = SEL, 1.1
    L.new(m('MULTIPLY', hot, .75), m1.inputs[0]); L.new(cm.outputs[0], m1.inputs[1]); L.new(em.outputs[0], m1.inputs[2])
    L.new(vis, m2.inputs[0]); L.new(tr.outputs[0], m2.inputs[1]); L.new(m1.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], go.inputs[0])
    return g


def lit_group():
    g = bpy.data.node_groups.new("LitAmount", 'ShaderNodeTree')
    g.interface.new_socket("Lit", in_out='OUTPUT', socket_type='NodeSocketFloat')
    v, o = g.nodes.new("ShaderNodeValue"), g.nodes.new("NodeGroupOutput")
    key(v.outputs[0], [(CUT - 1, 1), (CUT, 0), (LIT[0], 0), (LIT[1], 1)]); ease(g)
    g.links.new(v.outputs[0], o.inputs[0])
    return g


def overlays():
    """作業画面風の補助表示: 方眼と軸線、移動の矢印、照明の印。"""
    c = bpy.data.collections.new("Overlays"); bpy.context.scene.collection.children.link(c)

    def mat(n, col, s=1.0):
        m = bpy.data.materials.new("OV_" + n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        e, o = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value, e.inputs[1].default_value = (*col, 1), s; L.new(e.outputs[0], o.inputs[0]); return m

    def obj(n, v, f, m, loc=(0, 0, 0), show=None):
        me = bpy.data.meshes.new(n); me.from_pydata(v, [], f); me.materials.append(m)
        o = bpy.data.objects.new(n, me); o.location = loc; o.visible_shadow = False; c.objects.link(o)
        for fr_, hide in ((1, True), (show[0], False), (show[1], True)):
            o.hide_render = hide; o.keyframe_insert("hide_render", frame=fr_)
        return o

    def lines(segs, w):
        v, f = [], []
        for (x0, y0), (x1, y1) in segs:
            l = math.dist((x0, y0), (x1, y1)); nx, ny = (y0 - y1) / l * w / 2, (x1 - x0) / l * w / 2; k = len(v)
            v += [(x0 + nx, y0 + ny, 0), (x1 + nx, y1 + ny, 0), (x1 - nx, y1 - ny, 0), (x0 - nx, y0 - ny, 0)]; f.append((k, k + 1, k + 2, k + 3))
        return v, f
    R, on = 900, (CUT, LOOK[0])
    obj("OV_grid", *lines([s for i in range(-36, 37) if i for s in (((i * 25, -R), (i * 25, R)), ((-R, i * 25), (R, i * 25)))], .32), mat("grid", (.075, .077, .082)), (0, 0, -30), on)
    obj("OV_x", *lines([((-R, 0), (R, 0))], .8), mat("x", (.50, .06, .07)), (0, 0, -29.9), on)
    obj("OV_y", *lines([((0, -R), (0, R))], .8), mat("y", (.20, .42, .04)), (0, 0, -29.9), on)

    def arrow(ax, L_=46, r=.55, h=8, hr=2.6, n=12):
        v, f = [], []
        for z, q in ((4, r), (L_ - h, r), (L_ - h, hr), (L_, .01)):
            for i in range(n):
                a = 2 * math.pi * i / n; p = (math.cos(a) * q, math.sin(a) * q, z)
                v.append({"z": p, "x": (p[2], p[0], p[1]), "y": (p[0], p[2], p[1])}[ax])
        for s in range(3): f += [(s * n + i, s * n + (i + 1) % n, (s + 1) * n + (i + 1) % n, (s + 1) * n + i) for i in range(n)]
        return v, f
    a, b = STEPS["tower"]
    f0, f1 = a + 60 / 453 * (b - a), a + 393 / 453 * (b - a)
    for ax, col in (("x", (.85, .09, .13)), ("y", (.28, .62, .05)), ("z", (.07, .28, .85))):          # 塔の伸びる先端に付いて動く
        o = obj("OV_move_" + ax, *arrow(ax), mat("move_" + ax, col), (*city.TOWER_XY, 0), (round(f0) - 8, 218))      # 上のロゴに重なる前に消す
        for fr_, z in ((f0, 0), (f1, 333)): o.location.z = z; o.keyframe_insert("location", frame=fr_)
        ease(o); [setattr(k, "interpolation", "CONSTANT") for l in o.animation_data.action.layers for bg in l.strips[0].channelbags for fc in bg.fcurves if fc.data_path == "hide_render" for k in fc.keyframe_points]

    m = mat("light", (1, .42, .06), 1.3)                                                             # 投光器の位置と届く範囲
    zs = [(o.location.z, o) for o in bpy.data.objects if o.name.startswith("TT_flood")]
    for i, (z, L0) in enumerate(sorted(zs, key=lambda q: q[0])):
        import tower
        rad, v, f, n = tower.half(min(z, 253)) + 14, [], [], 72
        for k in range(n):
            if k % 3 == 2: continue                                                                  # 破線
            t0, t1, q = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n, len(v)
            for t in (t0, t1):
                for dz in (-.45, .45): v.append((math.cos(t) * rad, math.sin(t) * rad, dz))
            f.append((q, q + 1, q + 3, q + 2))
        obj(f"OV_light_{i}", v, f, m, (*city.TOWER_XY, z), (464 + i * 6, 552))


def group_node(m, g):
    n = m.node_tree.nodes.new("ShaderNodeGroup"); n.node_tree = g
    return n


def climb(sc, cam, aim):
    """567〜865コマ: 引きの夕景 -> 祝田通りを車と一緒に走る -> 脇道から足元 -> てっぺん -> 引きの夜景。道は OpenStreetMap の実際の道順。"""
    import numpy as np
    ter = city.Terrain(); G = lambda x, y, h: (x, y, ter.at(x, y) + h)

    def state(f):                                                    # カメラの位置と、注視点の高さ
        sc.frame_set(f); return np.array([*cam.matrix_world.translation, aim.matrix_world.translation.z, 0])
    pol = lambda a, r_, z: (r_ * math.cos(math.radians(a)), r_ * math.sin(math.radians(a)), z)
    s0, s1 = state(566), state(640); v0, v1 = s0 - state(565), state(641) - s1
    # コマ, カメラの x, y, 高さ, 注視点の高さ, 注視点の x（道路を走る間は、道の先も入るように少し右を見る）
    K = [(566, s0), (590, (246, -512, 170, 108, 0)), (610, (108, -470, 90, 88, 3)), (628, (46, -402, *G(46, -402, 38)[2:], 60, 8)), (650, (*G(37, -334, 13), 34, 13)), (672, (*G(42.5, -284, 7.2), 25, 15)),
         (692, (*G(45, -243, 6.8), 24, 14)), (708, (*G(49, -209, 9.8), 26, 8)), (722, (*G(43.5, -181, 10.8), 31, 3)), (736, (*G(36, -146, 13), 38, 0)), (748, (*G(28, -118, 19), 43, 0)), (758, (*pol(-77.5, 104, 32), 54, 0)),
         (822, (*pol(-85, 92, 286), 300, 0)), (832, (*pol(-83, 101, 304), 306, 0)), (640 + SHIFT, s1)]
    x = np.array([k[0] for k in K], float); y = np.array([k[1] for k in K], float); h = np.diff(x); d = np.diff(y, axis=0) / h[:, None]
    m = np.zeros_like(y); m[0], m[-1] = v0, v1
    for i in range(1, len(x) - 1):
        cat = (h[i] * d[i - 1] + h[i - 1] * d[i]) / (h[i] + h[i - 1]); w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = d[i - 1] * d[i] > 0; m[i][:2] = cat[:2]                  # 平面はなめらかな曲線、高さは行き過ぎない補間
        for c in (2, 3, 4): m[i][c] = (w1 + w2) / (w1 / d[i - 1][c] + w2 / d[i][c]) if ok[c] else 0
    tail = {f: state(f) for f in range(640, NIGHT_END + 1)}; path = {}
    for f in range(567, NIGHT_END + SHIFT + 1):
        if f >= 640 + SHIFT: path[f] = tail[f - SHIFT]; continue
        i = min(int(np.searchsorted(x, f, side="right")) - 1, len(h) - 1); t = (f - x[i]) / h[i]
        path[f] = (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]
    curves = lambda: [fc for o in (cam, aim) for l in o.animation_data.action.layers for bag in l.strips[0].channelbags for fc in bag.fcurves]
    for fc in curves():
        for q in [q for q in fc.keyframe_points if q.co.x > 566.5]: fc.keyframe_points.remove(q)
    for f, (px, py, pz, az, ax) in path.items():
        cam.location = (px, py, pz); aim.location = (ax, 0, az)
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    for fc in curves():
        for q in fc.keyframe_points:
            if q.co.x > 566.5: q.interpolation = 'LINEAR'


def main():
    build.main()
    sc = bpy.context.scene
    cat = {}
    pick = {"Tower": "tower", "Buildings_PLATEAU": "buildings", "Roads_OSM": "roads", "Trees": "trees", "FarBackground": "far", "Props_Road": "roads", "Props_Roof": "buildings", "Terrain_GSI": "ground"}
    for cn, k in pick.items():
        for o in bpy.data.collections[cn].objects:
            if o.type == 'MESH':
                for m in o.data.materials:
                    if m: cat.setdefault(m.name, k)
    cat["FAR_ground"] = "ground"
    col = {}
    for cn in ("Props_Road", "Props_Roof"):
        for me in {o.data for o in bpy.data.collections[cn].objects if o.type == 'MESH'}:
            c = ROOF if cn == "Props_Roof" else CAR if me.name.startswith("CAR_") else POLE
            for m in me.materials:
                if m: col.setdefault(m.name, c)
    tall = {"tower": 333, "buildings": 345, "trees": 40, "far": 200, "ground": 0, "roads": 0}
    edge = {"tower": 2.5, "buildings": 9, "trees": 5, "far": 0, "ground": 12, "roads": 10}
    grp = {k: reveal_group(k, STEPS[k], tall[k], edge[k]) for k in STEPS}
    lit = lit_group()
    for name, k in cat.items():
        m = bpy.data.materials[name]; N, L = m.node_tree.nodes, m.node_tree.links
        b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
        if b:
            s = b.inputs["Emission Strength"]; mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
            if s.is_linked: L.new(s.links[0].from_socket, mul.inputs[0])
            else: mul.inputs[0].default_value = s.default_value
            L.new(group_node(m, lit).outputs[0], mul.inputs[1]); L.new(mul.outputs[0], s)
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        r = group_node(m, grp[k]); src = out.inputs[0].links[0].from_socket
        L.new(src, r.inputs[0]); L.new(r.outputs[0], out.inputs[0])
        r.inputs["Clay"].default_value = (*(CLAY_MAT.get(name) or col.get(name) or CLAY[k]), 1)
        if b and b.inputs["Alpha"].is_linked: L.new(b.inputs["Alpha"].links[0].from_socket, r.inputs["Alpha"])
        for n in N:                                   # 昼の空気の色 -> 夕暮れの空気の色
            if n.type == 'EMISSION' and n.outputs[0].links and n.outputs[0].links[0].to_node.type == 'MIX_SHADER':
                dusk = tuple(n.inputs[0].default_value)
                key(n.inputs[0], [(CUT - 1, dusk), (CUT, (.31, .39, .48, 1)), (DUSK[0], (.31, .39, .48, 1)), (DUSK[1], dusk)])
        ease(m.node_tree)

    # 空: 昼と夕暮れを混ぜる
    w = sc.world; N, L = w.node_tree.nodes, w.node_tree.links
    out = next(n for n in N if n.type == 'OUTPUT_WORLD'); dusk = out.inputs[0].links[0].from_socket
    day, mix, ramp = N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeValToRGB")
    sep = next(n for n in N if n.type == 'SEPXYZ'); L.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.50, .63, .78, 1), (.07, .19, .48, 1)
    L.new(ramp.outputs[0], day.inputs[0]); day.inputs[1].default_value = .62
    key(mix.inputs[0], [(CUT - 1, 0), (CUT, 1), (DUSK[0], 1), (DUSK[1], 0)])
    L.new(dusk, mix.inputs[1]); L.new(day.outputs[0], mix.inputs[2]); work, wm = N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader"); work.inputs[0].default_value = BG
    key(wm.inputs[0], [(CUT - 1, 0), (CUT, 1), (LOOK[0] + 10, 1), (LOOK[0] + 40, 0)])
    L.new(mix.outputs[0], wm.inputs[1]); L.new(work.outputs[0], wm.inputs[2]); L.new(wm.outputs[0], out.inputs[0]); ease(w.node_tree)
    overlays()

    def anim(d, frames, attr="energy"):
        for f, v in frames: setattr(d, attr, v); d.keyframe_insert(attr, frame=f)
        ease(d)
    glow = bpy.data.objects["SUN_afterglow"].data
    anim(glow, [(CUT - 1, glow.energy), (CUT, 0), (DUSK[0], 0), (DUSK[1], glow.energy)])
    for o in bpy.data.objects:
        if o.name.startswith("TT_flood"): anim(o.data, [(CUT - 1, o.data.energy), (CUT, 0), (LIT[0], 0), (LIT[1], o.data.energy)])
    sd = bpy.data.lights.new("SUN_day", 'SUN'); sd.color, sd.angle = (1, .86, .68), .02
    so = bpy.data.objects.new("SUN_day", sd); sc.collection.objects.link(so)
    so.rotation_euler = Vector((-.45, .62, -.64)).to_track_quat('-Z', 'Y').to_euler()
    anim(sd, [(CUT - 1, 0), (CUT, 6.5), (DUSK[0], 6.5), (DUSK[1], 0)])

    # カメラ: 塔を中心に回り込み、最後は冒頭と同じ構図に戻る（ループ用）
    aim = bpy.data.objects.new("AIM", None); sc.collection.objects.link(aim)
    cd = bpy.data.cameras.new("CAM_reel"); cd.lens, cd.clip_end = 32, 12000
    cam = bpy.data.objects.new("CAM_reel", cd); sc.collection.objects.link(cam)
    c = cam.constraints.new('TRACK_TO'); c.target, c.track_axis, c.up_axis = aim, 'TRACK_NEGATIVE_Z', 'UP_Y'
    #        frame  方位  距離 高さ 注視点の高さ
    path = [(1, -56, 640, 180, 122), (CUT - 1, -52, 630, 178, 122), (CUT, -112, 290, 66, 14), (110, -104, 320, 66, 26), (240, -80, 560, 130, 120),
            (372, -50, 680, 290, 84), (470, -30, 670, 245, 100), (566, -50, 645, 183, 121), (END, -56, 640, 180, 122)]
    for f, a, r, h, z in path:
        cam.location = (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), h); aim.location = (0, 0, z)
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    for o in (cam, aim):
        for layer in o.animation_data.action.layers:
            for bag in layer.strips[0].channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
                        k.interpolation = 'CONSTANT' if k.co.x == CUT - 1 else 'BEZIER'
    if NIGHT:                                        # 566コマまでは夕景版と同じ動きのまま、その先と冒頭だけ変える
        a, r = math.radians(-61), 636
        goal = {cam: (r * math.cos(a), r * math.sin(a), 179), aim: (0, 0, 122)}
        for o, g in goal.items():
            for fc in (fc for l in o.animation_data.action.layers for bag in l.strips[0].channelbags for fc in bag.fcurves):
                fc.update(); v = g[fc.array_index]
                fix = [(q, tuple(q.handle_left), tuple(q.handle_right)) for q in fc.keyframe_points]
                for q, hl, hr in fix: q.handle_left_type = q.handle_right_type = 'FREE'; q.handle_left, q.handle_right = hl, hr
                f1, fa, fb, fe = (next(q for q in fc.keyframe_points if round(q.co.x) == f) for f in (1, CUT - 1, 566, END))
                sl = (fb.co.y - fb.handle_left.y) / (fb.co.x - fb.handle_left.x); d = (NIGHT_END - 566) / 3
                fb.handle_right = (566 + d, fb.co.y + sl * d)                                            # 速さを保ったまま、ゆるやかに止まる
                fe.co = (NIGHT_END, v); fe.handle_left, fe.handle_right = (NIGHT_END - d, v), (NIGHT_END + 1, v)
                f1.co.y = v; f1.handle_left, f1.handle_right = (0, v), (1 + 16, v + (fa.co.y - v) * .33); fa.handle_left = (CUT - 1 - 16, v + (fa.co.y - v) * .67)
    if CLIMB: climb(sc, cam, aim)
    sc.camera = cam
    sc.frame_start, sc.frame_end, sc.render.fps = 1, (NIGHT_END + SHIFT * CLIMB) if NIGHT else END, FPS
    opt = lambda k, d: next((a[len(k) + 3:] for a in build.ARG if a.startswith(f"--{k}=")), d)
    r = sc.render
    r.resolution_x, r.resolution_y = map(int, opt("size", "432x768").split("x"))
    sc.eevee.taa_render_samples = int(opt("samples", "12"))
    cd.lens, cd.shift_y = float(opt("lens", "32")), float(opt("shift", "0"))      # 細部の確認用
    r.image_settings.file_format = 'PNG'
    out = opt("dir", "/tmp")
    fr = opt("frames", "")
    if fr: frames = [int(f) for f in fr.split(",")]
    else:
        a, b = map(int, opt("range", f"1-{END}").split("-")); frames = range(a, b + 1, int(opt("step", "1")))
    faces = sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH')
    build.log("total faces", faces)
    if faces > 45_000_000: raise SystemExit("ポリゴンが多すぎます。16GBのメモリに収まらないので中止")
    looks = opt("night", "")                          # 夜景の試し画像（静止画だけ）
    if looks:
        import night
        st = night.setup()
        for k in looks.split(","):
            night.still(st, k)
            for f in frames:
                sc.frame_set(f); r.filepath = os.path.join(out, f"night_{k}_{f:04d}.png"); bpy.ops.render.render(write_still=True); build.log('night', k, f)
        return
    if NIGHT:
        import night
        night.animate(night.setup(), "blue", CUT, NIGHT_SPAN)
    move = near = None
    if CLIMB:
        import traffic
        move = traffic.Traffic(566, NIGHT_END + SHIFT, CUT); build.log("moving cars", len(move.cars), "short", sum(not c[-1] for c in move.cars), "beacons", move.n_red, "thinned", len(move.off))
        globals()["MOVE"] = move
        if "--plain-street" not in sys.argv:
            import street
            near = street.Street(move, CUT); globals()["NEAR"] = near; build.log("street", near.n)
            if "--plain-finish" not in sys.argv:
                import finish
                build.log("finish", finish.Finish(near).n)
    for f in frames:
        p = os.path.join(out, f"{f:04d}.png")
        if os.path.exists(p) and not fr: continue
        sc.frame_set(f); r.filepath = p; move and move.update(f); near and near.update(f); bpy.ops.render.render(write_still=True); build.log('f', f)
    build.log("rendered", len(frames), "frames")


if __name__ == "__main__": main()
