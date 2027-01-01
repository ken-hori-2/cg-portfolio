"""制作過程リール: 連番をつなぎ、ロゴ・題名・工程・進行バーを重ねる
usage: python3 mk/reel.py OUT.mp4 [--still=秒,秒,...]   (字幕だけの直しは3Dを描き直さずに済む)
Blenderロゴは公式データ(https://download.blender.org/branding/)を無加工で使用"""
import sys,os,subprocess,functools,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path.insert(0,ROOT)
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from grade import grade
from assemble import lens
AI=os.environ.get('AI_NAME','CLAUDE')            # 使ったモデル名まで出す時は AI_NAME で渡す
W,H,FPS=1080,1920,24; FV,VZ,CS=f'{ROOT}/final_v',f'{ROOT}/mk/d1',f'{ROOT}/mk/c2'
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1.,max(0.,(x-a)/(b-a))))
@functools.lru_cache(3)
def film(i): a=Image.open(f'{FV}/f_{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2)); return grade(lens(a),i)
@functools.lru_cache(3)
def viz(s,i): return Image.open(f'{VZ}/{s}_{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS)
@functools.lru_cache(6)
def stage(k): a=Image.open(f'{CS}/C_{k}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2)); return a.point(lambda v:min(255,int(v*1.16+4))) if k=='tex' else grade(lens(a),84)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); DIAG=(xx/W*.55+(1-yy/H)*.45)      # 左下→右上
RAD=np.hypot((xx-430)/1080,(yy-900)/1080)
def wipe(a,b,u,f):
    """緑の細い境目を見せながら b に入れ替える"""
    if u<=0: return a
    if u>=1: return b
    lo,hi=f.min(),f.max(); q=lo+(hi-lo+.02)*u; m=(f<q); A=np.asarray(a),np.asarray(b); r=np.where(m[...,None],A[1],A[0]).astype(np.float32); e=np.clip(1-np.abs(f-q)/.0035,0,1)[...,None]; return Image.fromarray((r*(1-e)+np.array((74,222,140))*e).astype(np.uint8))
mix=lambda a,b,u:a if u<=0 else b if u>=1 else Image.blend(a,b,u)
# ---- 場面C: 駅の視点。形 → 質感 → 月明かり → 駅の灯り → 前照灯 → 蒸気と雪 ----
C_T=dict(tex=(12,42),moon=(48,68),lamp=(84,96),train=(108,118),fx=(132,144)); C_N=144      # 120BPM=1拍12コマ。変わり目を拍の頭に置く
def scC(n):
    if n<48: return wipe(viz('D',84),stage('tex'),ss(*C_T['tex'],n),RAD)
    if n<84: return mix(stage('tex'),stage('moon'),ss(*C_T['moon'],n))
    if n<108:
        u=ss(*C_T['lamp'],n); u*=.35 if n in(87,88,91) else 1; return mix(stage('moon'),stage('lamp'),u)      # 裸電球がちらついて点く
    if n<132: return mix(stage('lamp'),stage('train'),ss(*C_T['train'],n))
    return mix(stage('train'),film(72+n-132),ss(*C_T['fx'],n))
HOOK=[('F',i) for i in range(108,132)]+[('F',i) for i in range(150,186)]
MAKE=[('A',i) for i in range(192)]+[('B',i) for i in range(144)]+[('D',i) for i in range(140,188)]+[('C',n) for n in range(C_N)]
END=[('F',i) for i in range(84,288)]; N_REW=36
REW=[MAKE[round((len(MAKE)-1)*(1-(lambda u:u*u*(3-2*u))((j+1)/N_REW)))] for j in range(N_REW)]
SEQ=HOOK+REW+MAKE+END; T0=dict(hook=0,rew=len(HOOK),A=len(HOOK)+N_REW); T0['B']=T0['A']+192; T0['D']=T0['B']+144; T0['C']=T0['D']+48; T0['film']=T0['C']+C_N; NF=len(SEQ)
def picture(k,i):
    if k=='F': return film(i)
    if k=='C': return scC(i)
    if k=='D': return wipe(viz('D',i),film(i),ss(150,182,i),DIAG)
    return viz(k,i)
# ---- 文字 ----
def F(n,s,w=None):
    f=ImageFont.truetype(f'{ROOT}/fonts/{n}',s)
    if w: f.set_variation_by_axes([w])
    return f
LABEL,TITLE,STEP,STEP_S=F('Montserrat.ttf',25,600),F('BebasNeue-Regular.ttf',168),F('BebasNeue-Regular.ttf',88),F('BebasNeue-Regular.ttf',66 if len(AI)>8 else 76)
HUD1,HUD2,TCF,SPEC,SRC=(F('JetBrainsMono.ttf',s,400) for s in(22,17,30,17,22)); TOOL=F('Montserrat.ttf',27,600); NOTE=F('ZenKakuGothicNew-Regular.ttf',19)
GREEN,WHITE,GREY=(74,222,140),(248,248,248),(205,205,205); TT=os.environ.get('TITLE','STEAM & SNOW/MIDNIGHT/TRAIN')
def title(d,tt):
    """題名。「日本語/英語/英語」なら、明朝の題名の右に小さな英語を2段で添える"""
    p=tt.split('/'); ja=ord(p[0][0])>255; f=ImageFont.truetype(f"{ROOT}/fonts/{os.environ.get('TFONT','Shippori.ttf')}",150 if len(p[0])<4 else 132 if len(p[0])<5 else 120) if ja else F('BebasNeue-Regular.ttf',142) if len(p)>1 and len(p[0])>9 else TITLE; z=f.size/168 if not ja else 1; sp=10 if ja else 0
    w=sum(d.textlength(c,font=f) for c in p[0])+sp*(len(p[0])-1) if ja else d.textlength(p[0],font=f); e=F('BebasNeue-Regular.ttf',round(62*z)); g=round(34*z) if len(p)>1 else 0; we=max([d.textlength(q,font=e) for q in p[1:]] or [0]); x=(W-w-g-we)/2
    if ja:
        for c in p[0]: d.text((x,1480),c,font=f,fill=WHITE,anchor='lm'); x+=d.textlength(c,font=f)+sp
        x-=sp
    else: d.text((x,1484),p[0],font=f,fill=WHITE,anchor='lm'); x+=w
    for k,q in enumerate(p[1:]): d.text((x+g,(1459+54*k if ja else 1484-25*z+54*z*k)),q,font=e,fill=WHITE,anchor='lm')
def scene(n):
    """(ラベル, (左,右,緑の側), 注記, 場面の始まり, 終わり)"""
    R=lambda a,b,l,s,note='':(l,s,note,a,b)
    a,b,d,c,f=(T0[k] for k in 'ABDC')if 0 else(T0['A'],T0['B'],T0['D'],T0['C'],T0['film']); E_=('EMPTY SCENE','FINAL')
    L=[R(0,T0['rew'],'FINAL',(*E_,1)),R(T0['rew'],a,'REWIND',(*E_,None)),R(a,a+26,'VIEWPORT  ·  LAYOUT',(*E_,0)),R(a+26,a+79,'VIEWPORT  ·  MODELING',('TRACK','STATION',0)),R(a+79,a+122,'VIEWPORT  ·  MODELING',('TRACK','STATION',1)),R(a+122,b,'VIEWPORT  ·  ENVIRONMENT',('FOREST','SNOW',1)),
       R(b,b+62,'VIEWPORT  ·  MODELING',('WHEELS','BOILER',0)),R(b+62,b+116,'VIEWPORT  ·  MODELING',('WHEELS','BOILER',1)),R(b+116,d,'RIGGING',('STILL','MOTION',1)),R(d,c,'LOOKDEV',('SHAPE','TEXTURE',1)),R(c,c+48,'LOOKDEV',('SHAPE','TEXTURE',1)),
       R(c+48,c+84,'LIGHTING',('DAY','NIGHT',1)),R(c+84,c+108,'LIGHTING',('LAMPS','HEADLIGHT',0)),R(c+108,c+132,'LIGHTING',('LAMPS','HEADLIGHT',1)),R(c+132,f+6,'EFFECTS',('STEAM','SNOW',1)),R(f+6,NF-76,'FINAL',None),R(NF-76,NF,'FINAL',('MADE WITH BLENDER',AI,'+'),'素材：Poly Haven・Freesound（CC0）　駅と機関車は架空のものです\n制作手順を再現した映像です')]
    return next(s for s in L if s[3]<=n<s[4])
DATA=[('PYTHON',T0['A'],T0['D']),('POLY HAVEN',T0['D'],T0['C']+48),('CYCLES',T0['C']+48,T0['film'])]
def tracked(d,y,s,font,sp,fill):
    x=(W-sum(d.textlength(c,font=font) for c in s)-sp*(len(s)-1))/2
    for c in s: d.text((x,y),c,font=font,fill=fill,anchor='ls'); x+=d.textlength(c,font=font)+sp
def fade(im,a):
    if a<1: im.putalpha(im.getchannel('A').point(lambda v:int(v*a)))
    return im
LOGO=Image.open(f'{ROOT}/fonts/blender_logo.png').convert('RGBA'); LOGO=LOGO.crop(LOGO.getchannel('A').getbbox()); LOGO=LOGO.resize((330,round(LOGO.height*330/LOGO.width)),Image.LANCZOS)
def shade(top,low):
    u=np.arange(H)/H; a=np.maximum(top*.62*np.clip(1-u/.24,0,1)**1.3,low*.82*np.clip((u-.58)/.24,0,1)**1.15); s=Image.new('RGBA',(W,H),(4,5,9,255)); s.putalpha(Image.fromarray(np.repeat((a*255).astype(np.uint8)[:,None],W,1))); return s
MARK=[(T0['A'],T0['D'],(232,144,62)),(T0['D'],T0['film'],(150,150,150)),(T0['film'],NF,GREEN)]
def compose(n):
    im=picture(*SEQ[n]).convert('RGBA'); label,st,note,a,b=scene(n); rew=label=='REWIND'
    lo=1-ss(T0['film'],T0['film']+10,n)*(1-ss(NF-80,NF-68,n)); hi=lo           # 完成映像の間は文字を引っ込める
    if lo>0: im.alpha_composite(fade(shade(1,1),lo))
    o=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(o)
    title(d,TT)
    im.alpha_composite(fade(o,lo))
    if st:
        o=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(o); tracked(d,1388,label,LABEL,9,GREY); l,r,on=st; ft=STEP_S if on=='+' else STEP; wl,wr,gap,ar=d.textlength(l,font=ft),d.textlength(r,font=ft),30,56; x=(W-wl-wr-2*gap-ar)/2; y=1612
        d.text((x,y),l,font=ft,fill=GREEN if on==0 else WHITE,anchor='lm'); d.text((x+wl+2*gap+ar,y),r,font=ft,fill=GREEN if on==1 else WHITE,anchor='lm'); ax,ay=x+wl+gap,y-3
        if on=='+': cx=ax+ar/2; d.line([(cx-14,ay),(cx+14,ay)],fill=GREEN,width=4); d.line([(cx,ay-14),(cx,ay+14)],fill=GREEN,width=4)
        else:
            d.line([(ax,ay),(ax+ar,ay)],fill=GREY,width=4); d.line([(ax+ar-11,ay-11),(ax+ar,ay),(ax+ar-11,ay+11)],fill=GREY,width=4,joint='curve')
            if on is not None: ux,uw=(x+wl+2*gap+ar,wr) if on else (x,wl); d.rectangle([ux,y+41,ux+uw,y+45],fill=GREEN)
        if note: d.multiline_text((W/2,1776),note,font=NOTE,fill=(215,215,215),anchor='ma',align='center',spacing=9)
        im.alpha_composite(fade(o,lo*(1 if rew or n<T0['rew'] else min(1,(n-a+1)/5,(b-n)/3 if b<NF else 1))))
    o=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(o); m,c1,c2=60,(255,255,255,215),(255,255,255,140)
    d.text((m,134),'CG BREAKDOWN',font=HUD1,fill=c1,anchor='ls'); d.text((m,162),'YUKIMACHI STATION',font=HUD2,fill=c2,anchor='ls'); tc=f'00:00:{n//24:02d}:{n%24:02d}'; d.text((W-m,134),tc,font=TCF,fill=c1,anchor='rs'); d.text((W-m,162),f'F {n+1:04d} / {NF:04d}',font=HUD2,fill=c2,anchor='rs')
    if rew:
        x=W-m-d.textlength(tc,font=TCF)-48
        for q in(0,17): d.polygon([(x+q,123),(x+q+17,113),(x+q+17,133)],fill=c1)
    tracked(d,222,'×  '+AI,TOOL,4,WHITE); ws=[d.textlength(s,font=SRC) for s,*_ in DATA]; x=(W-sum(ws)-34*2)/2
    for k,((s,p,q),w) in enumerate(zip(DATA,ws)):
        d.text((x,260),s,font=SRC,fill=GREEN if p<=n<q else (225,225,225),anchor='ls')
        if k: d.text((x-17,260),'/',font=SRC,fill=(150,150,150),anchor='ms')
        x+=w+34
    o.alpha_composite(LOGO,(round((W-LOGO.width)/2),round(134-LOGO.height/2)))
    y,w,u=1690,W-2*m,n/(NF-1); d.line([(m,y),(W-m,y)],fill=(255,255,255,90),width=2)
    for p,q,c in MARK: d.line([(m+w*p/NF,y-7),(m+w*q/NF,y-7)],fill=(*c,255 if p<=n<q else 110),width=3)
    d.line([(m,y),(m+w*u,y)],fill=(255,255,255,235),width=2); d.ellipse([m+w*u-6,y-6,m+w*u+6,y+6],fill=WHITE); d.text((W/2,1730),'BLENDER 5.3   1080 x 1920   24 FPS',font=SPEC,fill=c2,anchor='ms')
    im.alpha_composite(fade(o,hi)); return im.convert('RGB')
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    out=sys.argv[1]; st=[a[8:] for a in sys.argv if a.startswith('--still=')]
    if st:
        L=[compose(min(NF-1,int(float(t)*24))).resize((360,640),Image.LANCZOS) for t in st[0].split(',')]; c=Image.new('RGB',(360*len(L),640)); [c.paste(a,(360*k,0)) for k,a in enumerate(L)]; c.save(out); print(T0,NF,NF/24); sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-profile:v','high','-level','4.0','-preset','medium','-crf','21','-maxrate','12M','-bufsize','18M','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for a in ex.map(compose,range(NF),chunksize=6): p.stdin.write(a.tobytes())
    p.stdin.close(); sys.exit(p.wait())
