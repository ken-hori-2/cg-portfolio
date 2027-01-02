"""仮の音。すべて計算で合成(音源・曲は不使用)。時間割は timeline.py、部品の着く時刻は car.py の FLY から取る
usage: python3 sound.py 出力.wav"""
import sys,re,os,wave,subprocess,ast,numpy as np
from timeline import *
SR=48000; D=N/FPS; n=round(D*SR); rng=np.random.default_rng(4); sec=lambda f:f/FPS; T=lambda d:np.arange(round(d*SR))/SR
bus=np.zeros((n,2)); wet=np.zeros((n,2))
def band(x,lo,hi,p=4): f=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(np.fft.rfft(x)/(1+(lo/np.maximum(f,1e-3))**p)/(1+(f/hi)**p),len(x))
def nz(d,lo,hi): x=band(rng.standard_normal(round(d*SR)),lo,hi); return x/np.abs(x).max()
def put(x,t,g,pan=0.,rev=.2):
    a=(np.clip(pan,-1,1)+1)*np.pi/4; x=np.outer(x,(1,1))*np.stack(np.broadcast_arrays(np.cos(a),np.sin(a)),-1); i=round(t*SR); q=slice(max(i,0),min(i+len(x),n)); x=x[q.start-i:q.stop-i]; bus[q]+=x*g; wet[q]+=x*g*rev
src=open(os.path.dirname(os.path.abspath(__file__))+'/car.py').read(); i=src.index('FLY={')+4; FLY=ast.literal_eval(src[i:src.index('}',i)+1])
# ---- 部品が来て、着く
def clunk(w):      # 低い一打+金属の短い響き
    t=T(.9); f=95-30*w; y=np.sin(2*np.pi*(f*t+40*.02*(1-np.exp(-t/.02))))*np.exp(-t/(.05+.09*w))*(.5+.6*w); base=520-190*w
    for r,a in((1,.30),(1.52,.20),(2.37,.13),(3.1,.07)): y+=a*np.sin(2*np.pi*base*r*t)*np.exp(-t/(.10+.05*w)*r**.5)
    return (y+nz(.9,300,2600)*np.exp(-t/.012)*.5)*np.minimum(t/.0015,1)
W={'f':.5,'w':.8,'c':1.,'n':.9,'p':.7,'r':.7,'h':1.3}
for k,(u,d,dist,_) in FLY.items():
    w=min(W.get(k[0],.3),1.3); L=land(u); x=d[0]*.7; put(clunk(min(w,1)),sec(L)-.005,.30+.34*w,x*.6,.35)
    m=round(.62*SR); e=np.linspace(0,1,m)**2.5; put(nz(.62,200+150*(1-w),1500)*e,sec(L)-.66,.13+.08*w,x,.2)
t=T(sec(CUT['visor'][0]-14)); u=t/t[-1]; put(np.sin(2*np.pi*np.cumsum(38+34*u**2)/SR)*u**1.5,sec(14),.20)      # 下から持ち上がる低い唸り
# ---- エンジン: 始動 → 空ぶかし → 発進。カットごとに回転数が上がり、切り替えで落ちる
a=sec(CUT['visor'][0]); z=sec(CUT['under'][1]); tt=T(z-a); K=[(0,0.),(.10,26),(.30,70),(.52,48),(sec(LAUNCH)-a-.04,62)]; c=[CUT[k] for k in('chase','wheel','onboard','pan','drone','under')]
K+=[(sec(c[0][0])-a-.02,135)]
for i,(p,q) in enumerate(c): K+=[(sec(p)-a+.03,118+i*7),(sec(q)-a-.03,176+i*8)]
r=np.interp(tt,*zip(*K)); ph=2*np.pi*np.cumsum(r)/SR; eng=sum(g*np.sin(h*ph+p) for h,g,p in((.5,.35,0),(1,.8,.4),(1.5,.35,1.1),(2,.62,2),(3,.55,.7),(4,.32,1.9),(5,.2,.2),(6,.16,2.4),(8,.08,1))); eng=np.tanh(eng*1.1)*(1+.22*band(rng.standard_normal(len(tt)),20,90)/.05*.05)
mo=np.interp(tt+a,[a,a+.12,sec(LAUNCH)-.02,sec(c[0][0])],[0,.5,.55,1.]); G={'chase':.9,'wheel':.8,'onboard':1.,'pan':0,'drone':.62,'under':0}
for k,g in G.items():
    p,q=CUT[k]; m=(tt+a>=sec(p))&(tt+a<sec(q)); mo[m]=g
