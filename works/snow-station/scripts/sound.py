"""効果音を numpy だけで合成する（素材音源なし）  usage: python3 sound.py out.wav
列車の位置は anim.py の yt と同じ式。排気は動輪の回転角、継ぎ目の音は車輪の通過時刻から決める。"""
import sys,wave,numpy as np
SR=48000; DUR=12.; N=int(SR*DUR); T=np.arange(N)/SR; rg=np.random.default_rng(5); CS=343.
CUT1,CUT2=5.5,8.5; RD,PH0=.76,0.
AX=[.95,3.9,5.5,7.1,8.85,11.2,12.75,14.1,15.5]+[17+c*18.6+d for c in range(3) for d in(1.8,3.9,14.1,16.2)]
def pos(k,t):
    if k==0: t=t-1; return 125-33*t+1.85*t*t
    if k==1: return 13.5-7.2*(t-CUT1)
    u=t-CUT2; return 39-(8.5*u+1.15*u*u)-72.2
WIN=((0,CUT1),(CUT1,CUT2),(CUT2,DUR)); CAM=((2.36,9.8),(-2.95,5.8),(2.42,32.3)); RIGHT=((1,0),(.85,-.53),(-1,0))
def rel(k,y,x=0.):
    """聞き手から見た距離と左右(-1..1)"""
    dx,dy=x-CAM[k][0],y-CAM[k][1]; d=np.sqrt(dx*dx+dy*dy+2.); return d,(dx*RIGHT[k][0]+dy*RIGHT[k][1])/d
def filt(x,lo,hi,o=2.):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR)+1e-6; return np.fft.irfft(X/np.sqrt(1+(lo/f)**(2*o))/np.sqrt(1+(f/hi)**(2*o)),len(x))
def noise(n,lo,hi,o=2.): x=filt(rg.standard_normal(n),lo,hi,o); return x/x.std()
def smooth(x,s): n=int(s*SR)|1; w=np.hanning(n+2)[1:-1]; w/=w.sum(); p=np.pad(x,n//2,mode='edge'); m=len(p)+n; return np.fft.irfft(np.fft.rfft(p,m)*np.fft.rfft(w,m),m)[n-1:n-1+len(x)]
def conv(x,h): n=len(x)+len(h); return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)]
pan=lambda p:(np.cos((np.clip(p,-1,1)*.75+1)*np.pi/4),np.sin((np.clip(p,-1,1)*.75+1)*np.pi/4))
BUS={}
def bus(n): return BUS.setdefault(n,np.zeros((2,N)))
def hit(name,s,t,g,p):
    i=int(t*SR)
    if i<0 or i>=N: return
    s=s[:N-i]; l,r=pan(p); b=bus(name); b[0,i:i+len(s)]+=s*g*l; b[1,i:i+len(s)]+=s*g*r
def dull(fn):
    """同じ音の 近/中/遠 3種類(遠いほど高音が減る)"""
    return [[filt(s,30,h,1.5) for s in fn] for h in(3200,1500,750)]
near=lambda d:0 if d<14 else 1 if d<45 else 2
def chuff():
    n=int(.34*SR); t=np.arange(n)/SR; a=(1-np.exp(-t/.007)); e=a*np.exp(-t/.034); r=a*np.exp(-t/.075)
    return noise(n,220,1100,1.5)*e*1.15+noise(n,600,2200,1.5)*r*.20+np.sin(2*np.pi*(62*t+1.1*(1-np.exp(-t/.03))))*np.exp(-t/.045)*a*1.1
def modal(fs,ds,gs,noi,n=.4):
    n=int(n*SR); t=np.arange(n)/SR; x=sum(g*np.sin(2*np.pi*f*t*rg.uniform(.985,1.015)+rg.uniform(0,.6))*np.exp(-t/d) for f,d,g in zip(fs,ds,gs)); return (x+noi*noise(n,250,1500)*np.exp(-t/.014))*(1-np.exp(-t/.0016))
