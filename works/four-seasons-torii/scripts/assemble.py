"""四季をつなぐ(前進カメラ版): 鳥居から広がる切り替え+字幕。最後は秋の鳥居の中に最初の冬が現れてループする
usage: python assemble.py frames_dir 出力名(拡張子なし)      → 出力名.mp4(字幕あり) / 出力名_clean.mp4(字幕なし)
       python assemble.py frames_dir out.png コマ番号        → 1枚だけ確認"""
import sys,os,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageFilter
import grade as G,hud
HERE=os.path.dirname(os.path.abspath(__file__)); Q=['winter','spring','summer','autumn']; W,H=1080,1920; NF,OV,FPS=336,8,24; SEG=NF//4
rng=np.random.default_rng(3); Y,X=np.mgrid[0:H,0:W]
def nzmap():
    a=0
    for n,k in((4,.65),(9,.27),(24,.08)): a=a+k*np.asarray(Image.fromarray(rng.random((n*16//9,n)).astype(np.float32)).resize((W,H),Image.BICUBIC))
    return a
R=np.hypot((X/W-.5)*.62,(Y/H-.44)); R=R/R.max()*.72+nzmap()*.42; R=(R-R.min())/(R.max()-R.min())
def load(k,i,seed):
    im=Image.open(f'{sys.argv[1]}/{Q[k]}_{i+100:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,45,2)); return np.asarray(G.grade(im,seed,warm=Q[k] in('spring','autumn')),np.float32)
def frame(f):
    k,j=divmod(f,SEG); a=None
    if j<OV: a,ia,b,ib,t=(k-1)%4,f+(NF if k==0 else 0),k,f,(j+OV)/(2*OV)
    elif j>=SEG-OV: a,ia,b,ib,t=k,f,(k+1)%4,f-(NF if k==3 else 0),(j-SEG+OV)/(2*OV)
    if a is None: return load(k,f,f).astype(np.uint8)
    A,B=load(a,ia,f),load(b,ib,f); e=t*1.24-.12; m=np.clip((e-R)/.13+.5,0,1)[...,None]; rim=(4*m*(1-m))**2*.18
    o=A*(1-m)+B*m; return (o+rim*(np.array([255,226,180])-o)).clip(0,255).astype(np.uint8)
def subs(im,f): return np.asarray(hud.apply(im,f))
def both(f): c=frame(f); return c.tobytes(),subs(c,f).tobytes()
if __name__=='__main__':
    if len(sys.argv)>3: Image.fromarray(subs(frame(int(sys.argv[3])),int(sys.argv[3]))).save(sys.argv[2]); sys.exit()
    p=[subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',sys.argv[2]+x+'.mp4'],stdin=subprocess.PIPE) for x in('_clean','')]
    with Pool(4) as q:
        for r in q.imap(both,range(NF),2):
            for pp,d in zip(p,r): pp.stdin.write(d)
    for pp in p: pp.stdin.close()
    sys.exit(max(pp.wait() for pp in p))
