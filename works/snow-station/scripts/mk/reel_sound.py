"""制作過程リールの音: 完成映像の走行音(sound.py)と、部品が載る瞬間の鉄・木の音  usage: python3 mk/reel_sound.py OUT.wav
時刻は reel.py の並びと make.py の工程表から計算する"""
import sys,os,re,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
import sound as Q
from sound import SR,filt,noise,smooth,modes,sat,conv,ir,pan,rg
import reel; T0,NF=reel.T0,reel.NF; N=round(NF/24*SR); Y=np.zeros((2,N)); WET=np.zeros((2,N)); sec=lambda f:f/24
film=Q.finish(Q.mix(),1.05); film=film/np.maximum(1e-9,(np.clip(Q.T/.5,0,1)**.7*np.clip((12-Q.T)/.75,.02,1)**1.3)); film[:,:int(.05*SR)]=0
def put(s,t,g,p=0.,wet=.25):
    i=int(t*SR); s=np.atleast_2d(s)
    if i<0: s=s[:,-i:]; i=0
    s=s[:,:max(0,N-i)]
    if not s.shape[1]: return
    l,r=pan(p) if s.shape[0]==1 else (1,1); a=np.stack([s[0]*l,s[-1]*r])*g; Y[:,i:i+a.shape[1]]+=a; WET[:,i:i+a.shape[1]]+=a*wet
def clip(f0,f1,at,g=1.,fi=.03,fo=.05,hi=None):
    """完成映像の音を、同じコマ範囲だけ切り出して置く"""
    a=film[:,int(sec(f0)*SR):int(sec(f1)*SR)].copy(); n=a.shape[1]; t=np.arange(n)/SR; a*=np.clip(t/fi,0,1)*np.clip((n/SR-t)/fo,0,1)
    if hi is not None: lo=np.stack([filt(c,30,420,2.) for c in a]); u=np.clip((t-hi[0])/(hi[1]-hi[0]),0,1); a=lo*(1-u)*1.1+a*u
    put(a,at,g,wet=0)
# 1 完成映像 / 2 巻き戻し
clip(108,132,0); clip(150,183,1.,1.,.02,.10)
n=int(1.30*SR); t=np.arange(n)/SR; w=noise(n,160,900,1.)*np.sin(np.pi*np.clip(t/1.3,0,1))**1.5; put(np.stack([w,np.roll(w,800)]),sec(T0['rew']),.10)
for k in range(9): put(Q.clack()[::-1][-int(.16*SR):],sec(T0['rew'])+1.2*(1-(1-k/9)**1.5),.10+.012*k,(-1)**k*.5)
# 3 組み立て中の土台: 遠くの「ガタンゴトン」が一定の拍で続き、だんだん近づく (1小節=1秒)
a,c=sec(T0['A']),sec(T0['C']); n=int((c-a+.6)*SR); t=np.arange(n)/SR; g=np.clip(t/2,0,1)*np.clip((n/SR-t)/.8,0,1)*(.35+.65*t/t[-1]); put(np.tanh(noise(n,32,95,1.6))*g,a,.085); put(noise(n,90,420,1.)*g,a,.016,wet=.1)
for b in np.arange(1.,c-a-.1,1.):
    v=.10+.22*(b/(c-a))
    for dt,q in((0,1.),(.17,.72),(.50,.85),(.67,.62)): put(Q.CL[1 if b>8 else 2][rg.integers(8)],a+b+dt,v*q,-.3 if dt<.4 else .3,.35)
# 部品の音
def wood(hz=1.):
    n=int(.45*SR); t=np.arange(n)/SR; return sat((modes(t,(74*hz,128*hz,236*hz,402*hz),(.07,.06,.04,.025),(1.,.8,.5,.25))+noise(n,200,1400,1.2)*np.exp(-t/.011)*.6)*(1-np.exp(-t/.0012)),1.4)
def iron(size=1.):
    n=int(1.1*SR); t=np.arange(n)/SR; return Q.clack()[:n].copy() if size<.1 else np.pad(Q.clack(),(0,n-int(.6*SR)))*.8+modes(t,(61/size**.3,143/size**.3,229/size**.3,391/size**.3,617/size**.3),(.20,.17,.14,.10,.07),(.9,.7,.5,.28,.16))*(1-np.exp(-t/.0015))
