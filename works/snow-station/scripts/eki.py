"""雪夜の無人駅 — 構図案  usage: python eki.py OUT W H SPP cam[,cam..] [frame]"""
import time; T0=time.time()
from kit import *; from kit import _plain
def snow2(N,L):
    '''雪: 大きなうねり→固まり→粒の3段の凹凸と、氷のきらめき'''
    p=N('ShaderNodeBsdfPrincipled'); c,ro,h=pbr(N,L,'snow_02',1.3,sat=.15); q=nz(N,L,3.1,6,.6); L(mixc(N,L,.75,c,ramp(N,L,q.outputs[0],[(.3,(.80,.84,.90)),(.7,(.92,.93,.95))])),p.inputs['Base Color'])
    p.inputs['Subsurface Weight'].default_value=.18; p.inputs['Subsurface Radius'].default_value=(.012,.018,.030); p.inputs['Subsurface Scale'].default_value=.5; p.inputs['Specular IOR Level'].default_value=.35
    a=nz(N,L,16,6,.65); b=nz(N,L,75,4,.7); g=nz(N,L,330,2,.7); L(bump(N,L,[(a.outputs[0],.010,.40),(h,.006,.6),(b.outputs[0],.0028,.55),(g.outputs[0],.0014,.75)]),p.inputs['Normal'])
    v=N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=300; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],v.inputs['Vector']); sp=N('ShaderNodeSeparateColor'); L(v.outputs['Color'],sp.inputs[0])
    m=N('ShaderNodeMapRange'); L(sp.outputs[0],m.inputs[0]); m.inputs[1].default_value=.93; m.inputs[2].default_value=.95; m.inputs[3].default_value=.72; m.inputs[4].default_value=.14; L(m.outputs[0],p.inputs['Roughness']); return p.outputs[0]
import kit; kit.snow=snow2; SNOW=material('snow',snow2)
def timber(aid,size,axis,tint,val=1,frost=True,rot=(0,0,0)):
    '''古材: 実写の板 × 繊維方向に伸ばした木目 × 雨染み × 足元に吹き付けた雪'''
    def f(N,L):
        c,ro,h=pbr(N,L,aid,size,rot,sat=.75,val=val); tc=N('ShaderNodeTexCoord'); m=N('ShaderNodeMapping'); k=[38.,38.,38.]; k['xyz'.index(axis)]=1.6; m.inputs['Scale'].default_value=k; L(tc.outputs['Object'],m.inputs[0])
        g=N('ShaderNodeTexNoise'); g.inputs['Scale'].default_value=1; g.inputs['Detail'].default_value=7; g.inputs['Roughness'].default_value=.68; g.inputs['Distortion'].default_value=.35; L(m.outputs[0],g.inputs['Vector'])
        gr=ramp(N,L,g.outputs[0],[(.34,(.30,.27,.25)),(.50,(.95,.92,.88)),(.70,(1.45,1.40,1.32))]); st=nz(N,L,1.3,7,.65); col=mixc(N,L,1.,mixc(N,L,1.,mixc(N,L,.45,c,(.21,.165,.125)),gr,'MULTIPLY'),ramp(N,L,st.outputs[0],[(.34,(.50,.49,.50)),(.62,(1.1,1.08,1.05))]),'MULTIPLY'); col=mixc(N,L,1.,col,tint,'MULTIPLY')
        p=N('ShaderNodeBsdfPrincipled'); L(col,p.inputs['Base Color']); L(mixc(N,L,.5,ro,(.62,)*3),p.inputs['Roughness']); L(bump(N,L,[(h,.004,.6),(g.outputs[0],.0045,.85)]),p.inputs['Normal'])
        if not frost: return p.outputs[0]
        ge=N('ShaderNodeNewGeometry'); z=N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'],z.inputs[0]); nn=N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'],nn.inputs[0]); a=nz(N,L,9,9,.72)
        def M(op,a_,b_,c_=None):
            n=N('ShaderNodeMath'); n.operation=op
            for i,x in enumerate((a_,b_,c_)):
                if x is None: continue
                if isinstance(x,(int,float)): n.inputs[i].default_value=x
                else: L(x,n.inputs[i])
            return n.outputs[0]
        low=M('EXPONENT',M('MULTIPLY',M('MAXIMUM',M('SUBTRACT',z.outputs[2],.92),0.),-3.2),0.); low.node.inputs[1].default_value=1; low.node.operation='EXPONENT'
        w=M('MULTIPLY_ADD',nn.outputs[0],-.13,M('MULTIPLY_ADD',low,.42,a.outputs[0])); r=N('ShaderNodeMapRange'); L(w,r.inputs[0]); r.inputs[1].default_value=.80; r.inputs[2].default_value=.95; r.inputs[4].default_value=.9
        d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.82,.86,.92,1); mx=N('ShaderNodeMixShader'); L(r.outputs[0],mx.inputs[0]); L(p.outputs[0],mx.inputs[1]); L(d.outputs[0],mx.inputs[2]); return mx.outputs[0]
    return f
sys.path.insert(0,HERE)
OUT,W_,H_,SPP=sys.argv[1],*map(int,sys.argv[2:5]); CAMS=sys.argv[5].split(',')
TRAIN_Y=dict(A=41,B=28.5,C=50)
# ---------- 材質 ----------
def tex(aid,size,dist=.01,rot=(0,0,0),tint=None,val=1,sat=1,cap=None,metal=0,rmul=None):
    def f(N,L):
        p=surf(N,L,pbr(N,L,aid,size,rot,tint,sat,val),dist); p.inputs['Metallic'].default_value=metal
        return snowcap(N,L,p.outputs[0],*cap) if cap else p.outputs[0]
    return f
