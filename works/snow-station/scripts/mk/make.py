"""制作過程の連番を描く  usage: python mk/make.py OUT W H SPP SHOT start end step   (SHOT: A=駅 B=機関車 D=線路脇 / C=静止画5枚)
部品ごとの色分け表示。見た目を変えたら OUT も変えること(描けたコマは飛ばす)"""
import sys,os,inspect; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); AV=sys.argv[:]; OUT_,W_,H_,SP_,SHOT=AV[1],*AV[2:5],AV[5]; rng_=list(map(int,AV[6:9])) if len(AV)>8 else [0,1,1]
sys.argv=['x',OUT_,W_,H_,SP_,'0','0','1']
from anim import *
import eki as E; from kit import FOG
CLR=dict(land=(.16,.17,.20),near=(.19,.20,.23),ballast=(.30,.20,.13),crumb=(.55,.58,.64),sleepers=(.62,.30,.10),plates=(.75,.55,.2),rail=(.25,.55,.85),railtop=(.45,.75,1.),
 platform=(.10,.42,.42),coping=(.20,.66,.62),pfine=(.62,.68,.76),psnow=(.62,.68,.76),post=(.95,.55,.10),frame=(.95,.55,.10),bolts=(1,.9,.3),footing=(.35,.5,.5),rafters=(.98,.72,.18),roof=(.42,.22,.72),roofsnow=(.72,.78,.88),ice=(.5,.85,1.),
 walls=(.14,.34,.78),clap=(.20,.46,.90),batten=(.35,.62,.98),room=(.10,.25,.60),glass=(1,.85,.35),sill=(.5,.8,.98),shade=(.9,.9,.3),bulbs=(1,.95,.6),sema=(.85,.12,.10),arm=(1,.2,.15),siglamp=(1,.5,.3),poles=(.50,.34,.20),ps=(.6,.7,.8),wires=(.6,.6,.65),
 sign=(.92,.92,.92),signleg=(.5,.5,.5),signline=(.9,.1,.1),signsnow=(.8,.85,.9),i=(.13,.42,.20),
 wheel=(.90,.16,.10),mainrod=(1,.80,.15),coupling=(1,.62,.10),eccrod=(.95,.9,.4),retcrank=(.95,.9,.4),link=(.9,.7,.3),xhead=(1,.9,.5),vrod=(.9,.8,.5),guides=(.8,.8,.6),cyls=(.10,.62,.62),bracket=(.3,.5,.5),brakes=(.45,.30,.62),
 loco1=(.20,.40,.86),loco2=(.13,.30,.74),loco3=(.55,.75,1),bands=(.55,.75,1),rivets=(.9,.95,1),red=(1,.1,.1),hrail=(.9,.9,.9),headl=(1,.95,.6),cabwin=(1,.6,.2),cabfr=(.6,.8,1),coal=(.10,.10,.12),ashpan=(.4,.2,.1),grab=(.9,.9,.9),
 coach=(.60,.13,.20),cframe=(.85,.35,.35),cglass=(1,.82,.40),cunder=(.45,.32,.55),vents=(.6,.5,.6),crivet=(.9,.6,.6),csnow=(.72,.78,.88),endwall=(.66,.16,.24),seats=(.15,.5,.35),tl=(1,.1,.05))
def col(o):
    n=o.name.split('.')[0]
    for k in(n,n.rstrip('0123456789'),n[:5],n[:4]):
        if k in CLR: return CLR[k]
    return (.5,.52,.56)
