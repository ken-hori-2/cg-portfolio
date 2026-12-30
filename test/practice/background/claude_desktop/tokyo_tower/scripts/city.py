"""東京タワー周辺の実在の街を組み立てる。原点=塔の中心(OSM)、X=東、Y=北、Z=塔の地面からの高さ、単位m。

建物・樹木: 国土交通省 PLATEAU 港区2025 / 地形: 国土地理院 DEM5A / 道路・緑地: (c) OpenStreetMap contributors (ODbL)
"""
import glob, json, math, os, random, re, struct, sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LA0, LO0 = 35.65858, 139.74543
TOWER_XY, TOWER_ROT = (1.4, 1.2), math.radians(56.0)
GEOID = 36.7            # 東京付近のジオイド高（楕円体高 -> 標高）
RADIUS = 1000.0
A, E2 = 6378137.0, 0.00669437999014


def ecef(lat, lon, h):
    la, lo = math.radians(lat), math.radians(lon)
    n = A / math.sqrt(1 - E2 * math.sin(la) ** 2)
    return np.array([(n + h) * math.cos(la) * math.cos(lo), (n + h) * math.cos(la) * math.sin(lo), (n * (1 - E2) + h) * math.sin(la)])


_o = ecef(LA0, LO0, 0)
_x = ecef(LA0, LO0 + 1e-4, 0) - ecef(LA0, LO0 - 1e-4, 0)
_y = ecef(LA0 + 1e-4, LO0, 0) - ecef(LA0 - 1e-4, LO0, 0)
MX, MY = np.linalg.norm(_x) / 2e-4, np.linalg.norm(_y) / 2e-4      # 1度あたりのm


def to_xy(lon, lat):
    return (lon - LO0) * MX, (lat - LA0) * MY