H90=math.pi/2
WALL=material('wall',timber('weathered_planks',1.7,'y',(.62,.50,.42),.9)); BATTEN=material('batten',timber('weathered_planks',1.3,'z',(.50,.40,.34),.8)); POST=material('post',timber('old_planks_02',1.0,'z',(.95,.78,.64),1.))
WOOD=material('wood',timber('old_planks_02',1.1,'y',(.72,.58,.47),.9,False)); RAFT=material('raft',timber('old_planks_02',1.1,'x',(.80,.64,.52),.9,False))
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
def _frost(N,L):
    '''結露と霜: 下と隅ほど白く曇り、中央は室内が透ける'''
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); n=nz(N,L,3.2,10,.7); r=N('ShaderNodeMapRange'); L(sp.outputs[2],r.inputs[0]); r.inputs[1].default_value=1.8; r.inputs[2].default_value=2.75; r.inputs[3].default_value=.42; r.inputs[4].default_value=.0
    a=N('ShaderNodeMath'); L(n.outputs[0],a.inputs[0]); L(r.outputs[0],a.inputs[1]); fac=ramp(N,L,a.outputs[0],[(.46,(.16,)*3),(.78,(.88,)*3)]); t=N('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(.95,.93,.90,1); tr=N('ShaderNodeBsdfTransparent'); m=N('ShaderNodeMixShader'); L(fac,m.inputs[0]); L(tr.outputs[0],m.inputs[1]); L(t.outputs[0],m.inputs[2])
    fr=N('ShaderNodeFresnel'); fr.inputs[0].default_value=1.4; g=N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.06; k=N('ShaderNodeMath'); k.operation='MULTIPLY'; L(fr.outputs[0],k.inputs[0]); k.inputs[1].default_value=.55; o=N('ShaderNodeMixShader'); L(k.outputs[0],o.inputs[0]); L(m.outputs[0],o.inputs[1]); L(g.outputs[0],o.inputs[2]); return o.outputs[0]
GLASS=material('glass',_win(1.5)); FROST=material('frost',_frost); CGLASS=material('cglass',_win(2.2))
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
    k=fbm(u*lu*.7+seed,v*lv*.7+seed*2,5)+(.30*(fbm(u*lu*3+seed,v*lv*3,6)-.45)+.10*(fbm(u*lu*13,v*lv*13+seed,4)-.45) if lv>8 else 0); p[...,2]+=th*e*(.55+.9*k)-.03; q=(fbm(u*lu*1.5+seed,v*lv*1.5,3)-.45)*over*2*(1-e); p[...,0]+=q*np.sign(u-.5); p[...,1]+=q*np.sign(v-.5)
    return mesh(name,p.reshape(-1,3),F,SNOW)
# ---------- 線路と地形 ----------
tc=lambda y:-.0045*np.maximum(np.asarray(y,float)-52,0)**2          # 線路の中心。奥で左へ曲がる
def height(x,y):
    X=x-tc(y); a=np.abs(X)
    h=.10-.05*np.exp(-((a-.44)/.09)**2)-.06*ss(.62,.8,a)*(1-ss(1.05,1.35,a))        # フランジ溝とレール脇
    h=h+.42*ss(1.35,2.3,a)*(.7+.7*fbm(x*.5,y*.28,4))                                  # 除雪の土手
    h=h+(.9*fbm(x*.10+5,y*.10,5)+.25*fbm(x*.5+1,y*.5,4)-.45)*ss(2.6,7,a)
    h=h+ss(9,60,-X)*24*(.7+.6*fbm(x*.02,y*.02,4))+ss(15,70,X)*28*(.7+.6*fbm(x*.02+9,y*.02,4))+(ss(95,260,y)*46+ss(110,250,-y)*40)*(.6+.8*fbm(x*.012,y*.012,5))*ss(5,34,a)
    return h+.035*(fbm(x*2.4,y*2.4,4)-.45)*ss(.75,1.6,a)+.012*(fbm(x*9,y*9,3)-.45)
X,Y,F=grid(np.linspace(-7,5,801),np.linspace(-9,36,1700)); mesh('near',np.stack([X,Y,height(X,Y)],-1).reshape(-1,3),F,SNOW)
X,Y,F=grid(np.concatenate([np.linspace(-150,-30,121),np.linspace(-29.7,20,320),np.linspace(20.5,150,130)]),np.concatenate([np.linspace(-300,-41,150),np.linspace(-40,130,680),np.linspace(131,330,130)])); H=height(X,Y); H=np.where((X>-6.8)&(X<4.8)&(Y>-8.8)&(Y<35.8),H-.5,H); mesh('land',np.stack([X,Y,H],-1).reshape(-1,3),F,SNOW)
ys=np.concatenate([np.arange(-260,52,4.),np.arange(52,150,2.)])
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
py=np.linspace(12.4,30.6,7); PR=np.random.default_rng(31)
STEP=[(2.55+.35*math.sin((3.6+i*.62)*.35)+(.125 if i%2 else -.125)+PR.normal(0,.02),3.6+i*.62+PR.normal(0,.035),PR.normal(0,.10)+(-.12 if i%2 else .12)) for i in range(34)]
def psnow(X,Y,fine=False):
    ed=np.clip(np.minimum(np.minimum(X-1.53,Y-PY0),PY1-Y)/.22,0,1); e=np.sqrt(ed*(2-ed))
    dry=ss(2.85,3.7,X+.9*(fbm(X*1.1,Y*1.1,5)-.45))*ss(11.4,12.6,Y+1.2*(fbm(X*.9,Y*.9,4)-.45))*(1-ss(30.4,31.6,Y))*(1-ss(10,10.4,X))
    d=.10+.20*fbm(X*.5+3,Y*.5,5)+.014*fbm(X*7,Y*7,4)
    for q in py: d=d+.12*np.exp(-((X-3.34)**2/.05+(Y-q)**2/.07))*(X<3.6)
    if fine: d=d+.006*(fbm(X*24,Y*24,4)-.45)+.005*(fbm(X*70,Y*70,3)-.45)+.006*ss(.58,.74,fbm(X*11+3,Y*11,3))
    Z=PT-.02+e*d*(1-dry*.97)-.004*dry; print
    for fx,fy,an in STEP:
        m=(np.abs(X-fx)<.34)&(np.abs(Y-fy)<.40)
        if fy>24 or not m.any(): continue
        x_,y_=X[m]-fx,Y[m]-fy; u=x_*math.cos(an)+y_*math.sin(an); w=-x_*math.sin(an)+y_*math.cos(an)
        r=np.minimum(np.sqrt((u/(.052+.010*(w>0)))**2+((w-.055)/.105)**2),np.sqrt((u/.043)**2+((w+.105)/.060)**2)); r=np.minimum(r,np.sqrt((u/.040)**2+((w+.03)/.095)**2)); r=r+.13*(vn(X[m]*26,Y[m]*26)-.5)+.08*(vn(X[m]*70,Y[m]*70)-.5)
        ins=1-ss(.86,1.06,r); tread=.0055*np.sign(np.sin(w*2*math.pi/.030+np.abs(u)*18))*(1-ss(.6,.9,r)); rim=np.exp(-((r-1.24)/.16)**2)*(.005+.012*vn(X[m]*32,Y[m]*32)); drag=.035*np.exp(-(u/.045)**2-((w+.26)/.10)**2)
        base=PT+.055+.02*vn(X[m]*4,Y[m]*4); Z[m]=np.where(dry[m]<.6,Z[m]*(1-ins)+(np.maximum(np.minimum(base,Z[m]-.02),Z[m]-.062)+tread)*ins+rim-drag*(1-ins),Z[m])
    return Z
X,Y,F=grid(np.linspace(1.53,11,420),np.linspace(PY0,PY1,1800)); Z=psnow(X,Y); Z=np.where((X<4.55)&(((Y>9.2)&(Y<18.9))|((Y>27.2)&(Y<33.9))),Z-.25,Z); mesh('psnow',np.stack([X,Y,Z],-1).reshape(-1,3),F,SNOW)
X,Y,F=grid(np.linspace(1.53,4.66,440),np.concatenate([np.linspace(9,13.5,640),np.linspace(13.51,19,420)])); Z=psnow(X,Y,True); mesh('pfine',np.stack([X,Y,Z],-1).reshape(-1,3),F,SNOW)
X,Y,F=grid(np.linspace(1.53,4.66,400),np.linspace(27,34,800)); Z=psnow(X,Y,True); mesh('pfine2',np.stack([X,Y,Z],-1).reshape(-1,3),F,SNOW)
def lumps(name,n,pos,s0,s1,seed):   # 砕けた雪の粒
    r=np.random.default_rng(seed); th=np.linspace(0,np.pi,8); v,f=tube([(max(math.sin(t),1e-3),-math.cos(t)) for t in th],'z',n=11); p=pos(r,n); sc=s0+(s1-s0)*r.random(n)**4; V=v[None]*sc[:,None,None]*r.uniform(.6,1.2,(n,1,3))*(1+.30*(vn(v[None,:,0]*1.1+r.random((n,1))*90+v[None,:,2],v[None,:,1]*1.1+r.random((n,1))*90)-.5))[...,None]; a=r.random(n)*6.28
    V=np.stack([V[...,0]*np.cos(a)[:,None]-V[...,1]*np.sin(a)[:,None],V[...,0]*np.sin(a)[:,None]+V[...,1]*np.cos(a)[:,None],V[...,2]],-1)+(p+np.stack([0*sc,0*sc,sc*.1],1))[:,None]; return mesh(name,V.reshape(-1,3),(f[None]+np.arange(n)[:,None,None]*len(v)).reshape(-1,4),SNOW)
def near_steps(r,n):
    k=r.integers(8,30,n); st=np.array(STEP)[k]; a=r.random(n)*6.28; d=.12+np.abs(r.normal(0,.09,n)); x=st[:,0]+np.cos(a)*d*.8; y=st[:,1]+np.sin(a)*d*1.3; return np.stack([x,y,psnow(x[None],y[None],True)[0]],1)
lumps('crumb1',900,near_steps,.002,.011,1)
def trackside(r,n): x=np.where(r.random(n)<.6,r.normal(1.15,.17,n),r.normal(-1.25,.22,n)).clip(-2,1.45); y=r.uniform(6,40,n); return np.stack([x,y,height(x,y)],1)
lumps('crumb2',2600,trackside,.006,.042,2)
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
op=sorted([(a,b,W0-.05,W1+.05) for a,b in wins]+[(door[0]-.07,door[1]+.07,PT,DZ+.06)]); cl=[]
for z in np.arange(PT-.05,top-.1,.19):   # 羽重ねの横板
    cur=BY0
    for a,b,z0,z1 in op+[(BY1,BY1,0,9)]:
        if z+.19>z0+.03 and z<z1-.03 or a==BY1:
            if a>cur: cl.append((np.array([(BX0-.032,cur,z),(BX0,cur,z),(BX0,cur,z+.2),(BX0-.010,cur,z+.2),(BX0-.032,a,z),(BX0,a,z),(BX0,a,z+.2),(BX0-.010,a,z+.2)]),BF))
            cur=b
    x0=BX0+.02; w=(z-1)
for z in np.arange(PT-.05,4.2,.19): cl.append(box(x0,BX1,BY0-.024,BY0,z,z+.185)) if z<top-.15 else None
cl+=[box(x0,BX1,BY1,BY1+.024,z,z+.185) for z in np.arange(PT-.05,top-.15,.19)]; add('clap',cl,WALL,.003); bt=[]
for y in np.arange(BY0+.05,BY1,.47):
    z=[(z0,z1) for a,b,z0,z1 in op if a-.02<y<b+.02]
    for u0,u1 in ([(PT-.05,z[0][0]),(z[0][1],top)] if z else [(PT-.05,top)]):
        if u1-u0>.05: bt.append(box(BX0-.052,BX0-.02,y-.018,y+.018,u0,u1))
add('batten',bt,BATTEN,.003)
PLAST=material('plast',lambda N,L:(lambda p,n:(L(ramp(N,L,n.outputs[0],[(.3,(.30,.20,.11)),(.7,(.55,.42,.27))]),p.inputs['Base Color']),p.outputs[0])[-1])(N('ShaderNodeBsdfPrincipled'),nz(N,L,2,7)))
add('room',[box(7.4,7.5,BY0+.2,BY1-.2,PT-.1,top),box(BX0+.13,7.5,BY0+.2,BY1-.2,PT-.12,PT-.08),box(BX0+.13,7.5,BY0+.2,BY1-.2,PT+2.75,PT+2.8)]+[box(BX0+.13,7.5,y,y+.08,PT-.1,top) for y in(BY0+.2,20.9,BY1-.3)],PLAST)
add('furn',[box(7.05,7.39,16.2,20.2,PT+.38,PT+.44),box(7.33,7.39,16.2,20.2,PT+.44,PT+1.0),box(7.30,7.39,17.2,18.6,PT+1.25,PT+2.05),box(6.9,7.39,21.6,24.4,PT-.1,PT+1.05),box(7.2,7.39,21.6,24.4,PT+1.5,PT+1.55)]+[box(7.0,7.05,y,y+.05,PT-.1,PT+.4) for y in(16.3,18.2,20.1)],WOOD,.01)
add('stove',[tube([(.001,.0),(.24,.0),(.26,.1),(.22,.5),(.25,.55),(.25,.62),(.001,.64)],'z',(6.0,17.6,PT-.08),24),cyl(.055,.6,2.8,'z',(6.05,17.6,PT-.08),14),tube([(.001,0),(.12,.01),(.13,.10),(.07,.18),(.001,.19)],'z',(5.95,17.5,PT+.57),18)],IRON,0,True)
fr=[];gl=[]
for a,b in wins:
    gl.append(box(BX0+.05,BX0+.06,a,b,W0,W1)); fr+=[box(BX0-.04,BX0+.08,a-.06,b+.06,z-.04,z+.04) for z in(W0,W1)]+[box(BX0-.04,BX0+.08,y-.04,y+.04,W0,W1) for y in(a,b)]
    fr+=[box(BX0+.01,BX0+.07,y-.015,y+.015,W0,W1) for y in np.linspace(a,b,5)[1:-1]]+[box(BX0+.01,BX0+.07,a,b,z-.012,z+.012) for z in np.linspace(W0,W1,4)[1:-1]]
a,b=door; gl.append(box(BX0+.05,BX0+.06,a,b,PT+.8,DZ)); fr+=[box(BX0+.02,BX0+.08,a,b,PT,PT+.8),box(BX0-.04,BX0+.08,a-.07,b+.07,DZ-.04,DZ+.06)]+[box(BX0-.02,BX0+.08,y-.04,y+.04,PT,DZ) for y in(a,(a+b)/2,b)]+[box(BX0+.01,BX0+.07,a,b,z-.012,z+.012) for z in np.linspace(PT+.8,DZ,4)[1:-1]]
# 妻側の小窓
gl.append(box(5.9,7.3,BY0-.03,BY0-.02,W0,W1)); fr+=[box(5.84,7.36,BY0-.09,BY0,z-.04,z+.04) for z in(W0,W1)]+[box(x-.03,x+.03,BY0-.09,BY0,W0,W1) for x in(5.9,6.6,7.3)]
add('glass',gl[:-1],FROST); add('glassg',gl[-1:],GLASS); posts=[]
for y in py: posts.append(box(3.27,3.41,y-.07,y+.07,PT-.02,roofz(3.3)-.16))
add('posts',posts,POST,.012); add('footing',[tube([(.001,-.2),(.19,-.2),(.17,.04),(.15,.06),(.001,.06)],'z',(3.34,y,PT),16) for y in py],CONC,0,True); rfs=[]
# 梁・垂木・破風
fr.append(box(3.26,3.42,RY0+.1,RY1-.1,roofz(3.3)-.32,roofz(3.3)-.14))
def rafter(y,w,h,dz=0,x0=EX,x1=RX): z0,z1=roofz(x0)-.05+dz,roofz(x1)-.05+dz; return np.array([(x0,y-w,z0-h),(x1,y-w,z1-h),(x1,y+w,z1-h),(x0,y+w,z0-h),(x0,y-w,z0),(x1,y-w,z1),(x1,y+w,z1),(x0,y+w,z0)]),BF
rfs+=[rafter(y,.03,.09) for y in np.arange(RY0+.3,RY1,.6)]+[rafter(RY0,.025,.24,.05),rafter(RY1,.025,.24,.05)]
for y in py:   # 方杖
    z=roofz(3.3)-.2; rfs.append((np.array([(3.30,y-.04,z-.75),(3.38,y-.04,z-.75),(BX0,y-.04,z+.42),(BX0,y-.04,z+.30),(3.30,y+.04,z-.75),(3.38,y+.04,z-.75),(BX0,y+.04,z+.42),(BX0,y+.04,z+.30)]),BF))
add('rafters',rfs,RAFT,.006)
sl=[slab('sill',(BX0-.09,a-.05,W0+.04),(BX0-.0,a-.05,W0+.04),(BX0-.09,b+.05,W0+.04),(BX0-.0,b+.05,W0+.04),.07,int(a),10,80,.01) for a,b in wins]
bol=[cyl(.014,-.012,.0,'x',(3.27,y,z),8) for y in py for z in(roofz(3.3)-.28,roofz(3.3)-.42,PT+.5)]; add('bolts',bol,IRON,0,True)
# 掲示物・時刻表・雪かき
PAPR=material('papr',lambda N,L:(lambda p,n:(L(ramp(N,L,n.outputs[0],[(.3,(.34,.27,.17)),(.7,(.66,.58,.43))]),p.inputs['Base Color']),p.outputs[0])[-1])(N('ShaderNodeBsdfPrincipled'),nz(N,L,9,8)))
add('board',[box(BX0-.085,BX0-.05,20.80,21.28,PT+1.05,PT+1.95)],BATTEN,.004); add('sheet',[box(BX0-.09,BX0-.085,20.84,21.24,PT+1.10,PT+1.90)],PAPR); add('rows',[box(BX0-.092,BX0-.09,20.88+.09*j,20.94+.09*j,PT+1.70-.055*i,PT+1.715-.055*i) for i in range(10) for j in range(4) if (i*7+j*3)%5],INK)
add('shovel',[(np.array([(4.60+.0,18.42,PT+1.25),(4.625,18.42,PT+1.25),(4.42,18.36,PT+.35),(4.395,18.36,PT+.35),(4.60,18.445,PT+1.25),(4.625,18.445,PT+1.25),(4.42,18.385,PT+.35),(4.395,18.385,PT+.35)]),BF)],POST); add('blade',[(np.array([(4.44,18.22,PT+.38),(4.45,18.52,PT+.38),(4.33,18.52,PT-.0),(4.32,18.22,PT-.0),(4.45,18.22,PT+.385),(4.46,18.52,PT+.385),(4.34,18.52,PT+.005),(4.33,18.22,PT+.005)]),BF)],REDP)
add('frame',fr,WOOD,.006)
def deck(x0,z0,x1,z1,t=.04): return np.array([(x0,RY0,z0-t),(x1,RY0,z1-t),(x1,RY1,z1-t),(x0,RY1,z0-t),(x0,RY0,z0),(x1,RY0,z1),(x1,RY1,z1),(x0,RY1,z0)]),BF
add('roof',[deck(EX,EZ,RX,RZ),deck(RX,RZ,QX,QZ)],WOOD)
slab('roofsnow',(EX-.10,RY0-.08,EZ),(RX+.15,RY0-.08,RZ+.07),(EX-.10,RY1+.08,EZ),(RX+.15,RY1+.08,RZ+.07),.46,2,260,1000,.16); slab('roofsnow2',(RX-.15,RY0-.08,RZ+.07),(QX+.1,RY0-.08,QZ),(RX-.15,RY1+.08,RZ+.07),(QX+.1,RY1+.08,QZ),.50,5,90,300)
def _ice(N,L):
    tr=N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.80,.88,.93,1); d=N('ShaderNodeBsdfTranslucent'); d.inputs[0].default_value=(.75,.85,.95,1); m=N('ShaderNodeMixShader'); m.inputs[0].default_value=.30; L(tr.outputs[0],m.inputs[1]); L(d.outputs[0],m.inputs[2]); n=nz(N,L,45,3); nb=bump(N,L,[(n.outputs[0],.003,.6)])
    g=N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.10; L(nb,g.inputs['Normal']); f=N('ShaderNodeLayerWeight'); f.inputs[0].default_value=.45; L(nb,f.inputs['Normal']); o=N('ShaderNodeMixShader'); L(f.outputs['Facing'],o.inputs[0]); L(m.outputs[0],o.inputs[1]); L(g.outputs[0],o.inputs[2]); return o.outputs[0]
