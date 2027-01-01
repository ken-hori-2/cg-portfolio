"""仕上げ: ブルーム・周辺減光・フィルム粒子  usage: python grade.py in.png out.png [seed]"""
import sys,numpy as np
from PIL import Image
def blur(a,s):
    p=int(3*s)+1; a=np.pad(a,((p,p),(p,p),(0,0))); h,w=a.shape[:2]
    k=np.exp(-2*(np.pi*s)**2*(np.fft.fftfreq(h)[:,None]**2+np.fft.rfftfreq(w)[None]**2))[...,None]
    return np.fft.irfft2(np.fft.rfft2(a,axes=(0,1))*k,s=(h,w),axes=(0,1))[p:-p,p:-p].astype(np.float32)
def grade(a,seed=0,warm=False):
    x=(np.asarray(a.convert('RGB'),np.float32)/255)**2.2; h,w,_=x.shape
    hot=np.clip(x[...,0]-x[...,2]*1.05-(.62 if warm else .16),0,1)[...,None]*x*np.array([1.7,.85,.30],np.float32)
    glow=0
    for r,k in((.006,.5),(.02,.55),(.06,.6)):
        g=blur(hot,r*h); glow=glow+g*k
    x=x+glow
    Y,X=np.mgrid[0:h,0:w]; d=((X/w-.5)**2*.9+(Y/h-.5)**2*1.1); x=x*(1-.75*d)[...,None]
    y=np.clip(x,0,1)**(1/2.2); g=np.random.default_rng(seed).normal(0,.007,(h,w,1)); return Image.fromarray((np.clip(y+g,0,1)*255).astype(np.uint8))
if __name__=='__main__': grade(Image.open(sys.argv[1]),int(sys.argv[3]) if len(sys.argv)>3 else 0).save(sys.argv[2])
