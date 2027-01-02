"""水面の中だけ春の音。すべて計算で合成(既存の曲・音源は不使用)。輪になる8秒。
音色と仕上げは四季の鳥居の sound.py を読み込んで使う(元のファイルは変えない)
usage: python3 sound.py 出力の頭   -> 頭_bgm.wav 頭_sfx.wav 頭.wav(-14LUFS)"""
import os
src=open(os.path.dirname(os.path.abspath(__file__))+'/../../four-seasons-torii/scripts/sound.py').read()
def cut(a,b): assert src.count(a)==1 and src.count(b)==1; return src.index(a),src.index(b)
i,j=cut('# ---- 曲','# ---- 残響'); head,tail=src[:i],src[j:]
for a,b in(('DUR,B=48000,14.0,.875','DUR,B=48000,8.0,1.0'),): assert head.count(a)==1; head=head.replace(a,b)
for a,b in(('for i in range(14)]','for i in range(8)]'),('i*3.5*SR','i*2*SR'),('(i+1)*3.5*SR','(i+1)*2*SR')): assert tail.count(a)==1,a; tail=tail.replace(a,b)
exec(head)
# 動画の時刻 = (コマ-20)/24。assemble.py が20コマ目から始めるため
D1,D2=2.0-20/24,7.85-20/24
# ---- 曲: 長く伸びる和音だけ。前半は冬(開いた響き)、出会いのあと春(3度が入って温まる)
for t,d,ns,g in((D2+.05,2.2,(50,57,64,69),.8),(D1,3.2,(43,59,62,66,69),1.),(D1+3.0,2.9,(47,57,62,66,73),.8)): put('bgm',rhodes(ns,d,.3),t,g,rev=.8)
for t,m,d in((D1,43,2.6),(D1+3.0,47,2.4)): put('bgm',bass(m,d),t,.22,rev=.05)
for t,m in((D1+1.0,69),(D1+1.5,74),(D1+2.5,78),(D1+3.5,76),(D1+4.0,74),(D1+4.75,69)): put('bgm',koto(m,.7),t,.34,.15*(-1)**m,.8)
# ---- 効果音: 雪は下がる音、花びらは上がる音。同じ音で水面に出会う
def drop(f,g,t):
    x=T(.5); y=np.sin(2*np.pi*np.cumsum(f*(1+.55*(1-np.exp(-x/.035))))/SR)*np.exp(-x/.07)*np.minimum(x/.004,1); put('sfx',y,t,g,0,1.); put('sfx',boom(1.6,70),t,g*.5,0,.4)
for D,g,N in((D1,1.,4),(D2,.9,5)):
    for k in range(1,N): 
        t=D-k*.27; dn=(81,83,86,90,93)[k]; up=(81,78,74,71,69)[k]
        put('sfx',kalimba(dn,.45),t,.085*g*(1-.13*k),-.55,1.); put('sfx',kalimba(up,.55),t+.09,.10*g*(1-.13*k),.55,1.)
    drop(430,.50*g,D); put('sfx',bell(81,1.5),D+.02,.16*g,0,1.); put('sfx',bell(74,1.8),D+.05,.10*g,.2,1.)
    for k,m in enumerate((78,81,86,90)): put('sfx',kalimba(m,.5),D+.28+.19*k,.06*g*.8**k,(-1)**k*.6,1.)      # 広がる波紋
put('sfx',air(1.5,240,1500,.55),D2-.15,.24,0,.4)                                                                # 波紋が画面いっぱいに広がる
w=band(rng.standard_normal(n),150,520); w/=np.abs(w).max(); tt=np.arange(n)/SR; a=.6+.4*np.sin(2*np.pi*(tt/8-.2)); put('sfx',np.column_stack([w*a,np.roll(w,1300)*a]),0,.13,0,.2)  # 雪の夜の静かな空気(輪)
bus['bgm']*=.6; send['bgm']*=.6      # 静かな場面なので、水滴と鈴を和音より前に出す
exec(tail)
