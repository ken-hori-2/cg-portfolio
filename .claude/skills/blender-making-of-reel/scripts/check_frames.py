#!/usr/bin/env python3
"""連番PNGの検査: 欠け・壊れ・大きさ違い・1コマだけのちらつき・つなぎ目・ループ。

usage: check_frames.py <dir> <最初> <最後> [--seam=566,748] [--loop] [--cut=49]
  --seam  別々に書き出した区間の境目（そのコマと次のコマを比べる）
  --cut   場面が切り替わるコマ（ちらつき判定から外す。カンマ区切り）
問題があれば終了コード1。
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
opt = {x.split("=")[0]: x.split("=")[1] for x in sys.argv[4:] if "=" in x}
num = lambda k: [int(v) for v in opt.get(k, "").split(",") if v]


def load(f):
    p = os.path.join(d, f"{f:04d}.png")
    if not os.path.exists(p): return f, None, "欠け"
    try:
        im = Image.open(p); size = im.size
        return f, (size, np.asarray(im.convert("RGB").resize((90, 160), Image.BILINEAR), np.float32)), None
    except Exception as e:
        return f, None, f"壊れ {e!r}"


with ThreadPoolExecutor(4) as p: R = {f: (v, e) for f, v, e in p.map(load, range(a, b + 1))}
bad = [(f, e) for f, (v, e) in R.items() if e]
X = {f: v for f, (v, e) in R.items() if v}
if not X: sys.exit("画像がない")
sizes = {}
for f, (s, _) in X.items(): sizes.setdefault(s, []).append(f)
if len(sizes) > 1: bad.append(("大きさ", {k: len(v) for k, v in sizes.items()}))
diff = lambda f, g: float(np.abs(X[f][1] - X[g][1]).mean())
cuts = set(num("--cut"))
for f in range(a + 1, b):                                # 前後のコマは似ているのに、このコマだけ違う = ちらつき
    if not all(q in X for q in (f - 1, f, f + 1)) or f in cuts or f + 1 in cuts: continue
    skip = diff(f - 1, f + 1); own = min(diff(f - 1, f), diff(f, f + 1))
    if own > 1.5 and own > 1.6 * skip: bad.append((f, f"ちらつき? 自分との差 {own:.1f} / 前後の差 {skip:.1f}"))
print(f"{len(X)}/{b - a + 1} 枚, 大きさ {list(sizes)}")
for s in num("--seam"):
    if all(q in X for q in (s - 1, s, s + 1, s + 2)):
        n, m = diff(s, s + 1), max(diff(s - 1, s), diff(s + 1, s + 2)); print(f"つなぎ目 {s}->{s + 1}: 差 {n:.2f}（前後の差の最大 {m:.2f}）")
        if n > 2 * m + .5: bad.append((s, "つなぎ目で飛んでいる"))
if "--loop" in sys.argv and a in X and b in X: print(f"ループ {b}->{a}: 差 {diff(b, a):.2f}")
for x in bad: print("NG", *x)
sys.exit(1 if bad else 0)
