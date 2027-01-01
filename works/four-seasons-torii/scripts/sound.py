"""四季リールの音。すべて計算で合成(既存の曲・音源は不使用)。cg-portfolio の bgm.py / sfx_soft.py の作り方を元にした、輪になる14秒
1季節=1小節=3.5秒(1拍 .875秒=21コマ)。書き込みを14秒で折り返すので、余韻も最後→最初へつながる
usage: python3 sound.py 出力の頭   -> 頭_bgm.wav 頭_sfx.wav 頭.wav(-14LUFS)"""
import sys,wave,subprocess,re,numpy as np
SR,DUR,B=48000,14.0,.875; n=round(SR*DUR); rng=np.random.default_rng(5); T=lambda d:np.arange(round(d*SR))/SR; hz=lambda m:440*2**((m-69)/12)
bus={k:np.zeros((n,2)) for k in('bgm','sfx')}; send={k:np.zeros((n,2)) for k in bus}
def put(k,x,t,g=1.,pan=0.,rev=.3):
    if x.ndim==1: a=(pan+1)*np.pi/4; x=np.outer(x,(np.cos(a),np.sin(a)))
    i=(round(t*SR)+np.arange(len(x)))%n; np.add.at(bus[k],i,x*g); np.add.at(send[k],i,x*g*rev)
def band(x,lo,hi,p=4): f=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft((np.fft.rfft(x,axis=0).T/(1+(lo/np.maximum(f,1e-3))**p)/(1+(f/hi)**p)),len(x)).T
def noise(d,lo,hi): x=band(rng.standard_normal(round(d*SR)),lo,hi); return x/np.abs(x).max()
def rhodes(ns,d,br=.5):
    t=T(d+.8); y=np.zeros((len(t),2)); rel=np.clip((d+.8-t)/.8,0,1)**1.5
    for j,m in enumerate(ns):
        f=hz(m); x=np.sin(2*np.pi*f*t+(br*1.5*np.exp(-t/.4)+.12)*np.sin(2*np.pi*f*t))*np.exp(-t/2.4); w=.5+.2*np.sin(2*np.pi*.6*t+j); y+=np.column_stack([x*np.sqrt(1-w),x*np.sqrt(w)])
    return y*(np.minimum(t/.01,1)*rel)[:,None]/len(ns)
def koto(m,d=.55):
    """箏のような弦: 弾いた直後だけ明るく、わずかに音程が下がって落ち着く"""
    t=T(d*4); f=hz(m); ph=2*np.pi*f*(t+.0009*(1-np.exp(-t/.05))*2); return sum(a*np.sin(k*ph)*np.exp(-t*(1/d)*(1+.55*(k-1))) for k,a in((1,1),(2,.5),(3,.30),(4,.13),(5,.07)))*np.minimum(t/.002,1)*.6
def kalimba(m,d=.6): t=T(d*4); f=hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t/d)+.3*np.sin(4*np.pi*f*t)*np.exp(-t/(d*.5)))*np.minimum(t/.004,1)
def bass(m,d): t=T(d+.1); f=hz(m); return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-t/.3)+.12*np.sin(6*np.pi*f*t)*np.exp(-t/.15))*np.minimum(t/.012,1)*np.clip((d+.1-t)/.1,0,1)
def kick(): t=T(.45); return np.sin(2*np.pi*(47*t+62*.035*(1-np.exp(-t/.035))))*np.exp(-t/.14)*np.minimum(t/.003,1)*np.clip((.45-t)/.06,0,1)
def boom(d=2.8,f=52): t=T(d); ph=2*np.pi*(f*t+30*.07*(1-np.exp(-t/.07))); e=np.minimum(t/.008,1)*np.exp(-t/(d/4.5)); return .6*np.sin(ph)*e+.22*np.sin(2*ph)*e+.1*np.sin(3*ph)*e
def bell(m,d=1.6): t=T(d*2.5); f=hz(m); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/(d*q)) for r,a,q in((1,.6,1),(2.01,.35,.6),(2.76,.22,.35),(5.4,.07,.08)))*np.minimum(t/.004,1)
def air(d,f0,f1,peak=.5):
    m,h=4096,1024; L=round(d*SR); x=rng.standard_normal(L+m); y=np.zeros(L+m); w=np.hanning(m); fr=np.maximum(np.fft.rfftfreq(m,1/SR),1)
    for i in range(0,L,h): u=i/L; c=f0*(f1/f0)**(min(u/peak,1) if u<peak else 1-.8*(u-peak)/(1-peak)); y[i:i+m]+=np.fft.irfft(np.fft.rfft(x[i:i+m]*w)*np.exp(-(np.log2(fr/c)/.8)**2)/np.sqrt(c))*w
    y=y[:L]; u=np.linspace(0,1,L); y*=np.where(u<peak,np.sin(np.pi/2*u/peak)**2,np.cos(np.pi/2*np.clip((u-peak)/(1-peak),0,1))**2); return y/np.abs(y).max()