r=np.random.default_rng(3); ic=[]
for y in np.arange(RY0+.05,RY1-.1,.045):
    k=float(fbm(np.array(y*1.3),np.array(1.),4))
    if r.random()<.80: l=.03+.62*max(k-.25,0)*r.random()**1.6; w=.004+.030*l; h=np.linspace(0,1,7); ic.append(tube([(max(w*(1-t)**.8*(1+.10*math.sin(t*22+y*9)),.0007),-l*t) for t in h],'z',(EX-.05+r.normal(0,.012),y+r.normal(0,.014),EZ-.02),8))
add('ice',ic,material('ice',_ice),0,True)
# 裸電球と傘
LAMPS=[]
def light(kind,loc,e,c,**k):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=c
    for a,b in k.items(): setattr(l,a,b)
    o=bpy.data.objects.new('l',l); o.location=loc; COL.objects.link(o); LAMPS.append(l); return o
sh=[];bu=[]; WARM=(1,.64,.33)
for y,e in((14.2,60),(22.5,45),(29.5,35)):
    z=PT+2.05; sh+=[tube([(.02,.16),(.035,.12),(.05,.09),(.19,.0)],'z',(3.75,y,z),24),cyl(.006,.1,roofz(3.75)-z,'z',(3.75,y,z),6)]; bu.append(tube([(max(.036*math.sin(t),.0005),-.026-.036*math.cos(t)) for t in np.linspace(0,2.5,14)]+[(.016,.05)],'z',(3.75,y,z),32)); light('POINT',(3.75,y,z-.09),e,WARM,shadow_soft_size=.05)
