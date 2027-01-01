"""チルハウス。120BPM(1拍=12コマ)・ニ短調。既存の曲やループは使わず、すべて計算で作る
usage: python3 mk/bgm.py OUT.wav   小節(2秒)の割り付けは reel.py の場面に合わせてある
0-1.25 完成映像 / -2 巻き戻し / 2-6 駅 / 6-9 機関車 / 9 質感 / 10-13 照明(ドラムなし、A7で汽笛を待つ) / 13-16 完成映像(全部鳴る) / 16 最後の和音"""
import sys,wave,numpy as np
SR,BEAT=48000,.5; S16=BEAT/4; DUR=34.5; N=round(SR*DUR); rng=np.random.default_rng(7); TT=np.arange(N)/SR
T=lambda d:np.arange(round(d*SR))/SR
hz=lambda m:440*2**((m-69)/12)
def filt(x,lo,hi,p=4): n=x.shape[-1]; f=np.fft.rfftfreq(n,1/SR); return np.fft.irfft(np.fft.rfft(x)/(1+(lo/np.maximum(f,1e-3))**p)/(1+(f/hi)**p),n)
def noise(d,lo,hi): x=filt(rng.standard_normal(round(d*SR)),lo,hi); return x/np.abs(x).max()
B={k:np.zeros((2,N)) for k in('kick','bass','chord','pad','hat','perc','lead')}; SEND=np.zeros((2,N)); kicks=[]
at=lambda bar,s=0:bar*2+s*S16+(.013 if s%2 else 0)          # 裏の16分を少し遅らせて跳ねさせる
def put(k,x,t,g=1.,p=0.,rev=0.):
    i=round(t*SR); x=np.atleast_2d(x)
    if i>=N: return
    x=x[:,:N-i]; a=(p+1)*np.pi/4; a=np.stack([x[0]*np.cos(a)*1.414,x[-1]*np.sin(a)*1.414])*g; B[k][:,i:i+a.shape[1]]+=a; SEND[:,i:i+a.shape[1]]+=a*rev
# 和音: Dm9 / B♭maj7 / Gm9 / A7  (低音, 上の音)
DM,BB,GM,A7=(38,(53,57,60,64)),(34,(53,57,62,65)),(31,(53,58,62,65)),(33,(52,55,61,64))
CH=[DM,A7,DM,BB,GM,A7,DM,BB,GM,A7,BB,GM,A7,DM,BB,GM,DM,DM]
def saw(f,t,h=18): return sum(np.sin(2*np.pi*f*k*t+k*k*.7)/k for k in range(1,h+1) if f*k<9000)
def stab(notes,d,cut):
    """ハウスのオルガン+のこぎり波の短い和音。cut=明るさ"""
    t=T(d+.35); y=[]
    for det in(-.0035,.0035): y.append(sum(saw(hz(m)*(1+det),t,12)*.30+np.sin(2*np.pi*hz(m)*t)*.8+.35*np.sin(4*np.pi*hz(m)*t) for m in notes)/len(notes))
    y=np.stack(y); lo=filt(y,120,cut*.45,2.); hi=filt(y,120,cut,2.); e=np.exp(-t/.09); return (lo*(1-e)+hi*e)*np.minimum(t/.004,1)*np.clip((d+.35-t)/.35,0,1)**2*np.exp(-t/(d*1.6+.1))
def pad(notes,d,cut=1100):
    t=T(d); return np.stack([filt(sum(saw(hz(m)*(1+q),t+j*.37,9)+saw(hz(m)*(1-q*.7),t+j*.11,9) for j,m in enumerate(notes))/len(notes)/2,140,cut,2.) for q in(.003,.005)])*np.clip(t/.35,0,1)*np.clip((d-t)/.35,0,1)
