"""夜汽車のハウス。120BPM(1拍=12コマ)・ニ短調。既存の曲やループは使わず、すべて計算で作る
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
def groove(b,lv,steps=16):
    """lv 1=キックと蒸気 2=+低音 3=+手拍子・裏のハット 4=全部"""
    root,ch=CH[b]
    for s in range(steps):
        if s%4==0: K4(b,(s//4,))
        put('hat',chuffhat(1. if s%4==0 else .5 if s%4==2 else .15),at(b,s),(.30,.13,.24,.15)[s%4]*(.55+.15*lv),(-.35,.35)[s%2],.08)      # シュッ・シュッ・ポッ・ポッの4拍子
        if lv>=3 and s%4==2: put('hat',OPEN,at(b,s),.20,.15)
        if lv>=3 and s in(4,12): put('perc',CLAP,at(b,s),.42,0,.30)
        if lv>=2 and s in(0,3,8,11): put('perc',rail((50,45,50,45)[(0,3,8,11).index(s)]),at(b,s),.17 if lv<4 else .22,(-.45,-.25,.45,.25)[(0,3,8,11).index(s)],.25)          # レールの継ぎ目「ガタンゴトン」
    if lv>=2:
        for s,d,o in((2,.17,0),(3,.10,0),(6,.20,12),(7,.10,0),(10,.20,0),(13,.10,12),(14,.20,7)):
            if s<steps: put('bass',bass(root+o if root>32 else root+o+(12 if root+o<33 else 0),d),at(b,s),.50)
def stabs(b,cut,g=.5,steps=16,pat=((0,.20),(3,.12),(6,.22),(10,.14),(13,.24))):
    for s,d in pat:
        if s<steps: put('chord',stab(CH[b][1],d,cut),at(b,s),g,0,.28)
MOT=((2,69),(5,72),(7,74),(10,77),(12,76),(14,72))       # 主題。A7の時だけC→C#、F→E
def lead(b,g,cut=None,steps=16):
    for s,m in MOT:
        if s>=steps: continue
        m={72:73,77:76}.get(m,m) if CH[b] is A7 else {69:70,76:74}.get(m,m) if CH[b] is GM else {72:74}.get(m,m) if CH[b] is BB else m
        put('lead',pluck(m),at(b,s),g,(-1)**s*.3,.55); put('lead',pluck(m),at(b,s)+.375,g*.30,-(-1)**s*.6,.5)
# 冒頭: いきなり全部。5拍で切り、逆再生で巻き戻す
groove(0,4); stabs(0,3600,.55); lead(0,.20); groove(1,3,4); rv=np.concatenate([stab(DM[1],.9,2600),pad(DM[1],1.0,1500)],axis=1)[:,::-1]; rv=rv[:,-round(1.45*SR):]; put('chord',rv*np.linspace(.15,1,rv.shape[1])**1.5,2.52,.75,0,.35)
n=noise(1.4,500,7000)*np.linspace(0,1,round(1.4*SR))**2.5; put('hat',n,2.58,.20,0,.2)
# 駅: 1つずつ楽器が増える
for b,c in((2,700),(3,800),(4,900),(5,1100)): put('pad',pad(CH[b][1],2.1,c),b*2,.34,0,.3)
put('kick',K,4.,.8); kicks.append(4.); groove(3,1); groove(4,2); groove(5,3,14); stabs(4,900,.30); stabs(5,1300,.38,14); lead(2,.10)
# 機関車: フルの土台に、和音が少しずつ明るくなる
for b,c in((6,1500),(7,2000),(8,2600)): groove(b,4); stabs(b,c,.48); put('pad',pad(CH[b][1],2.05,900),b*2,.16,0,.2)
lead(7,.13); lead(8,.16)
# 質感: 前半はこもらせ、後半で一気に開く(下の MASTER で全体にかける)
groove(9,4); stabs(9,3800,.52); lead(9,.18)
# 照明: ドラムを抜いて、灯りだけの静けさ。A7でためる
for b,c in((10,800),(11,1100),(12,1700)): put('pad',pad((CH[b][0]+12,)+CH[b][1],2.1,c),b*2,.50,0,.5)
lead(10,.15); lead(11,.15); put('bass',bass(34,1.6),20.,.30); put('bass',bass(31+12-12,1.6),22.,.30)
for s in range(0,16,2): put('hat',chuffhat(.2),at(11,s),.05+.006*s,(-1)**(s//2)*.4,.3)
for s in range(8): put('perc',filt(CLAP,500,1500+300*s),at(12,8+s),.06+.030*s,0,.3)                       # 裏で刻みが詰まっていく
n=T(1.9); put('hat',noise(1.9,700,9000)*(n/1.9)**2.6,24.08,.24,0,.3)
# 完成映像: 全部鳴らす
cr=T(2.6); put('hat',noise(2.6,3000,12000)*np.exp(-cr/.7),26.,.30,0,.4)
for b in(13,14,15): groove(b,4,16 if b<15 else 14); stabs(b,4200,.56,16 if b<15 else 14); lead(b,.21,steps=16 if b<15 else 13); put('pad',pad(CH[b][1],2.05,1500),b*2,.20,0,.3)
put('chord',stab((50,57)+A7[1],.24,3600),at(15,14),.5,0,.3)
# 最後の一打と余韻
put('kick',K,32.,1.); kicks.append(32.); put('bass',bass(38,1.1)*np.linspace(1,0,round(1.15*SR))**1.3,32.,.42); put('chord',stab((50,)+DM[1]+(69,),1.2,3000),32.,.62,0,.6); put('lead',pluck(77,.7),32.,.20,.2,.8); put('lead',pluck(81,.7),32.25,.12,-.2,.8); put('pad',pad(DM[1],2.4,1000),32.,.26,0,.5)
# まとめ: キックが鳴る瞬間に他を沈ませる(ハウスの「うねり」)、残響、質感の場面のフィルター
duck=np.ones(N)
for k in kicks: i=round(k*SR); t=T(.34)[:N-i]; duck[i:i+len(t)]=np.minimum(duck[i:i+len(t)],1-(1-np.clip(t/.30,0,1)**1.6)*np.minimum(1,1-.0*t))
dk=lambda a:1-a*(1-duck)
m=round(2.2*SR); t=np.arange(m)/SR; L=1<<int(np.ceil(np.log2(N+m))); wet=[]
for c in(0,1): ir=filt(rng.standard_normal(m),220,4200,2.)*np.exp(-t/.48); ir[:round(.018*SR)]=0; ir/=np.sqrt((ir**2).sum()); wet.append(np.fft.irfft(np.fft.rfft(SEND[c],L)*np.fft.rfft(ir,L),L)[:N])
Y=B['kick']*.46+B['bass']*.34*dk(.85)+B['chord']*1.05*dk(.70)+B['pad']*.72*dk(.75)+B['hat']*1.25*dk(.25)+B['perc']*.68+B['lead']*.78*dk(.35)+np.stack(wet)*.42*dk(.6)
u=np.clip((TT-18.3)/1.5,0,1); on=((TT>=18)&(TT<20)); lo=np.stack([filt(c,20,420,2.) for c in Y]); w=np.where(on,np.clip((TT-18)/.05,0,1)*(1-u**1.3),0); Y=Y*(1-w)+lo*w*1.15
Y=np.stack([filt(c,30,15000,2.)+.75*filt(c,2400,15000,2.) for c in Y]);      # 高い方を少し持ち上げる
Y=np.tanh(Y*1.5)/1.5*np.clip((DUR-TT)/.9,0,1)
if __name__=='__main__':
    with wave.open(sys.argv[1],'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(Y.T,-1,1)*32767).astype('<i2').tobytes())
    print('peak',abs(Y).max()); [print(f'{k:6s}',[round(float(20*np.log10(np.sqrt((b[:,i:i+2*SR]**2).mean())+1e-5))) for i in range(0,N,2*SR)]) for k,b in {**B,'計':Y}.items()]