add('shade',sh,INK,0,True); add('bulbs',bu,BULB,0,True)
for a,b in wins+[door]: o=light('AREA',(BX0-.08,(a+b)/2,(W0+W1)/2),9,WARM,shape='RECTANGLE',size=b-a,size_y=1.1); o.rotation_euler=(0,math.radians(75),0)
for y,e in((17.9,130),(23.6,130)): light('POINT',(5.9,y,PT+2.2),e,(1,.62,.30),shadow_soft_size=.08)
o=light('AREA',(6.6,BY0-.12,(W0+W1)/2),14,WARM,size=1.2); o.rotation_euler=(math.radians(-70),0,0)
# ---------- 駅名標・ベンチ・信号・電柱 ----------
FONT=bpy.data.fonts.load(os.environ['JFONT'])
def text(s,loc,size,mat,rot):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=FONT; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.002; o=bpy.data.objects.new('t',c); o.location=loc; o.rotation_euler=rot; c.materials.append(mat); COL.objects.link(o)
SY=10.4; add('sign',[box(3.05,4.55,SY,SY+.05,PT+1.05,PT+1.85)],WHITE,.01); add('signleg',[box(x-.045,x+.045,SY+.05,SY+.14,PT-.1,PT+1.95) for x in(3.2,4.4)]+[box(3.0,4.6,SY-.02,SY+.07,PT+1.84,PT+1.90)],WOOD,.006); slab('signsnow',(2.98,SY-.09,PT+1.91),(4.62,SY-.09,PT+1.91),(2.98,SY+.15,PT+1.91),(4.62,SY+.15,PT+1.91),.17,8,60,14,.02)
R3=(H90,0,0); text('ゆきまち',(3.8,SY-.004,PT+1.60),.25,INK,R3); text('雪 待',(3.8,SY-.004,PT+1.36),.13,INK,R3); light('POINT',(3.8,SY-.7,PT+2.15),5,WARM,shadow_soft_size=.05); add('signline',[box(3.08,4.52,SY-.004,SY,PT+1.215,PT+1.25)],REDP); text('しらはね        つきみさわ',(3.8,SY-.004,PT+1.13),.085,INK,R3)
_sc=kit.snowcap
def _old(N,L,o,lo,hi):
    n=nz(N,L,7,11,.75); d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.20,.165,.13,1); m=N('ShaderNodeMixShader'); L(ramp(N,L,n.outputs[0],[(.52,(0,0,0)),(.60,(.8,)*3)]),m.inputs[0]); L(o,m.inputs[1]); L(d.outputs[0],m.inputs[2]); return _sc(N,L,m.outputs[0],.96,1.10)