def bass(m,d): t=T(d+.05); f=hz(m); return np.tanh(1.5*(np.sin(2*np.pi*f*t)+.55*np.sin(4*np.pi*f*t)*np.exp(-t/.16)+.32*np.sin(6*np.pi*f*t)*np.exp(-t/.09)+.15*np.sin(8*np.pi*f*t)*np.exp(-t/.05)))*np.minimum(t/.005,1)*np.clip((d+.05-t)/.05,0,1)
def kick(): t=T(.40); return np.tanh(1.5*(np.sin(2*np.pi*(49*t+110*.026*(1-np.exp(-t/.026))))*np.exp(-t/.15)+noise(.40,900,3800)*np.exp(-t/.003)*.25))*np.clip((.40-t)/.08,0,1)*np.minimum(t/.001,1)
def chuffhat(a): t=T(.16); return filt(noise(.16,1100,9500),900,9500)*np.exp(-t/(.020+.030*a))*np.minimum(t/.003,1)          # 蒸気の「シュッ」をハイハット代わりに
def rail(m): t=T(.25); return (np.sin(2*np.pi*hz(m)*t)*np.exp(-t/.045)+.5*np.sin(2*np.pi*hz(m)*2.76*t)*np.exp(-t/.02)+.3*noise(.25,300,2200)*np.exp(-t/.006))*np.minimum(t/.001,1)
def pluck(m,d=.30): t=T(d*4); f=hz(m); return (np.sin(2*np.pi*f*t+1.1*np.exp(-t/.06)*np.sin(4*np.pi*f*t))*np.exp(-t/d))*np.minimum(t/.003,1)
K=kick(); CLAP=sum(np.pad(noise(.24,750,4200)*np.exp(-T(.24)/(.010 if k<2 else .065)),(round(k*.011*SR),round((2-k)*.011*SR))) for k in range(3)); CLAP/=np.abs(CLAP).max(); OPEN=noise(.24,6000,13000)*np.exp(-T(.24)/.075)*np.minimum(T(.24)/.003,1)
def K4(b,beats=(0,1,2,3),g=1.):
    for q in beats: kicks.append(b*2+q*.5); put('kick',K,b*2+q*.5,g)
def rhodes(notes,d,br=.5):
    """エレピ。打鍵で少しだけ倍音が立ち、すぐ丸くなる。左右にゆっくり揺れる"""
    t=T(d+.6); y=np.zeros((2,len(t))); rel=np.clip((d+.6-t)/.6,0,1)**1.5; wow=.0012*np.sin(2*np.pi*.55*t)/(2*np.pi*.55)
    for j,m in enumerate(notes): f=hz(m); u=t+wow; x=np.sin(2*np.pi*f*u+(br*1.6*np.exp(-t/.35)+.16)*np.sin(2*np.pi*f*u))*np.exp(-t/2.2)+.22*np.sin(np.pi*2*f*1.003*u)*np.exp(-t/1.2); w=.5+.2*np.sin(2*np.pi*.8*t+j); y+=np.stack([x*np.sqrt(1-w),x*np.sqrt(w)])
    return y*np.minimum(t/.008,1)*rel/len(notes)*1.6
