"""チルハウス調のオリジナルBGM。すべて計算で作り、既存の曲や音源は使わない。sfx_soft.py --bgm と同じ拍・調にそろえる。

120BPM = 1拍12コマ、1小節2秒。巻き戻しの後（3.25秒）を1小節目の頭にすると、
4小節目=建物、11小節目=道路へ出る所、17小節目=最後の夜景、と場面の変わり目に小節の頭が来る。
usage: bgm.py <出力.wav> [--x1.5] [--hold=秒]   --x1.5 = 1.5倍速の映像用。テンポは120BPMのまま、小節を選んで短く組み直す
"""
import sys, wave
import numpy as np

FAST = "--x1.5" in sys.argv; SPD = 1.5 if FAST else 1; HOLD = next((float(a[7:]) for a in sys.argv if a.startswith("--hold=")), 0)       # HOLD = 最後を延ばす秒
SR, DUR, T0, BEAT = 48000, 940 / 24 / SPD + HOLD, 37.25 / 1.5 - 22 if FAST else 3.25, .5       # 1.5倍速: 最後の夜景と、その4小節前の道路に小節の頭が来る
POS = {b: i for i, b in enumerate((1, 3, 4, 5, 6, 7, 10, 11, 12, 15, 16, 17) if FAST else range(18))}       # 元の小節 -> 並べる位置
S16 = BEAT / 4; n = round(SR * DUR); rng = np.random.default_rng(11)
bus = {k: np.zeros((n, 2)) for k in ("chord", "bass", "drum", "lead", "bed")}; send = np.zeros((n, 2))
T = lambda d: np.arange(round(d * SR)) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
BAR = lambda b, s=0: T0 + POS[b] * 4 * BEAT + s * S16 + (.014 if s % 2 else 0)            # 裏の16分だけ少し遅らせて跳ねさせる
# 低音, 和音（親指ピアノの5音音階とぶつからない、レの長調の中の和音）
GM, FM, BM, EM, AS, DM = (43, (59, 62, 66, 69)), (42, (57, 61, 64, 69)), (47, (57, 62, 66, 73)), (40, (55, 59, 62, 66)), (45, (55, 59, 62, 66)), (38, (54, 57, 61, 64))
CH = lambda b: DM if b == 17 else AS if b == 16 else (GM, FM, BM, EM)[(b - 11) % 4]


def put(k, x, t, g=1.0, pan=0.0, rev=0.0):
    i = round(t * SR)
    if i >= n: return
    x = x[:n - i]
    if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.outer(x, (np.cos(a), np.sin(a)))
    bus[k][i:i + len(x)] += x * g; send[i:i + len(x)] += x * g * rev


def band(x, lo, hi, p=4):
    f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x, axis=0).T / (1 + (lo / np.maximum(f, 1e-3)) ** p) / (1 + (f / hi) ** p), len(x)).T


def noise(d, lo, hi): x = band(rng.standard_normal(round(d * SR)), lo, hi); return x / np.abs(x).max()


def rhodes(notes, d, bright=.6):
    """エレピ。打鍵で倍音が立ち、すぐ丸くなる。左右にゆっくり揺れる。"""
    t = T(d + .5); y = np.zeros((len(t), 2)); rel = np.clip((d + .5 - t) / .5, 0, 1) ** 1.5
    for j, m in enumerate(notes):
        f = hz(m); x = np.sin(2 * np.pi * f * t + (bright * 1.5 * np.exp(-t / .35) + .12) * np.sin(2 * np.pi * f * t)) * np.exp(-t / 1.9) + .05 * bright * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t / .05)
        w = .5 + .22 * np.sin(2 * np.pi * .9 * t + j); y += np.column_stack([x * np.sqrt(1 - w), x * np.sqrt(w)])
    return y * (np.minimum(t / .006, 1) * rel)[:, None] / len(notes)