kit.snowcap=_old
be=scans('painted_wooden_bench',val=.55,sat=.55,tint=(.8,.85,.8),snowy=True)[0]; kit.snowcap=_sc
for y in(17.,22.4,25.2): put(be,4.25,y,PT-.05,1.15,-H90,0)
bk=scans('wooden_bucket_01',val=.7,snowy=False)[0]; put(bk,4.4,20.95,PT-.06,1.1,.5,0)
gx,gy=-2.9,30.   # 腕木信号機
add('sema',[tube([(.13,-.5),(.10,3.5),(.07,7.2),(.10,7.25),(.001,7.45)],'z',(gx,gy,0),14),box(gx-.16,gx-.13,gy-.02,gy+.02,0,6.8),box(gx+.13,gx+.16,gy-.02,gy+.02,0,6.8)]+[box(gx-.16,gx+.16,gy-.012,gy+.012,z,z+.025) for z in np.arange(.4,6.7,.36)],IRON,0,True)
add('arm',[box(gx-1.15,gx+.12,gy-.10,gy-.07,6.25,6.50)],REDP,.004); add('armw',[box(gx-.95,gx-.80,gy-.105,gy-.10,6.25,6.50)],WHITE); add('siglamp',[cyl(.085,-.14,-.10,'y',(gx+.20,gy,6.37),18)],RLAMP); light('POINT',(gx+.2,gy-.3,6.37),9,(1,.05,.02),shadow_soft_size=.08)
po=[];wi=[];px_=lambda y:float(tc(y))-5.2; YS=np.arange(-194,150,24.)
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
pi=lambda pts,rad,n=8:[ (lambda A,B:(lambda d:(lambda q:(np.concatenate([A+q[0]*rad*math.cos(t)+q[1]*rad*math.sin(t) for t in np.linspace(0,6.283,n,False)]+[B+q[0]*rad*math.cos(t)+q[1]*rad*math.sin(t) for t in np.linspace(0,6.283,n,False)]).reshape(-1,3),np.array([(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)])))((lambda u:(u,np.cross(d,u)))((lambda u:u/np.linalg.norm(u))(np.cross(d,[.3,.2,.93])))))((B-A)/np.linalg.norm(B-A)))(np.array(a,float),np.array(b,float)) for a,b in zip(pts[:-1],pts[1:])]
HR=[]
arc=[(.74*math.cos(t),1.25,2.32+.74*math.sin(t)) for t in np.linspace(.25,2.89,14)]; HR+=pi(arc,.017)                       # 煙室扉の手すり
for sx in(-1,1):
    HR+=pi([(sx*1.12,.22,1.26),(sx*1.12,.22,1.95),(sx*1.0,.5,2.05),(sx*.95,1.3,2.0)],.018); HR+=pi([(sx*1.2,.05,.35),(sx*1.2,.05,.86)],.014)+pi([(sx*1.45,.05,.35),(sx*1.45,.05,.86)],.014)
    sm+=pi([(sx*.98,2.2,1.6),(sx*.92,2.2,2.1),(sx*.72,2.2,2.8)],.07,12)+pi([(sx*.55,2.6,3.0),(sx*.60,4.0,3.02),(sx*.60,7.8,3.0)],.035)+pi([(sx*.86,2.6,2.05),(sx*.90,5.0,2.05),(sx*.90,7.9,2.0)],.045,10)+pi([(sx*.35,-.02,1.0),(sx*.36,-.14,.85),(sx*.38,-.14,.55),(sx*.34,-.06,.42)],.032)
    I+=[box(sx*1.30-.16,sx*1.30+.16,-.02,.16,z,z+.03) for z in(.42,.66)]; I.append(box(sx*1.02-.20,sx*1.02+.20,1.22,2.5,1.24,1.52))
    sm+=[tube([(.001,-.05),(.09,-.045),(.11,.0),(.11,.12),(.001,.13)],'y',(sx*1.12,.02,1.42),16),cyl(.16,1.3,1.34,'y',(sx*1.02,-.04,.98),20)]
