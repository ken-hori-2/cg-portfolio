"""カメラが近づく建物と東京タワーを作り込む（--climb の時だけ、street.py の後に呼ぶ）。

建物: 位置・外形・高さは PLATEAU のまま。壁の材質、窓割り、ベランダ、室外機、シャッターは近似で、実物の写しではない。色は PLATEAU の写真の平均から取る。
塔  : 部材ごとに、縁・綴り材・継ぎ板・ボルトの列を付ける。細部は近似。
素材: 外壁と舗装の写真は Poly Haven (CC0)、室外機・シャッター・配管・配電箱・マンホールは DTG。
"""
import math, os, random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import build, city, props, tower
from street import Quads, bsdf, setin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = [(108, -470), (46, -402), (37, -336), (42, -284), (45, -243), (49, -209), (43, -181), (36, -146), (28, -118)]     # カメラが低く通る所
NEAR = 115
WALLS = {  # 名前: (1枚の大きさm, 写真の色を残す割合, 粗さ)
    "rectangular_facade_tiles": (2.0, .10, .35), "rectangular_facade_tiles_02": (2.1, .75, .38), "concrete_tile_facade": (2.1, .05, .5), "concrete_wall_009": (1.8, .25, .8), "white_plaster_02": (2.0, .10, .85), "square_tiled_wall": (2.0, .70, .4)}


def image(name, kind):
    im = bpy.data.images.load(f"{ROOT}/assets/polyhaven/{name}_{kind}.jpg", check_existing=True)
    if kind != "diff": im.colorspace_settings.name = 'Non-Color'
    return im


def mean(im):
    c = im.copy(); c.scale(16, 16); p = np.array(c.pixels[:]).reshape(-1, 4)[:, :3].mean(0); bpy.data.images.remove(c); return np.where(p <= .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4)


class G:
    """ノードを短く書くための道具。"""
    def __init__(self, m): self.m, self.N, self.L = m, m.node_tree.nodes, m.node_tree.links

    def n(self, kind, *ins, **kw):
        q = self.N.new(kind)
        for k, v in kw.items(): setattr(q, k, v)
        for i, s in enumerate(ins):
            if s is None: continue
            if isinstance(s, bpy.types.NodeSocket): self.L.new(s, q.inputs[i])
            else: q.inputs[i].default_value = s
        return q

    def f(self, op, *a): return self.n("ShaderNodeMath", *a, operation=op).outputs[0]

    def v(self, op, a, b=None): return self.n("ShaderNodeVectorMath", a, b, operation=op).outputs[0]

    def mix(self, f, a, b):
        q = self.N.new("ShaderNodeMix"); q.data_type = 'RGBA'
        for i, s in ((0, f), (6, a), (7, b)):
            if isinstance(s, bpy.types.NodeSocket): self.L.new(s, q.inputs[i])
            else: q.inputs[i].default_value = s if i == 0 else (*s, 1)
        return q.outputs[2]


