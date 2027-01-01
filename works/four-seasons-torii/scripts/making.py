"""制作過程版の3D。seasons.py(冬)で本編と同じシーンを組み、そのまま段階ごとに見せる
usage: python making.py view|look|rig outdir W H SPP start end step
  view: 色分けの作業画面風(組み立て)  look: 実際の質感で昼→夕、灯籠が順に灯る  rig: カメラの動きを外から見た小窓"""
import sys,os
MODE,OUT,WW,HH,SP,A0,A1,ST=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:9])
HERE=os.path.dirname(os.path.abspath(__file__)); __file__=HERE+'/seasons.py'
sys.argv=['seasons.py','winter',OUT,str(WW),str(HH),str(SP),'0','0','1']; exec(compile(open(__file__).read(),__file__,'exec'))
import time,mk_time as K
fs=K.ss
# ---------- カメラ: 斜め上から回り込み、420コマまでに本編の道へ合流する ----------
def pose(f):
    i=K.idx(f); u=i/NF; p=np.array([.30*(1-u)**1.5,CAMY(i),2.15-.30*float(ss(.25,1.,np.array(u)))+.012*math.sin(2*math.pi*i/FPS/1.75)]); t=np.array([0,TY,3.55-.05*u])
    if f<430 and f>=K.LAY:
        k=1-fs(K.LAY-40,430,f); d=TY-p[1]; a=math.radians(44)*k; r=d+(16-d)*k; z=p[2]+(7.5-p[2])*k
        p=np.array([p[0]*(1-k)+r*math.sin(a),TY-r*math.cos(a),z]); t=t+np.array([0,0,-.75*k])
    return Vector(p),Vector(t)
def aim(f):
    p,t=pose(f); cam.location=p; cam.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); cd.dof.focus_distance=(t-p).length-1; return p
def by(*n): return [o for o in bpy.data.objects if o.name.split('.')[0] in n]
LROW=[6.6,10.4,14.2,18.0,30.0]; row=lambda o:min(range(5),key=lambda i:abs(LROW[i]-o.location.y))