sm+=[tube([(.001,-.62),(.20,-.60),(.23,-.52),(.23,.52),(.20,.60),(.001,.62)],'x',(0,1.75,3.30),24)]                                                                      # 給水温め器
sm+=[cyl(.05,-.22,.05,'y',(0,0,.91),12),tube([(.001,-.13),(.07,-.13),(.10,-.08),(.10,.08),(.07,.13),(.001,.13)],'z',(0,-.24,.91),14)]
for a in(.35,-.35): I.append(box(-.62,.05,1.20,1.235,2.32+a-.035,2.32+a+.035))                                                                              # 扉の蝶番
sm+=[cyl(.020,-.02,.0,'y',(x,.12,z),8) for x in np.linspace(-1.22,1.22,15) for z in(.92,1.10)]+[cyl(.016,-.015,0,'y',(.77*math.cos(t),1.50,2.32+.77*math.sin(t)),6) for t in np.arange(0,6.28,.21)]
for z in(2.0,2.32,2.64): HR+=pi([(-.98,1.36,z-.55),(-.80,1.36,z-.55)],.014)
sn=[slab('ts1',(-1.32,.10,1.27),(1.32,.10,1.27),(-1.32,.32,1.27),(1.32,.32,1.27),.10,3,90,14,.02),slab('ts2',(-.62,1.52,3.50),(.62,1.52,3.50),(-.62,1.98,3.50),(.62,1.98,3.50),.10,4,50,18,.02),slab('ts3',(-1.42,2.4,1.59),(-.9,2.4,1.59),(-1.42,8,1.59),(-.9,8,1.59),.11,5,20,120,.02),slab('ts4',(.9,2.4,1.59),(1.42,2.4,1.59),(.9,8,1.59),(1.42,8,1.59),.11,6,20,120,.02),slab('ts5',(-1.0,.35,1.31),(1.0,.35,1.31),(-1.0,1.1,1.31),(1.0,1.1,1.31),.14,9,60,26,.03)]
st_+=[box(s*1.12-.02,s*1.12+.02,2.5,7.1,.80,.90) for s in(-1,1)]+[box(s*1.16-.015,s*1.16+.015,1.9,3.9,.95,1.01) for s in(-1,1)]+[box(-1.31,-1.27,1.5,2.4,1.7,1.72)]+[cyl(.018,1.5,7.8,'y',(s*.90,0,2.72),8) for s in(-1,1)]
add('loco1',I,IRON,.012); add('loco2',sm,IRON,0,True); add('loco3',st_,STEEL); add('hrail',HR,STEEL,0,True); add('headl',[cyl(.175,0,.02,'y',(0,1.16,3.34),28)],HEAD); add('plate',[box(-.36,.36,1.235,1.25,2.36,2.52)],INK); text('No. 7',(0,1.23,2.44),.15,STEEL,R3); add('red',[box(-1.32,1.32,.10,.125,1.14,1.22)],REDP)
CARS=[]
def car(last):
    before=set(bpy.data.objects); y0=0; bo=[box(-1.38,1.38,y0,y0+18,.95,1.95),box(-1.38,1.38,y0,y0+18,2.75,3.3)]; cg=[box(-1.33,1.33,y0+.12,y0+17.88,1.95,2.75)]; bo+=[box(-1.385,1.385,y-.22,y+.22,1.95,2.75) for y in np.linspace(.22,17.78,13)]
    bo+=[box(-.42,.42,-.06,0,1.05,3.05),box(-.42,.42,18,18.06,1.05,3.05)]
    for i in range(12): bo.append((np.array([(x,y,zz(x)-.1+d) for d in(-.04,0) for x,y in((rf[i],y0-.1),(rf[i+1],y0-.1),(rf[i+1],y0+18.1),(rf[i],y0+18.1))]),BF))
    add('coach',bo,COACH,.01); add('cglass',cg,CGLASS); add('cwheel',[cyl(.42,-.06,.06,'x',(s_*.6,d,.58),20) for s_ in(-1,1) for d in(1.8,3.9,14.1,16.2)]+[box(-1.1,1.1,a,b,.5,.95) for a,b in((1.2,4.5),(13.5,16.8),(6,11))],IRON)
    slab('csnow',(-1.2,.05,3.40),(1.2,.05,3.40),(-1.2,17.95,3.40),(1.2,17.95,3.40),.20,int(9+last),30,160,.03)
    if last:
        add('rwin',[box(sx*.88-.24,sx*.88+.24,18.0,18.012,1.98,2.68) for sx in(-1,1)]+[box(-.24,.24,18.06,18.07,2.05,2.75)],CGLASS); add('tl',[cyl(.095,0,.03,'y',(sx*1.10,18.10,1.42),20) for sx in(-1,1)],RLAMP); add('tlb',[tube([(.095,.10),(.125,.13),(.125,-.12),(.001,-.14)],'y',(sx*1.10,18.0,1.42),20) for sx in(-1,1)]+[box(-1.3,1.3,18,18.12,.72,1.0),cyl(.14,18.05,18.4,'y',(0,0,.86),14)]+[box(sx*.55-.015,sx*.55+.015,18.08,18.11,1.1,2.4) for sx in(-1,1)],IRON,0,True)
        for sx in(-1,1): light('POINT',(sx*1.1,18.45,1.42),13,(1,.05,.02),shadow_soft_size=.1)
    o=light('AREA',(1.62,9,2.35),32,(1,.62,.30),shape='RECTANGLE',size=.7,size_y=17); o.rotation_euler=(0,math.radians(-70),0)
    e=bpy.data.objects.new('car',None); COL.objects.link(e)
    for o in set(bpy.data.objects)-before-{e}: o.parent=e
    CARS.append(e)