def viz_mat(clear=True):
    m=bpy.data.materials.new('viz' if clear else 'vizo'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
    def A(n,out): a=N('ShaderNodeAttribute'); a.attribute_type='OBJECT'; a.attribute_name=n; return a.outputs[out]
    def M(op,a,b=None):
        q=N('ShaderNodeMath'); q.operation=op
        for k,v in enumerate((a,b)):
            if v is None: continue
            if hasattr(v,'default_value'): L(v,q.inputs[k])
            else: q.inputs[k].default_value=v
        return q.outputs[0]
    g=N('ShaderNodeNewGeometry'); dv=N('ShaderNodeVectorMath'); dv.operation='DOT_PRODUCT'; L(g.outputs['Position'],dv.inputs[0]); L(A('rva','Vector'),dv.inputs[1])
    sub=N('ShaderNodeVectorMath'); sub.operation='SUBTRACT'; L(g.outputs['Position'],sub.inputs[0]); sub.inputs[1].default_value=(2,20,0); ml=N('ShaderNodeVectorMath'); ml.operation='MULTIPLY'; L(sub.outputs[0],ml.inputs[0]); ml.inputs[1].default_value=(1,1,0); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(ml.outputs[0],ln.inputs[0])
    s=M('ADD',dv.outputs['Value'],M('MULTIPLY',ln.outputs['Value'],A('rvr','Fac'))); d=M('SUBTRACT',A('rvt','Fac'),s); vis=M('GREATER_THAN',d,0.); ed=M('LESS_THAN',d,A('rvw','Fac'))
    oi=N('ShaderNodeObjectInfo'); p=N('ShaderNodeBsdfDiffuse'); L(oi.outputs['Color'],p.inputs[0]); gl=N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.35; mx=N('ShaderNodeMixShader'); mx.inputs[0].default_value=.06; L(p.outputs[0],mx.inputs[1]); L(gl.outputs[0],mx.inputs[2])
    em_=N('ShaderNodeEmission'); em_.inputs[0].default_value=(1,.36,.06,1); em_.inputs[1].default_value=1.6; m2=N('ShaderNodeMixShader'); L(ed,m2.inputs[0]); L(mx.outputs[0],m2.inputs[1]); L(em_.outputs[0],m2.inputs[2])
    tr=N('ShaderNodeBsdfTransparent'); m3=N('ShaderNodeMixShader'); L(vis,m3.inputs[0]); L(tr.outputs[0],m3.inputs[1]); L(m2.outputs[0],m3.inputs[2]); o=N('ShaderNodeOutputMaterial'); L((m3 if clear else mx).outputs[0],o.inputs[0]); return m
AL=[o for o in bpy.data.objects if o.type in('MESH','FONT')]; NM=lambda o:o.name.split('.')[0]
def top(o):
    while o.parent: o=o.parent
    return o
FXN={'dust','beam','grit','grass','plume','vent','haze','bb','flakes','spray','ashglow','ball'}
CURM={}
def paint(o,m):
    d=o.data
    if CURM.get(d.name)==m.name: return
    CURM[d.name]=m.name
    if not len(d.materials): d.materials.append(m)
    for k in range(len(d.materials)): d.materials[k]=m
def rv(o,a=(0,0,0),r=0.,t=1e6,w=0.):
    paint(o,VM if t<1e5 else VO)
    if t>=1e5: return
    o['rva']=[float(v) for v in a]; o['rvr']=float(r); o['rvt']=float(t); o['rvw']=float(w); o.update_tag()
def viz_on():
    global VM,VO; VM,VO=viz_mat(),viz_mat(False)
    for o in AL:
        o.color=(*col(o),1); rv(o); 
        if NM(o) in FXN or o in VOLS: o.hide_render=True
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.hide_render=True
    w=bpy.data.worlds.new('vw'); w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.030,.033,.040,1); b.inputs[1].default_value=1.; S.world=w
    # 光だけは明るい環境光、背景は暗い灰色
    N,L=w.node_tree.nodes.new,w.node_tree.links.new; lp=N('ShaderNodeLightPath'); b2=N('ShaderNodeBackground'); b2.inputs[0].default_value=(.60,.66,.78,1); b2.inputs[1].default_value=.55; mx=N('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'],mx.inputs[0]); L(b2.outputs[0],mx.inputs[1]); L(b.outputs[0],mx.inputs[2]); L(mx.outputs[0],[n for n in w.node_tree.nodes if n.type=='OUTPUT_WORLD'][0].inputs[0])
    s=light('SUN',(0,0,30),2.3,(1,.95,.88),angle=.12); s.rotation_euler=(math.radians(48),0,math.radians(-58)); cd.dof.use_dof=False; R.use_motion_blur=False; S.view_settings.exposure=0
    C.max_bounces=2; C.diffuse_bounces=1; C.glossy_bounces=1; C.transparent_max_bounces=12
    # 方眼
    g=[]; 
    return s
