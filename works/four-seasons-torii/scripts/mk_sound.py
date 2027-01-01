"""制作過程版(28秒・8小節)の音。音色と仕上げは sound.py をそのまま使い、曲の並びと効果音だけ時間割(mk_time.py)に合わせる
usage: python mk_sound.py 出力の頭"""
import os; import mk_time as K
_s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound.py')).read().replace('SR,DUR,B=48000,14.0,.875','SR,DUR,B=48000,28.0,.875'); _a=_s.index('# ---- 曲'); _b=_s.index('# ---- 残響'); exec(_s[:_a])
at=lambda b,q=0:b*4*B+q*B; F=lambda f:f/24
CH=[(43,(59,62,66,69)),(47,(57,62,66,73)),(40,(55,59,62,66)),(45,(55,59,64,66))]*2
SHK=noise(.10,4800,10000)*np.hanning(round(.10*SR)); RIM=noise(.12,500,2400)*np.exp(-T(.12)/.03)*np.minimum(T(.12)/.003,1); KK=kick()
LV=(0,.25,.6,.7,.75,.0,.45,.75)   # 小節ごとの拍の強さ(質感の場面でいったん静かに)
for b,(r,c) in enumerate(CH):
    d=2.2 if b==0 else 4; put('bgm',rhodes(c,d*B,(.4,.2,.3,.4,.5,.25,.35,.5)[b]),at(b),1.0,rev=.5); put('bgm',bass(r,min(2.3,d)*B),at(b),.30,rev=.02)
    if b: put('bgm',bass(r+(7 if r<45 else 0),.9*B),at(b,2.5),.22,rev=.02)
    if b in(2,3,4,6,7): put('bgm',rhodes([m+12 for m in c[1:3]],1.2,.4),at(b,2.5),.22,rev=.6)
    g=LV[b]
    if g:
        for q in((0,2.5) if g<.7 else (0,1.5,2)): put('bgm',KK,at(b,q),g,0,.02)
        for q in((3,) if g<.5 else (1,3)): put('bgm',RIM,at(b,q),.34*g,.1,.6)
        for e in range(16): put('bgm',SHK,at(b,e/4)+(.018 if e%2 else 0),(.11,.04,.075,.05)[e%4]*g*1.3,-.35,.15)
MEL={0:((0,78),(.5,81),(1,83),(1.5,86)),1:((1.5,78),(2.5,76),(3.5,74)),2:((0,74),(1,78),(2,81),(3,83)),3:((0,81),(.5,83),(1,86),(2.5,83),(3.5,81)),4:((0,86),(1.5,83),(2.5,81),(3.5,78)),5:((0,81),(1.5,78),(2.5,76)),6:((0,74),(.5,78),(1,81),(1.5,83),(2.5,86),(3.25,83)),7:((0,86),(1,83),(2,90),(2.5,88),(3,86),(3.5,81))}
for b,ph in MEL.items():
    for q,m in ph:
        put('bgm',koto(m-12),at(b,q),.50,.12,.6)
        for j,g in((1,.12),(2,.05)): put('bgm',koto(m-12),at(b,q)+j*.75*B,g,(-1)**j*.55,.5)