def sub(m,d): t=T(d+.10); f=hz(m); x=np.sin(2*np.pi*f*t)+.42*np.sin(4*np.pi*f*t)*np.exp(-t/.5)+.16*np.sin(6*np.pi*f*t)*np.exp(-t/.25); return np.tanh(x*1.3)*np.minimum(t/.012,1)*np.clip((d+.10-t)/.10,0,1)
def kick(): t=T(.50); return np.tanh(1.3*np.sin(2*np.pi*(46*t+70*.034*(1-np.exp(-t/.034))))*np.exp(-t/.19))*np.clip((.50-t)/.1,0,1)*np.minimum(t/.003,1)
K=kick(); RIM=filt(noise(.20,350,2300),300,2300)*np.exp(-T(.20)/.045)*np.minimum(T(.20)/.003,1); OPEN=noise(.26,4200,9000)*np.exp(-T(.26)/.07)*np.minimum(T(.26)/.006,1)
SW=.022                                                     # 裏の16分の遅れ。深めに跳ねさせて、のんびりさせる
at=lambda bar,s=0:bar*2+s*S16+(SW if s%2 else 0)
def drums(b,lv,steps=16):
    """lv 1=キック 2=+蒸気のシェイカー 3=+手拍子・裏のハット"""
    for s in range(steps):
        if s%4==0: K4(b,(s//4,),.9)
        if lv>=2: put('hat',filt(chuffhat(.9 if s%4==0 else .35),500,6000),at(b,s),(.16,.05,.11,.06)[s%4],(-.35,.35)[s%2],.15)
        if lv>=3 and s%4==2: put('hat',OPEN,at(b,s),.10,.2,.15)
        if lv>=3 and s in(4,12): put('perc',RIM,at(b,s),.40,0,.45)
        if lv>=2 and s in(3,8+3): put('perc',rail(45 if s==3 else 40),at(b,s),.11,(-.4,.4)[s>8],.5)                 # 遠いレールの継ぎ目
def low(b,g=.55,steps=16):
    root=CH[b][0]; root+=12 if root<33 else 0
    for s,d,o in((0,.42,0),(6,.30,0),(11,.16,7),(14,.20,12 if root<38 else 0)):
        if s<steps: put('bass',sub(root+o,d),at(b,s),g*(1 if s==0 else .8))
def keys(b,br,g,steps=16,pat=((0,.85),(7,.28),(10,.55))):
    for s,d in pat:
        if s<steps: put('chord',rhodes(CH[b][1],d,br),at(b,s),g*(1 if s==0 else .72),0,.40)
MOT={0:((3,69),(6,72),(10,74)),1:((2,77),(6,76),(11,72))}   # まばらな旋律。2小節で1組
def lead(b,g,k=0,steps=16):
    for s,m in MOT[k%2]:
        if s>=steps: continue
        m={72:73,77:76}.get(m,m) if CH[b] is A7 else {69:70,76:74,72:74}.get(m,m) if CH[b] is GM else {69:70,76:77}.get(m,m) if CH[b] is BB else m
        for j,q in enumerate((1.,.45,.22)): put('lead',rhodes((m,),.45,.35),at(b,s)+j*.375,g*q,(.05,-.55,.55)[j],.6)
wide=lambda b,c,g,d=2.3:put('pad',pad((CH[b][0]+12,)+CH[b][1],d,c),b*2,g,0,.45)
# レコードの針のざらつき(全体を通して、ごく小さく)
put('hat',(rng.random(N)>.99993)*rng.uniform(-1,1,N),0,.10); put('pad',noise(DUR,500,4000),0,.012)
# 冒頭: 完成映像。深いキックと和音、そのまま逆再生で巻き戻る
drums(0,3); low(0); keys(0,.55,.62); wide(0,900,.34); lead(0,.24); drums(1,2,4); low(1,.5,3)
rv=rhodes(DM[1],1.5,.4)+np.pad(pad(DM[1],2.1,1000),((0,0),(0,0)))*.6; rv=rv[:,::-1][:,-round(1.45*SR):]; put('chord',rv*np.linspace(.1,1,rv.shape[1])**1.6,2.52,.60,0,.4)
# 駅: 和音と空気だけで始まり、キック→低音→シェイカー→手拍子
for b,c in((2,600),(3,700),(4,800),(5,900)): wide(b,c,.42); keys(b,.25+.07*(b-2),.46,pat=((0,1.5),) if b<4 else ((0,.85),(10,.55)))
put('bass',sub(38,1.2),4.,.38); lead(2,.16); drums(3,1); low(4,.50); drums(4,2); low(5); drums(5,3,14); lead(5,.16,1)
# 機関車: 4小節の進行が回る、いちばん落ち着いたグルーヴ
for b in(6,7,8,9): drums(b,3); low(b); keys(b,.45,.60); wide(b,900,.30); lead(b,.20,b)
# 照明: 太鼓を抜いて、灯りだけの静けさ。A7で汽笛を待つ
for b,c in((10,800),(11,900),(12,1300)): wide(b,c,.56)
keys(10,.3,.50,pat=((0,1.6),)); keys(11,.3,.50,pat=((0,1.6),)); lead(10,.20,0); lead(11,.18,1); put('bass',sub(34,1.5),20.,.36); put('bass',sub(31,1.5),22.,.36); put('bass',sub(33,1.3),24.,.28)
n=T(1.9); put('hat',noise(1.9,400,5000)*(n/1.9)**2.6,24.08,.11,0,.4)
# 完成映像: 全部戻るが、音色は丸いまま
cr=T(2.4); put('hat',noise(2.4,2500,8000)*np.exp(-cr/.6),26.,.13,0,.5)
for b in(13,14,15): e=16 if b<15 else 14; drums(b,3,e); low(b,.58,e); keys(b,.60,.66,e); wide(b,1150,.38); lead(b,.25,b-13,e)
# 最後の和音と余韻
put('kick',K,32.,.9); kicks.append(32.); put('bass',sub(38,1.5)*np.linspace(1,0,round(1.6*SR))**1.3,32.,.50); put('chord',rhodes((50,)+DM[1]+(69,),2.0,.5),32.,.75,0,.7); put('pad',pad((50,)+DM[1],2.5,900),32.,.40,0,.5); put('lead',rhodes((77,),1.2,.3),32.375,.16,.2,.8)
# まとめ: キックが鳴る瞬間に他を沈ませる(ハウスの「うねり」)、残響、質感の場面のフィルター
duck=np.ones(N)
for k in kicks: i=round(k*SR); t=T(.34)[:N-i]; duck[i:i+len(t)]=np.minimum(duck[i:i+len(t)],1-(1-np.clip(t/.30,0,1)**1.6)*np.minimum(1,1-.0*t))
dk=lambda a:1-a*(1-duck)
m=round(2.2*SR); t=np.arange(m)/SR; L=1<<int(np.ceil(np.log2(N+m))); wet=[]
for c in(0,1): ir=filt(rng.standard_normal(m),220,4200,2.)*np.exp(-t/.48); ir[:round(.018*SR)]=0; ir/=np.sqrt((ir**2).sum()); wet.append(np.fft.irfft(np.fft.rfft(SEND[c],L)*np.fft.rfft(ir,L),L)[:N])
Y=B['kick']*.50+B['bass']*.42*dk(.70)+B['chord']*.95*dk(.42)+B['pad']*.95*dk(.55)+B['hat']*2.0*dk(.2)+B['perc']*.85+B['lead']*.44*dk(.25)+np.stack(wet)*.55*dk(.45)
u=np.clip((TT-18.3)/1.6,0,1); on=((TT>=18)&(TT<20)); lo=np.stack([filt(c,20,380,2.) for c in Y]); w=np.where(on,np.clip((TT-18)/.05,0,1)*(1-u**1.3),0); Y=Y*(1-w)+lo*w*1.1
Y=np.stack([filt(c,30,9500,2.) for c in Y]); Y=Y*.36/np.sqrt((Y[:,26*SR:31*SR]**2).mean())*.60; Y=np.tanh(Y*1.3)/1.3*np.clip((DUR-TT)/.9,0,1)      # 高音を丸めて、まろやかに歪ませる
if __name__=='__main__':
    with wave.open(sys.argv[1],'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(Y.T,-1,1)*32767).astype('<i2').tobytes())
    print('peak',abs(Y).max()); [print(f'{k:6s}',[round(float(20*np.log10(np.sqrt((b[:,i:i+2*SR]**2).mean())+1e-5))) for i in range(0,N,2*SR)]) for k,b in {**B,'計':Y}.items()]