if MODE in('view','rig'):
    # ---------- 1枚の発光材質で全部を塗る: 色と出現のしきい値は物ごとに持たせる ----------
    m=bpy.data.materials.new('VIEW'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
    def M(op,a,b=0,c=None):
        n=N('ShaderNodeMath'); n.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L(x,n.inputs[i])
        return n.outputs[0]
    def prop(n): a=N('ShaderNodeAttribute'); a.attribute_type='OBJECT'; a.attribute_name=n; return a.outputs['Fac']
    g=N('ShaderNodeNewGeometry'); P_=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],P_.inputs[0]); x,y,z=P_.outputs
    r=M('SQRT',M('ADD',M('POWER',x,2),M('POWER',M('SUBTRACT',y,TY),2)))
    e=M('MINIMUM',M('SUBTRACT',prop('zr'),z),M('MULTIPLY',M('SUBTRACT',prop('rr'),r),.22)); vis=M('GREATER_THAN',e,0); edge=M('MULTIPLY',vis,M('LESS_THAN',e,.13))
    def dot(v):
        n=N('ShaderNodeVectorMath'); n.operation='DOT_PRODUCT'; L(g.outputs['Normal'],n.inputs[0]); n.inputs[1].default_value=Vector(v).normalized(); return n.outputs['Value']
    ao=N('ShaderNodeAmbientOcclusion'); ao.samples=1; ao.inputs['Distance'].default_value=1.4
    sh=M('ADD',M('MULTIPLY',M('MAXIMUM',dot((.55,-.62,.62)),0),1.0),M('MULTIPLY',M('MAXIMUM',dot((-.8,-.3,.35)),0),.28)); sh=M('MULTIPLY',M('ADD',sh,.22),M('MULTIPLY_ADD',ao.outputs['AO'],.6,.4))
    w=prop('wire'); lines=0
    for q in(x,y): lines=M('MAXIMUM',lines,M('LESS_THAN',M('FRACT',M('DIVIDE',q,M('MAXIMUM',w,.01))),.05))
    lines=M('MULTIPLY',M('MULTIPLY',lines,M('GREATER_THAN',w,.02)),prop('wa'))
    oi=N('ShaderNodeObjectInfo'); mul=N('ShaderNodeVectorMath'); mul.operation='SCALE'; L(oi.outputs['Color'],mul.inputs[0]); L(M('ADD',sh,M('MULTIPLY',lines,.45)),mul.inputs['Scale'])
    col=mixc(N,L,edge,mul.outputs[0],(1.0,.42,.08)); em=N('ShaderNodeEmission'); L(col,em.inputs[0]); tr=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); L(vis,mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); o=N('ShaderNodeOutputMaterial'); L(mx.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'
    S.view_layers[0].material_override=m
    def paint(obs,c,**k):
        for o in obs:
            o.color=(*c,1); o['zr']=1e6; o['rr']=1e6; o['wire']=0.; o['wa']=0.
            for a,b in k.items(): o[a]=float(b)
    allo=[o for o in bpy.data.objects if o.type=='MESH']; paint(allo,(.5,.5,.5)); RKM={q.name for q in RK}
    ROCKS=[o for o in allo if o.data.name in RKM]; HEROS=by('hero'); FOREST=by('t'); MTREE=[o for o in by('i') if o.data.name not in RKM]
    paint(by('pillars'),(.80,.045,.02)); paint(by('nemaki'),(.16,.07,.42)); paint(by('nuki'),(.90,.24,.02)); paint(by('shimaki'),(.85,.50,.03)); paint(by('kasagi'),(.20,.08,.55)); paint(by('rope'),(.80,.72,.35)); paint(by('shide'),(.9,.9,.9))
    paint(by('lantern'),(.03,.36,.34)); paint(by('glow'),(1.,.75,.20)); paint(ROCKS,(.22,.24,.29)); paint(by('shore','land'),(.17,.115,.055),wire=1.,wa=.6); paint(by('water'),(.012,.075,.24),wire=2.,wa=.28); paint(by('mount'),(.125,.065,.29),wire=14.,wa=1)
    paint(HEROS,(.11,.42,.06)); paint(FOREST,(.035,.20,.05)); paint(MTREE,(.03,.17,.07))
    for o in by('cap','snowtop','flakes','lamp','moon'): o.hide_render=True
    BASE={o.name:(o.location.copy(),o.scale.copy()) for o in allo}
    # 方眼(空の空間)と移動の矢印
    gv=[];gf=[]
    def bar(a,b,h):
        a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0],0])*h; k=len(gv); gv.extend([a-n,a+n,b+n,b-n]); gf.append((k,k+1,k+2,k+3))
    for i in range(-40,41): bar((i,TY-40,-.02),(i,TY+60,-.02),.030 if i%5==0 else .012)
    for i in range(-40,61): bar((-40,TY+i,-.02),(40,TY+i,-.02),.030 if i%5==0 else .012)
    GRID=mesh('grid',gv,gf,None,False); paint([GRID],(.40,.41,.44),zr=1e6)
    def arrow(ax,c):
        v,f=lathe([(.022,0),(.022,1.35),(.085,1.35),(0,1.70)],12); v=v if ax==2 else v[:,[2,0,1]]; o=mesh('gizmo',v,f,None); paint([o],c); return o
    GZ=[arrow(2,(.45,.70,1.6)),arrow(0,(1.6,.35,.35))]; allo+=GZ
    # 山: 生のノイズ → 浸食後
    X,Y,_=grid(mx_,my_); wx=X+60*(fbm(X*.009+7,Y*.009,4)-.5); wy=Y+60*(fbm(X*.009,Y*.009+9,4)-.5)
    H0=ss(215,660,Y)*(330*fbm(wx*.0042+2.3,wy*.0042+5,8,True)**1.55+55*np.exp(-((X-70)/170)**2))+16*ss(250,330,Y)*(fbm(X*.03,Y*.03,5)-.4)-6
    MO=by('mount')[0]
    def mount(f):
        u=1-(1-min(1,max(0,(f-K.NOI)/34)))**3; sweep=-520+1040*max(0,min(1,(f-K.ERO)/36)); m=ss(-45,45,sweep-X+30*(fbm(Y*.02,X*.02,3)-.5)) if f>K.ERO-1 else 0*X
        z=(H0*(1-m)+Hm*m)*u-14*(1-u); MO.data.vertices.foreach_set('co',np.stack([X,Y,z],-1).astype(np.float32).ravel()); MO.data.update(); MO['wa']=1-.75*fs(K.ERO+20,K.TRE,f); MO.update_tag()
    def pop(o,a,dur=7):   # ぽんと出る。まだなら隠す
        l,s0=BASE[o.name]; u=(CUR-a)/dur; o.hide_render=u<=0
        if 0<u<1.4 or o.get('live',1): u=min(1,max(u,1e-3)); k=1+2.2*(u-1)**3+1.2*(u-1)**2; o.scale=s0*max(k,.001); o['live']=float(u<1)
    def fall(o,at,dz,n=15):
        l,_=BASE[o.name]; u=(CUR-at+n)/n; o.hide_render=u<=0; b=.05*math.sin(math.pi*min(1,max(0,(CUR-at)/5))); o.location=l+Vector((0,0,dz*(1-min(1,max(0,u))**2.2)+b)); o['zr']=1e6; o.color=o.color
    dist=lambda o:math.hypot(o.location.x,o.location.y-TY)
    fo=sorted(FOREST,key=dist); mo=sorted(MTREE,key=lambda o:o.location.y+abs(o.location.x)*.4); rk=sorted(ROCKS,key=dist)
    WHEN={}
    for i,o in enumerate(rk): WHEN[o.name]=(K.LAN+6+30*i/len(rk),6)
    for i,o in enumerate(fo): WHEN[o.name]=(K.TRE+4+22*(i/len(fo)),9)
    for i,o in enumerate(mo): WHEN[o.name]=(K.TRE+12+22*(i/len(mo)),7)
    for i,o in enumerate(HEROS): WHEN[o.name]=(K.TRE-2+5*i,16)
    for o in by('lantern','glow'): WHEN[o.name]=(K.LAN+[31.5,21,10.5,0,5][row(o)],8)
    def stage(f):
        global CUR; CUR=f
        for o in by('shore','land','water'): o['rr']=90*max(0,(f-(K.LAY+10))/34)**1.8 if f<K.LAY+48 else 1e6; o.hide_render=f<=K.LAY+10; o.update_tag()
        GRID.hide_render=f>K.LAY+52; top=-.3+5.75*fs(K.PIL,K.NUKI-3,f)
        for o in by('pillars','nemaki'): o['zr']=top if f<K.NUKI-3 else 1e6; o.hide_render=f<=K.PIL; o.update_tag()
        fall(by('nuki')[0],K.NUKI,3.2); fall(by('shimaki')[0],K.SHIM,3.2); fall(by('kasagi')[0],K.KASA,3.2)
        for o in by('rope','shide'): fall(o,K.ROPE_,-1.6,10)
        for n,(a,d) in WHEN.items(): pop(bpy.data.objects[n],a,d)
        MO.hide_render=f<=K.NOI
        if f>K.NOI: mount(f)
        hz_=max(top,.2) if f<K.NUKI-15 else next((BASE[q][0].z+bpy.data.objects[q].location.z-BASE[q][0].z+c for q,c,a in(('nuki',4.5,K.NUKI),('shimaki',5.6,K.SHIM),('kasagi',5.95,K.KASA)) if f<=a+5),6.0)
        for o in GZ: o.location=(0,TY,hz_); o.hide_render=not(K.PIL<f<K.ROPE_-8)
    S.view_settings.view_transform='Standard'; S.view_settings.look='None'; S.view_settings.exposure=0; cd.dof.use_dof=False
    w=S.world.node_tree; w.nodes.clear(); N=w.nodes.new; L=w.links.new; c=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'],s.inputs[0]); b=N('ShaderNodeBackground'); L(ramp(N,L,s.outputs[2],[(0,(.030,.031,.035)),(.12,(.022,.023,.027)),(.6,(.012,.013,.016))]),b.inputs[0]); o=N('ShaderNodeOutputWorld'); L(b.outputs[0],o.inputs[0])
    C.max_bounces=1; C.diffuse_bounces=0; C.glossy_bounces=0; C.transparent_max_bounces=24
