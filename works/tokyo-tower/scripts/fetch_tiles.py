"""PLATEAU 港区2025の3D Tilesのうち、東京タワー周辺の末端タイルだけを取得する。
usage: fetch_tiles.py <dataset> <outdir> <max_MB>   途中で止まっても再実行で続きから取得する。"""
import json, math, os, sys, time, urllib.request as U
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
T0 = time.time()
B = "https://assets.cms.plateau.reearth.io/assets/"
N = "13103_minato-ku_pref_2025_citygml_1_op_"
D = {"bldg1": "71/15d8f0-c4e1-4866-8df4-e66cac71c248/" + N + "bldg_3dtiles_13103_minato-ku_lod1",
     "bldg2tex": "b5/b5f79e-0c6c-4fc7-adde-6522014243a2/" + N + "bldg_3dtiles_13103_minato-ku_lod2",
     "tree3": "8f/9d2891-8d53-44ef-8bf2-419cb3f09100/" + N + "veg_SolitaryVegetationObject_3dtiles_lod3"}
LAT, LON, R = math.radians(35.65858), math.radians(139.74543), 800
key, out, cap = sys.argv[1], sys.argv[2], float(sys.argv[3]) * 1e6
os.makedirs(out, exist_ok=True)

def get(u):
    for i in range(4):
        try:
            return U.urlopen(U.Request(u, headers={"User-Agent": "generic-client/1.0"}), timeout=25).read()
        except Exception:
            if i == 3: raise
            time.sleep(1 + i)

def dist(v):
    if "region" not in v: return 0
    w, s, e, n = v["region"][:4]
    la, lo = min(max(LAT, s), n), min(max(LON, w), e)
    return math.hypot((la - LAT) * 6371000, (lo - LON) * 6371000 * math.cos(LAT))

def walk(t, base, ref, sub, res):
    if dist(t["boundingVolume"]) > R: return
    ref = t.get("refine", ref); c = t.get("content") or {}; u = c.get("uri") or c.get("url")
    if u and u.split("?")[0].endswith(".json"): sub.append(urljoin(base, u))
    elif u and (not t.get("children") or ref == "ADD"): res.append(urljoin(base, u))
    for k in t.get("children", []): walk(k, base, ref, sub, res)

index = os.path.join(out, "index.json")
with ThreadPoolExecutor(6) as p:
    if os.path.exists(index): res = json.load(open(index))
    else:
        res, todo = [], [B + D[key] + "/tileset.json"]
        while todo:
            sub = []
            for u, raw in zip(todo, p.map(get, todo)): walk(json.loads(raw)["root"], u, "REPLACE", sub, res)
            todo = sub
        json.dump(res, open(index, "w"))
    total = [0]
    def save(iu):
        f = os.path.join(out, "%04d%s" % (iu[0], os.path.splitext(iu[1].split("?")[0])[1]))
        if os.path.exists(f): total[0] += os.path.getsize(f); return 1
        if total[0] > cap or time.time() - T0 > 1500: return 0
        b = get(iu[1]); total[0] += len(b)
        open(f + ".part", "wb").write(b); os.replace(f + ".part", f); return 1
    done = sum(p.map(save, enumerate(res)))
print(key, f"{done}/{len(res)} tiles {total[0]/1e6:.1f}MB {time.time()-T0:.0f}s")
