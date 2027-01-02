"""仕上げ: 光のにじみ、明暗、色、周辺の暗さ、粒子。usage: python3 grade.py 入力.png 出力.png [コマ番号]"""
import sys,numpy as np
from PIL import Image
def grade(im,seed=0):
    a=np.asarray(im.convert('RGB'),np.float32)/255; h,w=a.shape[:2]; l=a**2.2; br=np.clip(l-.62,0,None); s=w/1080
    def b1(x,r):      # ぼかし(FFT。縁は折り返して埋める)
        p=min(int(r*3)+2,h-1,w-1); q=np.pad(x,p,'reflect'); H,W=q.shape; k=np.exp(-2*(np.pi*r)**2*(np.fft.fftfreq(H)[:,None]**2+np.fft.rfftfreq(W)[None]**2)); return np.fft.irfft2(np.fft.rfft2(q)*k,s=(H,W))[p:p+h,p:p+w].astype(np.float32)
    bl=lambda x,r:np.stack([b1(x[...,c],r*s) for c in range(3)],-1)
    l=l+bl(br,7)*.35+bl(br,34)*.45*np.array([1,.86,.70])+bl(l,60)*.035; a=np.clip(l,0,1.4)**(1/2.2); y=a@np.array([.25,.65,.10]); y=y[...,None]; a=a+(y-a)*-.06
    a=np.where(a<1,a+.16*(a-.46)*np.clip(1-np.abs(a-.5)*1.7,0,1)*1.6,a); sh=np.clip(1-y*2,0,1); hi=np.clip(y*2-1,0,1); a=a+sh*np.array([-.010,.0,.014])+hi*np.array([.016,.004,-.016])
    Y,X=np.mgrid[0:h,0:w]; r=np.hypot((X/w-.5)*.9,(Y/h-.5)*1.05); a*=(1-.55*np.clip(r-.30,0,None)**1.35)[...,None]; a*=(1-.16*np.clip(.42-Y/h,0,1)/.42)[...,None]
    g=np.random.default_rng(seed).normal(0,1,(h,w)).astype(np.float32); g=b1(g,.6*s); a=a+(g/g.std()*.011*(1.1-np.clip(y[...,0],0,1)))[...,None]; return Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
if __name__=='__main__': grade(Image.open(sys.argv[1]),int(sys.argv[3]) if len(sys.argv)>3 else 0).save(sys.argv[2])
