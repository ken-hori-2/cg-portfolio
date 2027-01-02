"""時間割。映像(anim.py)と音(sound.py)が同じ数字を使う。24fps・336コマ=14秒"""
FPS,N=24,336
CUT=dict(chair=(0,30),wheels=(30,68),wrap=(68,112),halo=(112,140),visor=(140,166),chase=(166,190),wheel=(190,208),onboard=(208,232),pan=(232,250),drone=(250,276),under=(276,296),empty=(296,336))
A0,A1,DUR=14,136,22          # 組み上がりの始まり・終わり、部品1つが来るのにかかるコマ
LAUNCH=153                   # 走り出すコマ
V=80.                        # 走っている時の速さ m/s
import math
def t0(u): return A0+u*(A1-DUR-A0)/.80      # FLYの順番(0〜.80) → 動き出すコマ
def land(u): return t0(u)+DUR                # 着くコマ
def reach(u):
    """残りの距離の割合。近くまで来て一瞬ためてから、吸い付く"""
    if u<=0: return 1.
    if u>=1: return 0.
    return .09+.91*(1-u/.72)**2.6 if u<.72 else .09*(1-((u-.72)/.28)**3)
