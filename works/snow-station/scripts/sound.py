"""効果音を numpy だけで合成する（素材音源なし）  usage: python3 sound.py out.wav
列車の位置は anim.py の yt と同じ式。排気は動輪の回転角、継ぎ目の音は車輪の通過時刻から決める。"""
import sys,os,subprocess,wave,numpy as np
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
sat=lambda x,g:np.tanh(x*g)/np.tanh(g)          # 軽い歪み: 低音に倍音が付き、スマホでも重さが聞こえる
def dull(fn):
    """同じ音の 近/中/遠 3種類(遠いほど高音が減る)"""
    return [[filt(s,24,h,1.5) for s in fn] for h in(4200,1700,800)]
near=lambda d:0 if d<14 else 1 if d<45 else 2
def modes(t,fs,ds,gs): return sum(g*np.sin(2*np.pi*f*rg.uniform(.99,1.01)*t+rg.uniform(0,.5))*np.exp(-t/d) for f,d,g in zip(fs,ds,gs))
def chuff():
    """排気の一打: 腹に来る低い圧力波 + 煙突の共鳴 + 荒い蒸気"""
    n=int(.55*SR); t=np.arange(n)/SR; a=1-np.exp(-t/.0045); f=46+52*np.exp(-t/.028)
    push=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.105); pipe=modes(t,(92,184,277,372),(.09,.06,.045,.035),(.8,.55,.38,.22))
    rough=1+.55*noise(n,20,75,1.); blast=noise(n,140,780,1.3)*np.exp(-t/.052)*rough; tail=noise(n,420,2600,1.1)*(np.exp(-t/.12)*.9+.5*np.exp(-((t-.05)/.05)**2))
    return sat((push*.80+pipe*.85+blast*1.35)*a,1.6)*.95+tail*a*.24
def clack():
    """車輪が継ぎ目を踏む: 地面の沈み + 台車の鉄 + レールの鳴き"""
    n=int(.6*SR); t=np.arange(n)/SR; a=1-np.exp(-t/.0011)
    thud=np.sin(2*np.pi*(44*t+1.5*(1-np.exp(-t/.022))))*np.exp(-t/.085); bogie=modes(t,(118,171,243,338),(.075,.06,.05,.04),(.9,.7,.6,.4)); rail=modes(t,(512,787,1143,1630),(.10,.075,.05,.03),(.20,.16,.11,.05))
    return sat((thud*.85+bogie*.95+noise(n,220,1700,1.2)*np.exp(-t/.016)*1.25)*a,1.8)+rail*a*1.7
def rodhit():
    n=int(.4*SR); t=np.arange(n)/SR; a=1-np.exp(-t/.0013); return sat((modes(t,(96,163),(.06,.05),(.9,.6))+modes(t,(402,655,1010,1490),(.085,.06,.04,.025),(.5,.36,.2,.1))+noise(n,250,1500)*np.exp(-t/.010)*.4)*a,1.3)