CH=dull([chuff() for _ in range(8)]); CL=dull([modal((88,176,318,540,905),(.050,.042,.034,.026,.020),(.95,.85,.75,.42,.20),.60) for _ in range(8)])
RO=dull([modal((430,742,1190),(.05,.035,.022),(.5,.3,.14),.2,.25) for _ in range(6)])
EV=[]
def crossings(k,fn,lo,hi):
    """fn(t) が整数をまたぐ時刻"""
    t=np.linspace(lo,hi,int((hi-lo)*2000)); f=np.floor(fn(t)); j=np.nonzero(np.diff(f))[0]; return t[j],f[j+1].astype(int)
for k,(a,b) in enumerate(WIN):
    lo=a-.6 if k else 0.      # 音は秒速343mで遅れて届くので、少し前から数える
    per=4 if k==1 else 2                              # 速い場面は1回転2打に間引く(うなりを防ぐ)
    ts,ix=crossings(k,lambda t:(-pos(k,t)/RD+PH0)/(2*np.pi)*per,lo,b)
    for t,i in zip(ts,ix):
        d,p=rel(k,pos(k,t)+1.1); ta=t+d/CS
        if a<=ta<b: hit('chuff',CH[near(d)][rg.integers(8)],ta,(1. if i%2==0 else .78)*(5.5/(d+2.5))**.85*rg.uniform(.9,1.1),p); EV.append(('chuff',ta))
    if k==1:
        ts,ix=crossings(k,lambda t:(-pos(k,t)/RD+PH0)/(2*np.pi)*2,lo,b)
        for t,i in zip(ts,ix):
            d,p=rel(k,pos(k,t)+5.5); ta=t+d/CS
            if a<=ta<b: hit('rod',RO[near(d)][rg.integers(6)],ta,.5*(3.6/(d+.6)),p)
    for n,ax in enumerate(AX):
        for J in np.arange(7.5-25*4,7.5+25*6,25):
            ts,_=crossings(k,lambda t:(J-(pos(k,t)+ax))/1e3,lo,b)
            for t in ts:
                d,p=rel(k,J); ta=t+d/CS
                if a<=ta<b: hit('clack',CL[near(d)][rg.integers(8)],ta,(.62 if n<9 else 1.)*(4.2/(d+1.2))*rg.uniform(.85,1.1),p); EV.append(('clack',ta))
# 連続音: 走行のうなり・蒸気・粉雪・風
def track(f):
    y=np.zeros(N)
    for k,(a,b) in enumerate(WIN): m=(T>=a)&(T<b); y[m]=f(k,T[m])
    return y
def body(k,t):
    """列車全長(約72m)のうち、聞き手に一番近い点"""
    y=pos(k,t); c=CAM[k][1]; return np.clip(c,y,y+72)
dB=smooth(track(lambda k,t:rel(k,body(k,t))[0]),.09); pB=smooth(track(lambda k,t:rel(k,body(k,t))[1]*.8),.12); dC=smooth(track(lambda k,t:rel(k,pos(k,t)+3.)[0]),.09); pC=smooth(track(lambda k,t:rel(k,pos(k,t)+3.)[1]),.12)
def cont(name,lo,hi,g,p,w=.35,mod=None):
    l,r=pan(p); m=noise(N,lo,hi); b=bus(name); mod=1 if mod is None else mod
    b[0]+=(m*(1-w)+noise(N,lo,hi)*w)*g*l*mod; b[1]+=(m*(1-w)+noise(N,lo,hi)*w)*g*r*mod
