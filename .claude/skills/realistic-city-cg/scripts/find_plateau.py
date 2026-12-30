#!/usr/bin/env python3
"""PLATEAU の公開カタログから、市区町村の 3D Tiles（建物・樹木など）の URL を探す。

usage: find_plateau.py <市区町村名または5桁コード> [種類の絞り込み=建築物]
例:    find_plateau.py 港区          find_plateau.py 13103 植生
同じ名前の区が複数の市にあるので、出てきた都道府県・市を確かめてから使う。
"""
import gzip, json, sys, urllib.request as U

API = "https://api.plateauview.mlit.go.jp/datacatalog/plateau-datasets"
if len(sys.argv) < 2: sys.exit(__doc__)
key, kind = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "建築物"
r = U.urlopen(U.Request(API, headers={"User-Agent": "generic-client/1.0", "Accept-Encoding": "gzip"}), timeout=60); b = r.read()
if b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
L = json.loads(b); L = L.get("datasets", L) if isinstance(L, dict) else L
place = lambda x: [str(x.get(k) or "") for k in ("pref", "city", "ward", "city_code", "ward_code")]
hit = [x for x in L if key in place(x) and kind in str(x.get("type") or "") + str(x.get("name") or "")]
for x in sorted(hit, key=lambda x: (place(x), str(x.get("year")), str(x.get("lod")))):
    print("\t".join([*filter(None, place(x)[:3]), str(x.get("year")), str(x.get("type")), str(x.get("format")), f"LOD{x.get('lod')}", "写真あり" if x.get("texture") else "写真なし", str(x.get("url"))]))
print(f"{len(hit)} 件 / 全 {len(L)} 件", file=sys.stderr)
if not hit and L: print("項目名:", list(L[0].keys()), file=sys.stderr)
sys.exit(0 if hit else 1)
