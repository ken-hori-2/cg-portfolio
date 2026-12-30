"""東京タワー本体（高さ333m）を実寸で手続き生成する。原点=塔の中心の地面、+Z=上、単位m。

公表値: 全高332.9m / メインデッキ150m / トップデッキ249.6m。
高さごとの幅・脚の位置・向き・フットタウンの外形は OpenStreetMap の輪郭を実測した値。
部材の太さ・本数・塗り分けの境界・アンテナの細部は近似。
"""
import bisect
import math
import random

import bpy
from mathutils import Vector

PROFILE = [(0, 44.8), (20, 37.0), (40, 30.0), (53, 26.0), (66, 20.8), (77, 17.3), (88, 15.4), (97, 14.0),
           (106, 12.7), (120, 11.2), (150, 9.9), (161, 9.4), (188, 7.6), (217, 5.9), (241, 4.15), (253, 3.4)]  # (高さ, 半幅)
BAND = 332.9 / 7                    # 7等分の塗り分け。最下段と最上段がオレンジ
LEVELS = [0, 11, 22, 32, 41, 50, 58, 66, 74, 81, 88, 95, 101, 107, 113, 119, 125, 131, 137, 143, 149, 155,
          161, 167, 173, 179, 185, 190, 195, 200, 205, 210, 215, 220, 225, 229, 233, 237, 241, 245, 249, 253]