def slide(d): n=int(d*SR); t=np.arange(n)/SR; return noise(n,220,1300,1.1)*np.sin(np.pi*t/d)**.8
src=open(f'{HERE}/make.py').read(); ST=eval(re.search(r'^ST=(\[.*\])$',src,re.M).group(1)); LD=eval(re.search(r'^LD=(\[.*\])$',src,re.M).group(1),{'TR':None})
for k,(nm,p,q,m) in enumerate(ST): put(slide(q-p),a+p,.040 if m=='r' else .055,(-1)**k*.35); put(wood(rg.uniform(.85,1.2)) if nm[0] not in('rail','ballast') else iron(1.),a+q-.04,.42 if nm[0]!='i' else .18,(-1)**k*.25)
b0=sec(T0['B'])
for k,y in enumerate((.95,3.9,5.5,7.1,8.85,11.2,12.75,14.1,15.5)): put(iron(1.3 if 1<=k<=3 else .8),b0+.1+.9*y/17+.34,.50 if 1<=k<=3 else .30,.5-k*.11)
for k,(nm,p,h) in enumerate(LD[1:]): big=nm[0] in('loco1','loco2','cyls'); put(iron(3. if big else .9) if nm[0]!='ts' else wood(.7),b0+p+.33,.80 if big else .38,(-1)**k*.25)
for p in(4.3,4.55,4.8): put(iron(1.8),b0+p+.55,.42,-.55)                 # 客車の連結
n=int(1.5*SR); t=np.arange(n)/SR; put(noise(n,260,2400,1.)*np.clip(t/.15,0,1)*np.exp(-t/.5),b0+4.95,.12,.2); put(Q.chuff(),b0+5.55,.55,.2); put(Q.chuff(),b0+6.15,.60,.2)     # 動き出し
# 4 質感: 車輪のカットの音が、形だけの間はこもり、質感が広がると本物の音になる
clip(140,190,sec(T0['D']),.95,.04,.10,hi=(.45,1.75))
# 5 照明: スイッチ、裸電球のうなり、前照灯、汽笛
c0=sec(T0['C']); cf=sec(T0['film']); put(slide(1.25),c0+.5,.05); n=int((cf-c0-1.9)*SR); t=np.arange(n)/SR; put(noise(n,90,420,1.)*np.clip(t/1.2,0,1)*np.clip((n/SR-t)/.4,0,1),c0+2.1,.030,wet=.1)
def relay(): n=int(.3*SR); t=np.arange(n)/SR; return (modes(t,(190,420,760),(.03,.022,.014),(.9,.6,.3))+noise(n,300,1700)*np.exp(-t/.006)*.6)*(1-np.exp(-t/.0008))
put(relay(),c0+84/24,.55,.45); [put(relay(),c0+f/24,.16,.5) for f in(87,91)]; n=int(1.6*SR); t=np.arange(n)/SR; put(modes(t,(100,200,300),(9,9,9),(.5,.35,.2))*np.clip(t/.1,0,1)*np.clip((1.6-t)/.6,0,1),c0+3.55,.020,.45)
put(iron(1.6),c0+112/24,.50,-.2); put(relay(),c0+112/24,.45,-.2)
Q.BUS.pop('whistle',None); Q.whistle(1.0,1.5,1.05,.34,-.2,1900); wh=Q.BUS['whistle']; wh=wh+.55*np.stack([conv(x,ir(3.2,1000,.03)) for x in wh]); put(wh[:,int(.95*SR):int(5.0*SR)],c0+114/24,.50,wet=0)
# 6 完成映像
clip(84,96,sec(T0['film']-12),.8,.5,.001); clip(96,288,cf,1.,.001,.75)
Y+=np.stack([conv(WET[k],ir(2.4,1300,.02)) for k in(0,1)])
from numpy.lib.stride_tricks import sliding_window_view as sw
Y=np.stack([1.25*(c-.50*filt(c,20,130,1.)) for c in Y])      # 低音に寄りすぎないよう整える
Y=np.tanh(Y*.95)/.95; pk=np.abs(Y).max(0); w=int(.006*SR); pm=sw(np.pad(pk,w,mode='edge'),2*w+1)[:].max(1); Y=np.clip(Y*smooth(np.minimum(1,.74/np.maximum(pm,1e-9)),.012),-.85,.85); tt=np.arange(N)/SR; Y*=np.clip(tt/.02,0,1)*np.clip((N/SR-tt)/.25,0,1); Q.save(sys.argv[1],Y)
r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); print('1秒ごと',[round(float(r(Y[:,i:i+SR]))) for i in range(0,N,SR)]); S_=np.abs(np.fft.rfft(Y.mean(0)))**2; f=np.fft.rfftfreq(N,1/SR); print('帯域%',*[round(100*float(S_[(f>=x)&(f<z)].sum()/S_.sum()),1) for x,z in((0,300),(300,2000),(2000,5000),(5000,24000))],'長さ',N/SR)
