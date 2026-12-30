"""聞き心地を優先した効果音（v2）。すべて計算で作り、素材音源は使わない。captions.py --cut=night --climb の時間割に合わせる。

方針: 耳に刺さりやすい2〜5kHzを控えめに / 立ち上がりを柔らかく / 音程は全部同じ5音音階 / 動きと打点を一致させる
usage: sfx_soft.py <出力.wav> [--bgm] [--x1.5] [--hold=秒]   --x1.5 = 1.5倍速の映像用（bgm.py と同じ指定にする）
         --bgm = bgm.py に重ねる版。打点を16分音符にそろえ、和音の敷きと道路の拍は曲に任せる
"""
import sys, wave
import numpy as np

SR, FPS, N_REW, END = 48000, 24, 30, 910
SPD = 1.5 if "--x1.5" in sys.argv else 1; G0 = 37.25 / 1.5 - 22 if SPD > 1 else 3.25       # G0 = 曲の1小節目の頭
HOLD = next((float(a[7:]) for a in sys.argv if a.startswith("--hold=")), 0)       # 最後を延ばす秒
DUR = (END + N_REW) / FPS / SPD + HOLD; n = round(SR * DUR); mix = np.zeros((n, 2)); send = np.zeros((n, 2)); rng = np.random.default_rng(7)
at = lambda f: (f - 1 + (N_REW if f >= 49 else 0)) / FPS / SPD                 # 3Dのコマ番号 -> 動画の秒
T = lambda d: np.arange(round(d * SR)) / SR
PENTA = (0, 2, 4, 7, 9)
BGM = "--bgm" in sys.argv
grid = lambda t: G0 + round((t - G0) / .125) * .125 if BGM and t > 3 / SPD else t             # 120BPMの16分音符
note = lambda i, base=146.83: base * 2 ** ((PENTA[i % 5] + 12 * (i // 5)) / 12)        # レから始まる長調の5音音階


def put(x, t, g=1.0, pan=0.0, rev=.3):
    i = max(0, round(t * SR)); x = x[:max(0, n - i)]; a = (pan + 1) * np.pi / 4
    s = np.outer(x, (np.cos(a), np.sin(a))) * g * 1.2
    mix[i:i + len(x)] += s; send[i:i + len(x)] += s * rev


def band(x, lo, hi, p=4):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1e-3)) ** p) / (1 + (f / hi) ** p), len(x))


def noise(d, lo, hi):
    x = band(rng.standard_normal(round(d * SR)), lo, hi); return x / np.abs(x).max()


def air(d, f0, f1, peak=.6, width=.75, f2=None):
    """やわらかい風。中心の高さが f0 -> f1（-> f2）と動く。"""
    m, hop = 4096, 1024; L_ = round(d * SR); x = rng.standard_normal(L_ + m); y = np.zeros(L_ + m); w = np.hanning(m); fr = np.maximum(np.fft.rfftfreq(m, 1 / SR), 1)
    for i in range(0, L_, hop):
        u = i / L_; c = f0 * (f1 / f0) ** min(u / peak, 1) * (1 if f2 is None or u < peak else (f2 / f1) ** ((u - peak) / (1 - peak))) if f2 else f0 * (f1 / f0) ** u
        y[i:i + m] += np.fft.irfft(np.fft.rfft(x[i:i + m] * w) * np.exp(-(np.log2(fr / c) / width) ** 2) / np.sqrt(c)) * w
    y = y[:L_]; u = np.linspace(0, 1, L_); y *= np.where(u < peak, np.sin(np.pi / 2 * u / peak) ** 2, np.cos(np.pi / 2 * (u - peak) / (1 - peak)) ** 2)
    return y / np.abs(y).max()


def kalimba(f, d=.55, soft=1.0):
    """親指ピアノ風。まるい基音と、すぐ消える上の倍音。"""
    t = T(d * 4); x = np.sin(2 * np.pi * f * t) * np.exp(-t / d) + .30 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (d * .5)) + .24 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / .035) * soft
    return x * np.minimum(t / .003, 1)


def thock(f=190, g=1.0):
    """木やキーボードのような、乾いた「コトッ」。"""
    t = T(.16); return (np.sin(2 * np.pi * (f * t + f * .012 * (1 - np.exp(-t / .012)))) * np.exp(-t / .028) + .5 * noise(.16, 400, 5200) * np.exp(-t / .009) * g) * np.minimum(t / .0015, 1)


def drop(f, d=.05):
    """水滴のような、下から上へ跳ねる「ポッ」。"""
    t = T(.28); return np.sin(2 * np.pi * np.cumsum(f * (1 + .55 * (1 - np.exp(-t / .03)))) / SR) * np.exp(-t / d) * np.minimum(t / .004, 1)


def soft_boom(d=2.6, f=49):
    t = T(d); ph = 2 * np.pi * (f * t + 30 * .07 * (1 - np.exp(-t / .07))); e = np.minimum(t / .006, 1) * np.exp(-t / (d / 4.5))
    return .62 * np.sin(ph) * e + .20 * np.sin(2 * ph) * e + .10 * np.sin(3 * ph) * e ** 1.4 + .16 * noise(d, 120, 900) * np.exp(-t / .05) * np.minimum(t / .004, 1)


