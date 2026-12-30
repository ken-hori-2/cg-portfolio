"""連番画像にロゴ・見出し・工程表示を重ねて mp4 にする（字幕だけのやり直しが数十秒で済むよう、3Dの書き出しとは分離）。

usage: captions.py <連番のdir> <出力.mp4> [--size=1080x1920] [--still=秒,秒,...] [--cut=night [--climb]]  （連番は0001.png〜0600.png。欠けたコマは近いコマで代用）
Blenderロゴ: https://download.blender.org/branding/ の公式データを無加工で使用（Blenderで制作したことのクレジット）
"""
import glob, json, os, subprocess, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, out = sys.argv[1], sys.argv[2]
opt = {a.split("=")[0]: a.split("=")[1] for a in sys.argv[3:] if "=" in a}
W, H = map(int, opt.get("--size", "1080x1920").split("x"))
K = W / 1080
SUP = "/System/Library/Fonts/Supplemental/"
F = lambda p, s, i=0: ImageFont.truetype(p, round(s * K), index=i)
LABEL, TITLE, STEP = F("/System/Library/Fonts/Avenir Next.ttc", 25, 5), F(SUP + "DIN Condensed Bold.ttf", 138), F(SUP + "DIN Condensed Bold.ttf", 82)
STEP_L, STEP_S = STEP, F(SUP + "DIN Condensed Bold.ttf", 66)
NOTE = F("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", 17)
MONO = "/System/Library/Fonts/SFNSMono.ttf"
HUD1, HUD2, TC, SPEC = F(MONO, 22), F(MONO, 17), F(MONO, 30), F(MONO, 17)
GREEN, WHITE, GREY = (74, 222, 140), (248, 248, 248), (205, 205, 205)
Y_LABEL, Y_TITLE, Y_STEP = 1388, 1484, 1608

T = opt.get("--title", "TOKYO TOWER")
# 開始秒, 終了秒（3Dの時刻）, ラベル, 見出し, (左, 右, 緑にする側), 注記, 工程名
SCENES = [
    (0.0, 2.0, "FINAL", T, ("EMPTY SCENE", "FINAL", 1), "", "FINAL"),
    (2.0, 3.6, "VIEWPORT  ·  LAYOUT", T, ("EMPTY SCENE", "FINAL", 0), "", "LAYOUT"),
    (3.6, 9.7, "VIEWPORT  ·  MODELING", T, ("{m} M", "333 M", 0), "", "MODELING"),
    (9.7, 14.0, "VIEWPORT  ·  CITY DATA", T, ("BUILDINGS", "TREES", 0), "", "CITY DATA"),
    (14.0, 16.9, "VIEWPORT  ·  CITY DATA", T, ("BUILDINGS", "TREES", 1), "", "CITY DATA"),
    (16.9, 18.8, "LOOKDEV", T, ("SHAPE", "TEXTURE", 1), "", "LOOKDEV"),
    (18.8, 21.0, "LIGHTING", T, ("DAY", "DUSK", 0), "", "LIGHTING"),
    (21.0, 22.6, "LIGHTING", T, ("DAY", "DUSK", 1), "", "LIGHTING"),
    (22.6, 25.0, "FINAL", T, ("MADE WITH BLENDER", "CLAUDE OPUS 5.6", "+"),
     "出典：国土交通省 PLATEAU、国土地理院 標高タイルを加工して作成 / © OpenStreetMap contributors (ODbL)\n制作手順を再現した映像です。車や設備の配置と、約1km以遠の街並みは実際と異なります。", "FINAL"),
]
NIGHT = opt.get("--cut") == "night"                      # 昼->夕->夜 の版
END, N_BACK, T_FIN = (684, 674, 26.0) if NIGHT else (600, 590, 22.6)
if NIGHT:
    SCENES[-1:] = [(22.6, 24.4, "LIGHTING", T, ("DUSK", "NIGHT", 0), "", "LIGHTING"), (24.4, T_FIN, "LIGHTING", T, ("DUSK", "NIGHT", 1), "", "LIGHTING"),
                   (T_FIN, 29.0, *SCENES[-1][2:])]
if "--climb" in sys.argv:                                # 足元からてっぺんまで追う場面が入る版
    END, N_BACK, T_FIN = 910, 900, 35.6
    SCENES[-3:] = [(22.6, 30.9, *SCENES[-3][2:]), (30.9, T_FIN, *SCENES[-2][2:]), (T_FIN, 39.0, *SCENES[-1][2:])]
