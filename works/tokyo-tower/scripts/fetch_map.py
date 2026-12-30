"""OpenStreetMap（道路・緑地・タワー輪郭）と国土地理院の標高タイル(DEM5A)を取得する。"""
import gzip, json, math, os, sys, time, urllib.parse, urllib.request as U
from concurrent.futures import ThreadPoolExecutor
out = sys.argv[1]; LA, LO = 35.65858, 139.74543
def get(u, data=None):
    for i in range(5):
        try:
            r = U.urlopen(U.Request(u, data=data, headers={"User-Agent": "generic-client/1.0", "Accept-Encoding": "gzip"}), timeout=60)
            b = r.read(); return gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
        except Exception as e:
            print("retry", u[:70], repr(e), flush=True); time.sleep(3 * (i + 1))
    raise SystemExit("failed " + u)
A = f"(around:950,{LA},{LO})"
Q = {"roads": f'way["highway"]{A};',
     "green": f'way["leisure"~"park|garden|pitch"]{A};relation["leisure"~"park|garden"]{A};way["natural"~"wood|water|tree_row"]{A};way["landuse"~"grass|forest|cemetery|religious"]{A};node["natural"="tree"]{A};',
     "tower": f'way(around:70,{LA},{LO})["building"];way(around:70,{LA},{LO})["building:part"];way(around:70,{LA},{LO})["man_made"];relation(around:70,{LA},{LO})["building"];'}
def osm(k):
    f = f"{out}/osm_{k}.json"
    if not os.path.exists(f):
        b = get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": f"[out:json][timeout:50];({Q[k]});out geom;"}).encode())
        json.loads(b); open(f, "wb").write(b)
    print(k, os.path.getsize(f), flush=True)
z = 15; n = 2 ** z; x = int((LO + 180) / 360 * n); y = int((1 - math.asinh(math.tan(math.radians(LA))) / math.pi) / 2 * n)
os.makedirs(out + "/dem", exist_ok=True)
def dem(ij):
    f = f"{out}/dem/{z}_{ij[0]}_{ij[1]}.txt"
    if not os.path.exists(f): b = get(f"https://cyberjapandata.gsi.go.jp/xyz/dem5a/{z}/{ij[0]}/{ij[1]}.txt"); open(f, "wb").write(b)
    print("dem", ij, os.path.getsize(f), flush=True)
with ThreadPoolExecutor(3) as p:
    list(p.map(lambda j: j[0](j[1]), [(osm, "tower"), (osm, "roads"), (osm, "green")] + [(dem, (i, j)) for i in (x - 1, x, x + 1) for j in (y - 1, y, y + 1)]))