def pluck(m, d=.22): t = T(d * 4); f = hz(m); return (np.sin(2 * np.pi * f * t + .9 * np.exp(-t / .05) * np.sin(4 * np.pi * f * t)) * np.exp(-t / d)) * np.minimum(t / .003, 1)
def kick(): t = T(.42); return np.sin(2 * np.pi * (47 * t + 62 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / .13) * np.minimum(t / .002, 1) * np.clip((.42 - t) / .06, 0, 1)
def bassn(m, d): t = T(d + .05); f = hz(m); x = np.sin(2 * np.pi * f * t) + .30 * np.sin(4 * np.pi * f * t) * np.exp(-t / .22) + .10 * np.sin(6 * np.pi * f * t) * np.exp(-t / .12); return x * np.minimum(t / .008, 1) * np.clip((d + .05 - t) / .05, 0, 1)


CLAP = noise(.22, 700, 2600); CLAP *= np.exp(-T(.22) / .055) * np.minimum(T(.22) / .004, 1); HAT = noise(.05, 7000, 13000) * np.exp(-T(.05) / .012); OPEN = noise(.22, 6500, 12500) * np.exp(-T(.22) / .06) * np.minimum(T(.22) / .003, 1)
SHAKE = noise(.09, 5200, 11000) * np.hanning(round(.09 * SR)); K = kick(); kicks = []
tv = np.arange(n) / SR
# 冒頭: 完成形。和音をひとつ置き、巻き戻しで吸い込まれる
r = rhodes((38, 50, *DM[1]), 1.9, .35); put("chord", r, 0, .9, rev=.5); rv = rhodes(EM[1], 1.0, .3)[::-1]; put("chord", rv, 3.25 / SPD - len(rv) / SR, .5, rev=.4)
put("bed", noise(DUR, 900, 6000), 0, .010); put("bed", (rng.random(n) > .99994) * rng.uniform(-1, 1, n), 0, .05)          # レコードの針のような、ごく小さなざらつき
STAB, STAB2 = ((0, .30), (3, .18), (6, .30), (10, .22), (13, .30)), ((0, .30), (3, .18), (7, .30), (10, .40))
BASS = ((0, .20, 0), (3, .16, 0), (6, .28, 0), (10, .16, 12), (11, .12, 0), (14, .20, 7))
for b in POS:
    root, c = CH(b); full = 4 <= b <= 9 or 11 <= b <= 15; last = b == 17
    # 和音: 組み立ての間は伸ばし、街が建つ所から刻む
    if last: put("chord", rhodes((*c, 69), DUR - BAR(b), .5), BAR(b), 1.0, rev=.6); put("bass", bassn(root, 1.6) * np.exp(-T(1.65) / .8), BAR(b), .7); continue
    put("chord", rhodes(c, 1.9, .25 if b < 4 else .4), BAR(b), .75 if not full else .42, rev=.45)
    if full or b in (2, 3):
        for s, d in (STAB if b % 2 else STAB2): put("chord", rhodes(c, d, .75 if b >= 11 else .5), BAR(b, s), .62 if full else .26, rev=.30)
    # 低音
    if full:
        for s, d, up in BASS: put("bass", bassn(root + up if root + up < 56 else root, d), BAR(b, s), .80 if s in (0, 6) else .62)
    elif b >= 1: put("bass", bassn(root, 1.7) * np.minimum(T(1.75) / .15, 1), BAR(b), .45)
    # 太鼓
    if full or b in (2, 3):
        for q in range(4):
            if b in (9,) and q == 3: continue
            t = BAR(b, q * 4); put("drum", K, t, .95 if full else .5); kicks.append((t, 1.0 if full else .5))
    if full:
        for s in (4, 12): put("drum", CLAP, BAR(b, s), .60, .05, .35)
        for s in (2, 6, 10, 14): put("drum", OPEN, BAR(b, s), .25 if b < 11 else .32, .2, .08)
    if b >= 1 and b != 10 and b != 16:
        for s in range(16): put("drum", SHAKE, BAR(b, s), (.18, .07, .12, .09)[s % 4] * (.6 if not full else 1), -.35, .08)
        for s in (7, 15): put("drum", HAT, BAR(b, s), .15, .3, .1)
    if b == 10:                                                         # 道路へ降りる前のため
        x = noise(2.0, 500, 7000) * np.linspace(0, 1, 2 * SR) ** 2.5; put("drum", x, BAR(b), .10, 0, .4)
        for j, s in enumerate((8, 10, 12, 13, 14, 15)): put("drum", CLAP, BAR(b, s), .06 + .03 * j, 0, .3)
    if b == 11: put("drum", noise(1.6, 3000, 9000) * np.exp(-T(1.6) / .45), BAR(b), .12, 0, .5)
# 旋律: 道路に出てから塔をのぼりきるまで。最後の小節は冒頭の4音（効果音側）に渡す
PH = (((0, 78), (3, 81), (6, 83), (10, 81), (14, 78)), ((2, 76), (6, 78), (10, 76), (13, 73)), ((0, 74), (3, 78), (6, 81), (11, 83)), ((2, 81), (6, 78), (10, 76), (14, 74)), ((0, 78), (3, 81), (6, 83), (9, 86), (12, 88), (14, 90)))
for b in (x for x in POS if 11 <= x <= 15):
    for s, m in PH[b - 11]:
        for j, g in enumerate((.30, .15, .08)): put("lead", pluck(m), BAR(b, s) + j * 3 * S16, g, (.0, -.55, .55)[j], .35)       # 付点8分のこだま
duck = np.ones(n)
for t, g in kicks:
    i = round(t * SR); m = min(round(.36 * SR), n - i); u = np.arange(m) / SR; duck[i:i + m] = np.minimum(duck[i:i + m], 1 - .62 * g * np.exp(-(u / .15) ** 2))
dark = band(bus["chord"], 60, 750); X = [0, 3.2, 3.3, 11.2, 19.2, 23.2, 25.1, 25.3, 31.2, 35.2, 35.4, 37.2, DUR]; Y = [.45, .1, .12, .45, .75, .35, .9, .65, .7, 1, .55, .7, .5]          # 場面に合わせて音色を開け閉めする
if FAST: X = [0, 2.1, 2.2, 6.8, 10.8, 14.8, 16.7, 16.85, 20.8, 22.8, 23.0, 24.8, DUR]
o = np.interp(tv, X, Y)[:, None]; bus["chord"] = bus["chord"] * o + dark * (1 - o)
L_ = round(2.2 * SR); tt = np.arange(L_) / SR; wet = np.zeros((n, 2))
for c in (0, 1):
    ir = band(rng.standard_normal(L_), 250, 4200) * np.exp(-tt / .5) * np.minimum(tt / .015, 1); ir /= np.sqrt((ir ** 2).sum()); wet[:, c] = np.fft.irfft(np.fft.rfft(send[:, c], n + L_) * np.fft.rfft(ir, n + L_), n + L_)[:n]
d = duck[:, None]; mix = bus["chord"] * d * .95 + bus["bass"] * (d ** 1.3) * .62 + bus["drum"] * .80 + bus["lead"] * (.4 + .6 * d) * .75 + bus["bed"] + wet * d * .55
f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); mix = np.fft.irfft(np.fft.rfft(mix, axis=0) * (1 / (1 + (30 / f) ** 4) / (1 + (f / 14000) ** 4) * (1 - .15 * np.exp(-(np.log2(f / 3200) / .8) ** 2)))[:, None], n, axis=0)
mix *= np.minimum(1, np.minimum(tv / .01, (DUR - tv) / .35))[:, None]; mix = np.tanh(mix / np.percentile(np.abs(mix), 99.7) * .9) * .8
with wave.open(sys.argv[1], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