REW = (0, 0, "REWIND", T, ("EMPTY SCENE", "FINAL", None), "", "REWIND")
N_REW = 30                                              # 巻き戻しのコマ数（1.25秒）
# 並び: 完成形 -> 完成から空へ高速で巻き戻し -> 組み立て -> 完成形
SEQ = [(f, False) for f in range(1, 49)]
for j in range(N_REW):
    u = (j + 1) / N_REW
    SEQ.append((round(N_BACK - (N_BACK - 50) * (u * u * (3 - 2 * u))), True))
SEQ += [(f, False) for f in range(49, END + 1)]
F_FIN = round(T_FIN * 24) + 1
MARKS = [(49 + N_REW, 340 + N_REW, (232, 144, 62)), (452 + N_REW, F_FIN - 3 + N_REW, (150, 150, 150)), (F_FIN + N_REW, END + N_REW, GREEN)]   # 進行バーの区間


def tower_height(t):
    """timelapse.py の塔の出現（84〜250コマ、-60〜393m）に合わせた現在の高さ。"""
    return max(0, min(333, round(-60 + 453 * (t * 24 + 1 - 84) / (250 - 84))))


def tracked(d, y, s, font, sp, fill):
    w = sum(d.textlength(c, font=font) for c in s) + sp * (len(s) - 1)
    x = (W - w) / 2
    for c in s:
        d.text((x, y), c, font=font, fill=fill, anchor="ls")
        x += d.textlength(c, font=font) + sp


def fit(img, a):
    if a < 1: img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return img


_logo = Image.open(ROOT + "/assets/blender_logo/blender_logo_no_socket_white.png").convert("RGBA")
_logo = _logo.crop(_logo.getchannel("A").getbbox())
# --logos=both: BlenderとClaudeを並べる（https://www.anthropic.com/press-kit の公式データを無加工で使用。
#   Anthropicの商標ガイドラインは事前承認を求めているので、承認なしで公開する版は既定の blender を使う）
def sized(im, w):
    return im.resize((round(w * K), round(im.height * w * K / im.width)), Image.LANCZOS)


if opt.get("--logos") == "both":
    _c = Image.open(ROOT + "/assets/claude_logo/Claude logo - Ivory.png").convert("RGBA")
    LOGOS, GAP = [sized(_logo, 216), sized(_c.crop(_c.getchannel("A").getbbox()), 178)], 58
else:
    LOGOS, GAP = [sized(_logo, 330)], 0


def shade(top=1, low=1):
    """上下だけを静かに暗くして、文字に縁取りを付けなくても読めるようにする。"""
    g = Image.new("L", (1, H))
    for y in range(H):
        u = y / H
        g.putpixel((0, y), int(255 * max(top * .62 * max(0, 1 - u / .24) ** 1.3, low * .80 * min(1, max(0, (u - .60) / .24)) ** 1.15)))
    s = Image.new("RGBA", (W, H), (4, 5, 9, 255)); s.putalpha(g.resize((W, H)))
    return s


SHADE, SHADE_TOP = shade(), shade(1, .30)


def text_layer(sc, t, parts):
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    _, _, label, title, (l, r, on), note, _ = sc
    if "head" in parts:
        d.text((W / 2, Y_TITLE * K), title, font=TITLE, fill=WHITE, anchor="mm")
    if "label" in parts: tracked(d, Y_LABEL * K, label, LABEL, 9 * K, GREY)
    if "step" in parts:
        STEP = STEP_S if on == "+" else STEP_L
        l = l.format(m=tower_height(t))
        wl, wr, gap, ar = d.textlength("000 M" if l.endswith(" M") else l, font=STEP), d.textlength(r, font=STEP), 30 * K, 56 * K
        x, y = (W - wl - wr - 2 * gap - ar) / 2, Y_STEP * K
        d.text((x + wl if l.endswith(" M") else x, y), l, font=STEP, fill=GREEN if on == 0 else WHITE, anchor="rm" if l.endswith(" M") else "lm")
        d.text((x + wl + 2 * gap + ar, y), r, font=STEP, fill=GREEN if on == 1 else WHITE, anchor="lm")
        ax, ay, h, lw = x + wl + gap, y - 5 * K, 11 * K, max(2, round(4 * K))
        if on == "+":
            cx, h = ax + ar / 2, 14 * K
            d.line([(cx - h, ay), (cx + h, ay)], fill=GREEN, width=lw)
            d.line([(cx, ay - h), (cx, ay + h)], fill=GREEN, width=lw)
        else:
            d.line([(ax, ay), (ax + ar, ay)], fill=GREY, width=lw)
            d.line([(ax + ar - h, ay - h), (ax + ar, ay), (ax + ar - h, ay + h)], fill=GREY, width=lw, joint="curve")
            if on is not None:
                ux, uw = (x + wl + 2 * gap + ar, wr) if on else (x, wl)
                d.rectangle([ux, y + 41 * K, ux + uw, y + 45 * K], fill=GREEN)
    if note:
        d.multiline_text((W / 2, 1776 * K), note, font=NOTE, fill=(200, 200, 200), anchor="ma", align="center", spacing=8 * K)
    return im


