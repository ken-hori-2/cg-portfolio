"""制作過程版の合成と字幕。3Dは描き直さず、連番を時間割(mk_time.py)どおりに並べて重ねる
usage: python mk_video.py 制作過程の連番 四季本編の連番 出力.mp4        python mk_video.py … out.png コマ,コマ,…  (一覧で確認)"""
import sys,os,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFilter
import mk_time as K,grade as G,hud as U
A=sys.argv; MK,V6=A[1],A[2]; sys.argv=['assemble.py',V6]
import assemble as S
W,H=1080,1920; N=K.N; ss=K.ss; F=U.F; mono=U.mono; T=U.T; GREEN,WHITE,GREY=U.GREEN,U.WHITE,U.GREY
rd=lambda p:Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS)
def real(p,seed,warm): return np.asarray(G.grade(rd(p).filter(ImageFilter.UnsharpMask(1.6,45,2)),seed,warm=warm),np.float32)
def season(k,i,f): lo,hi=((-8,91),(76,175),(160,259),(244,343))[k]; return real(f'{V6}/{S.Q[k]}_{min(hi,max(lo,i))+100:04d}.png',f,k in(1,3))
def view(f): return np.asarray(rd(f'{MK}/view_{f:04d}.png'),np.float32)
def look(f): return season(0,K.idx(f),f) if f>=536 else real(f'{MK}/look_{f:04d}.png',f,False)
def wipe(a,b,t,rim=(255,226,180),w=.13,k=.18):
    e=t*1.24-.12; m=np.clip((e-S.R)/w+.5,0,1)[...,None]; r=(4*m*(1-m))**2*k; o=a*(1-m)+b*m; return o+r*(np.array(rim)-o)
def raw(f):
    if K.LOOK+2<=f<K.LOOK+32: return wipe(view(f),look(f),(f-K.LOOK-1.5)/30,(255,150,60),.045,.75)   # 色分け→質感: 橙の縁で
    if K.LAY<=f<K.LOOK+2: return view(f)
    if K.LOOK+32<=f<K.SPR-5: return look(f)
    if f<K.REW: return season(3,K.idx(f),f)
    for c,k in((K.SPR,0),(K.SUM,1),(K.AUT,2)):
        if c-5<=f<c+5: a=look(f) if k==0 and f<c else season(k,K.idx(f),f); return wipe(a,season(k+1,K.idx(f),f),(f-c+5.5)/11)
    return season(1+(f>=K.SUM)+(f>=K.AUT),K.idx(f),f)
def frame(f):
    if K.REW<=f<K.LAY: u=(f-K.REW+1)/(K.LAY-K.REW); return raw(round(N-8-(N-8-K.LAY)*(u*u*(3-2*u)))).clip(0,255).astype(np.uint8)
    return raw(f).clip(0,255).astype(np.uint8)
