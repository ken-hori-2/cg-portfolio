"""夕暮れ -> 夜。timelapse.py のシーンに「夜の量」を足す（0=今までの夕景のまま、1=夜）。

空・空気の色・窓・道路・塔・灯りを1つのノードグループ NightAmount でまとめて動かす。
"""
import math

import bpy
import numpy as np

# win/street/tower/lamp = 夕景に対する発光の倍率、pool = 街灯が路面を照らす強さ、glow = 地平線の街明かりの色、moon = 建物の形を残す弱い光、flood = 塔の照り返しの倍率
LOOKS = {
    "blue": dict(zenith=(.0022, .0050, .020), mid=(.0065, .0125, .040), glow=(.050, .042, .062), haze=(.026, .026, .044), win=1.25, street=1.1, tower=1.25, lamp=1.3, pool=.60, moon=.38, flood=2.2),
    "deep": dict(zenith=(.0006, .0011, .0040), mid=(.0020, .0030, .0085), glow=(.034, .022, .017), haze=(.017, .0135, .0145), win=1.5, street=1.2, tower=1.35, lamp=1.6, pool=.85, moon=.22, flood=2.6),
}
GAINS = ("win", "street", "tower", "lamp")


def _group():
    g = bpy.data.node_groups.new("NightAmount", 'ShaderNodeTree'); N, L = g.nodes, g.links
    names = ("night", *GAINS, "pool", "haze")
    for n in names: g.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketColor' if n == "haze" else 'NodeSocketFloat')
    o = N.new("NodeGroupOutput")
    for n in names:
        v = N.new("ShaderNodeRGB" if n == "haze" else "ShaderNodeValue"); v.name = n; L.new(v.outputs[0], o.inputs[n])
    return g


def _use(tree, g):
    n = tree.nodes.new("ShaderNodeGroup"); n.node_tree = g; return n


MAP = 1700                                              # 光だまりの地図が覆う範囲(m)


def _pools():
    """街灯の真下の路面にできる丸い光を、真上から見た地図(画像)に焼く。半透明の面を重ねる方式は書き出しが2倍遅かった。"""
    v = bpy.data.objects["LAMP_head"].data.vertices; n = 2048; px = MAP / n; A = np.zeros((n, n), np.float32)
    for i in range(0, len(v), 8):
        q = [v[i + k].co for k in range(8)]; x, y = sum(p.x for p in q) / 8, sum(p.y for p in q) / 8
        r = 11 if max(p.x for p in q) - min(p.x for p in q) > .7 else 6.5
        cx, cy, w = (x + MAP / 2) / px - .5, (y + MAP / 2) / px - .5, r / px
        x0, x1, y0, y1 = (max(0, int(cx - w)), min(n, int(cx + w) + 2), max(0, int(cy - w)), min(n, int(cy + w) + 2))
        if x0 >= x1 or y0 >= y1: continue
        Y, X = np.mgrid[y0:y1, x0:x1]
        A[y0:y1, x0:x1] += np.clip(1 - np.hypot(X - cx, Y - cy) / w, 0, 1) ** 2.2
    im = bpy.data.images.new("NIGHT_pools", n, n, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.dstack([A, A, A, np.ones_like(A)]).ravel()); im.update(); im.pack()
    return im