# 使った道具とデータ。冒頭からずっと出し、そのデータで作っている間(コマ)だけ緑にする
DATA = [("GSI TERRAIN", 55, 100), ("OPENSTREETMAP", 228, 345), ("PLATEAU", 236, 372)]
TOOL, SRC = F("/System/Library/Fonts/Avenir Next.ttc", 27, 5), F(MONO, 22)


def credits(d, f, rew):
    tracked(d, 222 * K, "×  CLAUDE OPUS 5.6", TOOL, 4 * K, WHITE)
    gap = 34 * K; ws = [d.textlength(s, font=SRC) for s, *_ in DATA]; x = (W - sum(ws) - gap * (len(DATA) - 1)) / 2
    for i, ((s, a, b), w) in enumerate(zip(DATA, ws)):
        d.text((x, 260 * K), s, font=SRC, fill=GREEN if a <= f <= b and not rew else (225, 225, 225), anchor="ls")
        if i: d.text((x - gap / 2, 260 * K), "/", font=SRC, fill=(150, 150, 150), anchor="ms")
        x += w + gap


def top_alpha(f, rew):
    """塔に寄っている間は、上のロゴと道具名が鉄骨に重なって読めないので消す。"""
    if "--climb" not in sys.argv or rew: return 1
    return max(0, min(1, max((586 - f) / 10, (f - 850) / 10)))


RIG = ROOT + "/data/rig_climb"                           # rigview.py が書き出した、外から見た撮影の様子
CAM_H = json.load(open(RIG + "/height.json")) if "--climb" in sys.argv and os.path.exists(RIG + "/height.json") else {}
PIP = F(MONO, 19)
ELEV = 19                                              # 塔の足元の標高(m)。小窓は標高で出す（道路は塔より低いので、塔の足元からの高さだと負になる）


def inset(im, f, rew):
    """塔に寄っている間だけ、左上の小窓でカメラの軌道を見せる。標高は実際のカメラの値。"""
    a = 0 if rew or str(f) not in CAM_H else max(0, min(1, (f - 586) / 8, (850 - f) / 8))
    if a <= 0: return
    w, h, x, y = (round(v * K) for v in (368, 460, 60, 204)); a = a * a * (3 - 2 * a)
    p = Image.open(f"{RIG}/{f:04d}.png").convert("RGBA").resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(p); q = round(13 * K)
    d.rectangle([0, 0, w, round(40 * K)], fill=(16, 17, 19, 255)); d.rectangle([0, 0, w - 1, h - 1], outline=(225, 225, 225, 255), width=max(1, round(2 * K)))
    d.text((q, 27 * K), "CAMERA PATH", font=PIP, fill=(245, 245, 245), anchor="ls"); d.text((w - q, 27 * K), f"ALT {CAM_H[str(f)] + ELEV:>3} M", font=PIP, fill=GREEN, anchor="rs")
    im.alpha_composite(fit(p, a), (x, y))


def low_alpha(f, rew):
    """道路を車と走る間は、題名と下の影を引っ込めて道を見せる。"""
    if "--climb" not in sys.argv or rew: return 1
    return max(0, min(1, max((640 - f) / 10, (f - 742) / 10)))