CH=dull([chuff() for _ in range(8)]); CL=dull([clack() for _ in range(8)]); RO=dull([rodhit() for _ in range(6)])
# ---- 実録音(Freesound の CC0 素材)。REAL=音源フォルダ を指定した時だけ使う ----
REAL=os.environ.get('REAL')
def rec(i,a,b): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',f'{REAL}/{i}.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,'<f4').reshape(-1,2).T.astype(float)
if REAL:
    L_=[]                                       # 470646: 排気の一打ずつを切り出し、低い圧力波だけ合成で補う
    for t0 in(56.41,57.06,58.46,59.02,59.65,60.22,60.86,61.37,61.86):
        x=rec(470646,t0-.06,t0+.44).mean(0); x=filt(x,60,9000,1.5); j=int(np.argmax(smooth(np.abs(x[:int(.25*SR)]),.012))); j=max(0,j-int(.030*SR)); x=x[j:j+int(.36*SR)]; t=np.arange(len(x))/SR; x*=np.clip(t/.006,0,1)*np.exp(-np.clip(t-.10,0,9)/.075); x/=np.sqrt((x[:int(.15*SR)]**2).mean())
        L_.append(x*.50+np.sin(2*np.pi*np.cumsum(48+40*np.exp(-t/.03))/SR)*np.exp(-t/.09)*(1-np.exp(-t/.005))*.42)
    CH=dull([L_[k%len(L_)] for k in range(8)])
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
        if a<=ta<b: hit('chuff',CH[near(d)][rg.integers(8)],ta,(1.,.66,.82,.62)[i%4]*(5.5/(d+2.5))**.85*rg.uniform(.9,1.1),p); EV.append(('chuff',ta))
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
near_=np.clip(5/(dB+1.5),0,1.25); beat=np.clip(wob,.3,2.)
def heavy(name,lo,hi,g,p,w,gain):
    """低い地鳴り。歪ませて倍音を足す"""
    l,r=pan(p); m=noise(N,lo,hi,1.6); b=bus(name); a_=noise(N,lo,hi,1.6)
    for c,q in((0,l),(1,r)): x=(m*(1-w)+(a_ if c else -a_)*w)*beat; b[c]+=filt(np.tanh(x*.9),lo*.8,hi*3.2,1.2)*g*q*gain
heavy('rumble',30,85,near_**.9,pB*.5,.25,.42); heavy('rumble',85,260,near_**1.1,pB,.3,.26); heavy('rumble',260,760,near_**1.4,pB,.4,.085)
rot=track(lambda k,t:.62+.38*np.sin(pos(k,t)/.46)); cont('roll',650,1900,.060*near_**1.6*rot,pB,.5)      # 車輪とレールがこすれる音(車輪の回転で揺れる)
cont('steam',500,2400,.15*(3.5/(dC+.8))**1.25,pC,.5); cont('steam',160,700,.13*(3.5/(dC+.8)),pC,.5); cont('spray',900,2600,.05*(3.5/(dB+.8))**1.5,pB,.6)
coc=np.exp(-((T-6.55)/.42)**2)+.55*np.exp(-((T-7.45)/.16)**2); cont('steam',300,3000,.11*coc,pC,.5)      # 目の前でシリンダーから抜ける蒸気
gu=smooth(rg.standard_normal(N),1.6); gu=(gu-gu.min())/(gu.max()-gu.min()); cont('wind',90,420,.020+.022*gu,0*T,.9); cont('wind',420,900,.006+.010*gu,.5*np.sin(T*.5),.8)
# 汽笛: 5音の和音。近づく時は高く、遠ざかる時は低く聞こえる
def whistle(t0,ln,dop,g,p,hi):
    n=int((ln+.9)*SR); t=np.arange(n)/SR; e=np.clip(t/.11,0,1)**1.5*np.where(t<ln,1,np.exp(-(t-ln)/.13)); bend=1-.045*np.exp(-t/.07)-.05*np.clip((t-ln)/.35,0,1); vib=1+.0022*np.sin(2*np.pi*5.1*t)
    x=np.zeros(n); wah=1-np.exp(-t/.16)
    for f,a in((220.,1.),(277.2,.95),(329.6,.90),(415.3,.62),(493.9,.48)):      # 大型機の5音の汽笛をまねた、低めの和音
        for det in(-.0016,.0019):
            ph=2*np.pi*np.cumsum(f*dop*(1+det)*bend*vib*(1+.0018*smooth(rg.standard_normal(n),.03)/.02))/SR+rg.uniform(0,6); x+=.5*a*(np.sin(ph)+(.42*np.sin(2*ph+.5)+.24*np.sin(3*ph+1.)+.12*np.sin(4*ph)+.06*np.sin(5*ph))*wah)
    breath=noise(n,300,2200,1.)*(.16+.30*np.exp(-t/.09)); x=sat(x/2.5,1.1)*e*(1+.07*np.sin(2*np.pi*9.3*t+.8*np.sin(4*t)))+breath*e; x=filt(x,95,hi)
    hit('whistle',x,t0,g,p)
    for dl,gg,pp in((.42,.34,.8),(.86,.22,-.8),(1.45,.12,.5)): hit('whistle',filt(x,150,900),t0+dl,g*gg,pp)   # 山からのこだま