def grid():
    m=bpy.data.materials.new('grid'); V=[];F=[]
    def bar(x0,x1,y0,y1): k=len(V); V.extend([(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)]); F.append((k,k+1,k+2,k+3))
    for i in range(-30,41,2): w=.035 if i%10 else .07; bar(i-w/2,i+w/2,-30,90)
    for j in range(-30,91,2): w=.035 if j%10 else .07; bar(-30,40,j-w/2,j+w/2)
    me=bpy.data.meshes.new('grid'); me.from_pydata(V,[],F); o=bpy.data.objects.new('grid',me); S.collection.objects.link(o); o.color=(.42,.46,.52,1); o.location.z=-.02; rv(o); return o
ease=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0.,min(1.,(x-a)/(b-a)))); out=lambda a,b,x:1-(1-max(0.,min(1.,(x-a)/(b-a))))**3
def gear(y0):   # key_gear からキー登録を除いたもの
    src=''.join(l for l in inspect.getsource(E.key_gear).splitlines(True) if not l.strip().startswith('for o in(')).replace("; o.keyframe_insert('rotation_euler',index=0,frame=i)",''); ns={}; exec(src,E.__dict__,ns); ns['key_gear'](y0,0)
def look(p,q,lens): cam.location=p; cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cd.lens=lens
def freeze(y0):
    S.frame_set(0)
    for o in bpy.data.objects:
        if o.animation_data: o.animation_data_clear()
    consist(y0); gear(y0); bpy.context.view_layer.update()
"""工程の表: (名前, 開始, 終了, 向き)  秒"""
ST=[(('land','near','crumb'),1.1,2.1,'r'),(('ballast','sleepers','plates'),1.8,2.7,'y'),(('rail','railtop'),2.2,3.0,'y'),(('platform','coping','pfine','psnow','footing'),2.7,3.5,'y'),(('posts','frame','bolts'),3.3,4.0,'z'),(('room','walls','clap','batten','blade','board','sheet','rows','furn','stove','shovel'),3.7,4.6,'z'),(('glass','glassg','sill'),4.3,4.8,'z'),(('rafters',),4.3,4.8,'Y'),(('roof','shade','bulbs'),4.6,5.1,'Y'),(('sign','signleg','signline','signsnow','sema','arm','armw','siglamp','poles','ps','wires'),4.9,5.6,'z'),(('i',),5.2,6.8,'r'),(('roofsnow','ice'),5.7,6.3,'Y')]
def key(n,names): return n in names or n.rstrip('0123456789') in names
TREE={}
def shot_A(i):
    t=i/24; u=ease(0,7.2,t)
    look((-12.5+1.5*u,2.5+6*u,6.6-1.1*u),(3.6,19.5,1.9),24)
    M=np.array(cam.rotation_euler.to_matrix()); cp=np.array(cam.location)
    for o in AL:
        if top(o).type=='EMPTY': continue
        n=NM(o)
        if n=='i' and o.location.length>0 and len(o.data.polygons)>3000:      # 木: 中心から順に伸びる。画面の外と遠くは省く
            if o.name not in TREE: TREE[o.name]=tuple(o.scale)
            l=np.array(o.location); q=(l+np.array([0,0,4])-cp)@M; r=math.hypot(l[0]-2,l[1]-20); g=out(0,.55,t-5.2-r/95); o.hide_render=not(g>0 and q[2]<0 and abs(q[0])<-q[2]*.50+5 and r<140); o.scale=[v*max(g,.01) for v in TREE[o.name]]; continue
        s=[q for q in ST if key(n,q[0])]
        if not s: 
            if n not in FXN and n!='grid' and o not in VOLS: o.hide_render=t<4.2
            continue
        _,a,b,m=s[0]; v=(t-a)/(b-a); o.hide_render=v<=0
        if v<=0: continue
        if v>=1: rv(o); continue
        e=v if m!='r' else v*v
        if m=='r': rv(o,r=1,t=2+(60+120*(n in('i','land')))*e,w=.9)
        elif m=='y': rv(o,(0,1,0),t=-10+70*e,w=.5)
        elif m=='Y': rv(o,(0,1,0),t=11.5+20*e,w=.25)
        else: rv(o,(0,0,1),t=-.2+(8.6 if n in('sema','poles','ps','wires','arm') else 5.9)*e,w=.09)