for k in range(3): car(k==2)
def rigid(o,yf,L,a=2.,b=2.):
    """台車2点を線路上に置いて、車体の向きを決める"""
    A=np.array([float(tc(yf+a)),yf+a]); B=np.array([float(tc(yf+L-b)),yf+L-b]); d=(B-A)/np.linalg.norm(B-A); p=A-d*a; o.location=(p[0],p[1],0); o.rotation_euler=(0,0,-math.atan2(d[0],d[1]))
def consist(y0):
    rigid(TR,y0,16)
    for k,c in enumerate(CARS): rigid(c,y0+17+k*18.6,18,2.8,2.8)
light('POINT',(0,8.9,2.2),25,(1,.35,.10),shadow_soft_size=.3)
sp=light('SPOT',(0,.95,3.34),9000,(1,.88,.70),spot_size=math.radians(26),spot_blend=.8,shadow_soft_size=.12); sp.rotation_euler=(math.radians(-86.5),0,0)
sp.rotation_euler=(Vector((0,-40,-2.6))).to_track_quat('-Z','Y').to_euler()
fl=light('AREA',(0,-3.2,.35),190,(1,.80,.60),size=3.5); fl.rotation_euler=(math.radians(118),0,0); fl.visible_camera=False
TR=bpy.data.objects.new('train',None); COL.objects.link(TR)
for o in set(bpy.data.objects)-b0-{TR}:
    if o.parent is None and o not in CARS: o.parent=TR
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
HALO.materials[0]=_halo(); VOLS=[]
def vol(name,b,dens,col=(.985,.99,1),aniso=.1):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new; tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0])
    def M(op,a,b=0.,c=0.):
        n=N('ShaderNodeMath'); n.operation=op
        for i,x in enumerate((a,b,c)):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L(x,n.inputs[i])
        return n.outputs[0]
    v=N('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value=(*col,1); v.inputs['Anisotropy'].default_value=aniso; d=dens(N,L,M,tc,sp); 
    if isinstance(d,float): v.inputs['Density'].default_value=d
    else: L(d,v.inputs['Density'])
    o=N('ShaderNodeOutputMaterial'); L(v.outputs[0],o.inputs[1]); ob=add(name,[box(*b)],m); ob.visible_shadow=False; return ob
def nz3(N,L,tc,sc,det=6,dist=.6):
    n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.62; n.inputs['Distortion'].default_value=dist; mp=N('ShaderNodeMapping'); L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],n.inputs['Vector']); FLOW.append(mp.inputs['Location']); return n.outputs[0]
