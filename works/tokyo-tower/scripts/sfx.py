"""効果音をすべて計算で作る（素材音源は不使用）。captions.py --cut=night の時間割に合わせる。

usage: sfx.py <出力.wav>
"""
import sys, wave
import numpy as np

SR, FPS, N_REW, DUR = 48000, 24, 30, 714 / 24
n = int(SR * DUR); mix = np.zeros((n, 2)); send = np.zeros((n, 2)); rng = np.random.default_rng(333)
at = lambda f: (f - 1 + (N_REW if f >= 49 else 0)) / FPS                 # 3Dのコマ番号 -> 動画の秒


def put(x, t, g=1.0, pan=0.0, rev=.25):
    i = int(t * SR); x = x[:max(0, n - i)]; a = (pan + 1) * np.pi / 4
    s = np.outer(x, (np.cos(a), np.sin(a))) * g * 1.2
    mix[i:i + len(x)] += s; send[i:i + len(x)] += s * rev


T = lambda d: np.arange(round(d * SR)) / SR
env = lambda t, a, d: np.minimum(t / a, 1) * np.exp(-t / d)


def band(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(F / (1 + (lo / np.maximum(f, 1e-3)) ** 4) / (1 + (f / hi) ** 4), len(x))


def noise(d, lo, hi):
    x = band(rng.standard_normal(round(d * SR)), lo, hi); return x / np.abs(x).max()


def sweep(d, f0, f1, peak=.6, width=.8):
    """通り過ぎる風のような音。中心の高さが f0 から f1 へ動く。"""
    m, hop = 2048, 512; L = round(d * SR); x = rng.standard_normal(L + m); y = np.zeros(L + m); w = np.hanning(m); fr = np.fft.rfftfreq(m, 1 / SR)
    for i in range(0, L, hop):
        c = f0 * (f1 / f0) ** (i / L); g = np.exp(-(np.log2(np.maximum(fr, 1) / c) / width) ** 2)
        y[i:i + m] += np.fft.irfft(np.fft.rfft(x[i:i + m] * w) * g) * w
    y = y[:L]; u = np.linspace(0, 1, L); y *= np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.5)
    return y / np.abs(y).max()


def boom(d=2.2, f=46):
    t = T(d); ph = 2 * np.pi * (f * t + 34 * .055 * (1 - np.exp(-t / .055)))
    e = env(t, .003, d / 5)            # 小さなスピーカーでも聞こえるよう、倍音と打撃音を混ぜる
    return .34 * np.tanh(3 * np.sin(ph) * e) + .22 * np.sin(2 * ph) * e + .14 * np.sin(4 * ph) * e ** 1.5 + .30 * noise(d, 150, 1800) * env(t, .002, .05)


def metal(f, d=.5, hard=1.0):
    """鉄骨を打つ音。鐘のような割り切れない倍音。"""
    t = T(d * 2); x = sum(a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t / (d / (1 + .5 * k)))
                          for k, (r, a) in enumerate(((1, .6), (2.76, .8), (5.40, .5), (8.93, .3), (13.3, .15))))
    return (x * .4 + noise(len(t) / SR, 2500, 9000) * np.exp(-t / .006) * hard) * np.minimum(t / .001, 1)


def pop(f, d=.09):
    t = T(d * 5); return np.sin(2 * np.pi * (f * t + f * .5 * .02 * (1 - np.exp(-t / .02)))) * env(t, .002, d) + .15 * noise(len(t) / SR, 800, 4000) * np.exp(-t / .008)


def click(f=2400):
    t = T(.06); return (np.sin(2 * np.pi * f * t) * .5 + noise(.06, 1500, 9000)) * env(t, .0005, .006)


def bell(f, d=1.4):
    t = T(d * 2.5); return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (d / r ** .6)) for r, a in ((1, 1), (2.0, .35), (3.01, .15), (4.2, .06))) * np.minimum(t / .004, 1)


def pad(t0, t1, notes, g, a=.8, r=.8):
    t = T(t1 - t0); x = np.zeros((len(t), 2))
    for f in notes:
        for k in range(4):
            for c in (0, 1): x[:, c] += np.sin(2 * np.pi * f * (1 + rng.uniform(-.0025, .0025)) * t + rng.uniform(0, 6)) + .3 * np.sin(4 * np.pi * f * (1 + rng.uniform(-.002, .002)) * t + rng.uniform(0, 6))
    x *= (np.clip(t / a, 0, 1) * np.clip((t1 - t0 - t) / r, 0, 1))[:, None] ** 1.5 * g / (len(notes) * 4)
    i = int(t0 * SR); x = x[:n - i]; mix[i:i + len(x)] += x; send[i:i + len(x)] += x * .4


D = 73.42                                                               # レ。全体の調をそろえる
city = noise(DUR, 70, 420)                                              # 遠い街のざわめき: 夜と夕景だけ
tv = np.arange(n) / SR
night = np.interp(tv, (0, .15, 1.9, 2.4, at(500), at(566), at(684) - .2, DUR), (.0, 1, 1, 0, 0, .7, 1, .0))
mix += np.outer(city * night, (1, .92)) * .10