at=lambda bar,beat=0:bar*4*B+beat*B
# ---- 曲: レの5音音階。和音は1小節にひとつ(後半は2つ)
CH=[(43,(59,62,66,69)),(47,(57,62,66,73)),(40,(55,59,62,66)),(45,(55,59,64,66))]
SHK=noise(.10,4800,10000)*np.hanning(round(.10*SR)); RIM=noise(.12,500,2400)*np.exp(-T(.12)/.03)*np.minimum(T(.12)/.003,1); K=kick()
for b,(r,c) in enumerate(CH):
    put('bgm',rhodes(c,4*B,(.2,.4,.3,.5)[b]),at(b),1.0,rev=.5)
    if b in(1,3): put('bgm',rhodes([m+12 for m in c[1:3]],1.2,.4),at(b,2.5),.24,rev=.6)
    put('bgm',bass(r,2.3*B),at(b),(.22,.32,.30,.34)[b],rev=.02); put('bgm',bass(r+(7 if r<45 else 0),.9*B),at(b,2.5),(.10,.24,.21,.26)[b],rev=.02)
    kq,rq=((),()) if b==0 else ((0,2.5),(1,3)) if b<3 else ((0,1.5,2),(1,)); g=(0,.62,.5,.75)[b]
    for q in kq: put('bgm',K,at(b,q),g,0,.02)
    for q in rq: put('bgm',RIM,at(b,q),.34*g,.1,.6)
    if b:
        for e in range(16): put('bgm',SHK,at(b,e/4)+(.018 if e%2 else 0),(.11,.04,.075,.05)[e%4]*g*1.3 if at(b,e/4)<12.2 else 0,-.35,.15)
MEL=[((0,81),(1.5,78),(2.5,76)),((0,74),(.5,78),(1.5,81),(2.5,83),(3.25,81)),((.5,86),(1.5,83),(2.5,81),(3.5,78)),((0,78),(.5,81),(1,83),(1.5,86),(2,90),(3,88),(3.5,86))]
for b,ph in enumerate(MEL):
    for q,m in ph:
        put('bgm',koto(m-12),at(b,q),.52 if b else .46,.12,.6)
        for j,g in((1,.12),(2,.05)): put('bgm',koto(m-12),at(b,q)+j*.75*B,g,(-1)**j*.55,.5)
# ---- 効果音
def step_(kind):
    if kind=='snow': x=sum(np.pad(noise(.05,500,3200)*np.hanning(2400)*rng.uniform(.4,1),(int(o*SR),0))[:round(.24*SR)] if len(np.pad(np.zeros(2400),(int(o*SR),0)))>=round(.24*SR) else np.pad(np.pad(noise(.05,500,3200)*np.hanning(2400)*rng.uniform(.4,1),(int(o*SR),0)),(0,round(.24*SR)-2400-int(o*SR))) for o in np.linspace(0,.17,9)); return x+.5*noise(.24,90,300)*np.exp(-T(.24)/.05)
    if kind=='stone': return (np.sin(2*np.pi*150*T(.16))*np.exp(-T(.16)/.025)+.5*noise(.16,300,2600)*np.exp(-T(.16)/.018))*np.minimum(T(.16)/.003,1)
    if kind=='grass': return noise(.26,700,4200)*np.hanning(round(.26*SR))**1.4*.8
    x=noise(.34,900,6000)*np.hanning(round(.34*SR)); return x*(.25+1.5*(band(rng.random(len(x)),0.1,90)>.52))
