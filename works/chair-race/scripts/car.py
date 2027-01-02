"""架空の一人乗りレースカー。部品ごとに別のオブジェクトにして、座っている人の周りへ集められる
寸法の目安: 軸間 3.4m / 全幅 1.9m / タイヤ直径 約0.72m (2026年のF1規則の公表値の上限に近い大きさ。形は自作で、実在の車・チーム・スポンサーは使わない)
前は +Y、右は +X、上は +Z、原点は運転する人の腰の真下の路面"""
import bpy,bmesh,math,numpy as np
from mathutils import Vector,Matrix,Euler
FA,RA,TR=1.25,-2.15,.36      # 前軸、後軸、タイヤ半径
M={}
def mat(n,c,r=.4,m=0.,coat=0.,em=0.):
    if n in M: return M[n]
    k=bpy.data.materials.new(n); k.use_nodes=True; b=k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; b.inputs['Coat Weight'].default_value=coat
    if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
    M[n]=k; return k
def obj(n,v,f,ma,smooth=True,solid=0,bevel=0):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,q)) for q in v],[],[tuple(map(int,q)) for q in f]); me.materials.append(ma); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o)
    b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    if smooth: me.shade_smooth()
    if solid: q=o.modifiers.new('s','SOLIDIFY'); q.thickness=solid; q.offset=0
    if bevel: q=o.modifiers.new('b','BEVEL'); q.width=bevel; q.segments=2; q.limit_method='ANGLE'
    return o
def spline(sec,n):
    s=np.array(sec,float); t=np.linspace(s[0,0],s[-1,0],n); o=np.argsort(s[:,0]); d=s[o]; out=[t]
    for k in range(1,s.shape[1]):
        x,y=d[:,0],d[:,k]; m=np.gradient(y,x); i=np.clip(np.searchsorted(x,t)-1,0,len(x)-2); h=x[i+1]-x[i]; u=(t-x[i])/h; out.append((2*u**3-3*u**2+1)*y[i]+(u**3-2*u**2+u)*h*m[i]+(3*u**2-2*u**3)*y[i+1]+(u**3-u**2)*h*m[i+1])
    return np.stack(out,1)
def loft(n,sec,ma,cx=0.,e=3.,a0=0,a1=360,solid=0,ny=28,na=32,cap=True):
    """sec=(y, 半幅, 下端z, 上端z)の並び。断面は角の丸い四角。a0〜a1で上を開けられる"""
    S=spline(sec,ny); full=a1-a0>=360; A=np.radians(np.linspace(a0,a1,na,endpoint=not full)); v=[]; f=[]
    for y,w,b,t in S:
        c,s=np.cos(A),np.sin(A); x=np.sign(c)*np.abs(c)**(2/e)*w+cx; z=(b+t)/2+np.sign(s)*np.abs(s)**(2/e)*(t-b)/2; v+=[(p,y,q) for p,q in zip(x,z)]
    for i in range(ny-1):
        for j in range(na if full else na-1): k=(j+1)%na; f.append((i*na+j,i*na+k,(i+1)*na+k,(i+1)*na+j))
    if full and cap: f+=[tuple(range(na)),tuple(range((ny-1)*na,ny*na))]
    return obj(n,v,f,ma,solid=solid)
def box(n,c,s,ma,bevel=.008,rot=(0,0,0)):
    R=Euler(rot).to_matrix(); v=[Vector(c)+R@Vector((x*s[0]/2,y*s[1]/2,z*s[2]/2)) for x in(-1,1) for y in(-1,1) for z in(-1,1)]; return obj(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],ma,False,bevel=bevel)