class Finish:
    def __init__(self, street, only=("city", "tower", "ground")):
        self.st, self.n = street, {}; self.coll = bpy.data.collections.new("Near_detail"); bpy.context.scene.collection.children.link(self.coll)
        lib = ROOT + "/assets/dtg/details.blend"; self.dtg = {}
        if os.path.exists(lib):
            with bpy.data.libraries.load(lib, link=False) as (a, b): b.meshes = list(a.meshes)
            self.dtg = {m.name.split("_", 2)[2].strip(): m for m in b.meshes if m.name.startswith("DTG_")}
        if "city" in only: self.walls()
        if "tower" in only: self.tower()
        if "ground" in only: self.ground()
        rc = bpy.data.collections["LAMPLIT"]; [rc.objects.link(o) for o in bpy.data.objects if o.name.startswith("GEO_terrain")]                        # 街灯の光を、壁・木・信号にも当てる
        for o in self.coll.objects: rc.objects.link(o)
        P = np.array(PATH); k = 0
        for cn in ("Trees", "Props_Road"):
            for o in bpy.data.collections[cn].objects:
                if o.type == 'MESH' and o.name not in rc.objects and len(o.data.vertices) < 60000 and np.hypot(*(P - np.array(o.location[:2])).T).min() < 70: rc.objects.link(o); k += 1
        self.n["lamplit"] = k

    def mat(self, name, color, rough, metal=0):
        m = tower.material(name, color, rough=rough, metal=metal); g = G(m); out = next(n for n in g.N if n.type == 'OUTPUT_MATERIAL')
        x = g.n("ShaderNodeMixShader", self.st.detail(m), g.n("ShaderNodeBsdfTransparent").outputs[0], bsdf(m).outputs[0]); g.L.new(x.outputs[0], out.inputs[0]); return m

    # ---- 建物 ----
    def wallmat(self, tex):
        size, own, rough = WALLS[tex]; m = self.mat("NEAR_" + tex, (.5, .5, .5), rough); g = G(m); b = bsdf(m); d = image(tex, "diff"); av = mean(d)
        uv = g.v('MULTIPLY', g.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0], (1 / size, 1 / size, 1)); t = [g.n("ShaderNodeTexImage", uv, image=image(tex, k)) for k in ("diff", "nor", "rough")]
        tone = g.n("ShaderNodeVertexColor", layer_name="tone").outputs[0]; lum = g.v('MULTIPLY', t[0].outputs[0], tuple(1 / max(a, .01) for a in av))
        q = g.mix(own, g.v('MULTIPLY', lum, tone), g.v('MULTIPLY', lum, tuple(a * .30 / max(av.max(), .02) for a in av)))
        P = g.v('MULTIPLY', g.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0], (1.3, .09, 1)); no = g.n("ShaderNodeTexNoise", P); no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1, 6     # 雨だれの汚れ
        r = g.n("ShaderNodeMapRange", no.outputs[0], .40, .68, 1.0, .58); s = g.n("ShaderNodeVectorMath", q, operation='SCALE'); g.L.new(r.outputs[0], s.inputs["Scale"]); g.L.new(s.outputs[0], b.inputs["Base Color"])
        nm = g.n("ShaderNodeNormalMap", .8, t[1].outputs[0]); nm.uv_map = "UVMap"; g.L.new(nm.outputs[0], b.inputs["Normal"]); g.L.new(t[2].outputs[0], b.inputs["Roughness"]); return m

    def glass(self):
        """窓: 消えている窓は空を映す暗いガラス、点いている窓はカーテンか、奥に行くほど暗い部屋。"""
        m = self.mat("NEAR_glass", (.010, .012, .015), .05); g = G(m); b = bsdf(m); b.inputs["Specular IOR Level"].default_value = .8
        u = g.n("ShaderNodeSeparateXYZ", g.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0]); a = g.n("ShaderNodeSeparateColor", g.n("ShaderNodeVertexColor", layer_name="tone").outputs[0]); x, y = u.outputs[0], u.outputs[1]
        lit, rnd, hue = a.outputs[0], a.outputs[1], a.outputs[2]
        fold = g.f('MULTIPLY_ADD', g.f('SINE', g.f('MULTIPLY', x, 74.0)), .13, .62); fold = g.f('MULTIPLY', fold, g.f('MULTIPLY_ADD', y, .5, .6))
        lamp = g.f('LESS_THAN', g.n("ShaderNodeVectorMath", g.n("ShaderNodeCombineXYZ", g.f('MULTIPLY', g.f('SUBTRACT', x, g.f('MULTIPLY_ADD', rnd, .5, .25)), 1.0), g.f('MULTIPLY', g.f('SUBTRACT', y, .86), 2.6)).outputs[0], operation='LENGTH').outputs["Value"], .15)
        shelf = g.f('LESS_THAN', y, g.f('MULTIPLY_ADD', g.f('FRACT', g.f('MULTIPLY', g.f('FLOOR', g.f('MULTIPLY', g.f('ADD', x, rnd), 4.0)), .377)), .34, .06)); room = g.f('MULTIPLY', g.f('MULTIPLY_ADD', y, .55, .16), g.f('MULTIPLY_ADD', shelf, -.72, 1.0)); room = g.f('MULTIPLY_ADD', lamp, 1.8, room)
        open_ = g.f('GREATER_THAN', rnd, .52); half = g.f('MULTIPLY', open_, g.f('GREATER_THAN', g.f('ABSOLUTE', g.f('SUBTRACT', x, .5)), .30))
        val = g.f('ADD', g.f('MULTIPLY', open_, room), g.f('MULTIPLY', g.f('SUBTRACT', 1.0, open_), fold)); val = g.f('ADD', g.f('MULTIPLY', val, g.f('SUBTRACT', 1.0, half)), g.f('MULTIPLY', fold, half))
        g.L.new(g.f('MULTIPLY', g.f('MULTIPLY', val, lit), 1.5), b.inputs["Emission Strength"]); g.L.new(g.mix(hue, (1, .55, .24), (.80, .90, 1.0)), b.inputs["Emission Color"]); return m

    def walls(self):
        rnd = random.Random(8); P = np.array(PATH); V, polys = [], []; tones = {}
        for o in bpy.data.objects:
            if not o.name.startswith(("BLD2_", "BLD1_")): continue
            me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); d = np.min([np.hypot(co[:, 0] - x, co[:, 1] - y) for x, y in PATH], axis=0)
            if d.min() > NEAR + 60: continue
            base = len(V); V += co.tolist(); near = d < NEAR + 60
            for p in me.polygons:
                if near[p.vertices[0]]: polys.append((tuple(base + i for i in p.vertices), p.normal.copy(), p.center.copy(), p.area, me.materials[p.material_index] if me.materials else None))
        V = np.array(V); keys, par = {}, list(range(len(polys)))

        def root(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i, p in enumerate(polys):
            for v in p[0]:
                k = tuple(np.round(V[v] / .06).astype(int)); j = keys.setdefault(k, i); a, b = root(i), root(j)
                if a != b: par[a] = b
        isl = {}
        for i in range(len(polys)): isl.setdefault(root(i), []).append(i)
        solid = BVHTree.FromPolygons([tuple(v) for v in V], [p[0] for p in polys])

        def photo(m):
            if m is None: return None
            if m.name not in tones: t = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name != "NIGHT_pools"), None); tones[m.name] = mean(t.image) if t else None
            return tones[m.name]
        Q = {t: Quads() for t in WALLS}; col = {t: [] for t in WALLS}; trim, dark, pane, rail = Quads(), Quads(), Quads(), Quads(); pc = []; count = dict(houses=0, windows=0, balconies=0, ac=0, shutters=0); names = list(WALLS)
        for ids in isl.values():
            c = np.array([polys[i][2][:] for i in ids]); area = sum(polys[i][3] for i in ids)
            if area < 60 or np.min(np.hypot(c[:, None, 0] - P[None, :, 0], c[:, None, 1] - P[None, :, 1])) > NEAR: continue
            vz = V[[v for i in ids for v in polys[i][0]], 2]; z0, z1 = vz.min(), vz.max(); h = z1 - z0; g0 = max(z0, self.st.ter.at(float(c[:, 0].mean()), float(c[:, 1].mean())) - .3); H = z1 - g0
            if H < 3 or H > 190: continue
            t = next((x for x in (photo(polys[i][4]) for i in ids) if x is not None), None); t = np.array([.20, .19, .18]) if t is None else t; hue = t / max(t.mean(), 1e-3); val = rnd.uniform(.17, .42); tone = np.clip((1 + (hue * (1.12, 1, .9) - 1) * .5) * val, .05, .6)
            kind = "house" if H < 10.5 else "mansion" if rnd.random() < .58 and area < 9000 else "office"
            tex = rnd.choice({"house": ["white_plaster_02"] * 3 + ["concrete_tile_facade", "rectangular_facade_tiles"], "mansion": ["rectangular_facade_tiles", "rectangular_facade_tiles_02", "square_tiled_wall", "concrete_tile_facade", "white_plaster_02"], "office": ["rectangular_facade_tiles", "concrete_wall_009", "concrete_tile_facade", "rectangular_facade_tiles_02"]}[kind]); count["houses"] += 1
            planes = {}
            for i in ids:
                pts, n, cen, ar, _ = polys[i]
                if abs(n.z) > .2: continue
                n2 = Vector((n.x, n.y, 0)).normalized(); T = Vector((-n2.y, n2.x, 0)); q = [Vector(V[v]) for v in pts]
                Q[tex].add([p + n2 * .03 for p in q], [(p.dot(T), p.z) for p in q]); col[tex] += [(*tone, 1)] * len(q)
                planes.setdefault((round(math.degrees(math.atan2(n2.y, n2.x)) / 4) % 90, round(cen.dot(n2) / .4)), []).append((i, n2, T, ar))
            order = sorted(planes.values(), key=lambda g: -sum(x[3] for x in g))
            for rank, grp in enumerate(order):
                n, T = grp[0][1], grp[0][2]; mem = {x[0] for x in grp}; pts = [Vector(V[v]) for x in grp for v in polys[x[0]][0]]; us, zs = [p.dot(T) for p in pts], [p.z for p in pts]; d = float(np.median([p.dot(n) for p in pts])); u0, u1, top = min(us), max(us), max(zs)
                if u1 - u0 < 2.4 or top - g0 < 2.6: continue
                at = lambda u, z, o_: T * u + n * (d + o_) + Vector((0, 0, z))

                def box(q, a, b, lo, hi, i_, o_):
                    c_ = [at(u, z, k) for k in (i_, o_) for u, z in ((a, lo), (b, lo), (b, hi), (a, hi))]
                    for f in ((4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (0, 1, 5, 4)): q.add([c_[k] for k in f])

                def free(a, b, lo, hi, out):
                    for u, z in ((a, lo), (b, lo), (a, hi), (b, hi), ((a + b) / 2, (lo + hi) / 2)):
                        s = solid.ray_cast(at(u, z, .7), -n, 1.1)
                        if s[2] is None or s[2] not in mem: return False
                    return solid.ray_cast(at((a + b) / 2, (lo + hi) / 2, .25), n, out)[0] is None
                fh = {"house": 2.8, "mansion": 3.0, "office": 3.6}[kind]; pitch = {"house": 2.7, "mansion": 3.0, "office": 3.3}[kind]; nf, nb = int((top - g0 - .35) / fh), int((u1 - u0 - .5) / pitch); m0 = (u1 - u0 - nb * pitch) / 2; side = kind != "office" and rank > 1
                if nb < 1: continue
                for f in range(nf):
                    zb = g0 + f * fh + .3; run = []
                    for j in range(nb):
                        a = u0 + m0 + j * pitch; ground_ = f == 0; bal = kind == "mansion" and not side and not ground_
                        ww, lo, hi = (2.25, .08, 2.08) if bal else (1.0, 1.05, 2.1) if side else (1.65, .85, 2.05) if kind == "house" else (2.95, .85, 2.75) if kind == "office" else (1.7, .6, 2.1)
                        if side and rnd.random() < .45: continue
                        mid = a + pitch / 2; x0, x1, y0, y1 = mid - ww / 2, mid + ww / 2, zb + lo, zb + hi
                        if not free(x0, x1, y0, y1, 1.8): continue
                        sh = self.dtg.get("rollershutter_window_02")
                        if ground_ and not side and sh and rnd.random() < .34:                    # 閉まったシャッター
                            p = at(mid, zb - .05, .12); props.put(self.coll, sh, p, math.atan2(n.y, n.x) + math.pi / 2, 1.05); count["shutters"] += 1; continue
                        on = rnd.random() < (.60 if ground_ else .40); lum_ = rnd.uniform(.35, 1) if on else rnd.uniform(0, .012); r_, hu = rnd.random(), rnd.random() ** 2 * (1 if kind == "office" else .45); k = 2
                        for s in range(k):                                                        # ガラスは引き違いの2枚
                            p0, p1 = x0 + (x1 - x0) * s / k, x0 + (x1 - x0) * (s + 1) / k; pane.add([at(p0, y0, .05 + .02 * s), at(p1, y0, .05 + .02 * s), at(p1, y1, .05 + .02 * s), at(p0, y1, .05 + .02 * s)], [(s / k, 0), ((s + 1) / k, 0), ((s + 1) / k, 1), (s / k, 1)]); pc.extend([(lum_, r_, hu, 1)] * 4)
                        for e in ((x0 - .05, x0 + .01, y0, y1), (x1 - .01, x1 + .05, y0, y1), (x0 - .05, x1 + .05, y1 - .01, y1 + .06), ((x0 + x1) / 2 - .025, (x0 + x1) / 2 + .025, y0, y1)): box(dark, *e, .02, .11)
                        box(trim, x0 - .09, x1 + .09, y0 - .08, y0, .02, .17); count["windows"] += 1
                        if kind == "house" or side: box(trim, x0 - .10, x1 + .10, y1 + .12, y1 + .18, .02, .38)       # 小庇
                        if bal and free(a + .05, a + pitch - .05, zb - .1, zb + 1.0, 2.2): run.append(a)
                    i = 0
                    while i < len(run):                                                           # つながったベランダ
                        j = i
                        while j + 1 < len(run) and abs(run[j + 1] - run[j] - pitch) < .01: j += 1
                        a, b = run[i], run[j] + pitch; box(trim, a, b, zb - .20, zb - .02, .02, 1.25); solid_ = rnd.random() < .5; o_ = 1.25
                        if (hash((round(d), round(z0))) & 1): box(trim, a, b, zb - .02, zb + 1.02, o_ - .10, o_); box(dark, a, b, zb + 1.02, zb + 1.07, o_ - .11, o_ + .01)
                        else:
                            box(rail, a, b, zb + 1.02, zb + 1.09, o_ - .07, o_)
                            for u in np.arange(a, b, .14): box(rail, u, u + .022, zb, zb + 1.03, o_ - .045, o_ - .02)
                        for u in np.arange(a, b + .1, pitch): box(trim, u - .03, u + .03, zb, zb + 2.0, .02, 1.2)       # 隣との仕切り
                        ac = self.dtg.get("DT_OldAC.001")
                        for q_ in range(i, j + 1):
                            count["balconies"] += 1
                            if ac and rnd.random() < .7: props.put(self.coll, ac, at(run[q_] + .62, zb, .62), math.atan2(n.y, n.x) + math.pi / 2, .9); count["ac"] += 1
                        i = j + 1
                box(trim, u0, u1, top - .28, top + .10, -.05, .12) if all(solid.ray_cast(at(u, top - .3, .7), -n, 1.1)[2] in mem for u in (u0 + .2, (u0 + u1) / 2, u1 - .2)) else None          # 笠木
                pi = self.dtg.get("pipe_200cm_metal.002")
                if pi and kind != "office" and top - g0 > 6.5 and rank < 4 and free(u0 + .2, u0 + .5, g0 + .5, g0 + 6, .8):
                    for s in range(int((top - g0) / 6)): props.put(self.coll, pi, at(u0 + .35, g0 + s * 6, .22), math.atan2(n.y, n.x) + math.pi / 2, 1)

        def paint(o, C): a = o.data.color_attributes.new("tone", 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set("color", np.array(C, np.float32).ravel())
        for t in WALLS:
            if Q[t].v: paint(Q[t].obj("NEAR_wall_" + t, self.wallmat(t), self.coll), col[t])
        if pane.v: paint(pane.obj("NEAR_panes", self.glass(), self.coll), pc)
        for q, nm, m in ((trim, "NEAR_trim", self.mat("NEAR_trim", (.34, .33, .31), .75)), (dark, "NEAR_sash", self.mat("NEAR_sash", (.055, .05, .047), .35, .6)), (rail, "NEAR_rail", self.mat("NEAR_rail", (.30, .30, .31), .4, .5))):
            if q.v: q.obj(nm, m, self.coll)
        self.n.update(count)

    # ---- 東京タワー ----
    def tower(self):
        root = bpy.data.objects["TokyoTower"]
        for nm in ("TT_orange", "TT_white"):
            o = bpy.data.objects[nm]; me = o.data; n = len(me.vertices) // 8; assert len(me.polygons) == n * 6 and len(me.loops) == n * 24, nm
            co = np.empty(n * 24, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 8, 3); L = np.linalg.norm(co[:, 4] - co[:, 0], axis=1); A, B = np.zeros((n, 24, 2), np.float32), np.zeros((n, 24, 2), np.float32)
            B[:, :, 1] = L[:, None]; B[:, :8, 0] = .01
            for k in range(4):
                w = np.linalg.norm(co[:, (k + 1) % 4] - co[:, k], axis=1); s = slice(8 + k * 4, 12 + k * 4); B[:, s, 0] = w[:, None]
                A[:, s, 0] = np.stack([0 * L, L, L, 0 * L], 1); A[:, s, 1] = np.stack([0 * w, 0 * w, w, w], 1)
            for name, d in (("beam", A), ("size", B)): me.uv_layers.new(name=name).data.foreach_set("uv", d.ravel())
            m = bpy.data.materials[nm]; g = G(m); b = bsdf(m); a_, s_ = (g.n("ShaderNodeSeparateXYZ", g.n("ShaderNodeUVMap", uv_map=k).outputs[0]) for k in ("beam", "size")); a, c, W, Ln = a_.outputs[0], a_.outputs[1], s_.outputs[0], s_.outputs[1]
            e = g.f('MINIMUM', c, g.f('SUBTRACT', W, c)); end = g.f('MINIMUM', a, g.f('SUBTRACT', Ln, a)); flange = g.f('LESS_THAN', e, g.f('MAXIMUM', .055, g.f('MULTIPLY', W, .17)))
            zig = g.f('MULTIPLY', g.f('ABSOLUTE', g.f('MULTIPLY_ADD', g.f('FRACT', g.f('DIVIDE', a, g.f('MULTIPLY', W, 1.5))), 2.0, -1.0)), W); lace = g.f('LESS_THAN', g.f('ABSOLUTE', g.f('SUBTRACT', zig, c)), g.f('MULTIPLY', W, .13))
            plate = g.f('LESS_THAN', end, g.f('MULTIPLY', W, .9)); splice = g.f('LESS_THAN', g.f('ABSOLUTE', g.f('SUBTRACT', g.f('MODULO', a, 3.6), 1.8)), .28)
            solid = g.f('MAXIMUM', g.f('MAXIMUM', flange, lace), g.f('MAXIMUM', plate, splice)); wide = g.f('GREATER_THAN', W, .40)
            bx, by = (g.f('SUBTRACT', g.f('FRACT', g.f('DIVIDE', t, .17)), .5) for t in (a, c)); bolt = g.f('LESS_THAN', g.f('ADD', g.f('MULTIPLY', bx, bx), g.f('MULTIPLY', by, by)), .05); bolt = g.f('MULTIPLY', bolt, g.f('MAXIMUM', plate, splice))
            f = g.f('MULTIPLY_ADD', solid, .86, .30); f = g.f('MULTIPLY_ADD', flange, .12, f); f = g.f('MULTIPLY_ADD', bolt, -.28, f)
            thin = g.f('MULTIPLY_ADD', g.f('LESS_THAN', e, g.f('MULTIPLY', W, .22)), .30, .86); f = g.f('ADD', g.f('MULTIPLY', f, wide), g.f('MULTIPLY', thin, g.f('SUBTRACT', 1.0, wide)))
            P = g.v('MULTIPLY', g.n("ShaderNodeTexCoord").outputs["Object"], (1.1, 1.1, .16)); no = g.n("ShaderNodeTexNoise", P); no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.5, 7
            f = g.f('MULTIPLY', f, g.n("ShaderNodeMapRange", no.outputs[0], .30, .66, 1.16, .66).outputs[0])                       # 塗装のむらと流れた汚れ
            ao = g.n("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 3.0; f = g.f('MULTIPLY', f, g.n("ShaderNodeMapRange", ao.outputs["AO"], .15, .95, .42, 1.12).outputs[0])     # 部材が重なる奥は暗い
            self.st.tint(m, f, 0, 1)
            em = b.inputs["Emission Color"]; at = g.n("ShaderNodeAttribute", attribute_name="flood").outputs["Fac"]; old = tuple(em.default_value)[:3]; pair = ((1, .105, .009), (1, .185, .020)) if nm == "TT_orange" else ((1, .36, .10), (1, .56, .24))
            hot = g.mix(g.n("ShaderNodeMapRange", at, .15, .85, 0, 1).outputs[0], *pair); g.L.new(g.mix(self.st.detail(m), old, hot), em)            # 投光器の近くほど明るい色
        for nm, (bw, bh) in (("TT_deck", (1.5, .62)), ("TT_concrete", (1.8, .9))):                # 外装パネルの目地
            m = bpy.data.materials[nm]; g = G(m); s = g.n("ShaderNodeSeparateXYZ", g.n("ShaderNodeTexCoord").outputs["Object"]); v = g.n("ShaderNodeCombineXYZ", g.f('ADD', s.outputs[0], s.outputs[1]), s.outputs[2]).outputs[0]
            br = g.n("ShaderNodeTexBrick", v, offset=0); br.inputs["Scale"].default_value, br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 1, bw, bh, .022
            br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (.84,) * 3 + (1,), (1.04,) * 3 + (1,), (.42,) * 3 + (1,)
            no = g.n("ShaderNodeTexNoise", g.v('MULTIPLY', g.n("ShaderNodeTexCoord").outputs["Object"], (.9, .9, .10))); no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.2, 6
            self.st.tint(m, g.f('MULTIPLY', br.outputs["Color"], g.n("ShaderNodeMapRange", no.outputs[0], .35, .70, 1.08, .74).outputs[0]), 0, 1)
        # 点検通路・手すり・昇降ばしご・配管
        M = tower.Mesh(); H = tower.half; lw = lambda z: max(1.1, 5.6 * (1 - z / 175) + .6)

        def rot(p, i):
            x, y, z = p
            for _ in range(i): x, y = -y, x
            return Vector((x, y, z))
        for z in (50, 66, 81, 95, 107, 119, 131):
            s, y = H(z) - lw(z), H(z) - 1.0
            for i in range(4):
                M.beam(rot((-s, y, z + .35), i), rot((s, y, z + .35), i), 1.0, .10)
                for dy in (-.48, .48):
                    for dz in (.85, 1.4): M.beam(rot((-s, y + dy, z + dz), i), rot((s, y + dy, z + dz), i), .07)
                    for u in np.arange(-s, s, 1.6): M.beam(rot((u, y + dy, z + .35), i), rot((u, y + dy, z + 1.4), i), .06)
        for z in np.arange(4, 143, 3.0):
            for i in range(4):
                p = lambda q, k: rot((H(q) - lw(q) * .5 + k, H(q) - .10, q), i)
                for k in (-.45, .45, 1.0): M.beam(p(z, k), p(z + 3, k), .09 if k < 1 else .20)
                for r in np.arange(0, 3, .5): M.beam(p(z + r, -.45), p(z + r, .45), .05)
        o = M.make("TT_catwalk", self.mat("TT_catwalk", (.40, .10, .04), .5, .2), self.coll, root)
        m = o.data.materials[0]; g = G(m); at = g.n("ShaderNodeAttribute", attribute_name="flood").outputs["Fac"]; bsdf(m).inputs["Emission Color"].default_value = (1, .20, .05, 1); g.L.new(g.f('MULTIPLY', at, .35), bsdf(m).inputs["Emission Strength"])
        self.n["catwalk"] = len(M.f)
        nc = bpy.data.collections.new("NO_FLOOD"); nc.objects.link(bpy.data.objects["TT_deck"]); nc.collection_objects[0].light_linking.link_state = 'EXCLUDE'
        for z in (125, 175): bpy.data.objects[f"TT_flood_{z}"].light_linking.receiver_collection = nc     # 展望台の底に近すぎて、光の点々が出るため

    # ---- 路面 ----
    def ground(self):
        rnd = random.Random(4); m = bpy.data.materials["MAT_asphalt"]; g = G(m); b = bsdf(m); P = g.v('MULTIPLY', g.n("ShaderNodeNewGeometry").outputs["Position"], (1 / 3.4,) * 3)
        t = {k: g.n("ShaderNodeTexImage", P, image=image("asphalt_04", k)) for k in ("diff", "nor", "rough")}; lum = g.n("ShaderNodeRGBToBW", t["diff"].outputs[0]).outputs[0]; av = float(mean(image("asphalt_04", "diff")) @ (.2126, .7152, .0722))
        self.st.tint(m, g.f('MULTIPLY_ADD', g.f('SUBTRACT', g.f('DIVIDE', lum, av), 1.0), 1.25, 1.0), 0, 1)
        nm = g.n("ShaderNodeNormalMap", .7, t["nor"].outputs[0]); nm.space = 'WORLD'; bump = next(n for n in g.N if n.type == 'BUMP'); g.L.new(nm.outputs[0], bump.inputs["Normal"])       # 路面は水平なので、そのまま世界の向きとして使う
        gm = bpy.data.materials["MAT_ground"]; g2 = G(gm); no = g2.n("ShaderNodeTexNoise", g2.n("ShaderNodeNewGeometry").outputs["Position"]); no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.7, 9
        self.st.tint(gm, g2.n("ShaderNodeMapRange", no.outputs[0], .32, .68, 1.5, 4.2).outputs[0], 0, 1, also_glow=False)                    # 黒くつぶれていた植え込みの地面
        e = bsdf(gm).inputs["Emission Strength"]; g2.L.new(g2.f('MULTIPLY_ADD', g2.f('MULTIPLY', g2.n("ShaderNodeMapRange", no.outputs[0], .30, .70, .010, .050).outputs[0], g2.f('MULTIPLY', self.st.detail(gm), g2.n("ShaderNodeMapRange", g2.n("ShaderNodeCameraData").outputs["View Distance"], 110, 280, 1, 0).outputs[0])), 1.0, e.links[0].from_socket), e)     # 街全体の明かりの照り返し
        k = 0
        for W in self.st.ways:
            if W["k"] not in props.MAJOR: continue
            s = W["s"]; x = rnd.uniform(6, 20)
            while x < s[-1] - 3:
                i = int(np.searchsorted(s, x)); off = rnd.uniform(-.3, .3) * W["w"]; p = W["C"][i] + W["N"][i] * off; me = self.dtg.get(rnd.choice(("Manhole 01", "Manhole 02"))); x += rnd.uniform(16, 38)
                if me is not None: props.put(self.coll, me, (*p, W["z"][i] + .012), rnd.uniform(0, 6), .36); k += 1
                e = self.dtg.get("DT_Sidewalk manhole"); q = W["C"][i] + W["N"][i] * (W["w"] / 2 - .22)
                if e is not None: props.put(self.coll, e, (*q, W["z"][i] + .03), math.atan2(-W["N"][i][0], W["N"][i][1]), .8)
        self.n["manholes"] = k
