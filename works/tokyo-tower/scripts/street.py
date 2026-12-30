"""カメラが通る道路と車を近くで見られるように作り込む（--climb の時だけ）。

道路: 骨材・わだち・補修跡・ひび、車線と路側線、横断歩道と停止線、縁石・歩道・点字ブロック・ガードパイプ、日本式の横型信号。
車  : 塗装とガラス、灯体の形をしたライト、路面を照らす前照灯、車の下の影、タクシーの行灯。
道幅・線・歩道の位置は OpenStreetMap の道順と車線数からの推定で、実測ではない。引きの画（〜566コマ）とつながるよう、少しずつ現れる。
"""
import math, random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import build, city, props

BOX = (-170, 260, -500, 160)                            # 作り込む範囲(m): x0, x1, y0, y1
DOWN = Vector((0, 0, -1))
FADE = (567, 600)


def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def setin(m, **kw):
    b = bsdf(m)
    for k, v in kw.items():
        s = b.inputs[k.replace("_", " ")]
        for l in list(s.links): m.node_tree.links.remove(l)
        s.default_value = v


class Quads:
    def __init__(self): self.v, self.f, self.uv = [], [], []

    def add(self, q, uv=None):
        n = len(self.v); self.v += [tuple(map(float, p)) for p in q]; self.f.append(tuple(range(n, n + len(q)))); self.uv += uv or [(0, 0)] * len(q)

    def box(self, x, y, z0, z1, r):
        c = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
        for a, b in zip(c, c[1:] + c[:1]): self.add([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
        self.add([(*p, z1) for p in c])

    def obj(self, name, mat, coll):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); u = me.uv_layers.new(name="UVMap")
        u.data.foreach_set("uv", np.array(self.uv, np.float32).ravel()); me.materials.append(mat)
        o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


class Street:
    def __init__(self, move, cut):
        self.move, self.cut = move, cut; self.coll = bpy.data.collections["Roads_OSM"]; self.ter = city.Terrain()
        g = self.grp = bpy.data.node_groups.new("StreetDetail", 'ShaderNodeTree'); g.interface.new_socket("detail", in_out='OUTPUT', socket_type='NodeSocketFloat')
        self.val = g.nodes.new("ShaderNodeValue"); g.links.new(self.val.outputs[0], g.nodes.new("NodeGroupOutput").inputs[0])
        self.solid = build.bvh_of([o for o in bpy.data.objects if o.name.startswith(("BLD2_", "BLD1_"))])
        self.asphalt(); self.layout(); self.markings(); self.sidewalks(); self.signals(); self.lampheads(); self.carlook(); self.headlights()

    # ---- 材質 ----
    def detail(self, m):
        n = m.node_tree.nodes.new("ShaderNodeGroup"); n.node_tree = self.grp; return n.outputs[0]

    def variant(self, name, src, color, rough, fade=True, wear=0):
        """街灯の光だまりと夜の切り替えを持つ既存の材質を元に、色だけ替えた物を作る。"""
        m = bpy.data.materials[src].copy(); m.name = name; N, L = m.node_tree.nodes, m.node_tree.links; b = bsdf(m)
        setin(m, Base_Color=(*color, 1), Roughness=rough)
        if fade:
            out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); s = out.inputs[0].links[0].from_socket
            t, x = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader"); fac = self.detail(m)
            if wear:                                      # かすれた白線
                P, n1, r, mu = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeMath")
                n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 5, 8; r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value = wear - .05, wear + .05, .25
                L.new(P.outputs["Position"], n1.inputs["Vector"]); L.new(n1.outputs[0], r.inputs[0]); mu.operation = 'MULTIPLY'; L.new(r.outputs[0], mu.inputs[0]); L.new(fac, mu.inputs[1]); fac = mu.outputs[0]
            L.new(fac, x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(s, x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
        return m

    def tint(self, m, fac_socket, lo, hi, also_glow=True):
        """元の色と街灯の照り返しに、模様(0..1)で明るさの差を付ける。"""
        N, L = m.node_tree.nodes, m.node_tree.links; b = bsdf(m)
        r = N.new("ShaderNodeMapRange"); r.inputs[3].default_value, r.inputs[4].default_value = lo, hi; L.new(fac_socket, r.inputs[0])
        k = N.new("ShaderNodeMix"); k.data_type = 'FLOAT'; k.inputs[2].default_value = 1; L.new(self.detail(m), k.inputs[0]); L.new(r.outputs[0], k.inputs[3])
        s = b.inputs["Base Color"]; v = N.new("ShaderNodeVectorMath"); v.operation = 'SCALE'
        if s.is_linked: L.new(s.links[0].from_socket, v.inputs[0])
        else: v.inputs[0].default_value = s.default_value[:3]
        L.new(k.outputs[0], v.inputs["Scale"]); L.new(v.outputs[0], s)
        e = b.inputs["Emission Strength"]
        if also_glow and e.is_linked:
            mu = N.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; L.new(e.links[0].from_socket, mu.inputs[0]); L.new(k.outputs[0], mu.inputs[1]); L.new(mu.outputs[0], e)

    def asphalt(self):
        o = bpy.data.objects["ROAD_asphalt"]; me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        w = np.hypot(*(co[1::2, :2] - co[0::2, :2]).T); lanes = np.where(w > 5.6, np.maximum(1, ((w - 1) / 3.2).astype(int)), 1); lw = np.maximum(w - 1, 2.6) / lanes
        a = np.empty(n, np.float32); a[0::2] = lanes / 2 - w / 2 / lw; a[1::2] = lanes / 2 + w / 2 / lw
        me.attributes.new("lane", 'FLOAT', 'POINT').data.foreach_set("value", a)
        m = bpy.data.materials["MAT_asphalt"]; N, L = m.node_tree.nodes, m.node_tree.links; P = N.new("ShaderNodeNewGeometry").outputs["Position"]

        def tex(kind, scale, **kw):
            t = N.new(kind); t.inputs["Scale"].default_value = scale; L.new(P, t.inputs["Vector"])
            for k, v in kw.items(): t.inputs[k].default_value = v
            return t

        def math_(op, a_, b_=None, c_=None):
            q = N.new("ShaderNodeMath"); q.operation = op
            for i, s in enumerate((a_, b_, c_)):
                if s is None: continue
                if isinstance(s, (int, float)): q.inputs[i].default_value = s
                else: L.new(s, q.inputs[i])
            return q.outputs[0]
        grain = tex("ShaderNodeTexNoise", 28, Detail=3).outputs[0]; blot = tex("ShaderNodeTexNoise", .55, Detail=6).outputs[0]
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "lane"
        u = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', at.outputs["Fac"]), .5))                     # 車線の中心からの距離(車線幅=1)
        track = math_('EXPONENT', math_('MULTIPLY', math_('POWER', math_('DIVIDE', math_('SUBTRACT', u, .235), .085), 2), -1))   # タイヤの通る所
        oil = math_('EXPONENT', math_('MULTIPLY', math_('POWER', math_('DIVIDE', u, .07), 2), -1))
        patch = tex("ShaderNodeTexVoronoi", .13); sep = N.new("ShaderNodeSeparateColor"); L.new(patch.outputs["Color"], sep.inputs[0]); fix = math_('GREATER_THAN', sep.outputs[0], .80)
        cr = N.new("ShaderNodeTexVoronoi"); cr.feature = 'DISTANCE_TO_EDGE'; cr.inputs["Scale"].default_value = .22; wob = N.new("ShaderNodeVectorMath"); wob.operation = 'MULTIPLY_ADD'
        nz = tex("ShaderNodeTexNoise", 1.4, Detail=5); L.new(nz.outputs["Color"], wob.inputs[0]); wob.inputs[1].default_value = (1.5,) * 3; L.new(P, wob.inputs[2]); L.new(wob.outputs[0], cr.inputs["Vector"])
        crack = math_('MULTIPLY', math_('LESS_THAN', cr.outputs[0], .0045), math_('GREATER_THAN', blot, .52))
        # 明るさ = 骨材のざらつき + むら - わだち - 油じみ - 補修跡 - ひび（平均はほぼ1）
        s = math_('MULTIPLY_ADD', math_('SUBTRACT', grain, .5), 1.7, 1.10); s = math_('MULTIPLY_ADD', math_('SUBTRACT', blot, .5), .95, s)
        for q, k in ((track, -.20), (oil, -.13), (fix, -.09), (crack, -.55)): s = math_('MULTIPLY_ADD', q, k, s)
        s = math_('MAXIMUM', s, .12); self.tint(m, s, 0, 1)
        b = bsdf(m); setin(m, Roughness=.7); L.new(math_('SUBTRACT', math_('MULTIPLY_ADD', blot, .30, .58), math_('MULTIPLY', track, .16)), b.inputs["Roughness"])
        bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .35, .012; L.new(grain, bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])

    # ---- 道路の形 ----
    def layout(self):
        """city.roads と同じ計算で、道路の帯の左右の端を求め直す。"""
        self.ways, S = [], []; x0, x1, y0, y1 = BOX
        for e in city.osm("roads"):
            t = e.get("tags", {}); k = t.get("highway")
            if k not in props.DRIVE | {"service"} or t.get("tunnel") == "yes" or str(t.get("layer", "0")).startswith("-") or t.get("bridge") not in (None, "no") or t.get("area") == "yes" or t.get("indoor") == "yes": continue
            P = [q for q in city.resample([city.to_xy(p["lon"], p["lat"]) for p in e["geometry"]], 7) if math.hypot(*q) < city.RADIUS]
            if len(P) < 2 or not any(x0 < x < x1 and y0 < y < y1 for x, y in P): continue
            one = t.get("oneway") == "yes"; w = city.ROAD_W[k]
            if one and k in ("trunk", "primary", "secondary"): w *= .55
            if t.get("lanes", "").isdigit() and k != "motorway": w = max(w * .6, int(t["lanes"]) * 3.2 + 1)
            rank = {"motorway": .5, "trunk": .42, "primary": .4, "secondary": .36, "tertiary": .32}.get(k, .22); T = self.ter
            z = np.array([max(T.at(*q), T.at(q[0] + 3, q[1]), T.at(q[0], q[1] + 3)) + rank for q in P]); p = np.array(P); d = p[np.minimum(np.arange(len(p)) + 1, len(p) - 1)] - p[np.maximum(np.arange(len(p)) - 1, 0)]
            d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; nrm = np.column_stack([-d[:, 1], d[:, 0]]); i = len(self.ways)
            g = np.linspace(0, len(p) - 1, (len(p) - 1) * 4 + 1); f = lambda a: np.interp(g, np.arange(len(a)), a)
            C, M = np.column_stack([f(p[:, 0]), f(p[:, 1])]), np.column_stack([f(nrm[:, 0]), f(nrm[:, 1])])
            self.ways.append(dict(k=k, w=w, one=one, C=C, N=M, z=f(z), s=np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]))
            S += [(i, *a, *b_, w) for a, b_ in zip(p[:-1], p[1:])]
        self.S = np.array(S, float); self.sink()

    def sink(self):
        """地面の網目が粗く、坂で道路の上に突き出す所があるので、道路の下だけ地面を下げる。"""
        import bmesh
        A = np.vstack([np.column_stack([W["C"], W["z"], np.full(len(W["z"]), W["w"] / 2)]) for W in self.ways])
        for o in [o for o in bpy.data.objects if o.name.startswith("GEO_terrain")]:
            bm = bmesh.new(); bm.from_mesh(o.data); inn = lambda v: BOX[0] < v.co.x < BOX[1] and BOX[2] < v.co.y < BOX[3]
            for _ in range(4):
                E_ = [e for e in bm.edges if e.calc_length() > 2.6 and all(inn(v) for v in e.verts)]
                if not E_: break
                bmesh.ops.subdivide_edges(bm, edges=E_, cuts=1, use_grid_fill=True)
            V = [v for v in bm.verts if inn(v)]; co = np.array([v.co[:] for v in V])
            for i in range(0, len(co), 2000):
                d = np.hypot(co[i:i + 2000, None, 0] - A[None, :, 0], co[i:i + 2000, None, 1] - A[None, :, 1]) - A[None, :, 3]; lim = np.where(d < 3.4, A[None, :, 2], 1e9).min(1) - .45
                for v, l in zip(V[i:i + 2000], lim):
                    if v.co.z > l: v.co.z = l
            bm.to_mesh(o.data); bm.free()

    def covered(self, Q, me=-1, grow=0.0):
        """点が、他の道路の帯に入っているか。"""
        S = self.S[self.S[:, 0] != me]; a, d = S[:, 1:3], S[:, 3:5] - S[:, 1:3]; L = np.maximum(np.hypot(*d.T), 1e-6); d = d / L[:, None]; out = np.zeros(len(Q), bool)
        for i in range(0, len(Q), 1500):
            r = Q[i:i + 1500, None] - a[None]; t = (r * d).sum(2); lat = np.abs(r[..., 0] * d[:, 1] - r[..., 1] * d[:, 0]); out[i:i + 1500] = ((t > 0) & (t < L) & (lat < S[:, 5] / 2 + grow)).any(1)
        return out

    def junctions(self):
        use = {}
        for k, t, P in props.ways():
            if k not in props.MAJOR: continue
            w = city.ROAD_W[k]; one = t.get("oneway") == "yes"
            if one and k in ("trunk", "primary", "secondary"): w *= .55
            if t.get("lanes", "").isdigit(): w = max(w * .6, int(t["lanes"]) * 3.2 + 1)
            for i, q in enumerate(P):
                for j in (i - 1, i + 1):
                    if 0 <= j < len(P): use.setdefault((round(q[0], 1), round(q[1], 1)), []).append((P[j], w, one, j < i))      # 最後は「交差点へ向かう向きか」
        done = []
        for q, nb in use.items():
            if len(nb) < 3 or math.hypot(*q) > 900 or any(math.dist(q, p) < 32 for p, _ in done): continue
            done.append((q, nb))
        return [(q, nb) for q, nb in done if BOX[0] < q[0] < BOX[1] and BOX[2] < q[1] < BOX[3]]

    def markings(self):
        q, self.zones = Quads(), []; road = build.bvh_of([bpy.data.objects["ROAD_asphalt"]])

        def on(p):
            h = road.ray_cast(Vector((*p, self.ter.at(*p) + 4)), DOWN)[0]; return h.z + .04 if h else None

        def patch(c, u, a, b):                            # 中心, 道の向き, 道沿いの半分, 横の半分
            v = np.array([-u[1], u[0]]); pts = [c - u * a - v * b, c + u * a - v * b, c + u * a + v * b, c - u * a + v * b]; z = [on(p) for p in pts]
            if None not in z: q.add([(*p, h) for p, h in zip(pts, z)])
        n_z = 0
        for j, nb in self.junctions():
            j = np.array(j); wide = max(b[1] for b in nb); r0 = wide / 2 + 2.2; self.zones.append((*j, r0 + 6.2))
            for b, w, one, toward in nb:
                u = np.array(b) - j; L = np.hypot(*u)
                if L < .5: continue
                u /= L; v = np.array([u[1], -u[0]]); c = j + u * (r0 + 1.75); ks = np.arange(-w / 2 + .55, w / 2 - .3, .9); pts = c + v * ks[:, None]
                ends = [np.array([on(p) or -99 for p in pts + u * s]) for s in (-1.7, 1.7)]
                if L < r0 + 5 or min(e.min() for e in ends) < -90: continue
                many = [((np.array(p) - j) @ u, abs((np.array(p) - j) @ v)) for p, *_ in nb]
                if sum(1 for x, y in many if x > 0 and y < x * .5) > 1: continue      # 並んだ道には二重に描かない
                for p in pts: patch(p, u, 1.75, .225)
                n_z += 1
                if one and toward or not one: patch(j + u * (r0 + 5.6) + (0 if one else v * w / 4), u, .22, (w / 2 if one else w / 4) - .35)
        Z = np.array(self.zones or [(1e9, 0, 0)])

        def stripe(W, i, off, width, dash=None):
            C, M, z, s = W["C"], W["N"], W["z"], W["s"]; e0, e1 = C + M * (off - width / 2), C + M * (off + width / 2); mid = C + M * off
            bad = self.covered(mid, i) | (np.hypot(mid[:, None, 0] - Z[None, :, 0], mid[:, None, 1] - Z[None, :, 1]) < Z[None, :, 2]).any(1) & (W["k"] in props.MAJOR)
            for a in range(len(C) - 1):
                if bad[a] or bad[a + 1] or (dash and s[a] % 10 > 5): continue
                q.add([(*e0[a], z[a] + .04), (*e0[a + 1], z[a + 1] + .04), (*e1[a + 1], z[a + 1] + .04), (*e1[a], z[a] + .04)])
        for i, W in enumerate(self.ways):
            w, big = W["w"], W["k"] in props.MAJOR
            if W["k"] == "service": continue
            for sd in (-1, 1): stripe(W, i, sd * (w / 2 - (.35 if big else .55)), .15)
            if big:
                n = max(1, int((w - 1) / 3.2)) if W["one"] or w > 9 else 2
                for l in range(1, n): c = (l - n / 2) * (w - 1) / n; stripe(W, i, c, .15, not (abs(c) < .1 and not W["one"]))
        o = bpy.data.objects["ROAD_line"]; me = o.data                     # 範囲内の古い中央線を外す
        keep = [p.vertices[:] for p in me.polygons if not (BOX[0] < p.center.x < BOX[1] and BOX[2] < p.center.y < BOX[3])]; v = [x.co[:] for x in me.vertices]; new = bpy.data.meshes.new("ROAD_line2"); new.from_pydata(v, [], keep); new.materials.append(me.materials[0]); o.data = new
        q.obj("ROAD_marks", self.variant("MARK_paint", "MAT_line", (.52, .52, .49), .62, wear=.40), self.coll); self.n = dict(marks=len(q.f), zebra=n_z)

    def sidewalks(self):
        curb, walk, side, tact, rail, gap = (Quads() for _ in range(6)); Z = np.array(self.zones or [(1e9, 0, 0)])
        for i, W in enumerate(self.ways):
            if W["k"] not in props.MAJOR: continue
            C, M, z, s, w = W["C"], W["N"], W["z"], W["s"], W["w"]; hj = (np.hypot(C[:, None, 0] - Z[None, :, 0], C[:, None, 1] - Z[None, :, 1]) - Z[None, :, 2]).min(1)
            for sd in (-1, 1):
                E, wid = C + M * sd * w / 2, np.zeros(len(C))
                for cand in (.5, 1.2, 2.2, 3.2):          # 他の道路や建物に当たらない一番広い幅
                    ok = wid == {.5: 0, 1.2: .5, 2.2: 1.2, 3.2: 2.2}[cand]
                    for a in (.12, cand * .5, cand): ok &= ~self.covered(E + M * sd * a, i, .12)
                    for a in np.nonzero(ok)[0]:
                        p = E[a] + M[a] * sd * (cand + .2); h = self.solid.ray_cast(Vector((*p, 400)), DOWN)[0]
                        if h and h.z > z[a] + .8: ok[a] = False
                    wid[ok] = cand
                for a in range(len(C) - 1):               # 歩道が入らないすき間（中央分離帯など）を埋める
                    if wid[a] and wid[a + 1]: continue
                    for c0 in np.arange(0, 2.4, .4):
                        m_ = (E[a] + E[a + 1]) / 2 + (M[a] + M[a + 1]) / 2 * sd * (c0 + .2)
                        if self.covered(m_[None], i)[0]: break
                        P4 = [(*(E[x] + M[x] * sd * y), z[x] - .05) for x, y in ((a, c0), (a + 1, c0), (a + 1, c0 + .42), (a, c0 + .42))]; gap.add(P4)
                up = np.convolve(np.pad((wid > 0).astype(float), 1), np.ones(3), "valid") > 2.5
                wd = np.where(wid > 0, np.convolve(np.pad(wid, 2, mode="edge"), np.ones(5) / 5, "valid"), 0); wd = np.minimum(wd, wid)
                h = np.where(up, .16, .01); pt = lambda a, o, dz: (*(E[a] + M[a] * sd * o), z[a] + dz)
                for a in range(len(C) - 1):
                    b = a + 1
                    if not (wid[a] and wid[b]): continue
                    curb.add([pt(a, 0, -.3), pt(b, 0, -.3), pt(b, 0, h[b]), pt(a, 0, h[a])]); curb.add([pt(a, 0, h[a]), pt(b, 0, h[b]), pt(b, .17, h[b]), pt(a, .17, h[a])])
                    walk.add([pt(a, .17, h[a]), pt(b, .17, h[b]), pt(b, wd[b], h[b] - .01), pt(a, wd[a], h[a] - .01)], [(s[a], .17), (s[b], .17), (s[b], wd[b]), (s[a], wd[a])])
                    side.add([pt(a, wd[a], h[a] - .01), pt(b, wd[b], h[b] - .01), pt(b, wd[b] + .5, -1.6), pt(a, wd[a] + .5, -1.6)])
                    if min(wd[a], wd[b]) > 1.9:
                        c = 1.55; tact.add([pt(a, c - .15, h[a] + .012), pt(b, c - .15, h[b] + .012), pt(b, c + .15, h[b] + .012), pt(a, c + .15, h[a] + .012)], [(s[a], 0), (s[b], 0), (s[b], .3), (s[a], .3)])
                        if hj[a] > 4 and hj[b] > 4 and up[a] and up[b]:
                            x, y, zz = pt(a, .42, .16); rail.box(x, y, zz - .1, zz + .78, .032)
                            for t in (.42, .76): rail.add([pt(a, .42, .13 + t), pt(b, .42, .13 + t), pt(b, .42, .185 + t), pt(a, .42, .185 + t)]); rail.add([pt(a, .39, .185 + t), pt(b, .39, .185 + t), pt(b, .45, .185 + t), pt(a, .45, .185 + t)])
        V = self.variant; mw = V("WALK_paving", "MAT_walk", (.115, .108, .10), .8); mt = V("WALK_tactile", "MAT_walk", (.36, .22, .025), .7)
        for m, (bw, bh, mor) in ((mw, (.6, .3, .018)), (mt, (.3, .3, .03))):
            N, L = m.node_tree.nodes, m.node_tree.links; uv, br = N.new("ShaderNodeUVMap"), N.new("ShaderNodeTexBrick"); uv.uv_map = "UVMap"; L.new(uv.outputs[0], br.inputs["Vector"])
            br.inputs["Scale"].default_value, br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 1, bw, bh, mor
            br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (.78,) * 3 + (1,), (1.0,) * 3 + (1,), (.35,) * 3 + (1,); self.tint(m, br.outputs["Color"], 0, 1.15)
        curb.obj("ROAD_curb", V("CURB_stone", "MAT_walk", (.24, .235, .225), .8), self.coll); walk.obj("ROAD_paving", mw, self.coll); side.obj("ROAD_bank", V("BANK", "MAT_walk", (.06, .06, .05), .95), self.coll)
        gap.obj("ROAD_median", V("MEDIAN", "MAT_walk", (.085, .082, .078), .85), self.coll); tact.obj("ROAD_tactile", mt, self.coll); rail.obj("ROAD_guardpipe", V("GUARD_white", "MAT_walk", (.55, .55, .53), .4), self.coll); self.n.update(paving=len(walk.f), rail=len(rail.f))

    def signals(self):
        """交差点の信号を、日本で一般的な横型（左から青・黄・赤）に替える。"""
        old = [o for o in bpy.data.objects if o.type == 'MESH' and "Traffic light big" in o.data.name]
        if not old: return
        pole, body, dark, blue = Quads(), Quads(), Quads(), Quads()

        def tube(q, a, b, r, n=10):
            a, b = Vector(a), Vector(b); d = (b - a).normalized(); e = d.orthogonal().normalized(); g = d.cross(e); c = [e * math.cos(2 * math.pi * i / n) * r + g * math.sin(2 * math.pi * i / n) * r for i in range(n)]
            for i in range(n): q.add([a + c[i], a + c[(i + 1) % n], b + c[(i + 1) % n], b + c[i]])

        def cube(q, x0, x1, y0, y1, z0, z1):
            c = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)): q.add([c[i] for i in f])

        def disc(q, x, y, z, r, n=20): q.add([(x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)])
        tube(pole, (0, 0, -.6), (0, 0, 6.3), .10); tube(pole, (0, 0, 5.75), (3.75, 0, 5.95), .05); tube(pole, (0, 0, 5.2), (1.5, 0, 5.83), .03)
        cube(body, 2.35, 3.65, -.22, -.02, 5.32, 5.78); cube(body, -.16, .16, -.36, -.12, 2.55, 3.15)
        for i, x in enumerate((2.58, 3.0, 3.42)):
            disc(blue if i == 0 else dark, x, -.235, 5.55, .15)
            for a in range(9):                            # ひさし
                t0, t1 = math.pi * a / 9, math.pi * (a + 1) / 9; body.add([(x + .175 * math.cos(t0), -.22, 5.55 + .175 * math.sin(t0)), (x + .175 * math.cos(t1), -.22, 5.55 + .175 * math.sin(t1)), (x + .175 * math.cos(t1), -.46, 5.55 + .175 * math.sin(t1)), (x + .175 * math.cos(t0), -.46, 5.55 + .175 * math.sin(t0))])
        disc(blue, 0, -.37, 2.71, .09); disc(dark, 0, -.37, 2.99, .09)
        me = bpy.data.meshes.new("SIGNAL_jp"); v, f, mi = [], [], []
        for k, q in enumerate((pole, body, dark, blue)): n = len(v); v += q.v; f += [tuple(n + i for i in x) for x in q.f]; mi += [k] * len(q.f)
        me.from_pydata(v, [], f); V = self.variant
        em = V("SIGNAL_green", "MAT_walk", (0, .05, .04), .3, False); em.node_tree.links.remove(bsdf(em).inputs["Emission Strength"].links[0]); setin(em, Emission_Color=(.02, 1, .55, 1), Emission_Strength=9)
        for m in (V("SIGNAL_pole", "MAT_walk", (.30, .30, .29), .5, False), V("SIGNAL_body", "MAT_walk", (.20, .205, .20), .5, False), V("SIGNAL_off", "MAT_walk", (.02, .015, .012), .3, False), em): me.materials.append(m)
        me.polygons.foreach_set("material_index", mi)
        P = np.array([o.location[:2] for o in old]); inb = (P[:, 0] > BOX[0]) & (P[:, 0] < BOX[1]) & (P[:, 1] > BOX[2]) & (P[:, 1] < BOX[3]); bad = np.zeros(len(old), bool); bad[inb] = self.covered(P[inb], grow=.05)
        for o, x in zip(old, bad):
            o.data = me; o.hide_render = bool(x)                       # 車道の真ん中に立ってしまう物は出さない
        self.n["signals"] = (len(old), int(bad.sum()))

    def lampheads(self):
        """四角く大きすぎた街灯の灯りを、寄るにつれて薄いLED灯具の大きさへ。"""
        o = bpy.data.objects["LAMP_head"]; co = np.array([v.co[:] for v in o.data.vertices]).reshape(-1, 8, 3); c = co.mean(1, keepdims=True); big = np.ptp(co[:, :, 0], axis=1) > .7
        k = np.where(big[:, None], [[.62, .62, .28]], [[.75, .75, .5]])[:, None]; new = c + (co - c) * k; new[:, :, 2] -= (.12 * big)[:, None]
        poles = [p for p in bpy.data.objects if p.type == 'MESH' and "DT_Light_Pole.001" in p.data.name]; base = c[:, 0, :2].copy(); assert len(poles) == big.sum(), (len(poles), big.sum())
        me = poles[0].data; X = np.median([v.co.x for v in me.vertices if v.co.z < .4])
        for i, p in zip(np.nonzero(big)[0], poles): a = p.rotation_euler.z; base[i] = p.location.x + math.cos(a) * X * p.scale.x, p.location.y + math.sin(a) * X * p.scale.x
        inb = (base[:, 0] > BOX[0]) & (base[:, 0] < BOX[1]) & (base[:, 1] > BOX[2]) & (base[:, 1] < BOX[3]); bad = np.zeros(len(base), bool); bad[inb] = self.covered(base[inb], grow=.05); self.gone = bad.copy()
        hit = big & (np.hypot(*(base - (40.2, -290.2)).T) < 3); assert hit.sum() == 1, hit.sum(); bad |= hit           # 669コマ目でカメラが柱をすり抜け、画面を覆う1本。車に当たる光は残す
        new[bad] = c[bad]                                              # 車道の中に立つ街灯は、灯りを縮めて消す
        for i, p in zip(np.nonzero(big)[0], poles): p.hide_render = bool(bad[i])
        lp = bpy.data.objects["LAMP_post"]; pv = np.array([v.co[:] for v in lp.data.vertices]).reshape(-1, 8, 3); b2 = bad[~big]; assert len(pv) == len(b2); pv[b2] = pv[b2].mean(1, keepdims=True); lp.data.vertices.foreach_set("co", pv.astype(np.float32).ravel()); lp.data.update()
        self.n["lamps off road"] = int(bad.sum())
        o.shape_key_add(name="Basis"); s = o.shape_key_add(name="LED"); s.data.foreach_set("co", new.astype(np.float32).ravel()); self.led = s

    # ---- 車 ----
    def carlook(self):
        rnd = random.Random(21); mats = bpy.data.materials
        for m in mats:
            n = m.name
            if n.startswith("CAR_") and n[4:] in ("white", "black", "silver", "navy"): setin(m, Roughness=.34, Metallic=.65 if n[4:] == "silver" else .25 if n[4:] == "navy" else 0, Coat_Weight=1, Coat_Roughness=.04)
            elif n.startswith("WindowsGLass"): setin(m, Base_Color=(.006, .007, .008, 1), Roughness=.03, Transmission_Weight=0, Specular_IOR_Level=.8)
            elif n.startswith(("Crome", "Mirror")): setin(m, Transmission_Weight=0, Metallic=1, Roughness=.12, Base_Color=(.42, .42, .43, 1))
            elif n.startswith("LightGlass"): setin(m, Base_Color=(.05, .05, .055, 1), Roughness=.05)
            elif n.startswith("BrakeGlass"): setin(m, Base_Color=(.16, .004, .003, 1), Roughness=.08)
            elif n.startswith("tire-low"): setin(m, Base_Color=(.012, .012, .012, 1), Roughness=.85)
        extra = []
        for n, c in (("red", (.16, .008, .008)), ("blue", (.012, .05, .17)), ("beige", (.30, .25, .17))): m = mats["CAR_black"].copy(); m.name = "CAR_" + n; setin(m, Base_Color=(*c, 1), Metallic=.35); extra.append(m)

        def glow(name, src, color, power): m = mats[src].copy(); m.name = name; b = bsdf(m); k = next(n for n in m.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[0].is_linked and n.inputs[0].default_value > 5); k.inputs[0].default_value = power; b.inputs["Emission Color"].default_value = (*color, 1); return m
        lens, led, cab = glow("CAR_lens", "CAR_head", (1, .93, .82), 3.2), glow("CAR_led", "CAR_head", (1, .95, .88), 95), glow("CAR_cab", "CAR_head", (1, .62, .22), 2.2)
        sh = bpy.data.materials.new("CAR_shadow"); sh.use_nodes = True; N, L = sh.node_tree.nodes, sh.node_tree.links; N.clear()     # 車の下の影
        uv, ln, r, mu, t, e, x, o = (N.new(k) for k in ("ShaderNodeUVMap", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
        uv.uv_map = "UVMap"; ln.operation = 'LENGTH'; r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .62, 1.0, .88, 0; r.interpolation_type = 'SMOOTHSTEP'
        e.inputs[0].default_value = (0, 0, 0, 1); mu.operation = 'MULTIPLY'; L.new(uv.outputs[0], ln.inputs[0]); L.new(ln.outputs["Value"], r.inputs[0]); L.new(r.outputs[0], mu.inputs[0]); L.new(self.detail(sh), mu.inputs[1]); L.new(mu.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0])
        kit, var = {}, {}

        def lights(src, taxi):
            v0 = np.array([v.co[:] for v in src.vertices]); a, b = v0[:, 0].min(), v0[:, 0].max(); top = v0[v0[:, 2] > v0[:, 2].max() - .06]; V, F, M, U = [], [], [], []
            idx = {k: {i for i, m in enumerate(src.materials) if m and m.name.startswith(k)} for k in ("LightGlass", "BrakeGlass")}

            def add(pts, m, uv_=None): n = len(V); V.extend([tuple(p) for p in pts]); F.append(tuple(range(n, n + len(pts)))); M.append(m); U.extend(uv_ or [(0, 0)] * len(pts))
            spots = {-1: [], 1: []}
            for p in src.polygons:
                c = p.center
                if p.material_index in idx["LightGlass"] and c.x < a + .85 and abs(c.y) > .42 and c.z > .5: k = 0; spots[1 if c.y > 0 else -1].append((c.copy(), p.area))
                elif p.material_index in idx["BrakeGlass"] and c.x > b - .8 and p.normal.x > -.3: k = 1
                else: continue
                add([src.vertices[i].co + p.normal * .006 for i in p.vertices], k)
            tree = BVHTree.FromPolygons([tuple(p) for p in v0], [p.vertices[:] for p in src.polygons])
            for sd, L_ in spots.items():
                if not L_: y, z = sd * .62, .68
                else: A = sum(w for _, w in L_); y, z = sum(c.y * w for c, w in L_) / A, sum(c.z * w for c, w in L_) / A
                for dy in (-.075, .075):
                    h = tree.ray_cast(Vector((a - 1, y + dy, z)), Vector((1, 0, 0)))[0]; X = (h.x if h else a) - .012
                    add([(X, y + dy + .05 * math.cos(t_), z + .042 * math.sin(t_)) for t_ in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 2)
            n = 8; X, Y = (b - a) / 2 + .35, 1.28; cx = (a + b) / 2                                  # 影: 角を丸めた四角
            g = np.linspace(-1, 1, n + 1); 
            for i in range(n):
                for j in range(n):
                    q = [(g[i], g[j]), (g[i + 1], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j + 1])]; f = lambda s: (abs(s[0]) ** 5 + abs(s[1]) ** 3) ** .25
                    add([(cx + s[0] * X, s[1] * Y, .035) for s in q], 3, [(f(s), 0) for s in q])
            if taxi:
                x, z = float(np.median(top[:, 0])), float(top[:, 2].max()); c = [(x + i * .09, j * .21, z + k_) for k_ in (-.02, .15) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)): add([c[i] for i in f], 4)
            me = bpy.data.meshes.new("CAR_kit"); me.from_pydata(V, [], F); u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", np.array(U, np.float32).ravel())
            for m in (lens, mats["CAR_tail"], led, sh, cab): me.materials.append(m)
            me.polygons.foreach_set("material_index", M); return me
        taxis = 0
        for o1, o2, *_ in self.move.cars:
            src = o1.data; sedan = "Nissan" not in src.name; taxi = sedan and (("navy" in src.name and rnd.random() < .75) or ("black" in src.name and rnd.random() < .12)); taxis += taxi
            key = (src.name[:10], taxi)
            if key not in kit: kit[key] = lights(src, taxi)
            o2.data = kit[key]
            if not taxi and rnd.random() < .11:
                c = rnd.choice(extra); k = (src.name[:10], c.name)
                if k not in var: me = src.copy(); me.materials[next(i for i, m in enumerate(me.materials) if m and m.name in ("CAR_white", "CAR_black", "CAR_silver", "CAR_navy"))] = c; var[k] = me
                o1.data = var[k]
        self.n["taxis"] = taxis

    def headlights(self, n=28):
        """カメラに近い車だけ、前照灯で本当に路面を照らす。遠い車から順に暗くするので、急に消えたりしない。"""
        self.beams = []
        for i in range(n):
            d = bpy.data.lights.new("CAR_beam", 'SPOT'); d.color, d.spot_size, d.spot_blend, d.shadow_soft_size, d.use_shadow = (1, .90, .76), math.radians(74), 1, .25, False; d.specular_factor = .4
            o = bpy.data.objects.new("CAR_beam", d); o.rotation_mode = 'XYZ'; bpy.context.scene.collection.objects.link(o); self.beams.append(o)
        # 街灯の光を車体にも当てる（路面の光だまりは地図に焼いてあるので、車と小物だけを照らす）
        co = np.array([v.co[:] for v in bpy.data.objects["LAMP_head"].data.vertices]).reshape(-1, 8, 3); c, big = co.mean(1), np.ptp(co[:, :, 0], axis=1) > .7; self.posts = c[big & ~self.gone]; self.tops = []
        rc = bpy.data.collections.new("LAMPLIT")
        for o1, *_ in self.move.cars: rc.objects.link(o1)
        for i in range(20):
            d = bpy.data.lights.new("LAMP_real", 'SPOT'); d.color, d.spot_size, d.spot_blend, d.shadow_soft_size, d.use_shadow = (1, .70, .42), math.radians(150), .6, .3, False
            o = bpy.data.objects.new("LAMP_real", d); bpy.context.scene.collection.objects.link(o); o.light_linking.receiver_collection = rc; self.tops.append(o)

    def near(self, P, eye, look, n, far):
        d = np.hypot(P[:, 0] - eye[0], P[:, 1] - eye[1]); v = (P[:, 0] - eye[0]) * look[0] + (P[:, 1] - eye[1]) * look[1]; d = np.where(v < -14, 1e9, d); i = np.argsort(d)[:n + 1]
        lim = min(far, d[i[-1]]) if len(i) > n else far; return [(j, float(np.clip((lim - d[j]) / 25, 0, 1))) for j in i[:n]]

    def update(self, f):
        a, b = FADE; k = 1.0 if f < self.cut else min(1, max(0, (f - a) / (b - a))); k = k * k * (3 - 2 * k); self.val.outputs[0].default_value = k; self.led.value = k
        sc = bpy.context.scene; m = sc.camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world; eye = m.translation; look = -np.array(m.col[2][:2]); look /= np.hypot(*look) + 1e-9
        live = [c for c in self.move.cars if not c[0].hide_render]; P = np.array([c[0].location[:2] for c in live]) if live else np.zeros((0, 2)); on = eye.z < 95 and k > 0
        for o in self.beams + self.tops: o.hide_render = True
        if not on or not live: return
        h = k * min(1, max(0, (95 - eye.z) / 40))
        for o, (j, g) in zip(self.beams, self.near(P, eye, look, len(self.beams), 150)):
            if g <= 0: continue
            c = live[j][0]; r = c.rotation_euler.z; u = (-math.cos(r), -math.sin(r)); o.location = (c.location.x + u[0] * 2.25, c.location.y + u[1] * 2.25, c.location.z + .72)
            o.rotation_euler = (math.radians(90 - 7), 0, math.atan2(u[1], u[0]) - math.pi / 2); o.data.energy = 700 * g * h; o.hide_render = False
        for o, (j, g) in zip(self.tops, self.near(self.posts, eye, look, len(self.tops), 130)):
            if g > 0: o.location = self.posts[j] - np.array([0, 0, .4]); o.data.energy = 1500 * g * h; o.hide_render = False