# ---- 効果音
def thock(f=190,g=1.): t=T(.16); return (np.sin(2*np.pi*(f*t+f*.012*(1-np.exp(-t/.012))))*np.exp(-t/.028)+.5*noise(.16,400,4600)*np.exp(-t/.009)*g)*np.minimum(t/.0015,1)
P5=(62,64,66,69,71); nt=lambda i:P5[i%5]+12*(i//5)
put('sfx',boom(),0,.45,0,.3)
put('sfx',air(1.6,2400,260,.3),F(K.REW)-.08,.34)                                      # 巻き戻し
for j in range(18): u=(j/17)**.85; put('sfx',kalimba(nt(18-j),.10)[:round(.16*SR)][::-1],F(K.REW)+u*1.25,.09,.6*np.sin(j),.5)
put('sfx',thock(120),F(K.LAY),.5,0,.6); put('sfx',boom(1.6,55),F(K.LAY),.34)
put('sfx',air(1.7,150,620,.55),F(K.LAY+8),.28)                                        # 地面と水面が広がる
for j in range(9): put('sfx',thock(150+9*j,.8),F(K.PIL)+j*.219,.20 if j%2 else .30,.3*(-1)**j,.25); put('sfx',kalimba(nt(3+j),.34),F(K.PIL)+j*.219,.11,.4*np.sin(j*1.7),.6)   # 柱が伸びる
for i,f in enumerate((K.NUKI,K.SHIM,K.KASA)): put('sfx',air(.55,500,1400,.8),F(f)-.44,.12); put('sfx',thock(170-22*i),F(f),.62,(-.2,.2,0)[i],.45); put('sfx',boom(1.1,64-5*i),F(f),.26+.08*i)   # 貫・島木・笠木が載る
for j,m in enumerate((86,90,93)): put('sfx',bell(m,1.),F(K.ROPE_)+.09*j,.07,.4*(-1)**j,.9)     # しめ縄と紙垂
for i,o in enumerate((0,5,10.5,21,31.5)):                                              # 灯籠が並ぶ
    for s in(-1,1): put('sfx',thock(210+14*i,.7),F(K.LAN+o)+.10+.03*(s>0),.30,.55*s,.3); put('sfx',kalimba(nt(6+i),.4),F(K.LAN+o)+.10,.09,.5*s,.7)
put('sfx',air(1.9,110,420,.8),F(K.NOI)-.15,.42); put('sfx',boom(2.4,46),F(K.NOI),.42)     # 山が立ち上がる
x=noise(1.75,350,3200)*np.linspace(.3,1,round(1.75*SR))*np.hanning(round(1.75*SR))**.5; x*=.55+.45*band(rng.random(len(x)),.1,40); pn=np.linspace(-.8,.8,len(x)); put('sfx',np.column_stack([x*np.sqrt((1-pn)/2),x*np.sqrt((1+pn)/2)]),F(K.ERO),.34,0,.3)   # 浸食が左から右へ
for j in range(16): u=j/16; put('sfx',thock(230+12*(j%5),.5),F(K.TRE+3)+u*1.45,.20,.8*np.sin(j*2.1),.3); put('sfx',noise(.26,800,5200)*np.hanning(round(.26*SR))**1.5,F(K.TRE+3)+u*1.45,.13,.8*np.sin(j*1.3),.5)   # 木が生える
put('sfx',air(1.9,240,2100,.6),F(K.LOOK)-.1,.34)                                       # 質感が広がる
for j in range(8): put('sfx',kalimba(nt((10,12,13,14,16,17,18,20)[j]),.6),F(K.LOOK+6)+j*.11,.065,(-1)**j*.55,1.)
w_=air(3.6,180,480,.6); put('sfx',np.column_stack([w_,np.roll(w_,900)]),F(K.DUSK),.17,0,.2)          # 日が暮れて風
for i,o in enumerate((0,5.25,10.5,15.75,18)):                                             # 灯籠が手前から灯る
    if i<4: put('sfx',thock(170+16*i,.6),F(K.LIT+o),.26,.3*(-1)**i,.3); put('sfx',noise(.35,300,2400)*np.exp(-T(.35)/.09),F(K.LIT+o),.06,0,.4); put('sfx',bell(nt(8+2*i),.9),F(K.LIT+o),.11,.35*(-1)**i,.8)
for i,f in enumerate((K.SPR,K.SUM,K.AUT)): put('sfx',air(1.3,260,1700,.62),F(f)-.80,.30,0,.4); put('sfx',bell((86,81,83)[i],1.3),F(f)+.02,.16,.15*(-1)**i,.9)
for t,m in((23.3,86),(23.9,83),(24.2,88)): x=T(.3); f=hz(m); put('sfx',np.sin(2*np.pi*np.cumsum(f*(1+.4*(1-np.exp(-x/.03))))/SR)*np.exp(-x/.05)*np.minimum(x/.004,1),t,.08,.5*np.sin(m),.8)
for j in range(7): put('sfx',kalimba((81,83,86,88,90,93)[j*5%6],.45),24.75+j*.21,.045,.8*np.sin(j*2.3),1.)
for t in(26.4,27.0): put('sfx',noise(1.4,900,5000)*np.hanning(round(1.4*SR))**1.5,t,.05,.5*np.sin(t*3),.4)
exec(_s[_b:].replace('range(14)','range(28)').replace('range(4)]','range(8)]'))
