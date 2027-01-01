"""東京タワー作品(cg-portfolio/works/tokyo-tower/scripts/captions.py)の字幕の型を四季用に移したもの
上: 種別 / Blender公式ロゴ / × CLAUDE / 季節の要素(今の季節だけ緑)   下: ラベル→題名(固定)→「左→右」で現在地だけ緑→進行バー"""
import os
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); W,H=1080,1920; NF,FPS,SEG=336,24,84
def F(n,s,w=None):
    f=ImageFont.truetype(f'{HERE}/fonts/{n}.ttf',s)
    if w: f.set_variation_by_axes(w)
    return f
TITLE,STEP_L,STEP_S=F('BebasNeue-Regular',158),F('BebasNeue-Regular',94),F('BebasNeue-Regular',74)
LABEL,TOOL=F('ZenKakuGothicNew-Regular',25),F('ZenKakuGothicNew-Regular',28); NOTE=F('ZenKakuGothicNew-Regular',19)
def mono(s): return F('JetBrainsMono',s,[400])
HUD1,HUD2,TC,SRC=mono(22),mono(17),mono(30),mono(22)
GREEN,WHITE,GREY=(74,222,140),(248,248,248),(205,205,205)
T='FOUR SEASONS'; FIN=12.25   # FINALに変わる秒(曲の拍に合わせる)
SCENES=[(0,3.5,'SCENE 01  ·  SNOW',('WINTER','SPRING',0),''),(3.5,7,'SCENE 02  ·  SAKURA',('WINTER','SPRING',1),''),(7,10.5,'SCENE 03  ·  FIREFLIES',('SUMMER','AUTUMN',0),''),(10.5,FIN,'SCENE 04  ·  MOMIJI',('SUMMER','AUTUMN',1),''),
 (FIN,14.01,'FINAL',('MADE WITH BLENDER','CLAUDE OPUS 5.6','+'),'素材：Poly Haven（CC0）\n3DCGで制作した架空の風景です。')]
DATA=['SNOW','SAKURA','FIREFLIES','MOMIJI']; BAR=[(120,170,235),(240,160,190),GREEN,(232,144,62)]
def tracked(d,y,s,font,sp,fill):
    x=(W-sum(d.textlength(c,font=font) for c in s)-sp*(len(s)-1))/2
    for c in s: d.text((x,y),c,font=font,fill=fill,anchor='ls'); x+=d.textlength(c,font=font)+sp
def shade():
    g=Image.new('L',(1,H))
    for y in range(H): u=y/H; g.putpixel((0,y),int(255*max(.74*max(0,1-u/.27)**1.1,.68*min(1,max(0,(u-.60)/.24))**1.15)))
    s=Image.new('RGBA',(W,H),(4,5,9,255)); s.putalpha(g.resize((W,H))); return s
SHADE=shade(); LP=f'{HERE}/logo/blender_logo_no_socket_white.png'; LOGO=None
if os.path.exists(LP): LOGO=Image.open(LP).convert('RGBA'); LOGO=LOGO.crop(LOGO.getchannel('A').getbbox()); LOGO=LOGO.resize((330,round(LOGO.height*330/LOGO.width)),Image.LANCZOS)
def fit(im,a):
    if a<1: im.putalpha(im.getchannel('A').point(lambda v:int(v*a)))
    return im
def step(sc):
    im=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(im); _,_,label,(l,r,on),note=sc
    tracked(d,1388,label,LABEL,9,GREY); ST=STEP_S if on=='+' else STEP_L
    wl,wr,gap,ar=d.textlength(l,font=ST),d.textlength(r,font=ST),30,56; x,y=(W-wl-wr-2*gap-ar)/2,1608
    d.text((x,y),l,font=ST,fill=GREEN if on==0 else WHITE,anchor='lm'); d.text((x+wl+2*gap+ar,y),r,font=ST,fill=GREEN if on==1 else WHITE,anchor='lm')
    ax,ay,h=x+wl+gap,y-5,11
    if on=='+': cx=ax+ar/2; d.line([(cx-14,ay),(cx+14,ay)],fill=GREEN,width=4); d.line([(cx,ay-14),(cx,ay+14)],fill=GREEN,width=4)
    else:
        d.line([(ax,ay),(ax+ar,ay)],fill=GREY,width=4); d.line([(ax+ar-h,ay-h),(ax+ar,ay),(ax+ar-h,ay+h)],fill=GREY,width=4,joint='curve')
        ux,uw=(x+wl+2*gap+ar,wr) if on else (x,wl); d.rectangle([ux,y+45,ux+uw,y+49],fill=GREEN)
    if note: d.multiline_text((W/2,1772),note,font=NOTE,fill=(205,205,205),anchor='ma',align='center',spacing=8)
    return im
def hud(f):
    o=Image.new('RGBA',(W,H),(255,255,255,0)); d=ImageDraw.Draw(o); m,a,b=60,(255,255,255,215),(255,255,255,150)
    d.text((W/2,1484),T,font=TITLE,fill=WHITE,anchor='mm')
    d.text((m,134),'CG LANDSCAPE',font=HUD1,fill=a,anchor='ls')
    d.text((W-m,134),f'00:00:{f//24:02d}:{f%24:02d}',font=TC,fill=a,anchor='rs'); d.text((W-m,162),f'F {f+1:04d} / {NF:04d}',font=HUD2,fill=b,anchor='rs')
    tracked(d,222,'×  CLAUDE OPUS 5.6',TOOL,4,WHITE)
    gap=34; ws=[d.textlength(s,font=SRC) for s in DATA]; x=(W-sum(ws)-gap*3)/2
    for i,(s,w) in enumerate(zip(DATA,ws)):
        d.text((x,260),s,font=SRC,fill=GREEN if i==f//SEG else (225,225,225),anchor='ls')
        if i: d.text((x-gap/2,260),'/',font=SRC,fill=(190,190,190),anchor="ms")
        x+=w+gap
    y,w,u=1690,W-2*m,f/(NF-1); d.line([(m,y),(W-m,y)],fill=(255,255,255,90),width=2)
    for i,c in enumerate(BAR): d.line([(m+w*i/4+3,y-7),(m+w*(i+1)/4-3,y-7)],fill=(*c,255 if i==f//SEG else 110),width=3)
    d.line([(m,y),(m+w*u,y)],fill=(255,255,255,235),width=2); d.ellipse([m+w*u-6,y-6,m+w*u+6,y+6],fill=WHITE)
    d.text((W/2,1730),'BLENDER 5.3   1080 x 1920   24 FPS',font=HUD2,fill=b,anchor='ms'); return o
_C={}
def apply(arr,f):
    im=Image.fromarray(arr).convert('RGBA'); im.alpha_composite(SHADE); t=f/FPS; i=next(i for i,s in enumerate(SCENES) if s[0]<=t<s[1]); s=SCENES[i]
    a=max(0,min(1,(t-s[0])/.22 if i else 1,(s[1]-t)/.12 if i<4 else 1))
    if i not in _C: _C[i]=step(s)
    im.alpha_composite(fit(_C[i].copy(),a)); im.alpha_composite(hud(f))
    if LOGO: im.alpha_composite(LOGO,(round((W-LOGO.width)/2),round(134-LOGO.height/2)))
    return im.convert('RGB')
