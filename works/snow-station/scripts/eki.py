"""雪夜の無人駅 — 構図案  usage: python eki.py OUT W H SPP cam[,cam..] [frame]"""
import time; T0=time.time()
from kit import *; from kit import _plain
SNOW=material('snow',snow)
sys.path.insert(0,HERE)
OUT,W_,H_,SPP=sys.argv[1],*map(int,sys.argv[2:5]); CAMS=sys.argv[5].split(',')
TRAIN_Y=dict(A=41,B=31,C=50)
# ---------- 材質 ----------
def tex(aid,size,dist=.01,rot=(0,0,0),tint=None,val=1,sat=1,cap=None,metal=0,rmul=None):
    def f(N,L):
        p=surf(N,L,pbr(N,L,aid,size,rot,tint,sat,val),dist); p.inputs['Metallic'].default_value=metal
        return snowcap(N,L,p.outputs[0],*cap) if cap else p.outputs[0]
    return f
H90=math.pi/2
WALL=material('wall',tex('weathered_planks',1.6,.012,(0,0,0),(.62,.48,.38),.75,.8))
WOOD=material('wood',tex('old_planks_02',1.1,.008,(0,H90,0),(.55,.42,.33),.7,.8))
CONC=material('conc',tex('concrete_floor_worn_001',2.2,.008,tint=(.8,.8,.82),val=.65,sat=.5))
RUST=material('rust',tex('rusty_metal_02',.8,.004,val=.55,cap=(.62,.85)))
POLE=material('pole',tex('japanese_cedar_bark',.9,.006,val=.55,sat=.6))
def _iron(N,L):
    p=N('ShaderNodeBsdfPrincipled'); c,ro,h=pbr(N,L,'rusty_metal_02',1.1,sat=.35,val=.22); L(mixc(N,L,.55,c,(.012,.012,.014)),p.inputs['Base Color'])
    p.inputs['Metallic'].default_value=.3; L(mixc(N,L,.6,ro,(.30,)*3),p.inputs['Roughness']); L(bump(N,L,[(h,.003,.6)]),p.inputs['Normal']); return snowcap(N,L,p.outputs[0],.62,.86)
