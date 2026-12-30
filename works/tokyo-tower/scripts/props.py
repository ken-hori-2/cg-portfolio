"""DTGの小物（車・木・街灯・信号・屋上設備）を、実在の道路・緑地・屋上に置く。配置は乱数で、実際の車や設備の位置ではない。"""
import math, os, random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import city, tower

LIB = os.path.join(os.path.dirname(city.DATA), "assets", "dtg", "props.blend")
DOWN = Vector((0, 0, -1))
CARS = []                                              # 置いた車の記録（traffic.py が走らせる時に使う）
MAJOR = {"trunk", "primary", "secondary", "tertiary", "trunk_link", "primary_link", "secondary_link"}
DRIVE = MAJOR | {"motorway", "motorway_link", "residential", "unclassified"}


def available():
    return os.path.exists(LIB)


def load():
    with bpy.data.libraries.load(LIB, link=False) as (a, b):
        b.collections = list(a.collections)
    m = {}
    for c in b.collections:
        for o in list(c.objects):
            m[o.name.split("_", 2)[2]] = o.data
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    return m


def put(coll, me, loc, rot=0, scale=1):
    o = bpy.data.objects.new(me.name, me)
    o.location, o.rotation_euler.z, o.scale = loc, rot, (scale,) * 3
    coll.objects.link(o)
    return o


def car_variants(M):
    """塗装(CarPaint)を東京で多い白・黒・銀・濃紺に替え、前照灯と尾灯を付ける。"""
    paints = [tower.material(f"CAR_{n}", c, rough=.28, metal=.2) for n, c in
              (("white", (.75, .75, .74)), ("black", (.012, .012, .014)), ("silver", (.36, .37, .38)), ("navy", (.012, .018, .06)))]
    head = tower.material("CAR_head", (1, 1, 1), glow=(1, .88, .68), strength=26)
    tail = tower.material("CAR_tail", (.3, 0, 0), glow=(1, .03, .01), strength=11)
    out = []
    for n in ("Toyota_Corolla", "Nissan_Z_2023_OBJ", "S-Class_OBJ", "Skoda_Octavia_2020_OBJ", "Volkswagen Jetta"):
        src = M[n]
        body = next(i for i, m in enumerate(src.materials) if m and m.name.startswith("CarPaint"))
        x0, x1 = min(v.co.x for v in src.vertices), max(v.co.x for v in src.vertices)
        for paint in paints:
            me = src.copy(); me.materials[body] = paint; me.name = f"CAR_{n[:6]}_{paint.name[4:]}"
            out.append(me)
        lamps = bpy.data.meshes.new("CAR_lights_" + n[:6]); v, f = [], []
        for x, s in ((x0 - .02, 1), (x1 + .02, -1)):
            for y in (-.68, .68):
                k = len(v)
                v += [(x, y - .19, .60), (x, y + .19, .60), (x, y + .19, .76), (x, y - .19, .76)]
                f.append((k, k + 1, k + 2, k + 3))
        lamps.from_pydata(v, [], f); lamps.materials.append(head); lamps.materials.append(tail)
        lamps.polygons.foreach_set("material_index", [0, 0, 1, 1])
        for me in out[-4:]: me["lights"] = lamps.name
    return out


def ways():
    for e in city.osm("roads"):
        t = e.get("tags", {}); k = t.get("highway")
        if k in DRIVE and t.get("tunnel") != "yes" and not str(t.get("layer", "0")).startswith("-") and t.get("bridge") in (None, "no"):
            yield k, t, [city.to_xy(p["lon"], p["lat"]) for p in e["geometry"]]


