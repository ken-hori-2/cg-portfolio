"""連番を足し合わせて、途切れずループする動画にする(bpy の入った Python と ffmpeg が必要)
usage: python assemble.py 連番のフォルダ 出力.mp4 間隔 幅 高さ [反射の強さ 露出 彩度]
描いたコマは 0〜211。2粒目の波紋が画面全体へ広がり、その内側に冒頭の世界が現れて、192コマ(8秒)で頭へ戻る。足したPNGは 連番のフォルダ/png に残る。"""
import sys,os,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); D,OUT=sys.argv[1:3]; ST,W,H=map(int,sys.argv[3:6]); LOOK=sys.argv[6:9] or ['1.6','.9','1.35']
N,OV,A,B=192,20,'winter','spring'
def wipe(a,b,t):
    """a(終わり)の上を、波紋の輪が広がり、内側が b(冒頭)になる。輪の所だけ水のようにゆがむ"""
    Y,X=np.mgrid[0:H,0:W].astype(np.float32); dx,dy=(X/W-.49)*W/H,Y/H-.63; d=np.hypot(dx,dy*1.25)+1e-4; e=(d-(.02+.98*t**1.35))/.05
    push=.010*np.cos(e*2.2)*np.exp(-(e/1.6)**2)*min(1,(1-t)*3); x,y=np.clip(X+dx/d*push*H,0,W-1.001),np.clip(Y+dy/d*push*H,0,H-1.001); i,j=x.astype(int),y.astype(int); u,v=(x-i)[...,None],(y-j)[...,None]
    g=lambda q:(q[j,i]*(1-u)+q[j,i+1]*u)*(1-v)+(q[j+1,i]*(1-u)+q[j+1,i+1]*u)*v
    m=np.clip(.5-e*.9,0,1)[...,None]; m=m*m*(3-2*m); return g(a)*(1-m)+g(b)*m+(7*np.exp(-(e/.7)**2)*min(1,(1-t)*3))[...,None]
def one(i):
    p=f'{D}/png/{i:04d}.png'
    if not os.path.exists(p): subprocess.run([sys.executable,HERE+'/combine.py',f'{D}/base_{A}_{i:04d}.exr',f'{D}/reflect_{B}_{i:04d}.exr',p,*LOOK,str(W),str(H)],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':
    F=list(range(0,N+OV,ST)); miss=[i for i in F for m,s in(('base',A),('reflect',B)) if not os.path.exists(f'{D}/{m}_{s}_{i:04d}.exr')]
    if miss: sys.exit(f'まだ描けていないコマ: {sorted(set(miss))}')
    os.makedirs(D+'/png',exist_ok=True)
    with Pool(4) as q: q.map(one,F,chunksize=1)
    load=lambda i:np.asarray(Image.open(f'{D}/png/{i:04d}.png').convert('RGB'),np.float32)
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(24/ST),'-i','-','-vf','scale=out_color_matrix=bt709','-c:v','libx264','-crf','17','-r','24','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    for i in [*range(OV,N,ST),*range(0,OV,ST)]:                            # 重なりは末尾に置き、冒頭は澄んだ絵で始める
        a=load(i)
        if i<OV: a=wipe(load(i+N),a,(i+ST/2)/OV)
        ff.stdin.write(a.clip(0,255).astype(np.uint8).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
