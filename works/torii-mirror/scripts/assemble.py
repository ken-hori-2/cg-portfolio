"""連番を足し合わせて、途切れずループする動画にする(bpy の入った Python と ffmpeg が必要)
usage: python assemble.py 連番のフォルダ 出力.mp4 間隔 幅 高さ [反射の強さ 露出 彩度]
描いたコマは 0〜203。最後の12コマを最初の12コマに重ね、192コマ(8秒)で頭へ戻る。足したPNGは 連番のフォルダ/png に残る。"""
import sys,os,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); D,OUT=sys.argv[1:3]; ST,W,H=map(int,sys.argv[3:6]); LOOK=sys.argv[6:9] or ['1.6','.9','1.35']
N,OV,A,B=192,12,'winter','spring'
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
        if i<OV: t=(i+ST/2)/OV; t=t*t*(3-2*t); a=load(i+N)*(1-t)+a*t      # 前の周の終わりから、なめらかに引き継ぐ
        ff.stdin.write(a.clip(0,255).astype(np.uint8).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