def cars(M, road_bvh, solid, coll, seed=5):
    rnd, var, spots, n = random.Random(seed), car_variants(M), {}, 0
    for k, t, raw in ways():
        P = [q for q in city.resample(raw, 4) if math.hypot(*q) < 930]
        if len(P) < 4: continue
        w = city.ROAD_W[k]; one = t.get("oneway") == "yes"
        if one and k in ("trunk", "primary", "secondary"): w *= .55
        if t.get("lanes", "").isdigit(): w = max(w * .6, int(t["lanes"]) * 3.2 + 1)
        if w < 5.5: continue
        lanes = max(1, int((w - 1) / 3.2)) if one or w > 9 else 2
        busy = 26 if k in MAJOR else 95                     # 平均車間(m)
        for ln in range(lanes):
            off = (ln - (lanes - 1) / 2) * (w - 1) / lanes      # 進行方向の左が正
            fwd = one or off > 0                              # 左側通行
            s = rnd.uniform(0, busy)
            while s < (len(P) - 2) * 4:
                i = int(s / 4) + 1
                a, b = P[i - 1], P[min(i + 1, len(P) - 1)]
                d = math.dist(a, b)
                s += rnd.uniform(.35, 1.75) * busy + 6
                if d < .5: continue
                dx, dy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
                x, y = P[i][0] - dy * off, P[i][1] + dx * off
                cell = (round(x / 5), round(y / 5))
                if any((cell[0] + u, cell[1] + v) in spots for u in (-1, 0, 1) for v in (-1, 0, 1)): continue
                h = road_bvh.ray_cast(Vector((x, y, 60)), DOWN)[0]
                if not h or (solid.ray_cast(Vector((x, y, 400)), DOWN)[0] or h).z > h.z + .8: continue
                spots[cell] = 1
                me = rnd.choices(var, weights=[(5, 4, 3, 1)[j % 4] for j in range(len(var))])[0]
                r = math.atan2(dy, dx) + (math.pi if fwd else 0)    # モデルの前は -X
                o1 = put(coll, me, (x, y, h.z + .02), r); o2 = put(coll, bpy.data.meshes[me["lights"]], (x, y, h.z + .02), r); n += 1
                CARS.append((o1, o2, P, i, off, fwd, w))
    return n


def signals(M, ter, coll):
    use = {}
    for k, t, P in ways():
        if k not in MAJOR: continue
        for i, q in enumerate(P):
            nb = [P[j] for j in (i - 1, i + 1) if 0 <= j < len(P)]
            use.setdefault((round(q[0], 1), round(q[1], 1)), []).extend((b, city.ROAD_W[k]) for b in nb)
    done, n = [], 0
    for q, nb in use.items():
        if len(nb) < 3 or math.hypot(*q) > 900 or any(math.dist(q, p) < 32 for p in done): continue
        done.append(q)
        for (b, w) in nb[:4]:
            d = math.dist(q, b)
            if d < .5: continue
            dx, dy = (b[0] - q[0]) / d, (b[1] - q[1]) / d       # 交差点へ入る車から見た左手前の角に立てる
            r = w / 2 + 1.2
            x, y = q[0] + dx * (r + 3) + dy * r, q[1] + dy * (r + 3) - dx * r
            put(coll, M["Traffic light big.001"], (x, y, ter.at(x, y)), math.atan2(dy, dx) + math.pi / 2); n += 1
    return n


def lamps(M, L, coll):
    me = M["DT_Light_Pole.001"]
    lo = min(v.co.x for v in me.vertices); post = np.median([v.co.x for v in me.vertices if v.co.z < .4])
    n = 0
    for x, y, z, big, ix, iy in L:
        if not big: continue
        s = 9 / 6; r = math.atan2(iy, ix) + math.pi               # 腕(-X)を車道側へ
        put(coll, me, (x - math.cos(r) * post * s, y - math.sin(r) * post * s, z - .3), r, s); n += 1
    return n, (post - lo) * 9 / 6 - .35


def roofs(M, solid, ter, coll, seed=11, tries=42000):
    rnd, n, used = random.Random(seed), 0, set()
    kinds = [("DT_Solar panel.000", .30, 1.6), ("roof_element.003", .22, 2.8), ("RoofDoor towers", .28, 2.4), ("Tv_antenna", .20, 1.0)]
    for _ in range(tries):
        a, q = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.random()) * 850
        x, y = q * math.cos(a), q * math.sin(a)
        if math.hypot(x - city.TOWER_XY[0], y - city.TOWER_XY[1]) < 70 or (round(x / 9), round(y / 9)) in used: continue
        hit, nor, _, _ = solid.ray_cast(Vector((x, y, 500)), DOWN)
        if not hit or abs(nor.z) < .985: continue
        up = hit.z - ter.at(x, y)
        if up < 9: continue
        name, _, need = rnd.choices(kinds, weights=[k[1] for k in kinds])[0]
        ok = all((h := solid.ray_cast(Vector((x + u * need, y + v * need, 500)), DOWN)[0]) and abs(h.z - hit.z) < .15 for u in (-1, 1) for v in (-1, 1))
        if not ok: continue
        used.add((round(x / 9), round(y / 9)))
        if name == "DT_Solar panel.000":                        # 南向きに並べる
            for i in range(3):
                put(coll, M[name], (x + (i - 1) * 1.35, y, hit.z), 0, 1); n += 1
        else:
            put(coll, M[name], (x, y, hit.z - .05), rnd.choice((0, 1, 2, 3)) * math.pi / 2 + .6, rnd.uniform(.75, 1)); n += 1
    return n