wob=smooth(rg.standard_normal(N),.05); wob=1+.25*wob/wob.std()
cont('rumble',45,170,.30*(4/(dB+1))**.8,pB,mod=np.clip(wob,.4,1.8)); cont('rumble',180,620,.13*(4/(dB+1))**1.1,pB,mod=np.clip(wob,.4,1.8))
cont('steam',700,2300,.15*(3.5/(dC+.8))**1.25,pC,.5); cont('steam',260,900,.09*(3.5/(dC+.8)),pC,.5); cont('spray',900,2600,.05*(3.5/(dB+.8))**1.5,pB,.6)
gu=smooth(rg.standard_normal(N),1.6); gu=(gu-gu.min())/(gu.max()-gu.min()); cont('wind',90,420,.020+.022*gu,0*T,.9); cont('wind',420,900,.006+.010*gu,.5*np.sin(T*.5),.8)
# 汽笛: 5音の和音。近づく時は高く、遠ざかる時は低く聞こえる
def whistle(t0,ln,dop,g,p,hi):
    n=int((ln+.9)*SR); t=np.arange(n)/SR; e=np.clip(t/.11,0,1)**1.5*np.where(t<ln,1,np.exp(-(t-ln)/.13)); bend=1-.045*np.exp(-t/.07)-.05*np.clip((t-ln)/.35,0,1); vib=1+.0022*np.sin(2*np.pi*5.1*t)
    x=np.zeros(n)
    for f,a in((311.1,1.),(370.,.9),(466.2,.85),(554.4,.55),(622.3,.45)):
        ph=2*np.pi*np.cumsum(f*dop*bend*vib*(1+.0012*smooth(rg.standard_normal(n),.03)/.02))/SR; x+=a*(np.sin(ph)+.28*np.sin(2*ph+.5)+.10*np.sin(3*ph+1.))
    x=(x/2.6+.10*noise(n,350,1500))*e*(1+.05*np.sin(2*np.pi*11*t)); x=filt(x,120,hi)
    hit('whistle',x,t0,g,p)
    for dl,gg,pp in((.42,.34,.8),(.86,.22,-.8),(1.45,.12,.5)): hit('whistle',filt(x,150,900),t0+dl,g*gg,pp)   # 山からのこだま
whistle(1.05,1.25,1.085,.34,-.25,1500); whistle(9.95,.85,.965,.15,.25,1000)
# 谷の残響(雪が高音を吸う)
def ir(ln,hi,pre): n=int(ln*SR); t=np.arange(n)/SR; h=filt(rg.standard_normal(n)*np.exp(-t*6.9/ln),120,hi,1.); h[:int(pre*SR)]*=np.linspace(0,1,int(pre*SR)); return h/np.sqrt((h**2).sum())
SEND=dict(chuff=.13,clack=.10,rod=.12,rumble=.05,steam=.06,spray=0,wind=0,whistle=.55); GAIN=dict(chuff=.95,clack=1.05,rod=.75,rumble=.27,steam=.50,spray=.6,wind=1.5,whistle=.33)
def mix(mute=()):
    dry=sum(b*GAIN[k] for k,b in BUS.items() if k not in mute); snd=sum(b*GAIN[k]*SEND[k] for k,b in BUS.items() if k not in mute); rg2=ir(2.6,1100,.03),ir(2.6,1100,.03)
    return dry+np.stack([conv(snd[c],rg2[c]) for c in(0,1)])
def finish(y,drive):
    y=np.stack([filt(c,32,9000,1.5) for c in y])*drive; pk=np.abs(y).max(0); thr=.72; w=int(.006*SR)       # 先読みつきの柔らかい頭打ち
    from numpy.lib.stride_tricks import sliding_window_view as sw; pm=sw(np.pad(pk,w,mode='edge'),2*w+1).max(1); g=np.minimum(1,thr/np.maximum(pm,1e-9)); g=smooth(g,.012); y=np.clip(y*g,-.84,.84)
    return y*(np.clip(T/.5,0,1)**.7*np.clip((DUR-T)/.75,0,1)**1.3)
def save(p,y):
    with wave.open(p,'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(y.T,-1,1)*32767).astype('<i2').tobytes())
if __name__=='__main__':
    y=finish(mix(),float(sys.argv[2]) if len(sys.argv)>2 else 1.); save(sys.argv[1],y)
    rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
    print('0.5秒ごとの音量dB',[round(float(rms(y[:,i:i+SR//2]))) for i in range(0,N,SR//2)])
    for k,b in BUS.items(): print(f'{k:8s}',[round(float(rms(b[:,i:i+SR]*GAIN[k]))) for i in range(0,N,SR)])
    F=np.abs(np.fft.rfft(y.mean(0)))**2; f=np.fft.rfftfreq(N,1/SR); tot=F.sum(); print('帯域% <300 / 300-2k / 2-5k / 5k-:',*[round(100*float(F[(f>=a)&(f<b)].sum()/tot),2) for a,b in((0,300),(300,2000),(2000,5000),(5000,24000))]); print('peak',round(float(np.abs(y).max()),3),'events',{n:sum(e[0]==n for e in EV) for n in('chuff','clack')})