class Terrain:
    Z = 15

    def __init__(self):
        self.t = {}
        for f in glob.glob(DATA + "/dem/*.txt"):
            _, x, y = map(int, os.path.basename(f)[:-4].split("_"))
            rows = [[float(v) if v not in ("e", "") else np.nan for v in l.split(",")] for l in open(f).read().split()]
            self.t[x, y] = np.array(rows)
        self.miss = float(np.nanmedian(np.concatenate([a.ravel() for a in self.t.values()])))
        for a in self.t.values():                       # 欠測（水面など）は行方向に埋める
            for r in a:
                ok = ~np.isnan(r)
                r[~ok] = np.interp(np.flatnonzero(~ok), np.flatnonzero(ok), r[ok]) if ok.any() else self.miss
        self.z0 = 0.0
        self.z0 = self.at(0, 0)

    def px(self, gx, gy):
        a = self.t.get((gx // 256, gy // 256))
        return self.miss if a is None else a[gy % 256, gx % 256]

    def at(self, x, y):
        lon, lat = LO0 + x / MX, LA0 + y / MY
        n = 256 * 2 ** self.Z
        fx = (lon + 180) / 360 * n - .5
        fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n - .5
        i, j = math.floor(fx), math.floor(fy)
        u, v = fx - i, fy - j
        return ((self.px(i, j) * (1 - u) + self.px(i + 1, j) * u) * (1 - v) + (self.px(i, j + 1) * (1 - u) + self.px(i + 1, j + 1) * u) * v) - self.z0


def new_mesh(name, v, f, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ground(ter, mat, coll, step=8.0):
    n = int(RADIUS * 1.15 // step)
    v = [(i * step, j * step, ter.at(i * step, j * step)) for j in range(-n, n + 1) for i in range(-n, n + 1)]
    w = 2 * n + 1
    f = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(w - 1) for i in range(w - 1)]
    ob = new_mesh("GEO_terrain", v, f, mat, coll)
    ob.data.shade_smooth()
    return ob


# ---- PLATEAU 3D Tiles ----
def read_b3dm(path):
    """glTFインポータが読めるGLBと、RTCの中心座標(ECEF)、建物ごとの属性を返す。"""
    b = open(path, "rb").read()
    _, _, fj, fb, bj, bb = struct.unpack("<IIIIII", b[4:28])
    ft = json.loads(b[28:28 + fj] or b"{}")
    p = 28 + fj + fb
    batch = json.loads(b[p:p + bj]) if bj else {}
    g = b[p + bj + bb:]
    n = struct.unpack("<I", g[12:16])[0]
    j = json.loads(g[20:20 + n])
    c = np.array(j.get("extensions", {}).pop("CESIUM_RTC", {}).get("center") or ft.get("RTC_CENTER") or (0, 0, 0), float)
    for k in ("extensionsRequired", "extensionsUsed"):
        if k in j:
            j[k] = [e for e in j[k] if e != "CESIUM_RTC"]
    js = json.dumps(j).encode()
    js += b" " * (-len(js) % 4)
    rest = g[20 + n:]
    return struct.pack("<4sIIII", b"glTF", 2, 20 + len(js) + len(rest), len(js), 0x4E4F534A) + js + rest, c, batch


def enu():
    up = np.array([math.cos(math.radians(LA0)) * math.cos(math.radians(LO0)), math.cos(math.radians(LA0)) * math.sin(math.radians(LO0)), math.sin(math.radians(LA0))])
    e = _x / np.linalg.norm(_x)
    return np.array([e, np.cross(up, e), up])


def import_tiles(folder, prefix, ter, coll, tmp):
    R = enu()
    obs = []
    for path in sorted(glob.glob(f"{DATA}/{folder}/*.b3dm")):
        glb, c, batch = read_b3dm(path)
        f = os.path.join(tmp, prefix + os.path.basename(path)[:-5] + ".glb")
        open(f, "wb").write(glb)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f, merge_vertices=True)
        os.remove(f)
        t = R @ (c - _o)
        t[2] -= GEOID + ter.z0
        M = Matrix([[*map(float, R[i]), float(t[i])] for i in range(3)] + [[0, 0, 0, 1]])
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type != 'MESH':
                bpy.data.objects.remove(o)
                continue
            me = o.data
            me.transform(M @ o.matrix_world)
            o.parent, o.matrix_world = None, Matrix()
            o.name = me.name = prefix + os.path.basename(path)[:-5]
            for cc in list(o.users_collection):
                cc.objects.unlink(o)
            coll.objects.link(o)
            obs.append(o)
    return obs


# ---- OpenStreetMap ----
def osm(name):
    f = f"{DATA}/osm_{name}.json"
    if os.path.exists(f):
        return json.load(open(f))["elements"]
    d = {}                                      # 道路は4区画に分けて取得するので、揃うまでは届いた分だけ使う
    for p in glob.glob(f"{DATA}/{name}_part_*.json"):
        d.update({e["id"]: e for e in json.load(open(p))["elements"]})
    return list(d.values())


ROAD_W = {"motorway": 17, "motorway_link": 7, "trunk": 22, "primary": 20, "secondary": 16, "tertiary": 11, "trunk_link": 7, "primary_link": 7,
          "secondary_link": 7, "residential": 6, "unclassified": 6.5, "living_street": 5, "service": 4, "pedestrian": 5, "footway": 2.2, "steps": 2.2, "path": 1.8, "cycleway": 2.2}


def resample(P, step):
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def ribbon(P, zs, w, off, v, f):
    base = len(v)
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        d = math.dist(a, b) or 1
        nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
        for s in (off - w / 2, off + w / 2):
            v.append((x + nx * s, y + ny * s, zs[i]))
    f += [(base + 2 * i, base + 2 * i + 2, base + 2 * i + 3, base + 2 * i + 1)[::-1] for i in range(len(P) - 1)]


def roads(ter, mats, coll):
    asphalt, walk, line, deck, lamps = ([], []), ([], []), ([], []), ([], []), []
    for e in osm("roads"):
        t = e.get("tags", {})
        k = t.get("highway")
        if k not in ROAD_W or t.get("tunnel") == "yes" or t.get("area") == "yes" or t.get("indoor") == "yes" or str(t.get("layer", "0")).startswith("-"):
            continue
        P = [q for q in resample([to_xy(p["lon"], p["lat"]) for p in e["geometry"]], 7) if math.hypot(*q) < RADIUS]
        if len(P) < 2:
            continue
        w = ROAD_W[k]
        if t.get("oneway") == "yes" and k in ("trunk", "primary", "secondary"):
            w *= 0.55
        if t.get("lanes", "").isdigit() and k not in ("motorway",):
            w = max(w * 0.6, int(t["lanes"]) * 3.2 + 1)
        foot = k in ("footway", "steps", "path", "cycleway", "pedestrian")
        bridge = t.get("bridge") not in (None, "no")
        lift = (13.0 if k.startswith("motorway") else 5.5) if bridge else 0
        rank = {"motorway": .5, "trunk": .42, "primary": .4, "secondary": .36, "tertiary": .32}.get(k, .22 if not foot else .16)
        zs = [max(ter.at(*q), ter.at(q[0] + 3, q[1]), ter.at(q[0], q[1] + 3)) + lift + rank for q in P]
        if bridge:                                  # 高架は両端を結ぶなめらかな高さにする
            m = np.convolve(np.pad(zs, 6, mode="edge"), np.ones(13) / 13, "valid")
            zs = [float(z) for z in m]
            for off in (-w / 2, w / 2):             # 壁高欄
                for i in range(len(P) - 1):
                    a, b = P[i], P[i + 1]
                    d = math.dist(a, b) or 1
                    nx, ny = -(b[1] - a[1]) / d * off, (b[0] - a[0]) / d * off
                    n = len(deck[0])
                    deck[0].extend([(a[0] + nx, a[1] + ny, zs[i] - 1.8), (b[0] + nx, b[1] + ny, zs[i + 1] - 1.8), (b[0] + nx, b[1] + ny, zs[i + 1] + 1.1), (a[0] + nx, a[1] + ny, zs[i] + 1.1)])
                    deck[1].append((n, n + 1, n + 2, n + 3))
            ribbon(P, [z - 1.8 for z in zs], w, 0, *deck)
            for i in range(0, len(P), 5):           # 橋脚
                x, y = P[i]
                g = ter.at(x, y) - 1
                n = len(deck[0])
                deck[0].extend([(x + a, y + b, z) for z in (g, zs[i] - 1.8) for a, b in ((-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2))])
                deck[1].extend([(n + a, n + (a + 1) % 4, n + 4 + (a + 1) % 4, n + 4 + a) for a in range(4)])
        ribbon(P, zs, w, 0, *(walk if foot else asphalt))
        if not foot and w > 9:
            for i in range(0, len(P) - 1, 2):
                ribbon(P[i:i + 2], [z + .05 for z in zs[i:i + 2]], .25, 0, *line)
        if not foot and k != "service":
            for i in range(1, len(P), 5 if w > 9 else 7):
                s = 1 if (i // 5) % 2 else -1
                a, b = P[i - 1], P[i]
                d = math.dist(a, b) or 1
                lamps.append((b[0] - (b[1] - a[1]) / d * s * (w / 2 + .6), b[1] + (b[0] - a[0]) / d * s * (w / 2 + .6), zs[i], w > 9, (b[1] - a[1]) / d * s, -(b[0] - a[0]) / d * s))
    new_mesh("ROAD_asphalt", *asphalt, mats["asphalt"], coll)
    new_mesh("ROAD_walk", *walk, mats["walk"], coll)
    new_mesh("ROAD_line", *line, mats["line"], coll)
    new_mesh("ROAD_deck", *deck, mats["concrete"], coll)
    return lamps


def lamp_posts(lamps, mats, coll, arm=0):
    pv, pf, hv, hf = [], [], [], []
    def box(v, f, x, y, z0, z1, r):
        n = len(v)
        v += [(x + a * r, y + b * r, z) for z in (z0, z1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f += [(n + a, n + (a + 1) % 4, n + 4 + (a + 1) % 4, n + 4 + a) for a in range(4)] + [(n + 3, n + 2, n + 1, n), (n + 4, n + 5, n + 6, n + 7)]
    for x, y, z, big, ix, iy in lamps:
        h = 9 if big else 5
        if big and arm:                         # 柱はDTGの街灯を使い、光る部分だけを腕の先に置く
            x, y, h = x + ix * arm, y + iy * arm, 8.45
        else:
            box(pv, pf, x, y, z - .5, z + h, .09)
        box(hv, hf, x, y, z + h, z + h + .3, .42 if big else .26)
    new_mesh("LAMP_post", pv, pf, mats["concrete"], coll)
    new_mesh("LAMP_head", hv, hf, mats["lamp"], coll)


def inside(p, poly):
    x, y = p
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            r = not r
    return r


def greens():
    """樹林・公園の多角形と、OSMの単木を返す。(種類, 多角形)"""
    polys, trees = [], []
    for e in osm("green"):
        t = e.get("tags", {})
        if e["type"] == "node":
            trees.append(to_xy(e["lon"], e["lat"]))
            continue
        kind = "wood" if t.get("natural") == "wood" or t.get("landuse") == "forest" else "water" if t.get("natural") == "water" else \
            "row" if t.get("natural") == "tree_row" else "pitch" if t.get("leisure") == "pitch" else "park" if t.get("leisure") else t.get("landuse", "park")
        rings = [e["geometry"]] if e.get("geometry") else [m["geometry"] for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        for g in rings:
            P = [to_xy(p["lon"], p["lat"]) for p in g]
            if kind == "row":
                trees += resample(P, 8)
            elif len(P) > 3 and P[0] == P[-1]:
                polys.append((kind, P[:-1]))
    return polys, trees


def tree_protos(mat_leaf, mat_trunk, coll):
    out = []
    for s in range(4):
        rnd = random.Random(s)
        me = bpy.data.meshes.new(f"TREE_{s}")
        v, f, mi = [], [], []
        for k in range(6):
            a, b = 2 * math.pi * k / 6, 0
            v += [(.18 * math.cos(a), .18 * math.sin(a), 0), (.12 * math.cos(a), .12 * math.sin(a), 4)]
        f += [(2 * k, 2 * ((k + 1) % 6), 2 * ((k + 1) % 6) + 1, 2 * k + 1) for k in range(6)]
        mi += [1] * 6
        for _ in range(9):                              # 葉のかたまり
            c = Vector((rnd.uniform(-1.7, 1.7), rnd.uniform(-1.7, 1.7), rnd.uniform(3.2, 7.2)))
            r = rnd.uniform(1.2, 2.0) * (1.15 - abs(c.z - 5) * .13)
            n = len(v)
            for i in range(1, 5):
                for j in range(8):
                    th, ph = math.pi * i / 5, 2 * math.pi * (j + .5 * (i % 2)) / 8
                    q = r * rnd.uniform(.78, 1.18)
                    v.append((c.x + q * math.sin(th) * math.cos(ph), c.y + q * math.sin(th) * math.sin(ph), c.z + q * math.cos(th) * .85))
            for i in range(3):
                for j in range(8):
                    f.append((n + i * 8 + j, n + (i + 1) * 8 + j, n + (i + 1) * 8 + (j + 1) % 8, n + i * 8 + (j + 1) % 8))
                    mi.append(0)
            f += [tuple(n + j for j in range(8)), tuple(n + 31 - j for j in range(8))]
            mi += [0, 0]
        me.from_pydata([tuple(x) for x in v], [], f)
        me.materials.append(mat_leaf)
        me.materials.append(mat_trunk)
        me.polygons.foreach_set("material_index", mi)
        out.append(me)
    return out


def scatter_trees(ter, protos, coll, blocked, limit=9000):
    rnd = random.Random(7)
    polys, pts = greens()
    pts = [(p, 1.0) for p in pts]
    for kind, P in polys:
        if kind in ("water", "pitch"):
            continue
        sp = {"wood": 6.5, "forest": 6.5, "park": 10, "garden": 10, "cemetery": 17, "religious": 17}.get(kind, 13)
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        x = max(min(xs), -RADIUS)
        while x < min(max(xs), RADIUS):
            y = max(min(ys), -RADIUS)
            while y < min(max(ys), RADIUS):
                q = (x + rnd.uniform(-.45, .45) * sp, y + rnd.uniform(-.45, .45) * sp)
                if inside(q, P):
                    pts.append((q, rnd.uniform(.75, 1.45)))
                y += sp
            x += sp
    pts = [(p, s) for p, s in pts if math.hypot(*p) < RADIUS and not blocked(p)]
    rnd.shuffle(pts)
    for (x, y), s in pts[:limit]:
        me, k = (rnd.choices(protos, weights=[p[1] for p in protos])[0][::2] if isinstance(protos[0], tuple) else (rnd.choice(protos), 1))
        s *= k
        o = bpy.data.objects.new("TREE", me)
        o.location = (x, y, ter.at(x, y) - .2)
        o.rotation_euler.z = rnd.uniform(0, 6.28)
        o.scale = (s, s, s * rnd.uniform(.85, 1.25))
        coll.objects.link(o)
    return len(pts[:limit])