def half(z):
    for (z0, w0), (z1, w1) in zip(PROFILE, PROFILE[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            # 区間を指数補間すると、脚の反りが滑らかになる
            return w0 * (w1 / w0) ** t
    return PROFILE[-1][1]


# 投光器の明るさ(高さ, 強さ)。各段の投光器のすぐ上が明るく、離れるほど暗い。展望台の下は影になる
FLOOD = [(0, .50), (8, 1.0), (28, .85), (55, .50), (95, .30), (135, .16), (146, .08), (156, 1.0), (170, .75), (200, .36), (221, .18),
         (226, .90), (243, .42), (251, .20), (254, 1.0), (275, .70), (300, .50), (333, .40)]


def flood(x, y, z):
    i = min(max(bisect.bisect([f[0] for f in FLOOD], z), 1), len(FLOOD) - 1)
    (z0, a), (z1, b) = FLOOD[i - 1], FLOOD[i]
    v = a + (b - a) * min(max((z - z0) / (z1 - z0), 0), 1)
    r = max(abs(x), abs(y)) / half(min(max(z, 0), 253))          # 中心に近い部材ほど光が届きにくい
    return v * (.30 + .70 * min(1, max(0, r)) ** 1.6)


class Mesh:
    """箱型の部材をまとめて1つのメッシュにする。"""

    def __init__(self):
        self.v, self.f, self.g = [], [], {}

    def quad(self, pts, glow):
        """窓1枚。glow=室内の明るさ。"""
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append((i, i + 1, i + 2, i + 3))
        self.g.update({i + k: glow for k in range(4)})

    def beam(self, a, b, w, d=None):
        a, b = Vector(a), Vector(b)
        ax = b - a
        if ax.length < 1e-4:
            return
        ax.normalize()
        up = Vector((0, 0, 1)) if abs(ax.z) < 0.95 else Vector((1, 0, 0))
        s = ax.cross(up).normalized() * (w / 2)
        t = ax.cross(s).normalized() * ((d or w) / 2)
        i = len(self.v)
        for p in (a, b):
            self.v += [tuple(p + s + t), tuple(p - s + t), tuple(p - s - t), tuple(p + s - t)]
        self.f += [(i, i + 1, i + 2, i + 3), (i + 7, i + 6, i + 5, i + 4)]
        self.f += [(i + k, i + 4 + k, i + 4 + (k + 1) % 4, i + (k + 1) % 4) for k in range(4)]

    def prism(self, pts0, z0, pts1, z1):
        n, i = len(pts0), len(self.v)
        self.v += [(x, y, z0) for x, y in pts0] + [(x, y, z1) for x, y in pts1]
        self.f += [tuple(range(i + n - 1, i - 1, -1)), tuple(range(i + n, i + 2 * n))]
        self.f += [(i + k, i + (k + 1) % n, i + n + (k + 1) % n, i + n + k) for k in range(n)]

    def make(self, name, mat, coll, parent):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        at = me.attributes.new("flood", 'FLOAT', 'POINT')
        at.data.foreach_set("value", [self.g[i] if i in self.g else flood(*c) for i, c in enumerate(self.v)])
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.parent = parent
        coll.objects.link(ob)
        return ob


def chamfer(h, c):
    return [(h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h)]


def material(name, color, rough=0.45, metal=0.0, glow=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def floodlit(m, strength):
    """投光器の近似: 面の向き x 投光器からの距離(flood属性) x 細かなむら。"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    g, d, r = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeMapRange")
    d.operation = 'DOT_PRODUCT'
    d.inputs[1].default_value = (0.42, -0.30, -0.85)
    L.new(g.outputs["True Normal"], d.inputs[0])
    L.new(d.outputs["Value"], r.inputs["Value"])
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = -0.75, 0.9
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = strength * 0.07, strength
    at, m1 = N.new("ShaderNodeAttribute"), N.new("ShaderNodeMath")
    at.attribute_name, m1.operation = "flood", 'MULTIPLY'
    L.new(r.outputs[0], m1.inputs[0]); L.new(at.outputs["Fac"], m1.inputs[1])
    L.new(m1.outputs[0], b.inputs["Emission Strength"])


def weathered(m, color, amount=.30):
    """塗装の色むらと、縦に流れた汚れ。"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co, mp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (.55, .55, .07)
    no, rp, mx = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.6, 5
    L.new(co.outputs["Object"], mp.inputs[0]); L.new(mp.outputs[0], no.inputs["Vector"])
    rp.inputs["From Min"].default_value, rp.inputs["From Max"].default_value = .42, .72
    rp.inputs["To Max"].default_value = amount
    L.new(no.outputs[0], rp.inputs["Value"])
    mx.data_type = 'RGBA'
    mx.inputs[6].default_value, mx.inputs[7].default_value = (*color, 1), (*(c * .35 + .02 for c in color), 1)
    L.new(rp.outputs[0], mx.inputs[0]); L.new(mx.outputs[2], b.inputs["Base Color"])


def build(coll, lit=True):
    root = bpy.data.objects.new("TokyoTower", None)
    coll.objects.link(root)
    k = 1.0 if lit else 0.0
    M = {"orange": material("TT_orange", (0.72, 0.055, 0.008), glow=(1.0, 0.105, 0.008), strength=1.0 * k),
         "white": material("TT_white", (0.85, 0.82, 0.76), glow=(1.0, 0.42, 0.12), strength=0.8 * k),
         "deck": material("TT_deck", (0.80, 0.80, 0.80), glow=(1.0, 0.62, 0.34), strength=0.16 * k),
         "window": material("TT_window", (0.03, 0.04, 0.06), rough=0.08, glow=(1.0, 0.56, 0.22), strength=1.3 * k),
         "shaft": material("TT_shaft", (0.16, 0.13, 0.12), rough=.6, glow=(1.0, 0.25, 0.05), strength=0.10 * k),
         "lamp": material("TT_lamp", (1, 1, 1), glow=(1.0, 0.70, 0.36), strength=14.0 * k),
         "metal": material("TT_metal", (0.30, 0.31, 0.32), rough=.5, metal=.4),
         "concrete": material("TT_concrete", (0.42, 0.41, 0.39), rough=0.9)}
    if lit:
        floodlit(M["orange"], 1.15)
        floodlit(M["white"], 1.0)
        floodlit(M["shaft"], .22)
        floodlit(M["deck"], .16)
        N, L = M["window"].node_tree.nodes, M["window"].node_tree.links       # 窓ごとに室内の明るさを変える
        at, mu = N.new("ShaderNodeAttribute"), N.new("ShaderNodeMath")
        at.attribute_name, mu.operation, mu.inputs[1].default_value = "flood", 'MULTIPLY', 1.9
        L.new(at.outputs["Fac"], mu.inputs[0])
        L.new(mu.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs["Emission Strength"])
    weathered(M["orange"], (0.72, 0.055, 0.008))
    weathered(M["white"], (0.85, 0.82, 0.76))
    weathered(M["concrete"], (0.42, 0.41, 0.39), .5)
    weathered(M["deck"], (0.74, 0.74, 0.73), .25)
    rnd = random.Random(7)
    parts = {n: Mesh() for n in M}

    def paint(z):
        return parts["orange" if int(min(max(z, 0), 332) // BAND) % 2 == 0 else "white"]

    def beam(a, b, w):
        """塗り分けの境界で部材を切って、それぞれの色のメッシュへ入れる。"""
        a, b = Vector(a), Vector(b)
        if a.z > b.z:
            a, b = b, a
        cuts = [BAND * i for i in range(1, 7) if a.z + 0.05 < BAND * i < b.z - 0.05]
        pts = [a] + [a.lerp(b, (c - a.z) / (b.z - a.z)) for c in cuts] + [b]
        for p, q in zip(pts, pts[1:]):
            paint((p.z + q.z) / 2).beam(p, q, w)

    signs = [(1, 1), (-1, 1), (-1, -1), (1, -1)]

    def leg_width(z):
        return max(1.1, 5.6 * (1 - z / 175) + 0.6)      # 脚1本（4本組トラス）の太さ

    def chord(sx, sy, ix, iy, z):
        h, w = half(z), leg_width(z)
        return Vector((sx * (h - ix * w), sy * (h - iy * w), z))

    # 4本の脚。それぞれが4本の主材と斜材で組んだ箱型トラス
    for z0, z1 in zip(LEVELS, LEVELS[1:]):
        big = z0 < 143
        for sx, sy in signs:
            if big:
                ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
                for n, (ix, iy) in enumerate(ring):
                    jx, jy = ring[(n + 1) % 4]
                    beam(chord(sx, sy, ix, iy, z0), chord(sx, sy, ix, iy, z1), 0.95 - z0 * 0.0028)
                    mid = (z0 + z1) / 2
                    for a, b in ((z0, mid), (mid, z1)):
                        beam(chord(sx, sy, ix, iy, a), chord(sx, sy, jx, jy, b), 0.30)
                        beam(chord(sx, sy, jx, jy, a), chord(sx, sy, ix, iy, b), 0.30)
                        beam(chord(sx, sy, ix, iy, b), chord(sx, sy, jx, jy, b), 0.34)
            else:
                beam(chord(sx, sy, 0, 0, z0), chord(sx, sy, 0, 0, z1), 0.62 - (z0 - 143) * 0.0022)

    def face(i, u, z, inset=0.0):
        """i番目の面の点。u=-1..1（脚の内側どうしの間）。"""
        h = half(z)
        span = h - (leg_width(z) if z < 143 else 0)
        p = (u * span, h - inset)
        for _ in range(i):
            p = (-p[1], p[0])
        return Vector((p[0], p[1], z))

    # 各面のX字の斜材と水平材。最下部はアーチになるので32mから上
    for i in range(4):
        for z0, z1 in zip(LEVELS, LEVELS[1:]):
            if z0 < 32:
                continue
            w = 0.52 if z0 < 143 else 0.30
            mid = (z0 + z1) / 2
            if z0 < 100:                                   # 幅の広い所は2分割
                for u0, u1 in ((-1, 0), (0, 1)):
                    beam(face(i, u0, z0), face(i, u1, z1), w)
                    beam(face(i, u1, z0), face(i, u0, z1), w)
                beam(face(i, 0, z0), face(i, 0, z1), w * 0.8)
            else:
                beam(face(i, -1, z0), face(i, 1, z1), w)
                beam(face(i, 1, z0), face(i, -1, z1), w)
            beam(face(i, -1, z1), face(i, 1, z1), w * 1.15)
            if z0 < 143:
                beam(face(i, -1, z1 - 1.5), face(i, 1, z1 - 1.5), w * 0.6)
            beam(face(i, -0.5, mid), face(i, 0.5, mid), w * 0.55)
        # 脚の間の大アーチ（二重の弧と、その間のトラス）
        n = 22
        arc = lambda r, t: face(i, math.cos(t) * (0.99 if r else 0.93), (31.6 if r else 27.6) * math.sin(t) ** 0.72)
        for s in range(n):
            t0, t1 = math.pi * s / n, math.pi * (s + 1) / n
            beam(arc(1, t0), arc(1, t1), 0.62)
            beam(arc(0, t0), arc(0, t1), 0.62)
            beam(arc(0, t0), arc(1, t1), 0.28)
            beam(arc(1, t0), arc(0, t1), 0.28)
        beam(face(i, -1, 32), face(i, 1, 32), 0.95)

    # 水平面のブレース
    for z in LEVELS[4::2]:
        c = [face(i, -1, z) for i in range(4)]
        beam(c[0], c[2], 0.28)
        beam(c[1], c[3], 0.28)

    # 節点の補強板と、脚に付いた投光器
    for z in LEVELS[1:20]:
        for sx, sy in signs:
            for ix, iy in ((0, 0), (1, 0), (0, 1)):
                c = chord(sx, sy, ix, iy, z)
                paint(z).beam(c - Vector((0, 0, .9)), c + Vector((0, 0, .9)), 1.35 - z * .004)
    for z in (22, 50, 81, 113):
        for sx, sy in signs:
            c = chord(sx, sy, .5, .5, z)
            parts["metal"].beam(c - Vector((1.6, 0, 0)), c + Vector((1.6, 0, 0)), .5)
            parts["lamp"].beam(c + Vector((-1.2, 0, .3)), c + Vector((1.2, 0, .3)), .28)

    # エレベーター3基のかご道（奥の暗い芯 + 鉄骨の枠 + 灯り）
    s = parts["shaft"]
    for cx in (-2.7, 0, 2.7):
        s.prism([(cx - 1.0, -1.5), (cx + 1.0, -1.5), (cx + 1.0, 1.5), (cx - 1.0, 1.5)], 18, [(cx - 1.0, -1.5), (cx + 1.0, -1.5), (cx + 1.0, 1.5), (cx - 1.0, 1.5)], 145)
    s.prism(chamfer(1.1, 0.3), 156, chamfer(1.1, 0.3), 247)
    xs, y1 = (-4.2, -1.4, 1.4, 4.2), 2.5
    for x in xs:
        for y in (-y1, y1):
            beam((x, y, 20), (x, y, 145), .30)
    for n, z in enumerate(range(20, 144, 4)):
        for y in (-y1, y1):
            beam((-4.2, y, z), (4.2, y, z), .24)
            for x0, x1 in zip(xs, xs[1:]):
                beam((x0, y, z), (x1, y, z + 4), .13)
        for x in (-4.2, 4.2):
            beam((x, -y1, z), (x, y1, z), .24)
            beam((x, -y1, z), (x, y1, z + 4), .13)
        # 外階段（折り返し）と踊り場の灯り
        a, b = (-1, 1) if n % 2 else (1, -1)
        beam((6.0, a * 3.0, z), (6.0, b * 3.0, z + 4), .55)
        beam((6.5, a * 3.0, z + 1.1), (6.5, b * 3.0, z + 5.1), .10)
        parts["metal"].prism([(5.2, b * 3 - .8), (7.0, b * 3 - .8), (7.0, b * 3 + .8), (5.2, b * 3 + .8)], z + 3.9, [(5.2, b * 3 - .8), (7.0, b * 3 - .8), (7.0, b * 3 + .8), (5.2, b * 3 + .8)], z + 4.05)
        parts["lamp"].beam((6.9, b * 3, z + 5.9), (6.9, b * 3, z + 6.15), .22)
    for z in range(158, 246, 4):
        for q, t in (((-1.5, -1.5), (1.5, -1.5)), ((1.5, -1.5), (1.5, 1.5)), ((1.5, 1.5), (-1.5, 1.5)), ((-1.5, 1.5), (-1.5, -1.5))):
            beam((*q, z), (*t, z), .16)
            beam((*q, z), (*q, z + 4), .20)
            beam((*q, z), (*t, z + 4), .10)

    def glazing(ring, z0, z1, pitch, lit_p=.93, lean=0.0, split=.62, frame="deck", fw=.14):
        """窓を1枚ずつ張る。上側は天井の明かりで明るく、下側は床や人影で暗い。"""
        for p, q in zip(ring, ring[1:] + ring[:1]):
            L_ = math.dist(p, q)
            n = max(1, round(L_ / pitch))
            nx, ny = (q[1] - p[1]) / L_ * lean, -(q[0] - p[0]) / L_ * lean
            if (nx * p[0] + ny * p[1]) < 0: nx, ny = -nx, -ny
            at = lambda t, z: (p[0] + (q[0] - p[0]) * t + nx * (z - z0) / (z1 - z0), p[1] + (q[1] - p[1]) * t + ny * (z - z0) / (z1 - z0), z)
            zm = z0 + (z1 - z0) * split
            for j in range(n):
                a, b = j / n, (j + 1) / n
                v = rnd.uniform(.65, 1.0) if rnd.random() < lit_p else rnd.uniform(.02, .10)
                parts["window"].quad((at(a, zm), at(b, zm), at(b, z1), at(a, z1)), v)
                parts["window"].quad((at(a, z0), at(b, z0), at(b, zm), at(a, zm)), v * rnd.uniform(.22, .50))
                parts[frame].beam(at(a, z0), at(a, z1), fw, fw * 2.2)

    def deck(z, h, c, floors, fh):
        d = parts["deck"]
        d.prism(chamfer(h * .62, c * .6), z - 3.6, chamfer(h - .5, c), z - .5)               # すぼまった底
        d.prism(chamfer(h, c), z - .5, chamfer(h, c), z)
        under = chamfer(h - .35, c)
        for p, q in zip(under, under[1:] + under[:1]):                                         # 底の梁と下向きの灯り
            n = max(1, round(math.dist(p, q) / 2.6))
            for j in range(n):
                x, y = p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n
                parts["metal"].beam((x, y, z - .62), (x * .62, y * .62, z - 3.75), .26)
                if j % 2 == 0: parts["lamp"].beam((x * .97, y * .97, z - .78), (x * .97, y * .97, z - .62), .30)
        for f in range(floors):
            b = z + f * fh
            d.prism(chamfer(h, c), b, chamfer(h, c), b + fh * .20)                             # 腰壁
            parts["shaft"].prism(chamfer(h - 1.6, c), b + fh * .20, chamfer(h - 1.6, c), b + fh * .84)
            glazing(chamfer(h - .55, c), b + fh * .20, b + fh * .84, 1.45, lean=.30)
            d.prism(chamfer(h - .05, c), b + fh * .84, chamfer(h + .12, c), b + fh)             # 庇
        top = z + floors * fh
        d.prism(chamfer(h - .5, c), top, chamfer(h - 1.2, c), top + .7)
        ring = chamfer(h - .9, c)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            for e in (1.2, 1.9): parts["metal"].beam((*p, top + e), (*q, top + e), .09)
            n = max(1, round(math.dist(p, q) / 2))
            for j in range(n):
                x, y = p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n
                parts["metal"].beam((x, y, top + .7), (x, y, top + 1.9), .09)
        for j in range(8 if h > 10 else 4):                                                    # 屋上の設備と、上を照らす投光器
            t = 2 * math.pi * (j + .5) / (8 if h > 10 else 4)
            x, y = math.cos(t) * h * .80, math.sin(t) * h * .80
            parts["metal"].beam((x, y, top + .7), (x, y, top + .7 + rnd.uniform(.9, 1.9)), rnd.uniform(1.0, 1.9))
            parts["lamp"].beam((x * .90, y * .90, top + 1.0), (x * .90, y * .90, top + 1.35), .42)

    deck(145.2, 14.7, 3.4, 2, 4.6)          # メインデッキ
    deck(222.6, 6.2, 1.8, 1, 2.4)           # 中間の作業台
    deck(247.6, 6.3, 2.2, 1, 4.2)           # トップデッキ

    # アンテナ部: 角型トラス -> 細い角型 -> 支柱
    def mast(z0, z1, h0, h1, step, w):
        n = max(1, round((z1 - z0) / step))
        H = lambda z: h0 + (h1 - h0) * (z - z0) / (z1 - z0)
        for j in range(n):
            a, b = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n
            for m, (sx, sy) in enumerate(signs):
                tx, ty = signs[(m + 1) % 4]
                p = lambda q, z: (q[0] * H(z), q[1] * H(z), z)
                beam(p((sx, sy), a), p((sx, sy), b), w)
                beam(p((sx, sy), a), p((tx, ty), b), w * 0.5)
                beam(p((tx, ty), a), p((sx, sy), b), w * 0.5)
                beam(p((sx, sy), b), p((tx, ty), b), w * 0.6)
    mast(252, 281, 1.9, 1.5, 2.9, 0.42)
    mast(281, 311, 1.3, 1.0, 2.0, 0.30)
    beam((0, 0, 300), (0, 0, 332.9), 0.75)
    for z in range(256, 306, 4):            # 放送アンテナの素子
        r = 3.3 if z < 281 else 1.9
        for a in range(4):
            c, t = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            beam((c * r * 0.4, t * r * 0.4, z), (c * r, t * r, z), 0.14)
            paint(z).beam((c * r, t * r, z - 0.9), (c * r, t * r, z + 0.9), 0.5, 0.14)

    # 脚の基礎
    for sx, sy in signs:
        c = Vector((sx * (half(0) - leg_width(0) / 2), sy * (half(0) - leg_width(0) / 2), 0))
        sq = lambda h: [(c.x - h, c.y - h), (c.x + h, c.y - h), (c.x + h, c.y + h), (c.x - h, c.y + h)]
        parts["concrete"].prism(sq(5.6), -6, sq(4.4), 1.6)

    # フットタウン（52.6 x 76.7m、高さ21m、5階建て）。外形は実測、窓割りと設備は近似
    d, mt = parts["deck"], parts["metal"]
    rect = lambda e: [(-26.3 + e, -38.4 + e), (26.3 - e, -38.4 + e), (26.3 - e, 38.4 - e), (-26.3 + e, 38.4 - e)]
    box = lambda m, x0, y0, x1, y1, z0, z1: parts[m].prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1)
    parts["shaft"].prism(rect(1.6), -2, rect(1.6), 19.6)
    d.prism(rect(0), -4, rect(0), .35)
    glazing(rect(.9), .35, 3.5, 3.0, lit_p=1, split=.45, frame="metal", fw=.16)               # 1階は店舗風の大きなガラス
    for f in range(1, 5):
        b = f * 4.0
        d.prism(rect(0), b - .55, rect(0), b + .95)
        glazing(rect(.45), b + .95, b + 3.45, 1.75, lit_p=(.75, .6, .7, .45)[f - 1], split=.55, fw=.12)
    d.prism(rect(0), 19.45, rect(0), 21.1)                                                     # パラペット
    parts["concrete"].prism(rect(.5), 20.0, rect(.5), 21.14)
    for p, q in zip(rect(-.05), rect(-.05)[1:] + rect(-.05)[:1]):                              # 外壁の柱型
        n = round(math.dist(p, q) / 7)
        for j in range(n + 1):
            x, y = p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n
            d.beam((x, y, 0), (x, y, 21.1), .75)
    for x0, y0, x1, y1 in ((-9, -43.5, 9, -38.4), (-9, 38.4, 9, 43.5), (26.3, -9, 31, 9), (-31, -9, -26.3, 9)):   # 出入口の庇と灯り
        box("metal", x0, y0, x1, y1, 3.9, 4.25)
        for u in (.2, .5, .8):
            for v in (.3, .7):
                x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
                parts["lamp"].beam((x, y, 3.74), (x, y, 3.9), .5)
    for x, y, w, l, h in ((-17, -28, 5, 6, 3.4), (15, -27, 4, 5, 2.8), (-16, 26, 6, 5, 3.6), (17, 28, 4, 4, 2.6)):   # 塔屋
        box("concrete", x - w, y - l, x + w, y + l, 21, 21 + h)
        box("metal", x - w + .8, y - l + .8, x + w - .8, y + l - .8, 21 + h, 21.5 + h)
    for gx, gy, nx, ny in ((-22, -15, 3, 7), (16, -14, 3, 5), (17, 6, 3, 6), (-7, 30, 5, 2), (-6, -35, 5, 2)):   # 室外機の列と配管
        for i in range(nx):
            for j in range(ny):
                x, y = gx + i * 2.3, gy + j * 2.3
                box("metal", x, y, x + 1.5, y + 1.5, 21.2, 21.2 + rnd.uniform(1.3, 1.8))
        mt.beam((gx - .7, gy, 21.6), (gx - .7, gy + ny * 2.3, 21.6), .35)
    for j in range(14):                                                                        # 屋上の縁の投光器（塔を照らす）
        y = -36 + j * 72 / 13
        for x in (-25, 25): parts["lamp"].beam((x, y, 21.3), (x, y, 21.7), .38)

    for n, me in parts.items():
        me.make(f"TT_{n}", M[n], coll, root)
    return root
