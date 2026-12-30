"""街を動かす: 車を実在の道路の道なりに走らせ、高いビルの航空障害灯をゆっくり点滅させる。

車の台数・位置・速さは実際の交通ではない。遠くからでも動きが分かるよう、実際より速め（タイムラプス風）にしている。
"""
import math, random

import bpy
import numpy as np
from mathutils import Vector

import build, city, props

SPEED, STEP = .80, 3.0                                  # 1コマに進む距離(m) / 道順の刻み(m)
DOWN = Vector((0, 0, -1))


class Traffic:
    def __init__(self, start, end, cut):
        """start コマから走り出す。冒頭(cutより前)は最後のコマの続きなので、繰り返し再生でも途切れない。"""
        self.start, self.end, self.cut = start, end, cut
        need = self.clock(cut - 1) * SPEED * 1.25 + 30
        ways, ends = [], {}
        for k, t, raw in props.ways():
            P = city.resample(raw, STEP)
            if len(P) < 3: continue
            i = len(ways); ways.append((P, t.get("oneway") == "yes", k))
            for j, q in enumerate(P): ends.setdefault((round(q[0]), round(q[1])), []).append((i, j))
        road = [o for o in bpy.data.objects if o.name.startswith("ROAD_asphalt")]; bvh = build.bvh_of(road); rnd = random.Random(9)
        self.cars, self.stuck = [], []                      # stuck = 道の続きがなく走れない車。残すと交差点で他の車と重なるので、街が動き出したら外す
        for o1, o2, P, i, off, fwd, w in props.CARS:
            Q = P[i:] if fwd else P[i::-1]; path = list(Q) if len(Q) > 1 else [P[i], (P[i][0] + .01, P[i][1])]; L = (len(path) - 1) * 4; used = set(); ok = True
            while L < need:                               # 道の終わりに来たら、一番まっすぐな続きの道へ
                e = path[-1]; b = path[max(0, len(path) - 3)]; h = math.atan2(e[1] - b[1], e[0] - b[0]); best = None
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for (wi, j) in ends.get((round(e[0]) + dx, round(e[1]) + dy), ()):
                            W, one, k = ways[wi]
                            for sg in ((1,) if one else (1, -1)):
                                j2 = j + sg * 3
                                if not 0 <= j2 < len(W): j2 = len(W) - 1 if sg > 0 else 0
                                if abs(j2 - j) < 1 or (wi, sg) in used: continue
                                a = abs((math.atan2(W[j2][1] - W[j][1], W[j2][0] - W[j][0]) - h + math.pi) % (2 * math.pi) - math.pi)
                                if a < 1.25 and (best is None or a < best[0]): best = (a, wi, j, sg)
                if not best: ok = False; break
                _, wi, j, sg = best; used.add((wi, sg)); W = ways[wi][0]; add = W[j + 1:] if sg > 0 else W[:j][::-1]
                path += add; L += len(add) * STEP
            p = np.array(path); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; keep = np.r_[True, np.diff(d) > .02]; p, d = p[keep], d[keep]
            g = np.arange(0, min(d[-1], need), STEP)
            if len(g) < 3: self.stuck.append((o1, o2)); continue
            p = np.column_stack([np.interp(g, d, p[:, c]) for c in (0, 1)])
            m = np.ones(5) / 5; q = np.column_stack([np.convolve(np.pad(p[:, c], 2, mode="edge"), m, "valid") for c in (0, 1)]); q[0] = p[0]     # 曲がり角を丸める
            tan = np.gradient(q, axis=0); tan /= np.maximum(np.hypot(*tan.T), 1e-6)[:, None]; side = off if fwd else -off
            x = q[:, 0] - tan[:, 1] * side; y = q[:, 1] + tan[:, 0] * side; z = np.empty(len(x)); cur = o1.location.z
            for n_ in range(len(x)):                      # 道路の面に沿わせる。高架へは飛び上がらない
                hit = bvh.ray_cast(Vector((x[n_], y[n_], cur + 2.2)), DOWN, 9)[0]; cur = hit.z + .02 if hit else cur; z[n_] = cur
            z = np.convolve(np.pad(z, 2, mode="edge"), m, "valid"); ang = np.unwrap(np.arctan2(tan[:, 1], tan[:, 0]))
            self.cars.append((o1, o2, g, x, y, z, ang, 1.0 if w > 12 else .8, ok))
        self.thin(); self.beacons()
        t = bpy.data.materials["CAR_tail"].node_tree; self.tail = next(n.inputs[0] for n in t.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[0].is_linked and abs(n.inputs[0].default_value - 11) < .01)

    def thin(self, x0=-60, x1=160, y0=-430, y1=-45):
        """カメラが通る道の近くで、他の車と重なる車を外す（外すのは、飛び込みで画面が大きく動く間）。"""
        self.off = set(); rec = []
        for f in range(self.start + 40, self.start + 215, 2):
            s = self.clock(f) * SPEED; near = []
            for i, (o1, o2, g, x, y, z, ang, k, ok) in enumerate(self.cars):
                if s * k <= g[-1]:
                    p = (float(np.interp(s * k, g, x)), float(np.interp(s * k, g, y)))
                    if x0 < p[0] < x1 and y0 < p[1] < y1: near.append((i, *p, float(np.interp(s * k, g, ang))))
            rec.append(near)
        while True:
            hit = {}
            for near in rec:
                L = [q for q in near if q[0] not in self.off]
                for a in range(len(L)):
                    for b in range(a):
                        dx, dy, h = L[a][1] - L[b][1], L[a][2] - L[b][2], L[b][3]
                        if abs(dx) > 15 or abs(dy) > 15: continue
                        along, side = abs(dx * math.cos(h) + dy * math.sin(h)), abs(dy * math.cos(h) - dx * math.sin(h))
                        if (math.hypot(dx, dy) < 15) if abs(math.sin(L[a][3] - h)) > .3 else (along < 6.4 and side < 1.9):
                            for q in (L[a][0], L[b][0]): hit[q] = hit.get(q, 0) + 1
            if not hit: break
            self.off.add(max(hit, key=hit.get))

    def clock(self, f):
        """走り出してからの時間（コマ）。はじめの24コマで、なめらかに動き出す。"""
        t = (f + self.end) - self.start if f < self.cut else max(0, f - self.start)
        return t * t / 48 if t < 24 else t - 12

    def beacons(self):
        solid = [o for o in bpy.data.objects if o.name.startswith(("BLD2_", "BLD1_"))]; tops = []
        for o in solid:
            for v in o.data.vertices:
                if v.co.z > 78: tops.append((v.co.z, v.co.x, v.co.y))
        tops.sort(reverse=True); pick = []
        for z, x, y in tops:
            if all(math.hypot(x - a, y - b) > 22 for _, a, b in pick): pick.append((z, x, y))
        pick = pick[:70] + [(332.5, *city.TOWER_XY)]
        V, F = [], []
        for z, x, y in pick:
            n = len(V); V += [(x + a, y + b, z + .4 + c) for c in (0, 1.5 if z != 332.5 else .8) for a, b in (((-.75, -.75), (.75, -.75), (.75, .75), (-.75, .75)) if z != 332.5 else ((-.34, -.34), (.34, -.34), (.34, .34), (-.34, .34)))]
            F += [(n + a, n + (a + 1) % 4, n + 4 + (a + 1) % 4, n + 4 + a) for a in range(4)] + [(n + 4, n + 5, n + 6, n + 7)]
        me = bpy.data.meshes.new("BEACONS"); me.from_pydata(V, [], F); m = bpy.data.materials.new("BEACON"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        self.em, o = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial"); self.em.inputs[0].default_value = (1, .02, .01, 1); L.new(self.em.outputs[0], o.inputs[0]); me.materials.append(m)
        self.red = bpy.data.objects.new("BEACONS", me); self.red.visible_shadow = False; bpy.context.scene.collection.objects.link(self.red); self.n_red = len(pick)

    def update(self, f):
        t = self.clock(f); u = (f + self.end) if f < self.cut else f
        self.tail.default_value = 11 - 8.2 * min(1, max(0, (u - self.start) / 24))        # 尾灯は白く飛ばないよう、赤が残る明るさへ
        for i, (o1, o2, g, x, y, z, ang, k, ok) in enumerate(self.cars):
            s = t * SPEED * k; gone = bool(s > g[-1]) or (i in self.off and u > self.start + 36); o1.hide_render = o2.hide_render = gone
            if gone: continue
            loc = (np.interp(s, g, x), np.interp(s, g, y), np.interp(s, g, z)); r = np.interp(s, g, ang) + math.pi
            for o in (o1, o2): o.location = loc; o.rotation_euler.z = r
        for q in self.stuck: q[0].hide_render = q[1].hide_render = u > self.start + 36
        on = f < self.cut or f > self.start; self.red.hide_render = not on
        self.em.inputs[1].default_value = 9 * (.08 + .92 * (.5 - .5 * math.cos(2 * math.pi * u / 36)) ** 2) * min(1, max(0, (u - self.start) / 24))