def setup():
    g, pools = _group(), _pools()
    for m in list(bpy.data.materials):
        if not m.node_tree: continue
        N, L = m.node_tree.nodes, m.node_tree.links; u = None
        for n in [n for n in N if n.type == 'EMISSION' and n.outputs[0].links and n.outputs[0].links[0].to_node.type == 'MIX_SHADER']:     # 空気の色
            u = u or _use(m.node_tree, g); to = n.outputs[0].links[0].to_socket
            e, x = N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
            L.new(u.outputs["haze"], e.inputs[0]); L.new(u.outputs["night"], x.inputs[0]); L.new(n.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], to)
        b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
        s = b and b.inputs["Emission Strength"]
        if not s or not s.is_linked: continue
        win = any(n.type == 'GROUP' and "Photo" in n.inputs for n in N)
        k = "win" if win or m.name == "TT_window" else "lamp" if m.name in ("TT_lamp", "MAT_lamp", "CAR_head", "CAR_tail") else "tower" if m.name.startswith("TT_") else "street" if m.name.startswith("MAT_") else None
        if not k: continue
        u = u or _use(m.node_tree, g); mu = N.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'
        L.new(s.links[0].from_socket, mu.inputs[0]); L.new(u.outputs[k], mu.inputs[1]); L.new(mu.outputs[0], s)
        if m.name in ("MAT_asphalt", "MAT_walk", "MAT_line", "MAT_ground"):               # 街灯の光だまり
            P, sc_, tx, a = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeTexImage"), N.new("ShaderNodeMath")
            sc_.operation, sc_.inputs[1].default_value, sc_.inputs[2].default_value = 'MULTIPLY_ADD', (1 / MAP, 1 / MAP, 0), (.5, .5, 0)
            tx.image, tx.extension, a.operation, a.use_clamp = pools, 'CLIP', 'MULTIPLY_ADD', False
            L.new(P.outputs["Position"], sc_.inputs[0]); L.new(sc_.outputs[0], tx.inputs[0]); L.new(tx.outputs[0], a.inputs[0])
            L.new(u.outputs["pool"], a.inputs[1]); L.new(mu.outputs[0], a.inputs[2]); L.new(a.outputs[0], s)
            if m.name == "MAT_ground": b.inputs["Emission Color"].default_value = (1, .56, .24, 1)

    t = bpy.context.scene.world.node_tree; N, L = t.nodes, t.links                    # 空
    mix = next(n for n in N if n.type == 'MIX_SHADER' and n.inputs[1].links[0].from_node.type == 'BACKGROUND')   # 夕景と昼の混合
    dusk = mix.inputs[1].links[0].from_socket
    bg, ramp, x = N.new("ShaderNodeBackground"), N.new("ShaderNodeValToRGB"), N.new("ShaderNodeMixShader"); ramp.name = "NIGHT_ramp"
    L.new(next(n for n in N if n.type == 'SEPXYZ').outputs["Z"], ramp.inputs[0]); L.new(ramp.outputs[0], bg.inputs[0])
    for p in (.10, .30): ramp.color_ramp.elements.new(p)
    L.new(_use(t, g).outputs["night"], x.inputs[0]); L.new(dusk, x.inputs[1]); L.new(bg.outputs[0], x.inputs[2]); L.new(x.outputs[0], mix.inputs[1])
    sd = bpy.data.lights.new("SUN_moon", 'SUN'); sd.color, sd.angle = (.55, .70, 1), .05
    so = bpy.data.objects.new("SUN_moon", sd); bpy.context.scene.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(35))
    return g


def _colors(g, p):
    g.nodes["haze"].outputs[0].default_value = (*p["haze"], 1)
    e = bpy.context.scene.world.node_tree.nodes["NIGHT_ramp"].color_ramp.elements
    lerp = tuple((a + b) / 2 for a, b in zip(p["glow"], p["mid"]))
    for q, c in zip(e, (p["glow"], lerp, p["mid"], p["zenith"])): q.color = (*c, 1)


def animate(state, look, cut, span):
    """冒頭の先見せ(cutより前)は夜。span の間に夕景から夜へ変える。それ以外は今までと同じ絵のまま。"""
    from timelapse import ease, key
    g = state; p = LOOKS[look]; a, b = span; _colors(g, p)
    ks = lambda day, night: [(1, night), (cut - 1, night), (cut, day), (a, day), (b, night)]
    key(g.nodes["night"].outputs[0], ks(0, 1)); key(g.nodes["pool"].outputs[0], ks(0, p["pool"]))
    for k in GAINS: key(g.nodes[k].outputs[0], ks(1, p[k]))
    ease(g)

    def en(d, frames):
        for f, v in frames: d.energy = v; d.keyframe_insert("energy", frame=f)
        ease(d)
    en(bpy.data.objects["SUN_moon"].data, ks(0, p["moon"]))
    sc = bpy.context.scene; sc.frame_set(1)
    d = bpy.data.objects["SUN_afterglow"].data; e = d.energy; en(d, [(1, 0), (cut - 1, 0), (a, e), (b, 0)])
    for o in bpy.data.objects:
        if o.name.startswith("TT_flood"): d = o.data; e = d.energy; en(d, [(1, e * p["flood"]), (cut - 1, e * p["flood"]), (a, e), (b, e * p["flood"])])
    for o in (bpy.data.objects["SUN_moon"],):                                          # 使わない間は計算からも外す
        for f, h in ((1, False), (cut, True), (a + 1, False)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)


def still(state, look):
    """静止画用: 夜の量を1に固定する。"""
    g = state; p = LOOKS[look]; N = g.nodes; _colors(g, p)
    N["night"].outputs[0].default_value = 1
    for k in (*GAINS, "pool"): N[k].outputs[0].default_value = p[k]
    bpy.data.objects["SUN_moon"].data.energy = p["moon"]
    a = bpy.data.objects["SUN_afterglow"].data; a.animation_data_clear(); a.energy = 0
    for o in bpy.data.objects:
        if o.name.startswith("TT_flood"):
            d = o.data; d.animation_data_clear()
            if "base" not in d: d["base"] = d.energy
            d.energy = d["base"] * p["flood"]