def thin(src, keep, grow, tint, name, seed=3):
    """葉のカードを間引いて、残りを大きくする。葉の反射を消して緑に寄せる。"""
    rng = np.random.default_rng(seed)
    bm = bmesh.new(); bm.from_mesh(src); bm.verts.ensure_lookup_table()
    leaf = max(range(len(src.materials)), key=lambda i: sum(f.calc_area() for f in bm.faces if f.material_index == i))
    seen, drop = set(), []
    for v in bm.verts:
        if v.index in seen or not v.link_faces or v.link_faces[0].material_index != leaf: continue
        isl, st = [], [v]; seen.add(v.index)
        while st:
            q = st.pop(); isl.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen: seen.add(w.index); st.append(w)
        if rng.random() > keep: drop += isl; continue
        c = sum((q.co for q in isl), Vector()) / len(isl)
        for q in isl: q.co = c + (q.co - c) * grow
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    # 幹と枝は遠くからほぼ見えないので、別に取り出して強く減らす
    wood = bm.copy()
    bmesh.ops.delete(wood, geom=[f for f in wood.faces if f.material_index == leaf], context='FACES')
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != leaf], context='FACES')
    if len(bm.faces) > 900:
        ratio = 900 / len(bm.faces)                     # それでも多ければ、葉をさらに等間隔で間引く
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if rng.random() > ratio], context='FACES')
    done, isl = set(), []                               # 小枝(離れた部品)は捨て、太い順に残す
    for f in wood.faces:
        if f in done: continue
        part, st = [], [f]; done.add(f)
        while st:
            q = st.pop(); part.append(q)
            for v in q.verts:
                for g in v.link_faces:
                    if g not in done: done.add(g); st.append(g)
        isl.append(part)
    isl.sort(key=lambda t: -sum(f.calc_area() for f in t))
    bmesh.ops.delete(wood, geom=[f for t in isl[25:] for f in t], context='FACES')
    tmp = src.copy(); wood.to_mesh(tmp); wood.free()
    o = bpy.data.objects.new("tmp", tmp); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new("d", 'DECIMATE'); d.ratio = min(1, 700 / max(1, len(tmp.polygons)))
    dg = bpy.context.evaluated_depsgraph_get(); low = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(o); bm.from_mesh(low)
    me = src.copy(); me.name = name; bm.to_mesh(me); bm.free()
    m = src.materials[leaf].copy(); m.name = "LEAF_" + name; me.materials[leaf] = m
    N, L = m.node_tree.nodes, m.node_tree.links
    p = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    for k, v in (("Roughness", .95), ("Specular IOR Level", 0), ("Metallic", 0), ("Normal", None)):
        for l in list(p.inputs[k].links): L.remove(l)
        if v is not None: p.inputs[k].default_value = v
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'; mix.inputs[0].default_value = .85
    src_col = p.inputs["Base Color"].links[0].from_socket
    L.new(src_col, mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1); L.new(mix.outputs[2], p.inputs["Base Color"])
    print("tree", name, len(src.polygons), "->", len(me.polygons), flush=True)
    return me


def tree_meshes(M):
    """東京の緑地に多い広葉樹を中心に、少しだけ色づいた木を混ぜる。(メッシュ, 重み, 基準の倍率)"""
    a = M["tree _07.003"]
    return [(thin(a, .22, 2.1, (.018, .042, .006), "broad_a", 3), .5, 1.45), (thin(a, .22, 2.1, (.030, .052, .008), "broad_b", 4), .38, 1.3),
            (thin(M["DT_New Trees"], .3, 1.8, (.11, .040, .006), "autumn", 5), .12, 1.05)]