# ---------- 字幕(東京タワー版と同じ型) ----------
HN='MADE WITH BLENDER'
NOTE='素材：Poly Haven（CC0）\n制作手順を再現した映像です。3DCGで作った架空の風景です。'
SC=[(0,K.REW,'FINAL',('EMPTY SCENE','FINAL',1),''),(K.REW,K.LAY,'REWIND',('EMPTY SCENE','FINAL',None),''),(K.LAY,K.PIL,'VIEWPORT  ·  LAYOUT',('EMPTY SCENE','FINAL',0),''),
 (K.PIL,K.NUKI-15,'VIEWPORT  ·  MODELING',('PILLARS','BEAM',0),''),(K.NUKI-15,K.SHIM-15,'VIEWPORT  ·  MODELING',('PILLARS','BEAM',1),''),(K.SHIM-15,K.ROPE_-10,'VIEWPORT  ·  MODELING',('BEAM','ROOF',1),''),(K.ROPE_-10,K.LAN,'VIEWPORT  ·  MODELING',('ROOF','ROPE',1),''),(K.LAN,K.NOI,'VIEWPORT  ·  MODELING',('TORII','LANTERNS',1),''),(K.NOI,K.ERO,'VIEWPORT  ·  TERRAIN',('NOISE','EROSION',0),''),(K.ERO,K.TRE,'VIEWPORT  ·  TERRAIN',('NOISE','EROSION',1),''),
 (K.TRE,K.LOOK,'VIEWPORT  ·  FOREST',('MOUNTAIN','TREES',1),''),(K.LOOK,K.DUSK,'LOOKDEV',('SHAPE','TEXTURE',1),''),(K.DUSK,K.DUSK+16,'LIGHTING',('DAY','DUSK',0),''),(K.DUSK+16,K.LIT,'LIGHTING',('DAY','DUSK',1),''),(K.LIT,K.SPR,'LIGHTING',('LANTERNS','SNOWFALL',1),''),
 (K.SPR,K.SUM,'SEASONS',('WINTER','SPRING',1),''),(K.SUM,K.AUT,'SEASONS',('SPRING','SUMMER',1),''),(K.AUT,N,'FINAL',(HN,'CLAUDE OPUS 5.6','+'),NOTE)]
DATA=[('NUMPY',K.LAY+10,K.LOOK),('POLY HAVEN',K.LOOK,K.DUSK),('CYCLES',K.DUSK,N)]
STEPS=[K.LAY,K.PIL,K.NOI,K.TRE,K.LOOK,K.DUSK,K.SPR]   # 配置 造形 地形 森 質感 照明 四季
def count(f): return f'STEP {sum(f>=x for x in STEPS)} / {len(STEPS)}' if K.LAY<=f<K.AUT else f'{len(STEPS)} STEPS'
def step(s,f):
    im=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(im); _,_,label,(l,r,on),note=s;
    U.tracked(d,1388,label,U.LABEL,9,GREY); ST=U.STEP_S if on=='+' else U.STEP_L; wl=d.textlength(l,font=ST); wr=d.textlength(r,font=ST); gap,ar=30,56; x,y=(W-wl-wr-2*gap-ar)/2,1608
    d.text((x,y),l,font=ST,fill=GREEN if on==0 else WHITE,anchor='lm'); d.text((x+wl+2*gap+ar,y),r,font=ST,fill=GREEN if on==1 else WHITE,anchor='lm'); ax,ay,h=x+wl+gap,y-5,11
    if on=='+': cx=ax+ar/2; d.line([(cx-14,ay),(cx+14,ay)],fill=GREEN,width=4); d.line([(cx,ay-14),(cx,ay+14)],fill=GREEN,width=4)
    else:
        d.line([(ax,ay),(ax+ar,ay)],fill=GREY,width=4); d.line([(ax+ar-h,ay-h),(ax+ar,ay),(ax+ar-h,ay+h)],fill=GREY,width=4,joint='curve')
        if on is not None: ux,uw=(x+wl+2*gap+ar,wr) if on else (x,wl); d.rectangle([ux,y+45,ux+uw,y+49],fill=GREEN)
    if note: d.multiline_text((W/2,1772),note,font=U.NOTE,fill=(205,205,205),anchor='ma',align='center',spacing=8)
    return im