if MODE=='rig':
    stage(K.LOOK-1); pts=[tuple(pose(f)[0]) for f in range(K.DUSK,K.N,6)]
    def tube(name,ps,rad,c):
        q=bpy.data.curves.new(name,'CURVE'); q.dimensions='3D'; q.bevel_depth=rad
        for p in ps:
            s=q.splines.new('POLY'); s.points.add(len(p)-1)
            for a,b in zip(s.points,p): a.co=(*b,1)
        o=bpy.data.objects.new(name,q); COL.objects.link(o); paint([o],c); return o
    tube('path',[pts],.07,(2.2,1.1,.1)); a,b,d=1.15,2.05,3.9; v=[(0,0,0),(-a,-b,-d),(a,-b,-d),(a,b,-d),(-a,b,-d)]; RIG=tube('frus',[[v[i],v[j]] for i,j in((0,1),(0,2),(0,3),(0,4),(1,2),(2,3),(3,4),(4,1))],.06,(.3,2.2,1.0))
    for o in HEROS+FOREST:   # 見る側の木は外す
        if o.location.x>3 and o.location.y<40: o.hide_render=True
    vc=bpy.data.objects.new('vc',bpy.data.cameras.new('vc')); COL.objects.link(vc); vc.data.lens=38; vc.data.clip_end=3000; vc.location=(19,-5,14); vc.rotation_euler=(Vector((-.5,10.5,1.0))-vc.location).to_track_quat('-Z','Y').to_euler(); S.camera=vc
