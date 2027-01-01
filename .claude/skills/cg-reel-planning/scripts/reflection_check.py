#!/usr/bin/env python3
"""水たまり・池に映る物が、画面のどこに、どのくらいの強さで映るかを、作る前に計算する。

usage: reflection_check.py --cam 0.5 --lens 24 --horizon 0.25 [--obj 333@600 --obj 20@40] [--water 0]
  --cam      カメラの高さ(m)           --water  水面の高さ(m)
  --lens     焦点距離(mm)。縦動画の縦方向を36mmとする(Blenderの縦長画面の標準設定)
  --horizon  地平線の位置。画面の上端0〜下端1
  --obj      映したい物の「地面からの高さ@カメラからの水平距離」(m)。何度でも指定できる

前提: 平らな水面、屈折率1.33、カメラは画面の中央線上を見る。波・汚れ・泥の色は含まない。
反射率は明るさそのものではない。暗い夜に明るい看板が映れば、反射率が低くても見える。
"""
import argparse
from math import asin, atan, cos, degrees, radians, sin, tan

TOP, BOTTOM = .14, .65      # 広告向けの安全域の目安(上14%・下35%を空ける)


def fresnel(grazing_deg, n=1.33):
    """水面とのなす角(度)から反射率を返す。"""
    i = radians(90 - grazing_deg)
    t = asin(sin(i) / n)
    s = ((cos(i) - n * cos(t)) / (cos(i) + n * cos(t))) ** 2
    p = ((n * cos(i) - cos(t)) / (n * cos(i) + cos(t))) ** 2
    return (s + p) / 2


def screen_y(down_deg, lens, horizon):
    """水平から下向きの角度(度)が、画面の上端から何割の位置に来るか。"""
    pitch = atan((.5 - horizon) * 36 / lens)
    a = radians(down_deg) - pitch
    return .5 + tan(a) * lens / 36 if abs(a) < radians(89) else float("inf")


def place(y):
    if y < 0 or y > 1: return "画面の外"
    if y < TOP: return "上の表示に隠れやすい"
    if y > BOTTOM: return "下の説明文に隠れやすい"
    return "見える"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cam", type=float, required=True); p.add_argument("--water", type=float, default=0)
    p.add_argument("--lens", type=float, default=24); p.add_argument("--horizon", type=float, default=.25)
    p.add_argument("--obj", action="append", default=[])
    a = p.parse_args(); h = a.cam - a.water
    if h <= 0: p.error("カメラは水面より上に置く")
    if a.lens <= 0 or not 0 <= a.horizon <= 1: p.error("--lens は正の数、--horizon は0〜1")
    print(f"カメラは水面から{h:.2f}m / {a.lens:g}mm / 地平線は上から{a.horizon:.0%}\n")
    print("水面までの距離  反射率  画面の位置")
    for d in (.5, 1, 2, 4, 8, 16):
        g = degrees(atan(h / d)); y = screen_y(g, a.lens, a.horizon)
        print(f"{d:>10.1f}m  {fresnel(g):>5.0%}   上から{y:>4.0%}  {place(y)}")
    for o in a.obj:
        try: H, D = map(float, o.split("@")); assert H > a.water and D > 0
        except (ValueError, AssertionError): p.error(f"--obj は 高さ@距離 の形。水面より高い物だけ: {o}")
        g = degrees(atan((H - a.water + h) / D)); y = screen_y(g, a.lens, a.horizon); spot = h / tan(radians(g))
        up = degrees(atan((H - a.cam) / D)); r = fresnel(g)
        print(f"\n高さ{H:g}m・距離{D:g}mの物の先端")
        print(f"  実物    画面の上から{screen_y(-up, a.lens, a.horizon):.0%}  {place(screen_y(-up, a.lens, a.horizon))}")
        print(f"  反射    画面の上から{y:.0%}  {place(y)}。反射率{r:.0%}")
        print(f"  必要な水面  カメラから{spot:.2f}m先まで手前に広げる")
        if r < .10: print("  → 弱い。物から離れる、明るくする、先端以外を見せ場にする、のどれか")


if __name__ == "__main__": main()