def pad(t0, t1, deg, g, a=.8, r=.9, open_=0.0):
    """和音の敷き。open_ > 0 で、後半ほど明るく開く。"""
    if BGM: return
    t = T(min(t1, DUR) - t0); u = t / t[-1]; x = np.zeros((len(t), 2))
    for i in deg:
        f = note(i, 73.42)
        for c in (0, 1):
            for k in range(3): x[:, c] += np.sin(2 * np.pi * f * (1 + rng.uniform(-.0018, .0018)) * t + rng.uniform(0, 6))
            for h in (2, 3, 4): x[:, c] += (.22 / h + open_ * u ** 2 / h) * np.sin(2 * np.pi * h * f * (1 + rng.uniform(-.001, .001)) * t + rng.uniform(0, 6))
    x *= (np.sin(np.pi / 2 * np.clip(t / a, 0, 1)) ** 2 * np.sin(np.pi / 2 * np.clip((t[-1] - t) / r, 0, 1)) ** 2)[:, None] * g / (len(deg) * 3)
    i = round(t0 * SR); x = x[:n - i]; mix[i:i + len(x)] += x; send[i:i + len(x)] += x * .35


def shimmer(t, g=.05, k=(15, 17, 19, 20, 22), step=.07):
    for j, i in enumerate(k): put(kalimba(note(i), .9, .3), t + j * step, g, (-1) ** j * .55, 1.0)


tv = np.arange(n) / SR
# 0: 完成形。やわらかい一打と、覚えやすい4音
HOOK = ((0, 10), (.25, 12), (.5, 14), (1.0, 13))
put(soft_boom(), .01, .75); pad(0, 2.5, (0, 3, 5, 7, 9), .34, .05, .7)
for t, i in HOOK: put(kalimba(note(i), .7), .04 + t, .24, .2 * (-1) ** i, .7)
# 1: 巻き戻し。風と、逆再生の音の粒が駆け下りる
put(air(1.35 / SPD, 2600, 260, .3, .8), 1.95 / SPD, .34)
for j in range(20):
    u = (j / 19) ** .85; put(kalimba(note(19 - j), .10, .4)[:round(.16 * SR)][::-1], (1.98 + u * 1.12) / SPD, .10, .6 * np.sin(j), .5)
put(thock(120), 3.25 / SPD, .55, 0, .6); put(soft_boom(1.4, 55), 3.25 / SPD, .38)
# 2: 地面
put(air(1.9 / SPD, 140, 620, .55, .8), at(50), .32); put(kalimba(note(0), 1.2), at(56), .28, 0, .7); pad(at(52), at(92), (0, 3, 5), .24, .8, .7)
# 3: 塔。高くなるほど音階を上がる。木の打音と親指ピアノを16分で
t0, t1 = at(84 + 60 / 453 * 166), at(84 + 393 / 453 * 166); beats = np.arange(grid(t0), t1 - .06, .125) if BGM else np.linspace(t0, t1, 49)[:-1]
pad(t0 - .3, t1 + .2, (0, 3, 5, 7), .26, 1.0, .25, .35)
for i, t in enumerate(beats):
    u = i / len(beats); k = 5 + int(u * 11); step = (0, 2, 1, 3)[i % 4]; acc = i % 4 == 0
    put(thock(150 + 130 * u, .8), t, .34 if acc else .15, .35 * (-1) ** i, .2); put(kalimba(note(k + step), .34), t, .20 if acc else .12, .45 * np.sin(i * 1.7), .6)
