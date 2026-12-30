"""リールの表紙(1080x1920)を2案作る。プロフィール一覧では中央の3:4（y=240〜1680）だけが見えるので、題名と塔はその中に収める。

usage: cover.py <連番のdir> <出力の頭>   -> <頭>_split.jpg（制作画面｜完成） <頭>_road.jpg（道路から見上げる）
"""
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

src, out = sys.argv[1:3]; W, H = 1080, 1920; SUP = "/System/Library/Fonts/Supplemental/"
F = lambda p, s, i=0: ImageFont.truetype(p, s, index=i)
BIG, SUB = F(SUP + "DIN Condensed Bold.ttf", 222), F("/System/Library/Fonts/Avenir Next.ttc", 40, 5)
load = lambda f: Image.open(f"{src}/{f:04d}.png").convert("RGB")
WHITE, GREEN = (250, 250, 250), (74, 222, 140)


def bloom(im):
    hot = im.point(lambda v: max(0, min(255, (v - 215) * 6)))
    for r, a in ((4, .3), (18, .4)): im = ImageChops.screen(im, hot.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a)))
    return im


def tracked(d, y, s, font, sp, fill, cx=W / 2):
    x = cx - (sum(d.textlength(c, font=font) for c in s) + sp * (len(s) - 1)) / 2
    for c in s: d.text((x, y), c, font=font, fill=fill, anchor="lm"); x += d.textlength(c, font=font) + sp


def shade(im, y0, y1, a):
    m = np.clip((np.arange(H) - y0) / (y1 - y0), 0, 1); m = (m * m * (3 - 2 * m) * 255 * a).astype(np.uint8)
    return Image.composite(Image.new("RGB", (W, H), (6, 8, 14)), im, Image.fromarray(np.repeat(m[:, None], W, 1)))


def title(im):
    d = ImageDraw.Draw(im); d.text((W / 2, 1462), "TOKYO TOWER", font=BIG, fill=WHITE, anchor="mm"); tracked(d, 1592, "BLENDER  ×  CLAUDE OPUS 5.6", SUB, 5, WHITE); return im


def split(fa, a, fb, b):
    """左=制作画面、右=完成。塔の先端と足元が一致するように、左を拡大・移動して合わせる。a, b = (先端x, 先端y, 足元y)。"""
    A, B = load(fa), bloom(load(fb)); (xa, ta, ka), (xb, tb, kb) = a, b; s = (kb - tb) / (ka - ta)
    A = A.transform((W, H), Image.AFFINE, (1 / s, 0, xa - xb / s, 0, 1 / s, ta - tb / s), Image.BICUBIC); c = round(xb)
    im = B.copy(); im.paste(A.crop((0, 0, c, H)), (0, 0)); im = shade(im, 1200, 1560, .88); d = ImageDraw.Draw(im); d.rectangle([c - 2, 0, c + 2, 1345], fill=WHITE)
    return title(im)


if __name__ == "__main__":
    split(370, (545, 321, 1190), 588, (545, 275, 1318)).save(out + "_split.jpg", quality=95)
    title(shade(bloom(load(725)), 1050, 1500, .80)).save(out + "_road.jpg", quality=95)