IRON=material('iron',_iron)
def _steel(N,L):
    p=N('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(.5,.5,.52,1); p.inputs['Metallic'].default_value=1; p.inputs['Roughness'].default_value=.24; return p.outputs[0]
STEEL=material('steel',_steel); WHITE=material('white',_plain((.72,.72,.68),.5)); INK=material('ink',_plain((.015,.015,.018),.5)); REDP=material('redp',_plain((.42,.03,.02),.45))
COACH=material('coach',tex('rusty_metal_02',2.,.002,tint=(.55,.28,.22),val=.35,cap=(.62,.86)))
def em(c,k):
    def f(N,L):
        e=N('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); e.inputs[1].default_value=k; return e.outputs[0]
    return f
BULB=material('bulb',em((1,.62,.25),30)); HEAD=material('head',em((1,.80,.50),60)); RLAMP=material('rl',em((1,.03,.01),14))
def _win(k):
    def f(N,L):
        """曇った窓越しの室内: 上ほど明るく、結露でむらがある"""
        e=N('ShaderNodeEmission'); n=nz(N,L,1.7,6,.6); c=ramp(N,L,n.outputs[0],[(.32,(.36,.13,.03)),(.5,(.85,.40,.12)),(.68,(1,.62,.26))]); L(c,e.inputs[0]); e.inputs[1].default_value=k; g=N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12
        m=N('ShaderNodeMixShader'); m.inputs[0].default_value=.08; L(e.outputs[0],m.inputs[1]); L(g.outputs[0],m.inputs[2]); return m.outputs[0]
    return f
GLASS=material('glass',_win(1.5)); CGLASS=material('cglass',_win(2.2))
# ---------- 形の部品 ----------
BF=np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def box(x0,x1,y0,y1,z0,z1): return np.array([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],float),BF
def tube(prof,axis='y',c=(0,0,0),n=28):
    """prof=[(半径,軸位置)..] の回転体(端は半径0で閉じる)"""
    v=[];f=[]
    for r,h in prof:
        for k in range(n):
            a=2*math.pi*k/n; p=(r*math.cos(a),r*math.sin(a)); v.append(dict(y=(p[0],h,p[1]),x=(h,p[0],p[1]),z=(p[0],p[1],h))[axis])
    for j in range(len(prof)-1):
        for k in range(n): f.append((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k))
    return np.array(v,float)+np.array(c,float),np.array(f)
def cyl(r,a,b,axis='y',c=(0,0,0),n=20): return tube([(1e-4,a),(r,a),(r,b),(1e-4,b)],axis,c,n)
def add(name,parts,mat,bevel=0,smooth=False):
    v=[];f=[];o=0
    for a,b in parts: v.append(a); f.append(np.asarray(b)+o); o+=len(a)
    ob=mesh(name,np.concatenate(v),np.concatenate(f),mat,smooth)
    if bevel: b=ob.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2; b.limit_method='ANGLE'
    if smooth: ob.data.set_sharp_from_angle(angle=.7)
    return ob
def slab(name,P00,P10,P01,P11,th,seed,nu=90,nv=140,over=.10):
    """四角形の面に積もった、縁の丸い雪"""
    u,v,F=grid(np.linspace(0,1,nu),np.linspace(0,1,nv)); A,B,C,D=[np.array(p,float) for p in(P00,P10,P01,P11)]
    lu=np.linalg.norm(B-A); lv=np.linalg.norm(C-A); du=np.minimum(u,1-u)*lu; dv=np.minimum(v,1-v)*lv; e=np.sqrt(np.clip(np.minimum(du,dv)/.28,0,1)*(2-np.clip(np.minimum(du,dv)/.28,0,1)))
    p=(A[None,None]*((1-u)*(1-v))[...,None]+B*(u*(1-v))[...,None]+C*((1-u)*v)[...,None]+D*(u*v)[...,None])
    k=fbm(u*lu*.7+seed,v*lv*.7+seed*2,5); p[...,2]+=th*e*(.55+.9*k)-.03; q=(fbm(u*lu*1.5+seed,v*lv*1.5,3)-.45)*over*2*(1-e); p[...,0]+=q*np.sign(u-.5); p[...,1]+=q*np.sign(v-.5)
    return mesh(name,p.reshape(-1,3),F,SNOW)
# ---------- 線路と地形 ----------
tc=lambda y:-.0045*np.maximum(np.asarray(y,float)-52,0)**2          # 線路の中心。奥で左へ曲がる
def height(x,y):
    X=x-tc(y); a=np.abs(X)
    h=.10-.05*np.exp(-((a-.44)/.09)**2)-.06*ss(.62,.8,a)*(1-ss(1.05,1.35,a))        # フランジ溝とレール脇
    h=h+.42*ss(1.35,2.3,a)*(.7+.7*fbm(x*.5,y*.28,4))                                  # 除雪の土手
    h=h+(.9*fbm(x*.10+5,y*.10,5)+.25*fbm(x*.5+1,y*.5,4)-.45)*ss(2.6,7,a)
    h=h+ss(9,60,-X)*24*(.7+.6*fbm(x*.02,y*.02,4))+ss(15,70,X)*28*(.7+.6*fbm(x*.02+9,y*.02,4))+ss(95,260,y)*46*(.6+.8*fbm(x*.012,y*.012,5))
    return h+.035*(fbm(x*2.4,y*2.4,4)-.45)*ss(.75,1.6,a)+.012*(fbm(x*9,y*9,3)-.45)
X,Y,F=grid(np.linspace(-7,5,801),np.linspace(-9,30,1501)); mesh('near',np.stack([X,Y,height(X,Y)],-1).reshape(-1,3),F,SNOW)
X,Y,F=grid(np.concatenate([np.linspace(-150,-30,121),np.linspace(-29.7,20,320),np.linspace(20.5,150,130)]),np.concatenate([np.linspace(-40,130,680),np.linspace(131,330,130)])); H=height(X,Y); H=np.where((X>-6.8)&(X<4.8)&(Y>-8.8)&(Y<29.8),H-.5,H); mesh('land',np.stack([X,Y,H],-1).reshape(-1,3),F,SNOW)
ys=np.concatenate([np.arange(-12,52,4.),np.arange(52,150,2.)])
def sweep(sec,off):   # 断面をレールに沿って伸ばす
    v=[];m=len(sec)
    for y in ys:
        t=float(tc(y+.5)-tc(y-.5)); n=np.array([1,-t])/math.hypot(1,t); c=np.array([float(tc(y)),y])
        for a,z in sec: q=c+n*(a+off); v.append((q[0],q[1],z))
    f=[(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k) for i in range(len(ys)-1) for k in range(m)]; return np.array(v),np.array(f)
for s in(-1,1):
    add('rail',[sweep([(-.032,.0),(.032,.0),(.032,.155),(-.032,.155)],s*.565)],RUST); add('railtop',[sweep([(-.028,.15),(.028,.15),(.026,.166),(-.026,.166)],s*.565)],STEEL)
# ---------- ホーム ----------
PT=.95; PY0,PY1=2.,50.
add('platform',[box(1.62,10.5,PY0,PY1,-.6,PT-.10)],CONC,.02); add('coping',[box(1.50,2.0,y,y+1.96,PT-.12,PT) for y in np.arange(PY0,PY1,2.)],CONC,.018)
X,Y,F=grid(np.linspace(1.53,11,420),np.linspace(PY0,PY1,1800)); ed=np.clip(np.minimum(np.minimum(X-1.53,Y-PY0),PY1-Y)/.22,0,1); e=np.sqrt(ed*(2-ed))
dry=ss(2.75,3.5,X+.7*(fbm(X*1.1,Y*1.1,4)-.45))*ss(11.4,12.6,Y+1.2*(fbm(X*.9,Y*.9,4)-.45))*(1-ss(30.4,31.6,Y))*(1-ss(10,10.4,X))
Z=PT-.02+e*(.10+.20*fbm(X*.5+3,Y*.5,5)+.02*fbm(X*7,Y*7,3))*(1-dry)-.05*dry
for i in range(34):  # ひと筋の足跡(改札から先端へ)
    fy=3.6+i*.62; fx=2.55+.35*math.sin(fy*.35)+(.13 if i%2 else -.13); r=np.minimum(np.sqrt(((X-fx)/.062)**2+((Y-fy-.05)/.105)**2),np.sqrt(((X-fx)/.048)**2+((Y-fy+.10)/.062)**2)); r=r+.16*(vn(X*21,Y*21)-.5)
    if fy<24: Z-=(1-dry)*(.075*(1-ss(.7,1.12,r))-.02*np.exp(-((r-1.35)/.22)**2))
mesh('psnow',np.stack([X,Y,Z],-1).reshape(-1,3),F,SNOW)
# ---------- 駅舎 (x4.6-9.4, y15-28) ----------
BX0,BX1,BY0,BY1=4.7,9.3,15.,28.; EX,EZ,RX,RZ,QX,QZ=2.75,3.62,7.,5.75,10.6,3.95; RY0,RY1=12.,31.
roofz=lambda x: EZ+(RZ-EZ)*(x-EX)/(RX-EX)
wins=[(16.0,17.9),(21.4,23.3),(24.2,26.1)]; door=(18.7,20.7); W0,W1=PT+.95,PT+2.15; DZ=PT+2.1; top=roofz(BX0)
seg=[];p=BY0
for a,b,z0,z1 in sorted([(a,b,W0,W1) for a,b in wins]+[(*door,PT,DZ)]):
    seg+=[box(BX0,BX0+.12,p,a,PT-.1,top),box(BX0,BX0+.12,a,b,z1,top)]; 
    if z0>PT: seg.append(box(BX0,BX0+.12,a,b,PT-.1,z0))
    p=b
seg.append(box(BX0,BX0+.12,p,BY1,PT-.1,top))
for y in(BY0,BY1-.12):   # 妻壁(五角形)
    v=[(BX0,PT-.1),(BX1,PT-.1),(BX1,4.3),(RX,RZ-.05),(BX0,top)]; vv=np.array([(x,y+d,z) for d in(0,.12) for x,z in v]); seg.append((vv,np.array([(0,1,2,4),(2,3,4,4),(5,7,6,9),(7,9,8,8)][:1]+[(5,6,7,9)])));  seg.append((np.array([(BX1,y,4.3),(RX,y,RZ-.05),(BX0,y,top),(BX1,y,4.3),(BX1,y+.12,4.3),(RX,y+.12,RZ-.05),(BX0,y+.12,top),(BX1,y+.12,4.3)]),np.array([(0,1,2,2),(4,5,6,6)])))
def tri(parts): return [(v,np.concatenate([np.asarray(f)[:,[0,1,2]],np.asarray(f)[:,[0,2,3]]])) for v,f in parts]
add('walls',tri(seg),WALL)
fr=[];gl=[]
for a,b in wins:
    gl.append(box(BX0+.05,BX0+.06,a,b,W0,W1)); fr+=[box(BX0-.04,BX0+.08,a-.06,b+.06,z-.04,z+.04) for z in(W0,W1)]+[box(BX0-.04,BX0+.08,y-.04,y+.04,W0,W1) for y in(a,b)]
    fr+=[box(BX0+.01,BX0+.07,y-.015,y+.015,W0,W1) for y in np.linspace(a,b,5)[1:-1]]+[box(BX0+.01,BX0+.07,a,b,z-.012,z+.012) for z in np.linspace(W0,W1,4)[1:-1]]
a,b=door; gl.append(box(BX0+.05,BX0+.06,a,b,PT+.8,DZ)); fr+=[box(BX0+.02,BX0+.08,a,b,PT,PT+.8),box(BX0-.04,BX0+.08,a-.07,b+.07,DZ-.04,DZ+.06)]+[box(BX0-.02,BX0+.08,y-.04,y+.04,PT,DZ) for y in(a,(a+b)/2,b)]+[box(BX0+.01,BX0+.07,a,b,z-.012,z+.012) for z in np.linspace(PT+.8,DZ,4)[1:-1]]
# 妻側の小窓
gl.append(box(5.9,7.3,BY0-.03,BY0-.02,W0,W1)); fr+=[box(5.84,7.36,BY0-.09,BY0,z-.04,z+.04) for z in(W0,W1)]+[box(x-.03,x+.03,BY0-.09,BY0,W0,W1) for x in(5.9,6.6,7.3)]
add('glass',gl,GLASS); py=np.linspace(RY0+.4,RY1-.4,7)
for y in py: fr+=[box(3.27,3.41,y-.07,y+.07,PT-.1,roofz(3.3)-.16)]; fr.append(box(3.2,3.5,y-.16,y+.16,PT-.1,PT+.08))
# 梁・垂木・破風
fr.append(box(3.26,3.42,RY0+.1,RY1-.1,roofz(3.3)-.32,roofz(3.3)-.14))
def rafter(y,w,h,dz=0,x0=EX,x1=RX): z0,z1=roofz(x0)-.05+dz,roofz(x1)-.05+dz; return np.array([(x0,y-w,z0-h),(x1,y-w,z1-h),(x1,y+w,z1-h),(x0,y+w,z0-h),(x0,y-w,z0),(x1,y-w,z1),(x1,y+w,z1),(x0,y+w,z0)]),BF
fr+=[rafter(y,.03,.09) for y in np.arange(RY0+.3,RY1,.6)]+[rafter(RY0,.025,.24,.05),rafter(RY1,.025,.24,.05)]
for y in py:   # 方杖
    z=roofz(3.3)-.2; fr.append((np.array([(3.30,y-.04,z-.75),(3.38,y-.04,z-.75),(BX0,y-.04,z+.42),(BX0,y-.04,z+.30),(3.30,y+.04,z-.75),(3.38,y+.04,z-.75),(BX0,y+.04,z+.42),(BX0,y+.04,z+.30)]),BF))
add('frame',fr,WOOD,.006)
def deck(x0,z0,x1,z1,t=.04): return np.array([(x0,RY0,z0-t),(x1,RY0,z1-t),(x1,RY1,z1-t),(x0,RY1,z0-t),(x0,RY0,z0),(x1,RY0,z1),(x1,RY1,z1),(x0,RY1,z0)]),BF
add('roof',[deck(EX,EZ,RX,RZ),deck(RX,RZ,QX,QZ)],WOOD)
slab('roofsnow',(EX-.10,RY0-.08,EZ),(RX+.15,RY0-.08,RZ+.07),(EX-.10,RY1+.08,EZ),(RX+.15,RY1+.08,RZ+.07),.50,2,120,420); slab('roofsnow2',(RX-.15,RY0-.08,RZ+.07),(QX+.1,RY0-.08,QZ),(RX-.15,RY1+.08,RZ+.07),(QX+.1,RY1+.08,QZ),.50,5,90,300)
def _ice(N,L):
    p=N('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(.85,.93,1,1); p.inputs['Roughness'].default_value=.08; p.inputs['IOR'].default_value=1.31; p.inputs['Transmission Weight'].default_value=.85; return p.outputs[0]
r=np.random.default_rng(3); ic=[]
for y in np.arange(RY0+.1,RY1-.1,.085):
    if r.random()<.75: l=.06+.34*r.random()**2.4*(.5+fbm(np.array(y*.8),np.array(1.),3)); ic.append(tube([(.004+.030*l/.3,0),(.003+.018*l/.3,-l*.5),(.0015,-l)],'z',(EX-.03+r.normal(0,.012),y+r.normal(0,.03),EZ-.03),7))
add('ice',ic,material('ice',_ice),0,True)
# 裸電球と傘
LAMPS=[]
def light(kind,loc,e,c,**k):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=c
    for a,b in k.items(): setattr(l,a,b)
    o=bpy.data.objects.new('l',l); o.location=loc; COL.objects.link(o); LAMPS.append(l); return o
sh=[];bu=[]; WARM=(1,.56,.22)
for y,e in((14.2,60),(22.5,45),(29.5,35)):
    z=PT+2.05; sh+=[tube([(.02,.16),(.035,.12),(.05,.09),(.19,.0)],'z',(3.75,y,z),24),cyl(.006,.1,roofz(3.75)-z,'z',(3.75,y,z),6)]; bu.append(tube([(.001,-.06),(.028,-.045),(.036,-.02),(.028,.01),(.016,.05)],'z',(3.75,y,z),16)); light('POINT',(3.75,y,z-.09),e,WARM,shadow_soft_size=.05)
add('shade',sh,INK,0,True); add('bulbs',bu,BULB,0,True)
for a,b in wins+[door]: o=light('AREA',(BX0-.08,(a+b)/2,(W0+W1)/2),16,WARM,shape='RECTANGLE',size=b-a,size_y=1.1); o.rotation_euler=(0,math.radians(75),0)
o=light('AREA',(6.6,BY0-.12,(W0+W1)/2),14,WARM,size=1.2); o.rotation_euler=(math.radians(-70),0,0)
# ---------- 駅名標・ベンチ・信号・電柱 ----------
FONT=bpy.data.fonts.load(os.environ['JFONT'])
def text(s,loc,size,mat,rot):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=FONT; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.002; o=bpy.data.objects.new('t',c); o.location=loc; o.rotation_euler=rot; c.materials.append(mat); COL.objects.link(o)
SY=10.4; add('sign',[box(3.05,4.55,SY,SY+.05,PT+1.05,PT+1.85)],WHITE,.01); add('signleg',[box(x-.045,x+.045,SY+.05,SY+.14,PT-.1,PT+1.95) for x in(3.2,4.4)]+[box(3.0,4.6,SY-.02,SY+.07,PT+1.84,PT+1.90)],WOOD,.006); slab('signsnow',(2.98,SY-.09,PT+1.91),(4.62,SY-.09,PT+1.91),(2.98,SY+.15,PT+1.91),(4.62,SY+.15,PT+1.91),.17,8,60,14,.02)
R3=(H90,0,0); text('ゆきまち',(3.8,SY-.004,PT+1.60),.25,INK,R3); text('雪 待',(3.8,SY-.004,PT+1.36),.13,INK,R3); light('POINT',(3.8,SY-.7,PT+2.15),5,WARM,shadow_soft_size=.05); add('signline',[box(3.08,4.52,SY-.004,SY,PT+1.215,PT+1.25)],REDP); text('しらはね        つきみさわ',(3.8,SY-.004,PT+1.13),.085,INK,R3)
be=scans('painted_wooden_bench',val=.55,sat=.55,tint=(.8,.85,.8),snowy=False)[0]
for y in(17.,22.4,25.2): put(be,4.25,y,PT-.05,1.15,-H90,0)
bk=scans('wooden_bucket_01',val=.7,snowy=False)[0]; put(bk,4.4,20.95,PT-.06,1.1,.5,0)
gx,gy=-2.9,30.   # 腕木信号機
add('sema',[tube([(.13,-.5),(.10,3.5),(.07,7.2),(.10,7.25),(.001,7.45)],'z',(gx,gy,0),14),box(gx-.16,gx-.13,gy-.02,gy+.02,0,6.8),box(gx+.13,gx+.16,gy-.02,gy+.02,0,6.8)]+[box(gx-.16,gx+.16,gy-.012,gy+.012,z,z+.025) for z in np.arange(.4,6.7,.36)],IRON,0,True)
add('arm',[box(gx-1.15,gx+.12,gy-.10,gy-.07,6.25,6.50)],REDP,.004); add('armw',[box(gx-.95,gx-.80,gy-.105,gy-.10,6.25,6.50)],WHITE); add('siglamp',[cyl(.085,-.14,-.10,'y',(gx+.20,gy,6.37),18)],RLAMP); light('POINT',(gx+.2,gy-.3,6.37),9,(1,.05,.02),shadow_soft_size=.08)
po=[];wi=[];px_=lambda y:float(tc(y))-5.2; YS=np.arange(-26,150,24.)
for y in YS:
    x=px_(y); g=float(height(np.array(x),np.array(y))); po+=[tube([(.15,-1),(.11,7.6),(.001,7.65)],'z',(x,y,g),12)]+[box(x-.75,x+.75,y-.05,y+.05,g+z,g+z+.1) for z in(6.5,7.1)]
    slab('ps',(x-.77,y-.07,g+7.2),(x+.77,y-.07,g+7.2),(x-.77,y+.07,g+7.2),(x+.77,y+.07,g+7.2),.13,y,40,8,.01)
add('poles',po,POLE,0,True)
for y0,y1 in zip(YS[:-1],YS[1:]):
    for dx in(-.65,-.25,.25,.65):
        for z in(6.68,7.28):
            u=np.linspace(0,1,25); g0,g1=[float(height(np.array(px_(y)),np.array(y))) for y in(y0,y1)]; c=np.stack([px_(y0)+dx+(px_(y1)-px_(y0))*u,y0+(y1-y0)*u,g0+z+(g1-g0)*u-2.4*u*(1-u)],1); w=.013
            v=np.concatenate([c+np.array(d)*w for d in((-1,0,-1),(1,0,-1),(0,0,1.6))]); n=len(c); wi.append((v,np.array([(a*n+i,b*n+i,b*n+i+1,a*n+i+1) for i in range(n-1) for a,b in((0,1),(1,2),(2,0))])))
add('wires',wi,INK)
# ---------- 機関車(正面が -y) ----------
b0=set(bpy.data.objects); I=[];sm=[];st_=[]
sm+=[tube([(.001,-.13),(.25,-.12),(.50,-.07),(.66,.0),(.70,.02),(.70,.10),(.80,.10),(.84,.14),(.84,2.2),(.80,2.22),(.80,6.6)],'y',(0,1.4,2.32),48)]
sm+=[tube([(.24,0),(.21,.25),(.23,.62),(.27,.66),(.22,.66),(.20,.3)],'z',(0,2.35,3.1),28),tube([(.36,0),(.35,.35),(.22,.55),(.001,.6)],'z',(0,4.2,3.0),28),tube([(.32,0),(.30,.33),(.18,.5),(.001,.53)],'z',(0,6.2,3.0),28)]
sm+=[tube([(.17,.42),(.21,.32),(.215,0),(.20,0),(.19,.05)],'y',(0,1.12,3.34),28),cyl(.05,-.17,-.05,'y',(0,1.33,2.32),14)]+[cyl(.022,-.16,.04,'y',(.60*math.cos(a),1.5,2.32+.60*math.sin(a)),8) for a in np.arange(0,6.28,.698)]
sm+=[tube([(.29,0),(.29,1.15)],'y',(s*1.02,1.3,.98),24) for s in(-1,1)]+[cyl(.29,0,1.15,'y',(s*1.02,1.3,.98),24) for s in(-1,1)]
sm+=[cyl(.76,-.07,.07,'x',(s*.6,y,.93),36) for s in(-1,1) for y in(3.9,5.5,7.1)]+[cyl(.42,-.06,.06,'x',(s*.6,y,.58),28) for s in(-1,1) for y in(.9,8.8,11.2,12.8,15.6)]
I+=[box(-1.3,1.3,.12,.30,.86,1.26),box(-1.42,1.42,2.4,8.2,1.52,1.58),box(-1.1,1.1,.3,1.6,1.24,1.30),box(-.12,.12,-.18,.2,.80,1.02),box(-.45,.45,.3,9,.75,1.35),box(-1.38,1.38,8.0,9.9,1.2,3.35),box(-1.35,1.35,10.4,16,1.1,2.85)]
I+=[box(s*1.24-.015,s*1.24+.015,1.35,3.5,1.62,3.18) for s in(-1,1)]+[box(s*1.05-.015,s*1.05+.015,.17,.2,.4,1.5) for s in(-1,1)]
rf=np.linspace(-1.5,1.5,13); zz=lambda x:3.35+.35*(1-(x/1.5)**2)
for i in range(12): I.append((np.array([(rf[i],7.8,zz(rf[i])-.04),(rf[i+1],7.8,zz(rf[i+1])-.04),(rf[i+1],10.1,zz(rf[i+1])-.04),(rf[i],10.1,zz(rf[i])-.04),(rf[i],7.8,zz(rf[i])),(rf[i+1],7.8,zz(rf[i+1])),(rf[i+1],10.1,zz(rf[i+1])),(rf[i],10.1,zz(rf[i]))]),BF))
I.append((np.array([(-1.35,.35,.16),(0,-.55,.16),(1.35,.35,.16),(0,.4,.16),(-1.35,.30,.78),(0,-.18,.78),(1.35,.30,.78),(0,.4,.78)]),BF))  # 雪かき
st_+=[box(s*1.12-.02,s*1.12+.02,2.5,7.1,.80,.90) for s in(-1,1)]+[box(-1.31,-1.27,1.5,2.4,1.7,1.72)]+[cyl(.018,1.5,7.8,'y',(s*.90,0,2.72),8) for s in(-1,1)]
add('loco1',I,IRON,.012); add('loco2',sm,IRON,0,True); add('loco3',st_,STEEL); add('headl',[cyl(.175,0,.02,'y',(0,1.16,3.34),28)],HEAD); add('plate',[box(-.36,.36,1.235,1.25,2.36,2.52)],INK); text('C 5 1 2 7' .replace(' ',''),(0,1.23,2.44),.15,STEEL,R3); add('red',[box(-1.32,1.32,.10,.125,1.14,1.22)],REDP)
bo=[];cg=[];rfv=[]
for k in range(3):
    y0=17+k*18.6; bo+=[box(-1.38,1.38,y0,y0+18,.95,1.95),box(-1.38,1.38,y0,y0+18,2.75,3.3),box(-1.3,1.3,y0+.02,y0+17.98,1.9,1.92)]; cg.append(box(-1.33,1.33,y0+.05,y0+17.95,1.95,2.75)); bo+=[box(-1.385,1.385,y-.22,y+.22,1.95,2.75) for y in np.linspace(y0,y0+18,13)]
    for i in range(12): bo.append((np.array([(x,y,zz(x)-.1+d) for d in(-.04,0) for x,y in((rf[i],y0-.1),(rf[i+1],y0-.1),(rf[i+1],y0+18.1),(rf[i],y0+18.1))]),BF))
    rfv+=[cyl(.42,-.06,.06,'x',(s*.6,y0+d,.58),20) for s in(-1,1) for d in(1.8,3.9,14.1,16.2)]
add('coach',bo,COACH,.01); add('cglass',cg,CGLASS); add('cwheel',rfv,IRON,0,True)
light('POINT',(0,8.9,2.2),25,(1,.35,.10),shadow_soft_size=.3)
sp=light('SPOT',(0,.95,3.34),9000,(1,.80,.52),spot_size=math.radians(26),spot_blend=.8,shadow_soft_size=.12); sp.rotation_euler=(math.radians(-86.5),0,0)
sp.rotation_euler=(Vector((0,-40,-2.6))).to_track_quat('-Z','Y').to_euler()
fl=light('AREA',(0,-3.2,.35),70,(1,.72,.46),size=3.5); fl.rotation_euler=(math.radians(118),0,0); fl.visible_camera=False
TR=bpy.data.objects.new('train',None); COL.objects.link(TR)
for o in set(bpy.data.objects)-b0-{TR}: o.parent=TR
# ---------- 蒸気・光芒: カメラを向く板 ----------
def soft(kind):
    def f(N,L):
        c=N('ShaderNodeTexCoord'); v=N('ShaderNodeVectorMath'); v.operation='LENGTH'; L(c.outputs['Object'],v.inputs[0]); oi=N('ShaderNodeObjectInfo')
        fall=N('ShaderNodeMapRange'); fall.interpolation_type='SMOOTHERSTEP'; L(v.outputs['Value'],fall.inputs[0]); fall.inputs[1].default_value=1; fall.inputs[2].default_value=0
        e=N('ShaderNodeEmission'); L(oi.outputs['Color'],e.inputs[0])
        if kind=='puff':
            ad=N('ShaderNodeVectorMath'); ad.operation='MULTIPLY_ADD'; L(oi.outputs['Random'],ad.inputs[0]); ad.inputs[1].default_value=(37,91,53); L(c.outputs['Object'],ad.inputs[2]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.60; n.inputs['Distortion'].default_value=.5; L(ad.outputs[0],n.inputs['Vector'])
            a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(fall.outputs[0],a.inputs[0]); a.inputs[1].default_value=1.0; L(n.outputs[0],a.inputs[2]); r=N('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; L(a.outputs[0],r.inputs[0]); r.inputs[1].default_value=.72; r.inputs[2].default_value=1.45; al=r.outputs[0]
            q=N('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; L(n.outputs[0],q.inputs[0]); q.inputs[1].default_value=2.2; q.inputs[2].default_value=-.25; L(q.outputs[0],e.inputs[1]); m=N('ShaderNodeMath'); m.operation='MULTIPLY'; L(al,m.inputs[0]); L(oi.outputs['Alpha'],m.inputs[1]); al=m.outputs[0]
        else: p=N('ShaderNodeMath'); p.operation='POWER'; L(fall.outputs[0],p.inputs[0]); p.inputs[1].default_value=3.2; m=N('ShaderNodeMath'); m.operation='MULTIPLY'; L(p.outputs[0],m.inputs[0]); L(oi.outputs['Alpha'],m.inputs[1]); al=m.outputs[0]
        return e.outputs[0],al
    return f
q1=np.array([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]); PUFF=mesh('puff',q1,[(0,1,2,3)],material('puff',soft('puff')),link=False); HALO=mesh('halo',q1,[(0,1,2,3)],material('halo',soft('halo')),link=False)
def _halo():
    m=bpy.data.materials.new('haloA'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
    c=N('ShaderNodeTexCoord'); v=N('ShaderNodeVectorMath'); v.operation='LENGTH'; L(c.outputs['Object'],v.inputs[0]); oi=N('ShaderNodeObjectInfo'); f=N('ShaderNodeMapRange'); L(v.outputs['Value'],f.inputs[0]); f.inputs[1].default_value=1; f.inputs[2].default_value=0
    p=N('ShaderNodeMath'); p.operation='POWER'; L(f.outputs[0],p.inputs[0]); p.inputs[1].default_value=3.5; q=N('ShaderNodeMath'); q.operation='MULTIPLY'; L(p.outputs[0],q.inputs[0]); L(oi.outputs['Alpha'],q.inputs[1])
    e=N('ShaderNodeEmission'); L(oi.outputs['Color'],e.inputs[0]); L(q.outputs[0],e.inputs[1]); a=N('ShaderNodeAddShader'); L(e.outputs[0],a.inputs[0]); L(N('ShaderNodeBsdfTransparent').outputs[0],a.inputs[1]); o=N('ShaderNodeOutputMaterial'); L(a.outputs[0],o.inputs[0]); return m
HALO.materials[0]=_halo(); BB=[]
def bill(me,loc,sc,col,a,rot=0): o=bpy.data.objects.new('bb',me); o.location=loc; o.scale=(sc,)*3; o.color=(*col,a); COL.objects.link(o); o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False; BB.append((o,rot)); return o
def train(y0):
    for o,_ in BB: bpy.data.objects.remove(o)
    BB.clear(); TR.location=(float(tc(y0)),y0,0); r=np.random.default_rng(11); x0=float(tc(y0))
    for i in range(46):   # 煙突から後方へ流れる煙
        t=(i/46)**.9; age=t*6; p=np.array([x0+.0+1.9*age**1.1*.5+r.normal(0,.12+.25*age),y0+2.4+3.0*age+r.normal(0,.3*age),3.8+3.1*age**.62+r.normal(0,.1+.28*age)]); near=math.exp(-age*.7)
        col=np.array([.045,.075,.14])*(1-.3*t)+np.array([.60,.36,.16])*near*.45; bill(PUFF,p,.45+.95*age**.8,col,.80*(1-t)**.7,r.random()*6.28)
    for i in range(34):   # シリンダーから這う蒸気
        s=1 if i%2 else -1; d=r.random(); p=(x0+s*(1.75+1.9*d+abs(r.normal(0,.15))),y0+2.6+r.normal(0,1.0)-1.2*d,.55+.55*d+r.normal(0,.15)); bill(PUFF,p,.4+1.0*d,np.array([.10,.105,.12])+np.array([.42,.27,.13])*(1-d)*.8,.50*(1-d*.6),r.random()*6.28)
    h=(x0,y0+.7,3.34); bill(HALO,h,1.3,(1,.72,.38),1.6); bill(HALO,h,7,(.75,.48,.24),.16)
for y in(14.2,22.5,29.5): pass
# ---------- 森 ----------
fir=scans('fir_sapling_medium',tint=(.7,.85,.75),val=.55,sat=.7,trans=.25); r=np.random.default_rng(21); n=0; pts=[]
for _ in range(26000):
    x,y=r.uniform(-120,120),r.uniform(-12,260); X_=x-float(tc(y)); 
    if -8.5<X_<13 or (y<52 and 1<x<13.5): continue
    if y<22 and -46<X_<0 and not(-13<x+30<-4 and y<-4): continue                       # 俯瞰カメラの前を空ける
    if y<34 and X_>-13 and X_<0: continue
    if y>150 and r.random()<.35: continue
    if any((x-a)**2+(y-b)**2<(2.6+.012*y)**2 for a,b in pts[-900:]): continue
    pts.append((x,y)); sc=r.uniform(.9,1.75)*(1+.2*(y>90)); put(fir[r.integers(3)],x,y,float(height(np.array(x),np.array(y)))-.25,(sc*.95,sc*.95,sc*1.12),r.random()*6.28); n+=1
    if n>=1100: break
print('trees',n)
# ---------- 雪粒 ----------
v,f=tube([(.001,-1),(.7,-.6),(1,0),(.7,.6),(.001,1)],'z',n=6); NF=11000; r=np.random.default_rng(5); fd=1.6+42*r.random(NF)**.7; fu=r.random(NF)-.5; fv=r.random(NF)-.5; fr_=r.uniform(.0045,.0115,NF)*(1+.012*fd)
FD0,FR0=fd,fr_
FL=mesh('flakes',np.zeros((NF*len(v),3))+np.tile(v,(NF,1)),(f[None]+np.arange(NF)[:,None,None]*len(v)).reshape(-1,4),material('flake',lambda N,L:(lambda d,t,m:(d.inputs[0].__setattr__('default_value',(.9,.93,1,1)),t.inputs[0].__setattr__('default_value',(.9,.93,1,1)),L(d.outputs[0],m.inputs[1]),L(t.outputs[0],m.inputs[2]),(lambda e,a:(e.inputs[0].__setattr__('default_value',(.028,.042,.070,1)),L(m.outputs[0],a.inputs[0]),L(e.outputs[0],a.inputs[1]),a.outputs[0])[-1])(N('ShaderNodeEmission'),N('ShaderNodeAddShader')))[-1])(N('ShaderNodeBsdfDiffuse'),N('ShaderNodeBsdfTranslucent'),N('ShaderNodeMixShader'))))
FL.visible_shadow=False
# ---------- 空・月明かり・カメラ ----------
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
c=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'],s.inputs[0]); cn=nz(N,L,2.2,8,.6,'Generated'); a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(cn.outputs[0],a.inputs[0]); a.inputs[1].default_value=.35; L(s.outputs[2],a.inputs[2])
sky=ramp(N,L,a.outputs[0],[(.10,(.021,.044,.094)),(.34,(.018,.038,.084)),(.60,(.0085,.020,.050)),(.95,(.004,.010,.028))]); b=N('ShaderNodeBackground'); L(sky,b.inputs[0]); b.inputs[1].default_value=1; o=N('ShaderNodeOutputWorld'); L(b.outputs[0],o.inputs[0])
m=light('SUN',(0,0,50),.075,(.50,.70,1),angle=.25); m.rotation_euler=(math.radians(48),0,math.radians(-40))
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); COL.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=900; cd.dof.use_dof=True
CS=dict(A=((-.95,-4.5,1.30),(2.0,30,3.5),35,30,2.8),B=((2.42,9.6,2.5),(1.9,32,2.85),31,18,2.4),C=((-19,-27,19),(1.2,33,3.4),56,66,4.))
def aim(k):
    p,q,lens,fo,fs=CS[k]; p,q=Vector(p),Vector(q); cam.location=p; cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.focus_distance=fo; cd.dof.aperture_fstop=fs; train(TRAIN_Y[k])
    M=np.array(cam.rotation_euler.to_matrix()); fd,fr_=(FD0,FR0*.78) if k!='C' else (FD0*1.6+14,FR0*1.15); hv=36/lens; ctr=np.array(p)[:,None]+M@np.stack([fu*fd*hv*.62,fv*fd*hv*1.1,-fd]); FL.data.vertices.foreach_set('co',((v[None]*fr_[:,None,None]*np.array([1,1,1.9])+ctr.T[:,None]).reshape(-1,3)).astype(np.float32).ravel()); FL.data.update()
    for o,ro in BB: o.rotation_euler=((cam.location-o.location).to_track_quat('Z','Y')@__import__('mathutils').Quaternion((0,0,1),ro)).to_euler()
R=S.render; R.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.use_adaptive_sampling=True; C.adaptive_threshold=.05
C.max_bounces=5; C.transparent_max_bounces=24; C.diffuse_bounces=2; C.glossy_bounces=2; C.sample_clamp_indirect=3; C.caustics_reflective=False; C.caustics_refractive=False; C.use_light_tree=True
R.use_persistent_data=True; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=1.15
R.resolution_x,R.resolution_y,C.samples=W_,H_,SPP; os.makedirs(OUT,exist_ok=True); print(f'BUILD {time.time()-T0:.0f}s',flush=True)
if __name__=='__main__':
    for k in CAMS: t1=time.time(); aim(k); R.filepath=os.path.abspath(f'{OUT}/{k}.png'); bpy.ops.render.render(write_still=True); print(f'CAM {k} {time.time()-t1:.0f}s',flush=True)
