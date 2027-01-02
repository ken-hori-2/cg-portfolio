"""車体に貼る絵を作る(1m=900px)。赤=差し色、緑=継ぎ目とねじ、青=黒い文字と帯。文字・番号は架空
文字は「椅子」と番号だけ(実在の団体名と重ならない)
usage: python3 livery.py 出力フォルダ 太いフォント.ttf 和文フォント.ttf"""
import sys,os,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT,FT,JP=sys.argv[1:4]; K=900; os.makedirs(OUT,exist_ok=True); F=lambda s:ImageFont.truetype(FT,int(s*K))
class Cv:      # 縦横を m で描く。(u0,v0)が左下
    def __init__(s,u0,u1,v0,v1): s.b=(u0,v1); s.im=[Image.new('L',(int((u1-u0)*K),int((v1-v0)*K)),0) for _ in range(3)]; s.d=[ImageDraw.Draw(i) for i in s.im]
    def p(s,u,v): return ((u-s.b[0])*K,(s.b[1]-v)*K)
    def poly(s,c,q,f=255): s.d[c].polygon([s.p(*x) for x in q],fill=f)
    def line(s,q,w=.0035,f=255,c=1): s.d[c].line([s.p(*x) for x in q],fill=f,width=max(1,int(w*K)),joint='curve')
    def dot(s,u,v,r=.006): x,y=s.p(u,v); r*=K; s.d[1].ellipse((x-r,y-r,x+r,y+r),outline=255,width=2); s.d[1].line((x-r*.6,y,x+r*.6,y),fill=200,width=2)
    def text(s,u,v,t,h,c=2,rot=0,f=255,flip=False):
        jp=ord(t[0])>0x2fff; g=ImageFont.truetype(JP,int(h*K)) if jp else F(h); sw=int(h*K*.045) if jp else 0; b=g.getbbox(t,stroke_width=sw); i=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8),0); ImageDraw.Draw(i).text((4-b[0],4-b[1]),t,font=g,fill=f,stroke_width=sw,stroke_fill=f); i=i.transpose(Image.FLIP_LEFT_RIGHT) if flip else i; i=i.rotate(rot,expand=True); x,y=s.p(u,v); s.im[c].paste(255 if c!=0 else 255,(int(x-i.width/2),int(y-i.height/2)),i)
    def save(s,n): Image.merge('RGB',s.im).save(f'{OUT}/{n}.png')
# 上から見た絵: 横=x(右が+), 縦=y(上が前)
t=Cv(-1,1,-2.8,2.5)
t.poly(0,[(-.045,2.5),(.045,2.5),(.085,1.2),(.10,.60),(-.10,.60),(-.085,1.2)]); t.poly(0,[(-.03,-.6),(.03,-.6),(.05,-2.6),(-.05,-2.6)])
for g in(-1,1): t.poly(2,[(g*.055,2.5),(g*.063,2.5),(g*.125,.60),(g*.113,.60)]); t.poly(0,[(g*.30,.2),(g*.75,.2),(g*.75,-.10),(g*.30,-.32)]); t.poly(2,[(g*.30,-.35),(g*.75,-.13),(g*.75,-.16),(g*.30,-.39)])
t.d[0].ellipse((*t.p(-.095,1.13),*t.p(.095,.94)),fill=0); t.text(0,1.035,'24',.125)
for y in(.60,1.42,2.28): t.line([(-.4,y),(.4,y)]); [t.dot(x*.055,y+d) for x in range(-5,6) for d in(.022,-.022)]
for g in(-1,1):
    t.line([(g*.33,.25),(g*.34,-.7),(g*.28,-1.9)]); [t.dot(g*(.36-.03*(i>6)),.1-i*.14) for i in range(13)]
    for y in(-.62,-1.2): t.line([(g*.28,y),(g*.8,y)]); [t.dot(g*(.36+.07*i),y+.022) for i in range(6)]
    for i in range(5): t.poly(2,[(g*.42,-.78-.062*i),(g*.60,-.75-.062*i),(g*.60,-.772-.062*i),(g*.42,-.802-.062*i)])      # 放熱の切れ込み
for y in(-1.0,-1.62): t.line([(-.3,y),(.3,y)]); [t.dot(x*.06,y+.022) for x in range(-4,5)]
t.text(0,1.80,'椅',.10); t.text(0,1.66,'子',.10)
t.save('top')
# 横から見た絵: 横=y(右が前), 縦=z
for nm,fl in(('sideR',False),('sideL',True)):
    s=Cv(-2.8,2.5,0,1.15)
    s.poly(0,[(-2.8,.0),(.9,.0),(.62,.19),(-1.1,.23),(-2.8,.38)]); s.poly(2,[(-2.8,.385),(-1.1,.235),(.62,.195),(.60,.205),(-1.1,.25),(-2.8,.41)])
    s.poly(0,[(-.62,1.15),(-.82,1.15),(-1.45,.45),(-1.25,.45)]); s.poly(0,[(-.86,1.15),(-.90,1.15),(-1.53,.45),(-1.49,.45)])
    for y in(.60,1.42,2.28): s.line([(y,0),(y,.8)]); [s.dot(y+d,.14+.05*i) for i in range(10) for d in(.022,-.022)]
    for y in(-.60,-1.0,-1.62): s.line([(y,.1),(y-.05,1.1)]); [s.dot(y+.03-.004*i,.16+.075*i) for i in range(12)]
    s.line([(-.6,.58),(.6,.60)]); [s.dot(-.55+.1*i,.625) for i in range(12)]; s.line([(-.3,.15),(.1,.15),(.16,.48),(-.3,.5),(-.3,.15)])
    s.text(-.42,.40,'椅子',.15,flip=fl); s.text(.22,.79,'24',.15,flip=fl); s.text(1.02,.38,'椅子',.10,flip=fl); s.save(nm)
# タイヤの側面: 横=角度1周, 縦=半径 .235〜.36
w=Image.new('L',(4096,256),0); d=ImageDraw.Draw(w); g=ImageFont.truetype(FT,78); h=ImageFont.truetype(FT,40)
for k in range(2): d.text((k*2048+260,96),'SLICK',font=g,fill=255); d.text((k*2048+1180,118),'305 / 720 - 18   SOFT',font=h,fill=190)
for y in(40,232): d.line((0,y,4096,y),fill=120,width=4)
w.save(OUT+'/tire.png')
