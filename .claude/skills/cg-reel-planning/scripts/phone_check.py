#!/usr/bin/env python3
"""縦の静止画が、スマホの大きさで伝わるかを見る一覧を作る。

usage: phone_check.py 出力.png 画像1 [画像2 …]
  1枚ごとに4つ並べる: 原寸の縮小 / 安全域の目安 / 一覧(3:4)の切り抜き / 白黒
  安全域は広告向けの目安(上14%・下35%・左右6%)。通常の投稿での実際の重なりは、アプリのプレビューで確かめる。
  白黒で異常が消えるなら、色の違いだけに頼っている。
"""
import os, sys
from PIL import Image, ImageDraw, ImageOps

W, H, M = 270, 480, 12


def panels(path):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if abs(im.width / im.height - 9 / 16) > .01: print(f"注意: {path} は9:16ではない({im.width}x{im.height})。中央を切り抜く")
    im = ImageOps.fit(im, (W, H), Image.LANCZOS)
    safe = im.convert("RGBA"); sh = Image.new("RGBA", (W, H), (255, 40, 40, 110))
    box = (round(W * .06), round(H * .14), round(W * .94), round(H * .65))
    sh.paste((0, 0, 0, 0), box); safe.alpha_composite(sh)
    ImageDraw.Draw(safe).rectangle(box, outline=(60, 230, 140), width=2)
    h = W * 4 // 3; grid = Image.new("RGB", (W, H), (24, 24, 24)); small = im.crop((0, (H - h) // 2, W, (H + h) // 2)).resize((126, 168), Image.LANCZOS)
    grid.paste(small, ((W - 126) // 2, (H - 168) // 2))
    return im, safe.convert("RGB"), grid, im.convert("L").convert("RGB")


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    out, src = sys.argv[1], sys.argv[2:]
    if os.path.abspath(out) in map(os.path.abspath, src): sys.exit("出力先が入力画像と同じ。別の名前にする")
    s = Image.new("RGB", (4 * W + 5 * M, len(src) * (H + M) + M), (24, 24, 24))
    for r, f in enumerate(src):
        for c, q in enumerate(panels(f)): s.paste(q, (M + c * (W + M), M + r * (H + M)))
    s.save(out); print("保存:", out)


if __name__ == "__main__": main()