# 機関車: 部品が上から降りて載る
B0=15.
LD=[(lambda n,o:n=='wheel' and o.parent is TR,0.1,None),(('ashpan','brakes'),1.1,1.0),(('cyls','guides','bracket'),1.4,1.6),(('coupling',),1.8,1.2),(('xhead','mainrod'),2.05,1.2),(('retcrank','eccrod','link','vrod'),2.3,1.2),(('loco1',),2.6,4.),(('loco2','loco3'),3.0,4.),(('bands','rivets','cabfr','cabwin','hrail','grab','red','headl','plate','t'),3.5,2.2),(('coal',),3.8,2.5),(('ts',),4.0,2.0)]
BASE={}
def shot_B(i):
    t=i/24; u=ease(0,6.4,t); turn=max(0,t-4.9); y=B0-.55*turn*turn
    consist(y); gear(y); look((-5.9-.9*u,B0-3.0-2.3*u,1.45+.55*u),(.15,B0+4.9-.8*u,1.55+.25*u),24); M=np.array(cam.rotation_euler.to_matrix()); cp=np.array(cam.location)
    for o in AL:
        if top(o).type!='EMPTY':
            if NM(o)=='i' and len(o.data.polygons)>3000: l=np.array(o.location); q=(l+np.array([0,0,4])-cp)@M; o.hide_render=not(q[2]<0 and abs(q[0])<-q[2]*.50+5 and np.hypot(l[0],l[1]-20)<140)
            continue
        if top(o) is TR:
            n=NM(o); s=[q for q in LD if(q[0](n,o) if callable(q[0]) else key(n,q[0]))]
            if not s: o.hide_render=True; continue
            a,h=s[0][1],s[0][2]
            if h is None: a+=.9*(BASE[o.name][1]/17.); h=2.2        # 車輪は前から順に
            v=(t-a)/.34; o.hide_render=v<=0 or n in FXN or o in VOLS
            base=BASE[o.name] if n=='wheel' or not MOV.get(o.name) else o.location.copy()
            if v<1 and v>0: o.location=Vector(base)+Vector((0,0,h*(1-v*v)))
            elif v>=1: o.location=Vector(base)+Vector((0,0,.05*math.exp(-(v-1)*3)*abs(math.sin((v-1)*5)) if v<3 else 0))
            g=max(0,min(1,1.25-v*.8)); o.color=(*[a_*(1-g)+b_*g for a_,b_ in zip(col(o),(1.,.42,.10))],1)     # 置いた直後はオレンジ→部品の色へ
    for c_,ca in enumerate((4.3,4.55,4.8)):
        e=out(ca,ca+.7,t)
        for o in AL:
            if top(o) is CARS[c_]: o.hide_render=e<=0 or NM(o) in FXN
        CARS[c_].location.y+=(1-e)*16
def shot_D(i):
    setframe(i); cd.dof.use_dof=False
    for o in bpy.data.objects:
        if (o.type=='MESH' and (NM(o) in FXN or o in VOLS)) or (o.type=='LIGHT' and o.data.type!='SUN'): o.hide_render=True
        elif NM(o)=='i' and o.type=='MESH' and len(o.data.polygons)>3000: M=np.array(cam.rotation_euler.to_matrix()); l=np.array(o.location); q=(l+np.array([0,0,4])-np.array(cam.location))@M; o.hide_render=not(q[2]<0 and abs(q[0])<-q[2]*.65+5)
