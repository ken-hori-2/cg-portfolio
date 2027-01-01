"""連番 → 動画: 拡大・色の仕上げ・冒頭と最後の暗転(カットはそのまま切り替わる)
usage: python assemble.py FRAMES_DIR out.mp4 STEP OUT_W OUT_H [AUDIO.wav]   (STEP=2 なら毎秒12コマ)"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageFilter
from grade import grade
FPS,NF=24,288
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def lens(a):
    """画面の端だけ、赤と青をわずかにずらす(レンズの色収差)"""
    r,g,b=a.split(); w,h=a.size; z=lambda c,k:c.transform((w,h),Image.AFFINE,(1/k,0,w/2*(1-1/k),0,1/k,h/2*(1-1/k)),Image.BICUBIC); return Image.merge('RGB',(z(r,1.0011),g,z(b,.9989+.0011)))
def frame(job):
    D,i,W,H=job; a=Image.open(f'{D}/f_{i:04d}.png').convert('RGB')
    if a.size!=(W,H): a=a.resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2))
    a=grade(lens(a),i); t=i/FPS; f=ss(0,.6,t)*(1-ss(NF/FPS-.5,NF/FPS,t)); return a if f>=1 else Image.fromarray((np.asarray(a)*float(f)).astype(np.uint8))
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    D,out,ST,W,H=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:6]); au=sys.argv[6:7]
    ids=[i for i in range(0,NF,ST) if os.path.exists(f'{D}/f_{i:04d}.png')]
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS/ST),'-i','-',*(['-i',au[0],'-c:a','aac','-b:a','192k','-shortest'] if au else []),'-r','24','-c:v','libx264','-crf','16','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for a in ex.map(frame,[(D,i,W,H) for i in ids]): p.stdin.write(a.tobytes())
    p.stdin.close(); sys.exit(p.wait())
