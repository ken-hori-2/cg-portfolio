"""連番 → 動画: 蒸気のホワイトアウト(視点の切替を隠す)・色の仕上げ・拡大
usage: python assemble.py FRAMES_DIR out.mp4 STEP OUT_W OUT_H   (STEP=2 なら毎秒12コマ)"""
import sys,os,subprocess,numpy as np
from PIL import Image
from grade import grade,blur
D,out,ST,W,H=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]); FPS=24
r=np.random.default_rng(4); n=512
def cloud(p,seed):   # 継ぎ目のない雲模様
    g=np.random.default_rng(seed); k=np.hypot(np.fft.fftfreq(n)[:,None],np.fft.fftfreq(n)[None]); k[0,0]=1; a=np.fft.ifft2(np.fft.fft2(g.normal(size=(n,n)))*k**-p*(k<.5)).real; a-=a.mean(); return a/a.std()
C1,C2,C3=cloud(1.75,1),cloud(1.6,2),cloud(1.9,3)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def samp(c,x,y):
    x=x%n; y=y%n; i=np.floor(x).astype(int); j=np.floor(y).astype(int); u=x-i; v=y-j; f=lambda a,b:c[b%n,a%n]; return (f(i,j)*(1-u)+f(i+1,j)*u)*(1-v)+(f(i,j+1)*(1-u)+f(i+1,j+1)*u)*v
CUT=192/FPS; T0=CUT-1.06; NF=288      # 蒸気が湧き始める時刻・全コマ数
def steam(a,t):
    """切替の約1秒前に湧き、切替で全面を覆い、約1.8秒で晴れる"""
    e=ss(T0+.05,CUT-.10,t)*(1-ss(CUT+.12,CUT+1.85,t)); 
    if e<=0: return a
    x=np.asarray(a,np.float32)/255; h,w,_=x.shape; Y,X=np.mgrid[0:h,0:w].astype(np.float32); X=X/h*n; Y=Y/h*n; T=t-T0; U=T if t<CUT else 2*(CUT-T0)-T   # U: 切替で流れの向きだけ折り返す
    q=.8*samp(C1,X*.55-U*95,Y*.55+T*42)+.45*samp(C2,X*1.1-U*150,Y*1.1+T*75)+.22*samp(C3,X*2.3-U*210,Y*2.3+T*120)
    xr=X/X.max(); side=1-xr; bias=xr*.9+(Y/n)*.9-.9      # 線路側・下ほど濃い
    d=ss(-.9,1.3,q*.75+bias*(1-e)*1.2+(e*5.2-2.7))
    d=d[...,None]; warm=side*ss(.1,.8,Y/n); warm=warm[...,None]
    col=np.array([.60,.66,.76])*(1-warm)+np.array([.86,.74,.60])*warm; col=col*(.86+.085*q[...,None]).clip(.55,1.12)
    return Image.fromarray((np.clip(x*(1-d)+col*d,0,1)*255).astype(np.uint8))
def frame(i):
    a=Image.open(f'{D}/f_{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS); a=steam(a,i/FPS); a=grade(a,i)
    t=i/FPS; f=ss(0,.5,t)*(1-ss(NF/FPS-.45,NF/FPS,t)); return a if f>=1 else Image.fromarray((np.asarray(a)*float(f)).astype(np.uint8))
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    ids=[i for i in range(0,NF,ST) if os.path.exists(f'{D}/f_{i:04d}.png')]
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS/ST),'-i','-','-r','24','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for a in ex.map(frame,ids): p.stdin.write(a.tobytes())
    p.stdin.close(); sys.exit(p.wait())