if MODE=='look':
    # ---------- 昼の素の光 → 本編の冬の夕。灯籠は手前の列から順に灯る ----------
    for m_ in bpy.data.materials: m_.cycles.emission_sampling='NONE'
    near=lambda a,b:all(abs(p-q)<1e-4 for p,q in zip(a,b)); FE_=[];FD_=[]
    for m_ in bpy.data.materials:
        for n in m_.node_tree.nodes if m_.use_nodes else ():
            if n.type=='EMISSION' and near(n.inputs[0].default_value,FOG): FE_.append(n)
            if n.type=='MATH' and n.operation=='DIVIDE' and abs(n.inputs[1].default_value+CFG['fd'])<1e-3: FD_.append(n)
    wt=S.world.node_tree; FW=[(n,i) for n in wt.nodes if n.type=='MIX' for i in(6,7) if near(n.inputs[i].default_value,FOG)]; TI=[n for n in wt.nodes if n.type=='MIX' and near(n.inputs[7].default_value,HTINT)]
    print('fog',len(FE_),len(FD_),len(FW),len(TI)); assert FE_ and FD_ and FW and TI
    GM=[]
    for i in range(5):
        q=GLOW.copy(); q.cycles.emission_sampling='NONE'; e=next(n for n in q.node_tree.nodes if n.type=='EMISSION' and n.inputs[1].default_value<1); GM.append((e,e.inputs[1].default_value))
        for o in by('glow'):
            if row(o)==i: o.data=o.data.copy(); o.data.materials[0]=q
    LL=[(o,row(o)) for o in by('lamp')]; DF=(.50,.56,.64); DT=(4.2,4.9,5.6); mixg=lambda a,b,k:[p**(1-k)*q**k for p,q in zip(a,b)]
    def look(f):
        i=K.idx(f); setframe(i); p=aim(f); k=fs(K.DUSK,K.LIT-4,f)
        for n in FE_: n.inputs[0].default_value=(*mixg(DF,FOG,k),1)
        for n in FD_: n.inputs[1].default_value=-900*(CFG['fd']/900)**k
        for n,j in FW: n.inputs[j].default_value=(*mixg(DF,FOG,k),1)
        for n in TI: n.inputs[7].default_value=(*mixg(DT,HTINT,k),1)
        sun=bpy.data.objects['moon'].data; sun.energy=mixg((3.2,),(CFG['sun'],),k)[0]; sun.color=mixg((1,.93,.84),CFG['suncol'],k); sun.angle=.03+(CFG['ang']-.03)*k; S.view_settings.exposure=.15+(CFG['exp']-.15)*k
        def on(r): d=f-(K.LIT+[0,5.25,10.5,15.75,18][r]); return 0 if d<0 else 1+.7*math.exp(-d/3)-.7*math.exp(-d/1.2) if d<14 else 1
        for o,r in LL: o.data.energy*=on(r)
        for r,(e,v) in enumerate(GM): e.inputs[1].default_value=v*on(r)
        sn=fs(K.LIT-24,K.LIT+22,f); v=np.empty(NFk*len(KV)*3,np.float32); FO.data.vertices.foreach_get('co',v); v=v.reshape(NFk,-1,3); off=np.arange(NFk)/NFk>=sn; v[off]=v[off].mean(1,keepdims=True); FO.data.vertices.foreach_set('co',v.ravel()); FO.data.update(); FO.hide_render=sn<=0
R.resolution_x,R.resolution_y,C.samples=WW,HH,SP
for f in range(A0,A1,ST):
    R.filepath=os.path.abspath(f'{OUT}/{MODE}_{f:04d}.png')
    if os.path.exists(R.filepath): continue
    t0=time.time()
    if MODE=='view': stage(f); aim(f)
    elif MODE=='rig': p,q=pose(f); RIG.location=p; RIG.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()
    else: look(f)
    t1=time.time(); C.seed=f; bpy.ops.render.render(write_still=True); print(f'FRAME {MODE} {f} set {t1-t0:.1f}s render {time.time()-t1:.1f}s',flush=True)
