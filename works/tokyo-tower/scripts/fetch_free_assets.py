"""無料素材を公式の配布元から取得する。既にあるものは飛ばす。

- 外壁・舗装の写真テクスチャ（1K、拡散/法線/粗さ）: Poly Haven（CC0。商用可・表記不要）-> assets/polyhaven/
- Blender の公式ロゴ（背景が透明な白）: download.blender.org -> assets/blender_logo/
usage: python3 scripts/fetch_free_assets.py [出力先=assets]
"""
import hashlib, io, json, os, sys, urllib.request as U, zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets")
TEX = ["rectangular_facade_tiles", "rectangular_facade_tiles_02", "square_tiled_wall", "concrete_wall_009", "white_plaster_02",
       "concrete_tile_facade", "precast_concrete_wall", "rusty_painted_metal", "asphalt_04"]
MAPS = (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"))
LOGO = "blender_logo_no_socket_white.png"


def get(u): return U.urlopen(U.Request(u, headers={"User-Agent": "generic-client/1.0"}), timeout=60).read()


def save(path, data):
    with open(path + ".part", "wb") as f: f.write(data)
    os.replace(path + ".part", path)


def texture(name):
    todo = [(k, f"{OUT}/polyhaven/{name}_{s}.jpg") for k, s in MAPS]; todo = [t for t in todo if not os.path.exists(t[1])]
    if not todo: return f"ある {name}"
    files = json.loads(get("https://api.polyhaven.com/files/" + name))
    for k, path in todo:
        e = files[k]["1k"]["jpg"]
        if not e["url"].startswith("https://dl.polyhaven.org/"): raise SystemExit("想定外の配布元: " + e["url"])
        b = get(e["url"])
        if hashlib.md5(b).hexdigest() != e["md5"]: raise SystemExit("ファイルが壊れている: " + path)
        save(path, b)
    return f"取得 {name}"


for d in ("polyhaven", "blender_logo"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
with ThreadPoolExecutor(4) as p:
    for r in p.map(texture, TEX): print(r, flush=True)
if not os.path.exists(f"{OUT}/blender_logo/{LOGO}"):
    z = zipfile.ZipFile(io.BytesIO(get("https://download.blender.org/branding/blender_logo_kit.zip")))
    n = [i for i in z.namelist() if os.path.basename(i) == LOGO and "__MACOSX" not in i]
    if not n: raise SystemExit("ロゴキットの中身が変わっている: " + ", ".join(z.namelist()[:20]))
    save(f"{OUT}/blender_logo/{LOGO}", z.read(n[0])); print("取得", LOGO)