def tube(n,pts,r,ma,k=10,flat=1.):
    P=[Vector(p) for p in pts]; v=[]; f=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); q=d.to_track_quat('Z','Y').to_matrix(); v+=[p+q@Vector((r*math.cos(a),r*flat*math.sin(a),0)) for a in np.linspace(0,2*math.pi,k,endpoint=False)]
    for i in range(len(P)-1): f+=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for j in range(k)]
    return obj(n,v,f+[tuple(range(k)),tuple(range((len(P)-1)*k,len(P)*k))],ma)
def wing(n,y,z,span,chord,ang,ma,t=.10,curve=0.):
    u=np.concatenate([np.linspace(1,0,12),np.linspace(0,1,12)[1:-1]]); th=5*t*(.2969*np.sqrt(u)-.126*u-.3516*u**2+.2843*u**3-.1036*u**4); sg=np.r_[np.ones(12),-np.ones(10)]; cam=-.18*u*(1-u); py=-(u-.5)*chord; pz=(cam+sg*th)*chord; a=math.radians(ang); Y=py*math.cos(a)+pz*math.sin(a); Z=-py*math.sin(a)+pz*math.cos(a); v=[];f=[];k=len(u); X=np.linspace(-span/2,span/2,15)
    for x in X: c=curve*(2*x/span)**2; v+=[(x,y+p,z+q+c) for p,q in zip(Y,Z)]
    for i in range(14): f+=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for j in range(k)]
    return obj(n,v,f+[tuple(range(k)),tuple(range(14*k,15*k))],ma)
def join(n,os):
    bpy.ops.object.select_all(action='DESELECT'); dg=bpy.context.evaluated_depsgraph_get()
    for o in os:
        for m in list(o.modifiers): bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=m.name)
        o.select_set(True)
    bpy.context.view_layer.objects.active=os[0]; bpy.ops.object.join(); os[0].name=n; return os[0]
def wheel(n,x,y,w,rub,rim,hub,stripe):
    def lathe(pr,ma,k=64):
        v=[];f=[];m=len(pr)
        for i in range(k): a=2*math.pi*i/k; v+=[(px,r*math.cos(a),r*math.sin(a)) for px,r in pr]
        for i in range(k): f+=[(i*m+j,i*m+j+1,((i+1)%k)*m+j+1,((i+1)%k)*m+j) for j in range(m-1)]
        return obj(n,v,f,ma)
    h=w/2; R=TR; r0=.235; ty=lathe([(-h*.86,r0),(-h*.97,r0+.03),(-h,R-.07),(-h*.93,R-.02),(-h*.8,R),(h*.8,R),(h*.93,R-.02),(h,R-.07),(h*.97,r0+.03),(h*.86,r0)],rub); s=1 if x>0 else -1
    ring=lathe([(s*(h+.0015),R-.085),(s*(h+.002),R-.10)],stripe); ri=lathe([(-h*.86,r0),(-h*.8,r0-.02),(0,r0-.035),(h*.8,r0-.02),(h*.86,r0)],rim); sp=[ty,ring,ri,lathe([(s*h*.62,.001),(s*h*.66,.05),(s*h*.5,.062)],hub)]
    for i in range(10): a=2*math.pi*i/10; c=Vector((s*h*.45,math.cos(a)*.13,math.sin(a)*.13)); sp.append(box(n,c,(.022,.20,.03),rim,.004,(a,0,0)))
    o=join(n,sp); o.location=(x,y,TR); return o