MARKS=[(K.PIL,K.LOOK,(232,144,62)),(K.LOOK,K.SPR,(120,170,235)),(K.SPR,K.AUT,(240,160,190)),(K.AUT,N,GREEN)]; PIP=mono(19)
def hud(f):
    o=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(o); m,a,b=60,(255,255,255,215),(255,255,255,150); rew=K.REW<=f<K.LAY
    d.text((W/2,1484),T,font=U.TITLE,fill=WHITE,anchor='mm'); d.text((m,134),'CG BREAKDOWN',font=U.HUD1,fill=a,anchor='ls'); d.text((m,162),count(f),font=U.HUD2,fill=b,anchor='ls')
    tc=f'00:00:{f//24:02d}:{f%24:02d}'; d.text((W-m,134),tc,font=U.TC,fill=a,anchor='rs'); d.text((W-m,162),f'F {f+1:04d} / {N:04d}',font=U.HUD2,fill=b,anchor='rs')
    if rew:
        for q in(0,16): x=W-m-150+q; d.polygon([(x,184),(x+15,176),(x+15,192)],fill=a)
        d.text((W-m,190),'REWIND',font=U.HUD2,fill=a,anchor='rs')
    U.tracked(d,222,'×  CLAUDE OPUS 5.6',U.TOOL,4,WHITE); gap=34; ws=[d.textlength(s,font=U.SRC) for s,*_ in DATA]; x=(W-sum(ws)-gap*2)/2
    for i,((s,p,q),w) in enumerate(zip(DATA,ws)):
        d.text((x,260),s,font=U.SRC,fill=GREEN if p<=f<q else (225,225,225),anchor='ls')
        if i: d.text((x-gap/2,260),'/',font=U.SRC,fill=(190,190,190),anchor='ms')
        x+=w+gap
    y,w,u=1690,W-2*m,f/(N-1); d.line([(m,y),(W-m,y)],fill=(255,255,255,90),width=2)
    for p,q,c in MARKS: d.line([(m+w*p/N+3,y-7),(m+w*q/N-3,y-7)],fill=(*c,255 if p<=f<q else 110),width=3)
    d.line([(m,y),(m+w*u,y)],fill=(255,255,255,235),width=2); d.ellipse([m+w*u-6,y-6,m+w*u+6,y+6],fill=WHITE); d.text((W/2,1730),'BLENDER 5.3   1080 x 1920   24 FPS',font=U.HUD2,fill=b,anchor='ms')
    a=min(ss(K.SPR+8,K.SPR+18,f),1-ss(N-24,N-14,f)); p=f'{MK}/rig_{f:04d}.png'   # 小窓: カメラが進む様子
    if a>0 and os.path.exists(p):
        w,h=276,345; q=Image.open(p).convert('RGBA').resize((w,h),Image.LANCZOS); e=ImageDraw.Draw(q); e.rectangle([0,0,w,38],fill=(16,17,19,255)); e.rectangle([0,0,w-1,h-1],outline=(225,225,225,255),width=2)
        e.text((12,26),'CAMERA',font=PIP,fill=(245,245,245),anchor='ls'); e.text((w-12,26),'DOLLY IN',font=PIP,fill=GREEN,anchor='rs'); o.alpha_composite(U.fit(q,a),(60,300))
    return o
def compose(f):
    im=Image.fromarray(frame(f)).convert('RGBA'); im.alpha_composite(U.SHADE); i=next(i for i,s in enumerate(SC) if s[0]<=f<s[1]); s=SC[i]
    a=1 if i in(0,1) else max(0,min(1,(f-s[0]+1)/5,1 if i==len(SC)-1 else (s[1]-f)/3)); im.alpha_composite(U.fit(step(s,f),a)); im.alpha_composite(hud(f)); L=U.LOGO
    if L: im.alpha_composite(L,(round((W-L.width)/2),round(134-L.height/2)))
    return im.convert('RGB')
def by(f): return compose(f).tobytes()
def small(f): return compose(f).resize((360,640),Image.LANCZOS)
if __name__=='__main__':
    with Pool(4) as q:
        if len(A)>4:
            fs=[int(x) for x in A[4].split(',')]; c=min(7,len(fs)); o=Image.new('RGB',(360*c,640*((len(fs)+c-1)//c)))
            for i,m in enumerate(q.imap(small,fs)): o.paste(m,(i%c*360,i//c*640))
            o.save(A[3]); sys.exit()
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',A[3]],stdin=subprocess.PIPE)
        for b in q.imap(by,range(N),2): p.stdin.write(b)
        p.stdin.close(); sys.exit(p.wait())