def stage(k):
    '''照明の段階: tex=質感だけ / moon=月明かり / lamp=駅の灯り / train=前照灯'''
    setframe(84); R.use_motion_blur=False
    lit={'tex':(),'moon':(),'lamp':('st',),'train':('st','tr')}[k]
    for o in bpy.data.objects:
        own='st' if top(o).type!='EMPTY' else 'tr'
        if o.type=='LIGHT': o.hide_render=HD0.setdefault(o.name,o.hide_render) or own not in lit
        elif o.type=='MESH' and (o in VOLS or NM(o) in('flakes','spray','haze','ashglow')): o.hide_render=True
        elif NM(o)=='bb': o.hide_render=HD0.setdefault(o.name,o.hide_render) or 'tr' not in lit
    for o in AL:
        if NM(o) not in('glass','glassg','bulbs','headl','cabwin','cglass','globes','siglamp','tl'): continue
        own='st' if top(o).type!='EMPTY' else 'tr'; on=1. if own in lit else 0.
        for m in o.data.materials:
            T_=m.node_tree
            for n in list(T_.nodes):
                if n.type!='EMISSION' or (not n.inputs[0].is_linked and abs(n.inputs[0].default_value[2]-FOG[2])<1e-4): continue
                q=T_.nodes.get('SW_'+n.name)
                if q is None:       # 強さの手前に、灯りのスイッチ(掛け算)を挟む
                    q=T_.nodes.new('ShaderNodeMath'); q.name='SW_'+n.name; q.operation='MULTIPLY'; i_=n.inputs[1]
                    if i_.is_linked: T_.links.new(i_.links[0].from_socket,q.inputs[0])
                    else: q.inputs[0].default_value=i_.default_value
                    T_.links.new(q.outputs[0],i_)
                q.inputs[1].default_value=on
    if k=='tex':
        w=bpy.data.worlds.new('tw'); w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.42,.48,.58,1); b.inputs[1].default_value=.42; S.world=w
        SU=light('SUN',(0,0,30),1.5,(1,.95,.88),angle=.2); SU.rotation_euler=(math.radians(50),0,math.radians(-52)); S.view_settings.exposure=.35; return SU
HD0={}
def go(fp):
    if os.path.exists(fp): return
    t0=time.time(); R.filepath=fp; bpy.ops.render.render(write_still=True); print(f'FRAME {os.path.basename(fp)} {time.time()-t0:.1f}s',flush=True)
if __name__=='__main__':
    os.makedirs(OUT_,exist_ok=True); D_=os.path.abspath(OUT_); R.use_persistent_data=True
    if SHOT=='C':
        W0=S.world; X0=S.view_settings.exposure
        for k in('tex','moon','lamp','train'):
            SU=stage(k); go(f'{D_}/C_{k}.png')
            if SU: bpy.data.objects.remove(SU); S.world=W0; S.view_settings.exposure=X0
    if SHOT in 'ABD':
        if SHOT!='D': freeze(B0 if SHOT=='B' else 54); 
        viz_on(); G_=grid(); G_.hide_render=SHOT!='A'
        for o in AL: BASE[o.name]=tuple(o.location)
        MOV={o.name:True for g_ in E.GEARS for o in g_[3:] if hasattr(o,'location')}; MOV.update({g_[2].name:True for g_ in E.GEARS if hasattr(g_[2],'location')})
        if SHOT=='A':
            for o in AL:
                if top(o).type=='EMPTY': o.hide_render=True
        if SHOT=='B':
            for o in AL:
                if top(o).type!='EMPTY' and NM(o) not in('rail','railtop','grid'): o.color=(*[.07+.42*c for c in col(o)],1)
        TS=eval(os.environ.get('TS','1'))      # 再生を速める倍率(例 TS=4/3)。間の時刻を描き直すので、コマ落ちせず滑らか
        for i in range(*rng_):
            p=f'{D_}/{SHOT}_{i:04d}.png'
            if os.path.exists(p): continue
            {'A':shot_A,'B':shot_B,'D':shot_D}[SHOT](i if TS==1 else i*TS); go(p)