def build(body=(.86,.87,.88),accent=(.85,.10,.03),name='car'):
    B=mat(name+'_body',body,.28,0,1.); A=mat(name+'_acc',accent,.28,0,1.); C=mat('carbon',(.018,.019,.022),.38,0,.5); RB=mat('rubber',(.014,.014,.015),.75); RM=mat('rim',(.05,.05,.055),.3,.9); HB=mat('hub',(.7,.72,.75),.25,1.); ST=mat('stripe',(.95,.75,.05),.6); BK=mat('dark',(.004,.004,.005),.6); RD=mat('rain',(1,.02,.01),.4,em=14.); P={}
    fl=[(-.42,.62),(.42,.62),(.78,.1),(.80,-1.55),(.52,-1.75),(.45,-2.45),(-.45,-2.45),(-.52,-1.75),(-.80,-1.55),(-.78,.1)]; n=len(fl); P['floor']=obj('floor',[(x,y,z) for z in(.035,.07) for x,y in fl],[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],C,False,bevel=.01)
    for g,a0,a1 in(('R',270,368),('L',172,270)): P['cockpit'+g]=loft('cockpit'+g,[(-.62,.33,.07,.95),(-.3,.37,.07,.99),(.1,.36,.07,.99),(.62,.30,.09,.98)],B,a0=a0,a1=a1,solid=.035)      # 左右から閉じる。1枚で上から降ろすと、頭を突き抜ける
    P['seat']=loft('seat',[(-.52,.26,.10,.80),(-.1,.27,.09,.5),(.3,.25,.10,.4)],C,a0=185,a1=355,solid=.03)
    P['nose']=join('nose',[loft('n',[(.58,.305,.09,.635),(.95,.26,.11,.60),(1.45,.185,.17,.50),(2.0,.115,.20,.37),(2.42,.07,.20,.28)],B),loft('n2',[(1.5,.10,.40,.497),(1.9,.075,.35,.402),(2.3,.05,.26,.315)],A)])
    P['cover']=join('cover',[loft('e',[(-.60,.27,.12,.98),(-.85,.27,.10,1.0),(-1.3,.23,.10,.84),(-1.9,.16,.14,.58),(-2.5,.09,.20,.42)],B),loft('air',[(-.57,.10,.80,.955),(-.64,.09,.81,.95)],BK),box('fin',(0,-1.55,.80),(.012,.95,.34),A,.004),loft('head',[(-.60,.17,.62,.86),(-.50,.16,.64,.84)],BK)])
    for s,g in((1,'R'),(-1,'L')):
        P['pod'+g]=join('pod'+g,[loft('p',[(.18,.20,.20,.56),(-.35,.235,.10,.55),(-1.1,.19,.10,.40),(-1.85,.07,.10,.26)],B,cx=s*.50),loft('in',[(.19,.165,.27,.52),(.15,.16,.27,.51)],BK,cx=s*.51),box('str',(s*.71,-.5,.33),(.02,.9,.07),A,.006,(0,0,s*-.06))])
        P['mirror'+g]=join('mirror'+g,[box('m',(s*.60,.52,.70),(.17,.05,.06),A,.015),tube('ms',[(s*.34,.48,.55),(s*.55,.52,.68)],.009,C)])
        for ax,y,w,x,inx,iny,nm in((FA,0,.27,.815,.20,.0,'F'),(RA,0,.34,.78,.12,.15,'B')):
            arms=[tube('a',[(s*inx,ax+d,z0),(s*(x-.10),ax,z1)],.013,C,8,.5) for d,z0,z1 in((.22,.24,.24),(-.22,.24,.24),(.20,.44,.47),(-.20,.44,.47))]+[tube('pr',[(s*inx,ax+.02,.48),(s*(x-.1),ax,.25)],.012,C,8)]; P['arm'+nm+g]=join('arm'+nm+g,arms); P['wheel'+nm+g]=wheel('wheel'+nm+g,s*x,ax,w,RB,RM,HB,ST)
    P['fwing']=join('fwing',[wing('f1',2.34,.115,1.78,.28,-4,C,.09,.03),wing('f2',2.14,.16,1.78,.17,-16,B,.09,.05),wing('f3',2.01,.215,1.78,.14,-27,A,.09,.06)]+[box('ep',(s*.90,2.2,.20),(.014,.46,.22),B,.005) for s in(1,-1)])
    P['rwing']=join('rwing',[wing('r1',-2.52,.84,1.0,.30,-9,C,.10),wing('r2',-2.73,.92,1.0,.16,-34,A,.10),wing('r3',-2.5,.42,.80,.16,-8,C,.1)]+[box('ep',(s*.51,-2.58,.66),(.016,.46,.62),B,.006) for s in(1,-1)]+[box('py',(0,-2.44,.62),(.014,.16,.42),C,.004),box('rl',(0,-2.56,.33),(.06,.02,.10),RD,.004)])
    a=[(-.34,-.42,.70),(-.355,-.2,.80),(-.33,.1,.885),(-.25,.38,.90),(-.12,.56,.885),(0,.61,.875)]; c=spline([(i,*p) for i,p in enumerate(a)],26)[:,1:]; P['halo']=join('halo',[tube('h',[*map(tuple,c),*[(-x,y,z) for x,y,z in c[::-1][1:]]],.026,C,12),tube('hp',[(0,.61,.88),(0,.72,.74),(0,.80,.60)],.018,C)])
    P['steer']=join('steer',[box('sw',(0,.52,.60),(.27,.03,.13),C,.02,(-.35,0,0)),box('sc',(0,.505,.61),(.10,.02,.06),mat('lcd',(.1,.7,1),.3,em=2.),.004,(-.35,0,0)),tube('sh',[(0,.53,.60),(0,.75,.50)],.02,C)])
    return P