# 冒頭の完成形
put(boom(2.4), .02, .75); pad(0, 2.3, (D, D * 1.5, D * 2, D * 3), .20, .15, .5)
for i, f in enumerate((D * 8, D * 12, D * 10)): put(bell(f, .8), .25 + i * .22, .05, (-.4, .4, 0)[i], .8)
# 巻き戻し
put(sweep(1.3, 5500, 350, .35, .7), 2.0, .50); r = T(1.25); put(np.sin(2 * np.pi * np.cumsum(1300 * (.16 ** (r / 1.25))) / SR) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 26 * r))) * np.minimum(r / .05, 1) * np.clip((1.25 - r) / .05, 0, 1), 2.0, .045)
put(boom(1.2, 52), 3.25, .55); put(click(), 3.25, .30)
# 地面
put(sweep(1.7, 110, 900, .45, .9), at(52), .50); put(noise(1.8, 40, 170) * np.sin(np.pi * np.linspace(0, 1, int(1.8 * SR))) ** 2, at(55), .30)
# 塔: 高さに合わせて音程が上がる鉄骨の音。区切りの高さで強く打つ
t0, t1 = at(84 + 60 / 453 * 166), at(84 + 393 / 453 * 166); beats = np.arange(t0, t1 - .05, .125)
scale = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24]
for i, t in enumerate(beats):
    u = (t - t0) / (t1 - t0); acc = i % 4 == 0
    put(metal(D * 4 * 2 ** (scale[int(u * 10.99)] / 12), .30 if acc else .12, 1 if acc else .6), t, .30 if acc else .11, .5 * np.sin(i * 2.4), .35)
t = T(t1 - t0); put(np.sin(2 * np.pi * np.cumsum(D * 2 * 4 ** (t / t[-1])) / SR) * (t / t[-1]) ** 2 * .6 + sweep(t1 - t0, 300, 3500, .97, .8) * .8, t0, .16)
put(boom(2.0, 50), t1, .75); put(metal(D * 8, 1.6), t1, .38, 0, .8); put(bell(D * 16, 1.2), t1, .07, 0, .9)
# 道路と建物: 中心から外へ、だんだん密に
put(sweep(2.6, 500, 1800, .4, .6), at(230), .16, -.3); a, b = at(240), at(368)
for u in np.sort(rng.beta(1.6, 1.4, 120)): put(pop(D * rng.choice((2, 2.4, 3, 4, 4.8, 6)), rng.uniform(.04, .09)), a + u * (b - a), rng.uniform(.06, .17), rng.uniform(-.8, .8), .2)
for i in range(6): put(boom(.8, 58), a + (b - a) * (i + .5) / 6, .26)
# 樹木: 葉のざわめき
a, b = at(300), at(425)
for u in rng.uniform(0, 1, 46): put(noise(.35, 2200, 8000) * np.hanning(int(.35 * SR)), a + u * (b - a - .35), rng.uniform(.08, .17), rng.uniform(-.9, .9), .3)
# 質感が付く波 / 昼
put(sweep(2.3, 250, 6500, .62, .8), at(408), .42); pad(at(420), at(560), (D * 2, D * 3, D * 4, D * 5), .14, 1.2, 1.4)
for i in range(9): put(bell(D * (8, 10, 12, 15, 16, 18, 20, 24, 30)[i], .7), at(430) + i * .10, .030, -.8 + i * .2, .9)
# 投光器: 下から順に点灯
for i in range(7): put(click(900), at(464 + i * 6), .22, (-.3, .3)[i % 2]); put(metal(D * 3 * 2 ** (scale[i] / 12), .12, .3), at(464 + i * 6), .10)
t = T(at(566) - at(500)); put((np.sin(2 * np.pi * 100 * t) + .5 * np.sin(2 * np.pi * 200 * t) + .25 * np.sin(2 * np.pi * 300 * t)) * (t / t[-1]) ** 1.5 * np.clip((t[-1] - t) / .12, 0, 1), at(500), .09)
put(boom(1.8, 48), at(566), .40)
# 夕 -> 夜: 低く沈み、窓明かりがまたたく
pad(at(545), DUR, (D, D * 1.5, D * 2, D * 3, D * 4.5), .24, 1.6, .5); put(sweep(2.6, 1600, 180, .7, .8), at(566), .26)
for u in np.sort(rng.beta(2, 1.2, 26)): put(bell(D * rng.choice((16, 18, 20, 24, 30, 32)), .35), at(576) + u * 3.2, rng.uniform(.010, .028), rng.uniform(-.9, .9), .9)
put(boom(2.6, 46), at(625), .85); put(metal(D * 8, 1.8, .4), at(625), .20, 0, .9)
for i, f in enumerate((8, 12, 16)): put(bell(D * f, 1.5), at(625) + i * .16, .07, (-.4, .4, 0)[i], .9)
# 字幕が切り替わる時の小さな音
for s in (3.6, 9.7, 14.0, 16.9, 18.8, 21.0, 22.6, 24.4): put(click(3200), s + N_REW / FPS, .07)

m = int(1.6 * SR); tt = np.arange(m) / SR                               # 残響
for c in (0, 1):
    ir = band(rng.standard_normal(m), 180, 6000) * np.exp(-tt / .38); ir /= np.sqrt((ir ** 2).sum()); L = n + m
    mix[:, c] += np.fft.irfft(np.fft.rfft(send[:, c], L) * np.fft.rfft(ir, L), L)[:n] * .8
mix *= np.minimum(1, np.minimum(tv / .01, (DUR - tv) / .25))[:, None]
mix = np.column_stack([band(mix[:, c], 38, 19000) for c in (0, 1)])
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.7) * 1.1) * .8
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