for s in range(16):
    k=('snow','stone','grass','leaf')[s//4]; put('sfx',step_(k),s*B+.02,(.42,.30,.20,.24)[s//4]*(1 if s%2 else .85),.22*(-1)**s,.2)
for b in range(4):   # 季節の切り替わり: 風が抜け、鈴がひとつ
    t=at(b); put('sfx',air(1.5,260,1700,.62),t-.93,.30,0,.4); put('sfx',bell((86,86,81,83)[b],1.3),t+.02,.17,.15*(-1)**b,.9)
    for j,m in enumerate((86,90,93)): put('sfx',kalimba(m,.5),t+.12+.09*j,.05,(-1)**j*.6,1.)
wind=air(4.6,180,520,.5); put('sfx',np.column_stack([wind,np.roll(wind,900)]),-.6,.16,0,.2)            # 冬の風
for t,m in((3.9,81),(4.75,86),(5.6,83),(6.2,88)): x=T(.3); f=hz(m); put('sfx',np.sin(2*np.pi*np.cumsum(f*(1+.4*(1-np.exp(-x/.03))))/SR)*np.exp(-x/.05)*np.minimum(x/.004,1),t,.09,.5*np.sin(m),.8)   # 春の水滴
t=T(3.6); trill=np.sin(2*np.pi*2950*t+.6*np.sin(2*np.pi*31*t))*(.5+.5*np.sin(2*np.pi*31*t))**2*np.clip(np.sin(2*np.pi*t/.875-.6)*3,0,1)*np.sin(np.pi*t/3.6)**.5; put('sfx',np.column_stack([trill*.5,trill]),6.95,.020,0,.7)   # 夏の虫(ごく小さく)
for j in range(11): put('sfx',kalimba((81,83,86,88,90,93)[j*5%6],.45),7.2+j*.291,.045,.8*np.sin(j*2.3),1.)   # 蛍
for t in(10.6,11.5,12.6): put('sfx',noise(1.5,900,5200)*np.hanning(round(1.5*SR))**1.5*(.4+.6*rng.random(round(1.5*SR))),t,.055,.5*np.sin(t*3),.4)   # 葉擦れ
put('sfx',boom(),12.25,.50,0,.3); put('bgm',rhodes((50,57,62,66,69),1.7,.6),12.25,.55,rev=.8)
# ---- 残響(輪のまま畳み込む)と音量
L=round(2.6*SR); tt=np.arange(L)/SR; f=np.maximum(np.fft.rfftfreq(n,1/SR),1); eq=1/(1+(32/f)**4)/(1+(f/14000)**4)*(1-.2*np.exp(-(np.log2(f/3200)/.8)**2))
irs=[]
for c in(0,1): ir=band(rng.standard_normal(L),230,4000)*np.exp(-tt/.6)*np.minimum(tt/.015,1); irs.append(ir/np.sqrt((ir**2).sum()))
def save(p,x):
    with wave.open(p,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.clip(-1,1)*32767).astype('<i2').tobytes())
out={}
for k in bus:
    x=bus[k].copy()
    for c in(0,1): x[:,c]+=np.fft.irfft(np.fft.rfft(send[k][:,c])*np.fft.rfft(irs[c],n),n)*.7
    out[k]=np.fft.irfft(np.fft.rfft(x,axis=0)*eq[:,None],n,axis=0)
o=sys.argv[1]; mix=out['bgm']*.9+out['sfx']*1.15; g=.5/np.abs(mix).max()
def lufs(p): return [float(re.findall(k+r':\s+(-?[\d.]+)',subprocess.run(['ffmpeg','-hide_banner','-stream_loop','2','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr)[-1]) for k in('I','Peak')]
for _ in range(4):   # -14LUFSへ。上はなめらかに抑える
    lim=lambda x:np.tanh(x/.80)*.80; save(o+'.wav',lim(mix*g)); I,pk=lufs(o+'.wav'); g*=10**((-14-I)/20)
save(o+'_bgm.wav',lim(out['bgm']*.9*g)); save(o+'_sfx.wav',lim(out['sfx']*1.15*g))
x=mix*g; P=np.abs(np.fft.rfft(x.sum(1)))**2; print('LUFS',I,'peak dBTP',pk,'2-5kHz %',round(100*P[(f>2000)&(f<5000)].sum()/P.sum(),2),'>300Hz %',round(100*P[f>300].sum()/P.sum(),1),'つなぎ目の段差',float(np.abs(lim(x)[0]-lim(x)[-1]).max().round(4)))
print('1秒ごとRMS dB',[round(20*np.log10(np.sqrt((lim(x)[i*SR:(i+1)*SR]**2).mean())),1) for i in range(14)]); 
for k in out: print(k,[round(20*np.log10(np.sqrt(((out[k]*g)[int(i*3.5*SR):int((i+1)*3.5*SR)]**2).mean())),1) for i in range(4)])