# 集まる順番(0〜1)と、飛んでくる元の向き・距離(m)・回転。低い物から始め、最後に頭の上が閉じる
FLY={'floor':(.00,(0,-1,.0),9,(0,0,0)),'wheelBL':(.05,(-.5,-1,0),14,(-9,0,0)),'wheelBR':(.09,(.6,-1,0),14,(-9,0,0)),'wheelFL':(.13,(-.6,1,0),14,(9,0,0)),'wheelFR':(.17,(.5,1,0),14,(9,0,0)),'armBL':(.18,(-1,0,.3),4,(0,2,0)),'armBR':(.20,(1,0,.3),4,(0,-2,0)),'armFL':(.22,(-1,.2,.3),4,(0,2,0)),'armFR':(.24,(1,.2,.3),4,(0,-2,0)),
'cockpitL':(.27,(-1,.15,.05),5,(0,-.5,.5)),'cockpitR':(.30,(1,.15,.05),5,(0,.5,-.5)),'seat':(.33,(0,-1,.1),4,(0,0,0)),'cover':(.36,(0,-1,.5),8,(.9,0,1.)),'podL':(.42,(-1,0,.2),6,(0,-1.4,.5)),'podR':(.45,(1,0,.2),6,(0,1.4,-.5)),'nose':(.50,(0,1,.35),8,(-.8,.6,0)),'fwing':(.58,(0,1,.1),9,(.5,0,1.6)),'rwing':(.62,(0,-.6,1),7,(1.4,0,.6)),'mirrorL':(.68,(-1,.5,.5),4,(0,3,0)),'mirrorR':(.70,(1,.5,.5),4,(0,-3,0)),'steer':(.72,(0,1,.35),3,(0,0,3.1)),'halo':(.80,(0,.1,1),5,(-.5,0,.7))}
def assemble(P,t,home,dur=.16):
    """t=0〜1。home[名前]=完成位置。最後に少し行き過ぎてから吸い付く。消えている部品は描かない"""
    for n,o in P.items():
        t0,d,dist,rot=FLY[n]; u=(t-t0)/dur; o.hide_render=u<=0; u=min(max(u,0),1); k=(1-u)**2.2*(1-.18*math.sin(math.pi*u)*u); d=Vector(d).normalized(); o.location=Vector(home[n])+d*dist*k
        if n.startswith('wheel'): o.rotation_euler=(d.y*dist*k/TR*-1,0,0); o.location.z=home[n][2]      # 車輪は地面を転がってくる
        else: o.rotation_euler=Euler([q*k for q in rot]); o.location.z=max(o.location.z,home[n][2])