put(air(t1 - t0, 260, 1900, .97, .7), t0, .15); put(soft_boom(2.6, 49), t1, .78); shimmer(t1, .085, (15, 17, 19, 22, 24)); pad(t1, at(300), (0, 4, 5, 7, 9), .30, .05, 1.2)
# 4: 建物。水滴の粒が拍に乗って増えていく
a, b = grid(at(240)), at(370); g16 = .125 if BGM else .1224; m = int((b - a) / g16)
for j in range(m):
    u = j / m
    for _ in range(1 + (rng.random() < .25 + .7 * np.sin(np.pi * u))):
        put(drop(note(int(rng.integers(5, 16))), rng.uniform(.035, .06)), a + j * g16 + rng.uniform(0, .012), rng.uniform(.10, .19), rng.uniform(-.8, .8), .4)
    if j % 4 == 0: put(thock(105 + 5 * (j // 4 % 3)), a + j * g16, .34, 0, .35)
pad(at(300) - .8, at(412), (2, 4, 6, 8), .26, .9, 1.0)
# 5: 樹木。葉がそっと揺れる
a, b = grid(at(304)), at(424)
for j in range(int((b - a) / (g16 * 2))): put(noise(.30, 900, 6500) * np.hanning(round(.30 * SR)) ** 1.5, a + j * g16 * 2, .10 if j % 2 else .065, .7 * np.sin(j * 1.3), .5)
for j, i in enumerate((12, 14, 13, 16, 15, 18)): put(kalimba(note(i), .5), at(376) + j * g16 * 2, .11, .5 * (-1) ** j, .8)
# 6: 質感。大きくほどける風と、和音の切り替わり
put(air(2.5 / SPD, 240, 2400, .55, .9, 900), at(406), .36); shimmer(at(434), .06, (10, 12, 14, 15, 17, 19, 20, 22), .11); pad(at(412), at(512), (0, 3, 5, 7, 9, 11), .32, 1.0, 1.4)
# 7: 投光器が下から順に点く
for i in range(7): put(thock(170 + 14 * i, .9), grid(at(464 + i * 6)), .32, .3 * (-1) ** i, .3); put(kalimba(note(7 + i), .6), grid(at(464 + i * 6)), .15, .3 * (-1) ** i, .8)
pad(at(500), at(612), (1, 3, 5, 8, 10), .30, 1.2, 1.0); shimmer(at(548), .05, (12, 14, 17, 19, 22), .16)
# 8: 祝田通りへ舞い降りる
put(air(3.4 / SPD, 180, 1400, .74, .95, 220), at(566), .58); put(soft_boom(2.2, 46), at(636), .62)
# 9: 車と並んで走る。すれ違うたびに柔らかい風が左右へ抜け、足取りのような拍が続く
t0, t1 = at(638), at(742); g8 = .25; pad(t0 - .4, t1 + .5, (1, 3, 5, 8), .32, .8, .8, .15)
put(noise(t1 - t0, 55, 260) * np.sin(np.pi * np.linspace(0, 1, round((t1 - t0) * SR))) ** .6, t0, .11, 0, .1)
for j in range(0 if BGM else int((t1 - t0) / g8)):
    t = t0 + j * g8
    put(thock((112, 176, 130, 176)[j % 4], .9), t, (.32, .16, .24, .16)[j % 4], .15 * (-1) ** j, .25); put(kalimba(note((6, 8, 9, 11, 8, 10, 12, 9)[j % 8]), .38), t, .13, .5 * np.sin(j * 1.9), .6)
for j, f in enumerate((652, 666, 680, 696, 710, 726)):
    x = air(.8 / SPD, 900, 420, .45, .8); u = np.linspace(-1, 1, len(x)); sd = 1 if j % 3 else -1; i0 = round((at(f) - .36 / SPD) * SR); a_ = (np.clip(sd * (.35 + .6 * u), -1, 1) + 1) * np.pi / 4
    mix[i0:i0 + len(x)] += np.column_stack([x * np.cos(a_), x * np.sin(a_)]) * .24
put(soft_boom(2.2, 46), at(752), .72); put(kalimba(note(2), 1.1), at(752), .20, 0, .8)
# 10: 足元からてっぺんへ。和音が開きながら上がり、展望台を通る所で風が抜ける
t0, t1 = at(760), at(828); pad(t0 - .4, t1 + .15, (0, 3, 5, 7, 10), .36, .5, .2, .75); put(air(t1 - t0 + .1, 200, 2100, .96, .8), t0, .30)
seq = np.arange(grid(t0), t1 - .05, .25 if BGM else .125)
for i, t in enumerate(seq):
    u = i / len(seq); put(kalimba(note(5 + int(u * 13) + (0, 2, 1)[i % 3]), .40), t, .10 + .10 * u, .6 * np.sin(i * 2.1), .7)
    if i % 2 == 0: put(thock(130 + 150 * u, .6), t, .16, 0, .3)
for f, g in ((784, .30), (807, .24)): put(air(.7, 500, 1500, .5, .8, 380), at(f) - .35, g, .3)
# 11: てっぺん -> 引きの夜景。冒頭と同じ4音で終わり、頭へつながる
put(air(1.8 / SPD, 1500, 260, .35, .9), t1 - .05, .40); tf = 37.25 / SPD if BGM else at(859)
put(soft_boom(3.0, 49), tf, .62); pad(tf - .05, DUR, (0, 3, 5, 7, 9, 12), .30, .08, .35)
for t, i in HOOK: put(kalimba(note(i), .9), tf + .03 + t, .26, .2 * (-1) ** i, .9)
shimmer(tf + 1.25, .045, (17, 19, 20, 22, 24), .10)

L_ = round(2.4 * SR); tt = np.arange(L_) / SR                             # 暗めで長い残響
for c in (0, 1):
    ir = band(rng.standard_normal(L_), 220, 3800) * np.exp(-tt / .55) * np.minimum(tt / .012, 1); ir /= np.sqrt((ir ** 2).sum())
    mix[:, c] += np.fft.irfft(np.fft.rfft(send[:, c], n + L_) * np.fft.rfft(ir, n + L_), n + L_)[:n] * .75
f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); eq = 1 / (1 + (36 / f) ** 4) / (1 + (f / 15000) ** 4) * (1 - .22 * np.exp(-(np.log2(f / 3200) / .75) ** 2))
mix = np.fft.irfft(np.fft.rfft(mix, axis=0) * eq[:, None], n, axis=0)
mix *= np.minimum(1, np.minimum(tv / .004, (DUR - tv) / .18))[:, None]
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.8) * .85) * .85
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