mo=np.convolve(mo,np.ones(480)/480,'same'); put(band(eng*mo,60,3600),a,.34,0,.12)
def passby(k,cut,side,gain=.6):      # 道に置いたカメラの前を通る: 近づくと高く、離れると低い(ドップラー)
    p,q=CUT[k]; d=(q-p)/FPS+.5; t=T(d); x=V*(t-(cut-p)/FPS); R=np.hypot(x,3.); v=V*x/R; f=150*343/(343+v); ph=2*np.pi*np.cumsum(f)/SR; y=sum(g*np.sin(h*ph+h) for h,g in((1,.8),(2,.6),(3,.5),(4,.3),(5,.2),(6,.15)))
    y=np.tanh(y)*(3/R)**.75+nz(d,250,2400)*(3/R)**1.5*.9; e=np.minimum(t/.03,1)*np.clip((d-t)/.35,0,1); put(band(y*e,60,4200),sec(p),gain,np.clip(x/25,-1,1)*side,.3)
passby('pan',CUT['pan'][0]+10,1); passby('under',CUT['under'][1]-2.2,1,1.5)
for k in('wheel','onboard','drone'): put(nz((CUT[k][1]-CUT[k][0])/FPS,300,1900)*np.hanning(round((CUT[k][1]-CUT[k][0])/FPS*SR))**.3,sec(CUT[k][0]),.10)     # 風
for k in('chase','wheel','onboard','pan','drone','under'): put(nz(.20,200,2200)*np.exp(-T(.20)/.05),sec(CUT[k][0]),.16)
put(np.sin(2*np.pi*(44*T(1.3)+2*(1-np.exp(-T(1.3)/.05))))*np.exp(-T(1.3)/.3),sec(LAUNCH),.6)
# ---- 風だけが残る(冒頭へつながる)
w=band(rng.standard_normal(n),140,620); w/=np.abs(w).max(); x=np.arange(n)/SR; put(w*np.interp(x,[0,sec(20),sec(60),sec(292),sec(310),D],[.9,.9,.2,.1,.9,.9]),0,.20,.25*np.sin(2*np.pi*x/D),.1)
for j,(f0,g) in enumerate(((3,.16),(8,.11),(12.5,.07),(16,.04))): t=T(.12); put(np.sin(2*np.pi*310*t)*np.exp(-t/.016)+nz(.12,500,1800)*np.exp(-t/.01)*.5,sec(CUT['empty'][0]+f0),g,0,.3)      # 椅子がカタカタ鳴って止まる
L=round(1.6*SR); q=np.arange(L)/SR
for ch in(0,1): ir=band(rng.standard_normal(L),200,3600)*np.exp(-q/.38); ir/=np.sqrt((ir**2).sum()); y=np.fft.irfft(np.fft.rfft(wet[:,ch],n+L)*np.fft.rfft(ir,n+L),n+L); bus[:,ch]+=(y[:n]+np.pad(y[n:],(0,n-L)))*.6
def save(y):
    with wave.open(sys.argv[1],'wb') as h: h.setnchannels(2); h.setsampwidth(2); h.setframerate(SR); h.writeframes((y.clip(-1,1)*32767).astype('<i2').tobytes())
bus=np.stack([bus[:,c]+1.5*band(bus[:,c],420,3200) for c in(0,1)],1)      # スマホでも聞こえるように中音域を持ち上げる
g=.5/np.abs(bus).max()
for _ in range(5):
    y=np.tanh(bus*g/.82)*.82; save(y); I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',subprocess.run(['ffmpeg','-hide_banner','-i',sys.argv[1],'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr)[-1]); g*=10**((-14-I)/20)
f=np.fft.rfftfreq(n,1/SR); P=np.abs(np.fft.rfft(y.sum(1)))**2; print('LUFS',I,'最大',round(float(np.abs(y).max()),2),'2-5kHz %',round(100*P[(f>2000)&(f<5000)].sum()/P.sum(),1),'>300Hz %',round(100*P[f>300].sum()/P.sum(),1)); print('1秒ごと dB',[round(float(20*np.log10(np.sqrt((y[i*SR:(i+1)*SR]**2).mean())+1e-6)),1) for i in range(14)])