def hud(im, n, f, sc, rew):
    """制作画面風の表示。数字はすべて実際の値（コマ番号・レンズ・解像度・fps）。"""
    o = Image.new("RGBA", (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(o)
    m, a, b = 60 * K, (255, 255, 255, 215), (255, 255, 255, 130)
    d.text((m, 134 * K), "CG BREAKDOWN", font=HUD1, fill=a, anchor="ls"); d.text((m, 162 * K), "35.6586°N 139.7454°E", font=HUD2, fill=b, anchor="ls")
    tc = f"00:00:{f // 24:02d}:{f % 24:02d}"
    d.text((W - m, 134 * K), tc, font=TC, fill=a, anchor="rs"); d.text((W - m, 162 * K), f"F {f:04d} / {END:04d}", font=HUD2, fill=b, anchor="rs")
    if top_alpha(f, rew) > 0:
        c = Image.new("RGBA", (W, H), (255, 255, 255, 0)); credits(ImageDraw.Draw(c), f, rew); o.alpha_composite(fit(c, top_alpha(f, rew)))
    if rew:
        x, y, h = W - m - d.textlength(tc, font=TC) - 48 * K, 123 * K, 10 * K
        if len(LOGOS) > 1: x, y, h = W - m - d.textlength("F 0000 / 0600", font=HUD2) - 46 * K, 156 * K, 8 * K      # ロゴ2つの時は下の段へ
        for q in (0, 17 * K): d.polygon([(x + q, y), (x + q + 17 * K, y - h), (x + q + 17 * K, y + h)], fill=a)
    y, w, u = 1690 * K, W - 2 * m, n / (len(SEQ) - 1)
    d.line([(m, y), (W - m, y)], fill=(255, 255, 255, 90), width=max(1, round(2 * K)))
    for p, q, c in MARKS:
        on = p <= n <= q
        d.line([(m + w * p / len(SEQ), y - 7 * K), (m + w * q / len(SEQ), y - 7 * K)], fill=(*c, 255 if on else 110), width=max(1, round(3 * K)))
    d.line([(m, y), (m + w * u, y)], fill=(255, 255, 255, 235), width=max(1, round(2 * K)))
    d.ellipse([m + w * u - 6 * K, y - 6 * K, m + w * u + 6 * K, y + 6 * K], fill=WHITE)
    d.text((W / 2, 1730 * K), "BLENDER 5.2   1080 x 1920   24 FPS", font=SPEC, fill=b, anchor="ms")
    im.alpha_composite(o)


def bloom(im, amt):
    """灯りのにじみ。明るい所だけを取り出してぼかし、薄く重ねる（夕景だけ）。"""
    if amt <= 0: return im
    im = im.convert("RGB"); small = im.resize((im.width // 4, im.height // 4), Image.BOX)
    r, g, b = small.split(); top = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: max(0, min(255, (v - 225) * 9)))
    hot = Image.composite(small, Image.new("RGB", small.size), top)
    k = im.width / 1080
    for rad, a in ((3, .30), (12, .34)):
        q = hot.filter(ImageFilter.GaussianBlur(rad * k)).point(lambda v: int(v * a * amt)).resize(im.size, Image.BICUBIC)
        im = ImageChops.screen(im, q)
    return im


def compose(img, n):
    f, rew = SEQ[n]; t = (f - 1) / 24
    img = bloom(img, 1 if f < 49 else max(0, min(1, (f - 500) / 66)))
    im = img.convert("RGBA").resize((W, H), Image.LANCZOS) if img.size != (W, H) else img.convert("RGBA")
    lo = low_alpha(f, rew)
    im.alpha_composite(SHADE if lo == 1 else SHADE_TOP if lo == 0 else Image.blend(SHADE_TOP, SHADE, lo))
    i = next((i for i, s in enumerate(SCENES) if s[0] <= t < s[1]), len(SCENES) - 1)
    s = REW if rew else SCENES[i]
    a = 1 if rew or i == 0 else max(0, min(1, (t - s[0]) / .22, (s[1] - t) / .12 if i < len(SCENES) - 1 else 1))
    if lo > 0:
        head = text_layer((*s[:2], "", *s[3:]), t, ("head",)) if not s[5] else text_layer((*s[:2], "", *s[3:5], "", s[6]), t, ("head",))      # 見出しは動かさない
        im.alpha_composite(fit(head, lo)); im.alpha_composite(fit(text_layer(s, t, ("label", "step")), a * lo))
    hud(im, n, f, s, rew); inset(im, f, rew)
    x = (W - sum(l.width for l in LOGOS) - GAP * K * (len(LOGOS) - 1)) / 2
    if len(LOGOS) > 1: tracked(ImageDraw.Draw(im), 100 * K, "MADE WITH", HUD2, 6 * K, (205, 205, 205))
    for l in (fit(q.copy(), top_alpha(f, rew)) for q in LOGOS):     # 高さの中心をそろえる
        im.alpha_composite(l, (round(x), round(134 * K - l.height / 2))); x += l.width + GAP * K
    return im.convert("RGB")


have = {int(os.path.basename(f)[:4]): f for f in glob.glob(src + "/[0-9]*.png")}
load = lambda f: Image.open(have[min(have, key=lambda q: abs(q - f))])
if "--still" in opt:
    ims = [compose(load(SEQ[n][0]), n).resize((540, 960), Image.LANCZOS) for n in (min(len(SEQ) - 1, int(float(t) * 24)) for t in opt["--still"].split(","))]
    sheet = Image.new("RGB", (540 * len(ims), 960))
    for i, im in enumerate(ims): sheet.paste(im, (540 * i, 0))
    sheet.save(out)
else:
    if os.path.exists(out): sys.exit("既存ファイルは上書きしない: " + out)
    missing = [f for f in range(1, END + 1) if f not in have]
    if missing and "--draft" not in sys.argv: sys.exit(f"コマが {len(missing)} 枚足りない: {missing[:8]}…")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n, (f, _) in enumerate(SEQ): p.stdin.write(compose(load(f), n).tobytes())
    p.stdin.close(); sys.exit(p.wait())