whistle(1.0,1.55,1.085,.34,-.25,1700); whistle(9.9,1.0,.965,.17,.25,1100)
if REAL:
    BUS['whistle'][:]=0                         # 870876: 大型機の汽笛。終わりの切れ際まで本物を使う
    def rwh(t0,ln,g,p,hi,rate):
        x=rec(870876,5.05-ln*rate,5.75).mean(0); n=int(len(x)/rate); x=np.interp(np.arange(n)*rate,np.arange(len(x)),x); x=filt(x,150,hi,1.5); t=np.arange(n)/SR; x*=np.clip(t/.14,0,1)**1.4*np.clip((n/SR-t)/.12,0,1); x/=np.sqrt((x[int(.3*SR):int(.9*SR)]**2).mean())*2.2; hit('whistle',x,t0,g,p)
        for dl,gg,pp in((.42,.34,.8),(.86,.22,-.8),(1.45,.12,.5)): hit('whistle',filt(x,150,900),t0+dl,g*gg,pp)
    rwh(1.0,1.55,.36,-.25,2300,1.0); rwh(9.9,1.0,.17,.25,1300,.93)
    # 578759: 走行音の土台(近づく→通過→遠ざかる)。最後の部分だけ別の位置からつなぐ
    def bed(rs,t0,t1,g,fi,fo,flip=False):
        x=rec(578759,rs,rs+t1-t0); x=np.stack([filt(c,45,9000,1.5) for c in x]); n=min(x.shape[1],N-int(t0*SR)); x=x[:,:n]; t=np.arange(n)/SR; x=x*np.clip(t/fi,0,1)*np.clip((n/SR-t)/fo,0,1); b=bus('real'); i=int(t0*SR); b[:,i:i+n]+=(x[::-1] if flip else x)*g
    bed(8.3,.8,5.52,.55,2.2,.04); bed(13.5,5.48,8.52,1.0,.04,.04); bed(22.3,8.48,12.,1.0,.04,1.2,True); BUS['real']*=np.where(T>8.5,np.clip(5/(dB+1.),0,1)**.55,1.)      # 列車との距離で小さく
# 谷の残響(雪が高音を吸う)
def ir(ln,hi,pre): n=int(ln*SR); t=np.arange(n)/SR; h=filt(rg.standard_normal(n)*np.exp(-t*6.9/ln),120,hi,1.); h[:int(pre*SR)]*=np.linspace(0,1,int(pre*SR)); return h/np.sqrt((h**2).sum())
SEND=dict(real=.05,chuff=.16,clack=.13,rod=.12,rumble=.05,roll=.04,steam=.08,spray=0,wind=0,whistle=.6); GAIN=dict(real=.40,chuff=.74,clack=.78,rod=.55,rumble=.36,roll=1.1,steam=.62,spray=.6,wind=1.5,whistle=.36)
if REAL: GAIN.update(chuff=1.0,clack=.72,rod=.34,rumble=.26,roll=.3,steam=.35,spray=.3,whistle=.40)
def mix(mute=()):
    dry=sum(b*GAIN[k] for k,b in BUS.items() if k not in mute); snd=sum(b*GAIN[k]*SEND[k] for k,b in BUS.items() if k not in mute); rg2=ir(3.2,1000,.03),ir(3.2,1000,.03)
    return dry+np.stack([conv(snd[c],rg2[c]) for c in(0,1)])
def finish(y,drive):
    y=np.stack([filt(c,26,9500,1.5) for c in y])*drive; y=np.tanh(y*.85)/.85; pk=np.abs(y).max(0); thr=.72; w=int(.006*SR)       # 先読みつきの柔らかい頭打ち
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