FLOW=[]
def _plume(N,L,M,tc,sp):
    h=M('MAXIMUM',M('SUBTRACT',sp.outputs[2],3.72),0.); s_=M('POWER',M('DIVIDE',h,3.1),1.613); rad=M('MULTIPLY_ADD',M('POWER',s_,.75),1.35,.24)
    dx=M('DIVIDE',M('SUBTRACT',sp.outputs[0],M('MULTIPLY',M('POWER',s_,1.1),1.15)),rad); dy=M('DIVIDE',M('SUBTRACT',sp.outputs[1],M('MULTIPLY_ADD',s_,3.,2.38)),M('MULTIPLY_ADD',s_,.7,rad)); r=M('SQRT',M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',dy,dy)))
    q=M('MULTIPLY_ADD',M('SUBTRACT',nz3(N,L,tc,.95,9,1.1),.5),M('MULTIPLY_ADD',M('MINIMUM',s_,1.2),3.2,1.9),M('SUBTRACT',1.,r)); k=N('ShaderNodeMapRange'); k.interpolation_type='SMOOTHSTEP'; L(q,k.inputs[0]); k.inputs[1].default_value=.10; k.inputs[2].default_value=1.0
    return M('MULTIPLY',k.outputs[0],M('DIVIDE',7.5,M('MULTIPLY_ADD',s_,4.6,1.)))
def _vent(N,L,M,tc,sp):
    ax=M('ABSOLUTE',sp.outputs[0]); u=M('DIVIDE',M('SUBTRACT',ax,2.1),1.15); w=M('DIVIDE',M('SUBTRACT',sp.outputs[1],1.3),2.2); z=M('DIVIDE',M('SUBTRACT',sp.outputs[2],.45),.85); r=M('SQRT',M('ADD',M('ADD',M('MULTIPLY',u,u),M('MULTIPLY',w,w)),M('MULTIPLY',z,z)))
    q=M('MULTIPLY_ADD',M('SUBTRACT',nz3(N,L,tc,1.4,7),.5),3.2,M('SUBTRACT',1.,r)); k=N('ShaderNodeMapRange'); k.interpolation_type='SMOOTHSTEP'; L(q,k.inputs[0]); k.inputs[1].default_value=.0; k.inputs[2].default_value=.9; return M('MULTIPLY',k.outputs[0],2.6)
if 'B' in CAMS:
    VOLS+=[vol('plume',(-3,9,.8,26,3.72,13),_plume),vol('vent',(-4.4,4.4,-1.6,4.6,.05,2.4),_vent)]
    for o in VOLS: o.parent=TR
    vol('haze',(-9,12,*((-60,120) if os.environ.get('EKI_ANIM') else (9.0,75)),-.5,8.5),lambda *a:.0006,(.9,.94,1),.55)
    pl=light('POINT',(-.7,.3,4.6),150,(1,.80,.60),shadow_soft_size=.4); pl.parent=TR
    pc=light('AREA',(-9,4,13),2300,(.60,.76,1),size=6); pc.rotation_euler=(Vector((11,3,-6))).to_track_quat('-Z','Y').to_euler(); pc.parent=TR; lc=bpy.data.collections.new('steam_only'); [lc.objects.link(o) for o in VOLS]; pc.light_linking.receiver_collection=lc; pl.light_linking.receiver_collection=lc
BB=[]
def bill(me,loc,sc,col,a,rot=0): o=bpy.data.objects.new('bb',me); o.location=loc; o.scale=(sc,)*3; o.color=(*col,a); COL.objects.link(o); o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False; BB.append((o,rot)); return o
def train(y0):
    for o,_ in BB: bpy.data.objects.remove(o)
    BB.clear(); consist(y0); r=np.random.default_rng(11); x0=float(tc(y0))
    B_='B' in CAMS
    for i in range(0 if B_ else 46):   # 煙突から後方へ流れる煙
        t=(i/46)**.9; age=t*6; p=np.array([x0+.0+1.9*age**1.1*.5+r.normal(0,.12+.25*age),y0+2.4+3.0*age+r.normal(0,.3*age),3.8+3.1*age**.62+r.normal(0,.1+.28*age)]); near=math.exp(-age*.7)
        col=np.array([.045,.075,.14])*(1-.3*t)+np.array([.60,.36,.16])*near*.45; bill(PUFF,p,.45+.95*age**.8,col,.80*(1-t)**.7,r.random()*6.28)
    for i in range(0 if B_ else 34):   # シリンダーから這う蒸気
        s=1 if i%2 else -1; d=r.random(); p=(x0+s*(1.75+1.9*d+abs(r.normal(0,.15))),y0+2.6+r.normal(0,1.0)-1.2*d,.55+.55*d+r.normal(0,.15)); bill(PUFF,p,.4+1.0*d,np.array([.10,.105,.12])+np.array([.42,.27,.13])*(1-d)*.8,.50*(1-d*.6),r.random()*6.28)
    h=(x0,y0+.7,3.34); bill(HALO,h,1.0,(1,.72,.38),1.0 if B_ else 1.6); bill(HALO,h,7,(.75,.48,.24),.05 if B_ else .16)
for y in(14.2,22.5,29.5): pass
# ---------- 森 ----------
fir=scans('fir_sapling_medium',tint=(.7,.85,.75),val=.55,sat=.7,trans=.25); r=np.random.default_rng(21); n=0; pts=[]
for _ in range(26000):
    x,y=r.uniform(-120,120),r.uniform(-230,260); X_=x-float(tc(y)); 
    if -8.5<X_<13 or (y<52 and 1<x<13.5): continue
    if 'C' in CAMS and y<22 and -46<X_<0 and not(-13<x+30<-4 and y<-4): continue                       # 俯瞰カメラの前を空ける
    if y<34 and X_>-13 and X_<0: continue
    if (y>150 or y<-130) and r.random()<.35: continue
    if any((x-a)**2+(y-b)**2<(2.6+.012*abs(y))**2 for a,b in pts): continue
    pts.append((x,y)); sc=r.uniform(.9,1.75)*(1+.2*(y>90)); put(fir[r.integers(3)],x,y,float(height(np.array(x),np.array(y)))-.25,(sc*.95,sc*.95,sc*1.12),r.random()*6.28); n+=1
    if n>=1900: break
print('trees',n)
# ---------- 雪粒 ----------
v,f=tube([(.001,-1),(.7,-.6),(1,0),(.7,.6),(.001,1)],'z',n=6); NF=9000; r=np.random.default_rng(5); fd=1.6+30*r.random(NF)**.75; fu=r.random(NF)-.5; fv=r.random(NF)-.5; fr_=r.uniform(.0045,.0115,NF)*(1+.012*fd)
FD0,FR0=fd,fr_
FL=mesh('flakes',np.zeros((NF*len(v),3))+np.tile(v,(NF,1)),(f[None]+np.arange(NF)[:,None,None]*len(v)).reshape(-1,4),material('flake',lambda N,L:(lambda d,t,m:(d.inputs[0].__setattr__('default_value',(.9,.93,1,1)),t.inputs[0].__setattr__('default_value',(.9,.93,1,1)),L(d.outputs[0],m.inputs[1]),L(t.outputs[0],m.inputs[2]),(lambda e,a:(e.inputs[0].__setattr__('default_value',(.035,.045,.065,1)),L(m.outputs[0],a.inputs[0]),L(e.outputs[0],a.inputs[1]),(lambda x,k:(k.inputs[0].__setattr__('default_value',.72),L(x.outputs[0],k.inputs[1]),L(a.outputs[0],k.inputs[2]),k.outputs[0])[-1])(N('ShaderNodeBsdfTransparent'),N('ShaderNodeMixShader')))[-1])(N('ShaderNodeEmission'),N('ShaderNodeAddShader')))[-1])(N('ShaderNodeBsdfDiffuse'),N('ShaderNodeBsdfTranslucent'),N('ShaderNodeMixShader'))))
FL.visible_shadow=False
# ---------- 空・月明かり・カメラ ----------
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
c=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'],s.inputs[0]); cn=nz(N,L,2.2,8,.6,'Generated'); a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(cn.outputs[0],a.inputs[0]); a.inputs[1].default_value=.35; L(s.outputs[2],a.inputs[2])
sky=ramp(N,L,a.outputs[0],[(.10,(.021,.044,.094)),(.34,(.018,.038,.084)),(.60,(.0085,.020,.050)),(.95,(.004,.010,.028))]); b=N('ShaderNodeBackground'); L(sky,b.inputs[0]); b.inputs[1].default_value=1; o=N('ShaderNodeOutputWorld'); L(b.outputs[0],o.inputs[0])
m=light('SUN',(0,0,50),.13,(.45,.66,1),angle=.25); m.rotation_euler=(math.radians(48),0,math.radians(-40))
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); COL.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=900; cd.dof.use_dof=True
CS=dict(A=((-.95,-4.5,1.30),(2.0,30,3.5),35,30,2.8),B=((2.36,9.7,2.48),(2.12,32,2.80),30,17,3.2),C=((-19,-27,19),(1.2,33,3.4),56,66,4.))
def aim(k):
    p,q,lens,fo,fs=CS[k]; p,q=Vector(p),Vector(q); cam.location=p; cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.focus_distance=fo; cd.dof.aperture_fstop=fs; train(TRAIN_Y[k])
    M=np.array(cam.rotation_euler.to_matrix()); fd,fr_=(FD0,FR0*.62) if k!='C' else (FD0*1.6+14,FR0*1.15); hv=36/lens; ctr=np.array(p)[:,None]+M@np.stack([fu*fd*hv*.62,fv*fd*hv*1.1,-fd]); FL.data.vertices.foreach_set('co',((v[None]*fr_[:,None,None]*np.array([1,1,1.45])+ctr.T[:,None]).reshape(-1,3)).astype(np.float32).ravel()); FL.data.update()
    for o,ro in BB: o.rotation_euler=((cam.location-o.location).to_track_quat('Z','Y')@__import__('mathutils').Quaternion((0,0,1),ro)).to_euler()
R=S.render; R.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.use_adaptive_sampling=True; C.adaptive_threshold=.02 if SPP>24 else .05
C.max_bounces=5; C.transparent_max_bounces=24; C.diffuse_bounces=2; C.glossy_bounces=2; C.sample_clamp_indirect=3; C.caustics_reflective=False; C.caustics_refractive=False; C.volume_bounces=3; C.denoising_prefilter='ACCURATE'; C.denoising_input_passes='RGB_ALBEDO_NORMAL'; C.use_light_tree=True
R.use_persistent_data=True; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - High Contrast'; S.view_settings.exposure=1.3
R.resolution_x,R.resolution_y,C.samples=W_,H_,SPP; os.makedirs(OUT,exist_ok=True); print(f'BUILD {time.time()-T0:.0f}s',flush=True)
if __name__=='__main__':
    for k in CAMS: t1=time.time(); aim(k); R.filepath=os.path.abspath(f'{OUT}/{k}.png'); bpy.ops.render.render(write_still=True); print(f'CAM {k} {time.time()-t1:.0f}s',flush=True)
