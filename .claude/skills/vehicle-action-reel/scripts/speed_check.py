#!/usr/bin/env python3
"""速さの見え方を、描く前に計算する
usage: python3 speed_check.py 時速km [fps=24] [タイヤ直径m=0.72] [シャッター(0〜1)=0.5]"""
import sys,math
a=[float(x) for x in sys.argv[1:]]
if not a: sys.exit(__doc__)
kmh,fps,dia,sh=(a+[24,.72,.5][len(a)-1:])[:4]; v=kmh/3.6; d=v/fps; rev=d/(math.pi*dia)
print(f'時速{kmh:g}km = 秒速{v:.1f}m / 1コマ {d:.2f}m / ぶれる長さ {d*sh:.2f}m')
print(f'車輪: 1コマに {rev:.2f}回転、ぶれる角度 {rev*sh*360:.0f}度',end=' → ')
print('motion_steps は4以上' if rev*sh>.4 else 'motion_steps は2〜3' if rev*sh>.1 else '棒の数によっては逆回転に見えるので注意')
print(f'間隔が {d:.2f}m, {d/2:.2f}m, {d/3:.2f}m の繰り返し模様は、止まって見える。縁石や支柱はこの値を避ける')
print('横に置いたカメラの前を通る時(50mm相当): '+' / '.join(f'{r}m離れると1コマで画面幅の{d/(r*36/50)*100*16/9:.0f}%' for r in(3,6,10,20))+'  (縦画面。100%を超えると1コマしか写らない)')
