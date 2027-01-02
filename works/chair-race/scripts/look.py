"""質感の作り込み。模型(block.py)の場面に、本番用の材質・服のしわ・細部・日差しを足す。anim.py を LOOK=1 で動かすと使われる"""
import bpy,math,os,numpy as np
from mathutils import Vector,Matrix
import car
class G:      # 材質の線をつなぐ短い書き方
    def __init__(s,m): s.m=m; m.use_nodes=True; s.t=m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED')
    def n(s,k,**v):
        q=s.t.nodes.new('ShaderNode'+k)
        for a,b in v.items(): setattr(q,a,b)
        return q
    def l(s,a,b): s.t.links.new(a,b) if hasattr(a,'links') else setattr(b,'default_value',a); return b
    def m_(s,op,a,b=0.,c=None,cl=False):
        q=s.n('Math',operation=op,use_clamp=cl); s.l(a,q.inputs[0]); s.l(b,q.inputs[1]); c is not None and s.l(c,q.inputs[2]); return q.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.l(x,q.inputs[0]); [s.l(v,q.inputs[i+1]) for i,v in enumerate((a,b,c,d))]; return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=mode,clamp_factor=True); s.l(f,q.inputs[0]); s.l((*a,1) if isinstance(a,tuple) and len(a)==3 else a,q.inputs[6]); s.l((*b,1) if isinstance(b,tuple) and len(b)==3 else b,q.inputs[7]); return q.outputs[2]
    def noise(s,v,sc,det=4.,ro=.55,sx=(1,1,1)):
        if sx!=(1,1,1): p=s.n('Mapping'); s.l(v,p.inputs[0]); p.inputs['Scale'].default_value=sx; v=p.outputs[0]
        q=s.n('TexNoise'); s.l(v,q.inputs['Vector']); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=ro; return q.outputs['Fac']
    def sep(s,v): q=s.n('SeparateXYZ'); s.l(v,q.inputs[0]); return q.outputs
    def vec(s,x,y,z=0.): q=s.n('CombineXYZ'); [s.l(v,q.inputs[i]) for i,v in enumerate((x,y,z))]; return q.outputs[0]
    def img(s,f,v,cs='Non-Color',ext='REPEAT'): q=s.n('TexImage',extension=ext); q.image=bpy.data.images.load(f,check_existing=True); q.image.colorspace_settings.name=cs; s.l(v,q.inputs[0]); return q.outputs[0]
    def bump(s,h,st,d,prev=None): q=s.n('Bump'); s.l(h,q.inputs['Height']); s.l(st,q.inputs['Strength']); q.inputs['Distance'].default_value=d; prev is not None and s.l(prev,q.inputs['Normal']); return q.outputs[0]
    def set(s,**k): [s.l(v,s.b.inputs[a.replace('_',' ')]) for a,v in k.items()]
def paint(m,body,acc,T,dirt=1.):
    """車の塗装: 絵を上と左右から投影。継ぎ目は溝、低い所ほど砂ぼこり、飛び石の傷、うっすら波打つ反射"""
    g=G(m); tc=g.n('TexCoord'); p=tc.outputs['Object']; x,y,z=g.sep(p); nx,ny,nz=g.sep(tc.outputs['Normal'])
    u=lambda a,a0,a1:g.m_('DIVIDE',g.m_('SUBTRACT',a,a0),a1-a0); top=g.img(T+'/top.png',g.vec(u(x,-1,1),u(y,-2.8,2.5)),ext='EXTEND'); S=[g.img(f'{T}/{n}.png',g.vec(u(y,-2.8,2.5),u(z,0,1.15)),ext='EXTEND') for n in('sideR','sideL')]
    side=g.mix(g.m_('LESS_THAN',nx,0.),S[0],S[1]); im=g.mix(g.rng(nz,.62,.72),side,top); q=g.n('SeparateColor'); g.l(im,q.inputs[0]); R,Gn,B=q.outputs
    c=g.mix(R,body,acc); c=g.mix(g.m_('MULTIPLY',B,.97),c,(.012,.012,.014)); c=g.mix(g.m_('MULTIPLY',Gn,.8),c,(.02,.02,.02))
    d=g.m_('MULTIPLY',g.rng(z,.50,.10),g.rng(g.noise(p,5.,6,.65,(1,.35,1)),.38,.68)); d=g.m_('ADD',d,g.m_('MULTIPLY',g.rng(g.noise(p,16.,5,.7,(1,.12,1)),.60,.78),.30),cl=True); d=g.m_('MULTIPLY',d,.55*dirt); c=g.mix(d,c,(.16,.125,.095))
    chip=g.m_('MULTIPLY',g.rng(g.noise(p,160.,1,.5),.735,.76),g.rng(g.noise(p,7.,2),.50,.62)); c=g.mix(chip,c,(.05,.05,.05)); g.set(Base_Color=c,Roughness=g.m_('ADD',.30,g.m_('MULTIPLY',d,.9)),Coat_Weight=g.m_('SUBTRACT',1.,g.m_('MULTIPLY',d,1.7),cl=True),Coat_Roughness=g.m_('ADD',.035,g.m_('MULTIPLY',g.noise(p,9.,4),.07)))
    b=g.bump(g.m_('SUBTRACT',1.,Gn),1.,.0035); b=g.bump(g.noise(p,4.5,2,.4),.30,.006,b); g.l(b,g.b.inputs['Normal']); cb=g.bump(g.m_('SUBTRACT',1.,Gn),1.,.003,g.bump(g.noise(p,4.,2,.4),.30,.006)); g.l(cb,g.b.inputs['Coat Normal'])
def carbon(m):
    g=G(m); p=g.n('TexCoord').outputs['Object']; x,y,z=g.sep(p); w=lambda a,b:g.m_('SINE',g.m_('MULTIPLY',g.m_('ADD',a,b),900.)); t=g.m_('MULTIPLY',w(x,y),w(g.m_('ADD',x,z),g.m_('MULTIPLY',y,-1.))); d=g.rng(g.noise(p,7.,6,.7,(1,.3,1)),.45,.72)
    g.set(Base_Color=g.mix(g.m_('MULTIPLY',d,.5),g.mix(g.rng(t,-.3,.3),(.012,.013,.015),(.032,.034,.038)),(.13,.105,.08)),Roughness=g.m_('ADD',.28,g.m_('MULTIPLY',d,.35)),Coat_Weight=.6,Coat_Roughness=.10)
def rubber(m,T):
    """タイヤ: 側面に文字、接地面は細かくささくれて、砂と熱で灰色がかる"""
    g=G(m); p=g.n('TexCoord').outputs['Object']; x,y,z=g.sep(p); r=g.m_('SQRT',g.m_('ADD',g.m_('MULTIPLY',y,y),g.m_('MULTIPLY',z,z))); an=g.m_('DIVIDE',g.m_('ARCTAN2',z,y),2*math.pi); an=g.m_('MULTIPLY',an,g.m_('SIGN',x)); tx=g.img(T+'/tire.png',g.vec(an,g.m_('DIVIDE',g.m_('SUBTRACT',r,.235),.125)),ext='REPEAT'); tr=g.rng(r,.350,.357)
    tx=g.m_('MULTIPLY',tx,g.m_('SUBTRACT',1.,tr)); pv=g.vec(g.m_('MULTIPLY',x,1.),g.m_('MULTIPLY',an,2.2),0.); gr=g.noise(pv,60.,6,.75,(1,.5,1)); ro=g.noise(p,90.,5,.7); dust=g.noise(p,9.,5,.6)
    c=g.mix(tr,g.mix(g.rng(dust,.42,.75),(.010,.010,.011),(.022,.021,.020)),g.mix(g.rng(gr,.38,.68),(.008,.008,.009),(.030,.030,.031))); c=g.mix(g.m_('MULTIPLY',tx,.9),c,(.80,.62,.05)); g.set(Base_Color=c,Roughness=g.m_('ADD',.62,g.m_('MULTIPLY',ro,.35)),Specular_IOR_Level=.35)
    h=g.m_('ADD',g.m_('MULTIPLY',g.m_('ADD',gr,ro),tr),g.m_('MULTIPLY',tx,.3)); g.l(g.bump(h,.75,.0045),g.b.inputs['Normal'])
def road(m,AS):
    """路面: 大きさの違う2枚を混ぜて繰り返しを隠す。タイヤの黒い筋は板ではなく色で描き、縁をかすれさせる"""
    for n in list(m.node_tree.nodes):
        if n.type not in('BSDF_PRINCIPLED','OUTPUT_MATERIAL'): m.node_tree.nodes.remove(n)
    g=G(m); p=g.n('NewGeometry').outputs['Position']; x,y,z=g.sep(p); A=AS+'/tex/asphalt_track/'
    def mp(sc,rot,off): q=g.n('Mapping'); g.l(p,q.inputs[0]); q.inputs['Scale'].default_value=(sc,)*3; q.inputs['Rotation'].default_value=(0,0,rot); q.inputs['Location'].default_value=(off,off*.7,0); return q.outputs[0]
    a,b=mp(.42,0,0),mp(.31,1.1,.37); k=g.rng(g.noise(p,.35,3),.42,.58); im=lambda f,cs='Non-Color':g.mix(k,g.img(A+f,a,cs),g.img(A+f,b,cs)); c=im('diff.jpg','sRGB'); hs=g.n('HueSaturation'); hs.inputs['Saturation'].default_value=.3; g.l(c,hs.inputs['Color']); c=g.mix(1.,hs.outputs[0],(2.35,2.37,2.42),'MULTIPLY'); c=g.mix(.55,c,g.mix(g.noise(p,.5,5,.6),(.50,.50,.51),(1.45,1.43,1.40)),'MULTIPLY')
    f=0.; wob=g.m_('MULTIPLY',g.m_('SUBTRACT',g.noise(p,.9,3,.5,(1,.03,1)),.5),.7); X=g.m_('ADD',x,wob)
    for x0,w,s in((-1.15,.42,.75),(.80,.40,.85),(2.2,.22,.45),(-2.8,.25,.5),(3.7,.35,.35),(-4.3,.3,.3)): f=g.m_('ADD',f,g.m_('MULTIPLY',g.rng(g.m_('ABSOLUTE',g.m_('SUBTRACT',X,x0)),w,w*.15),s))
    br=g.m_('MULTIPLY',g.rng(g.noise(p,7.,5,.65,(1,.02,1)),.30,.62),g.rng(g.noise(p,.28,3,.6,(1,.25,1)),.28,.60)); f=g.m_('MULTIPLY',f,g.m_('ADD',g.m_('MULTIPLY',br,1.1),.35),cl=True); f=g.m_('ADD',f,g.m_('MULTIPLY',g.rng(g.noise(p,13.,6,.75,(1,.0016,1)),.46,.62),.75),cl=True); f=g.m_('MULTIPLY',f,g.rng(g.noise(p,260.,2,.5),.25,.60,.55,1.)); c=g.mix(g.m_('MULTIPLY',f,.82),c,(.010,.010,.011))
    sp=g.rng(g.noise(p,.55,5,.62),.60,.70); c=g.mix(g.m_('MULTIPLY',sp,.35),c,(.05,.05,.052)); st=g.rng(g.noise(p,420.,1,.5),.66,.72); c=g.mix(g.m_('MULTIPLY',st,.5),c,(.30,.29,.27))
    ab=lambda v,c0,w:g.rng(g.m_('ABSOLUTE',g.m_('SUBTRACT',v,c0)),w+.006,w-.006); ya=g.m_('SUBTRACT',g.m_('PINGPONG',g.m_('ADD',y,64.-1.35),8.),0.)      # スタート位置の白線(椅子の前 y=1.35 と、16mごと)
    ln=g.m_('MULTIPLY',ab(ya,0.,.07),g.rng(g.m_('ABSOLUTE',x),1.356,1.344)); ln=g.m_('ADD',ln,g.m_('MULTIPLY',ab(g.m_('ABSOLUTE',x),1.28,.07),g.rng(ya,.9,.888)),cl=True); wear=g.rng(g.noise(p,26.,6,.75),.36,.56); ln=g.m_('MULTIPLY',ln,g.m_('ADD',g.m_('MULTIPLY',wear,.75),.15)); c=g.mix(ln,c,(.68,.67,.63)); g.set(Base_Color=c,Roughness=g.m_('SUBTRACT',g.m_('ADD',g.m_('MULTIPLY',g.sep(im('rough.jpg'))[0],.30),.60),g.m_('MULTIPLY',f,.22)),Specular_IOR_Level=.4)
    nm=g.n('NormalMap'); nm.inputs['Strength'].default_value=1.; g.l(im('nor.jpg'),nm.inputs['Color']); h=g.m_('ADD',g.sep(im('disp.jpg'))[0],g.m_('MULTIPLY',g.noise(p,190.,3,.6),.45)); g.l(g.bump(h,.75,.007,nm.outputs[0]),g.b.inputs['Normal'])
def worn(m,c0,sc=3.,a=.5,c1=(.10,.09,.08)):
    g=G(m); p=g.n('NewGeometry').outputs['Position']; n=g.rng(g.noise(p,sc,6,.7,(1,.35,1)),.46,.70); g.set(Base_Color=g.mix(g.m_('MULTIPLY',n,a),c0,c1),Roughness=g.m_('ADD',.5,g.m_('MULTIPLY',n,.35)))
def cloth(m,base,acc):
    """スーツの布: 織り目、縫い目、肩と腕と脚の帯、ファスナー。体に貼りつく座標(rc)で描くので、動いてもずれない"""
    g=G(m); a=g.n('Attribute',attribute_name='rc'); p=a.outputs['Vector']; x,y,z=g.sep(p); ax=g.m_('ABSOLUTE',x); ab=lambda v,c,w,s=.0015:g.rng(g.m_('ABSOLUTE',g.m_('SUBTRACT',v,c)),w+s,w-s); M=g.m_
    chest=M('MULTIPLY',g.rng(z,1.0,1.002),g.rng(y,.03,.025)); torso=g.rng(ax,.205,.20); belt=M('MULTIPLY',ab(ax,.115,.024),M('MULTIPLY',g.rng(z,.99,.992),torso)); waist=M('MULTIPLY',ab(z,1.02,.022),torso)
    # 腕: 肩(.165,1.39)→手首(.405,.915) にそった長さ
    t=M('DIVIDE',M('ADD',M('MULTIPLY',M('SUBTRACT',ax,.165),.24),M('MULTIPLY',M('SUBTRACT',1.39,z),.475)),.2832); arm=g.rng(ax,.20,.215); armb=M('MULTIPLY',arm,M('ADD',ab(t,.33,.045),ab(t,.43,.010),cl=True)); leg=M('MULTIPLY',g.rng(z,.86,.855),M('ADD',ab(z,.62,.05),ab(z,.52,.010),cl=True)); acm=M('MAXIMUM',belt,M('MAXIMUM',M('MULTIPLY',armb,1.),leg))
    zip_=M('MULTIPLY',ab(ax,.0,.0045),M('MULTIPLY',chest,g.rng(z,1.5,1.49))); cuff=M('MULTIPLY',arm,ab(t,.90,.022)); glv=M('MULTIPLY',arm,g.rng(t,.86,.862)); sole=g.rng(z,.024,.0235); lace=M('MULTIPLY',M('MAXIMUM',ab(z,.125,.008),ab(z,.165,.008)),1.); boot=g.rng(z,.20,.198); dark=M('MAXIMUM',M('MAXIMUM',zip_,M('MAXIMUM',glv,boot)),waist)
    seam=0.
    for s in(ab(ax,.0885,.0018,.001),ab(ax,.1415,.0018,.001)): seam=M('MAXIMUM',seam,M('MULTIPLY',s,M('MULTIPLY',g.rng(z,.99,.992),torso)))
    for s in(ab(t,.02,.0018,.001),ab(t,.278,.0015,.001),ab(t,.455,.0015,.001)): seam=M('MAXIMUM',seam,M('MULTIPLY',s,arm))
    for s in(ab(z,.56,.0015,.001),ab(z,.685,.0015,.001),ab(z,.94,.0015,.001)): seam=M('MAXIMUM',seam,s)
    for s in(ab(y,.02,.0016,.001),): seam=M('MAXIMUM',seam,M('MULTIPLY',s,g.rng(z,1.3,1.29)))
    st=M('MULTIPLY',seam,g.rng(M('SINE',M('MULTIPLY',M('ADD',M('ADD',z,y),ax),1100.)),-.2,.2)); dirt=g.rng(g.noise(p,7.,6,.65),.52,.78); c=g.mix(acm,base,acc); c=g.mix(dark,c,(.025,.026,.03)); c=g.mix(sole,c,(.62,.60,.56)); c=g.mix(lace,c,acc); c=g.mix(M('MULTIPLY',arm,ab(t,.885,.008)),c,acc); c=g.mix(M('MULTIPLY',st,.55),c,(.10,.10,.10)); c=g.mix(M('MULTIPLY',dirt,.16),c,(.30,.26,.21))
    wv=M('MULTIPLY',M('SINE',M('MULTIPLY',M('ADD',ax,z),2600.)),M('SINE',M('MULTIPLY',M('SUBTRACT',ax,M('ADD',z,y)),2600.))); g.set(Base_Color=c,Roughness=g.mix(boot,(.82,.82,.82),(.42,.42,.42)),Sheen_Weight=.25,Sheen_Roughness=.45,Specular_IOR_Level=.25)
    b=g.bump(wv,.22,.0006); b=g.bump(M('SUBTRACT',1.,seam),.9,.0035,b); b=g.bump(g.noise(p,34.,4,.5,(1,1,.55)),.35,.006,b); g.l(b,g.b.inputs['Normal'])
def drape(par,cache,grow=.085,frames=34):
    """服のしわ: 体より少し大きい布を、姿勢をとった体にかぶせて落ち着かせる。しわは骨に対するずれとして元の形へ戻すので、姿勢が変わっても使える"""
    r=next(c for c in par.children if c.type=='ARMATURE'); o=next(c for c in r.children if c.type=='MESH'); me=o.data
    bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm=next(m for m in o.modifiers if m.type=='ARMATURE')
    n=len(me.vertices)
    if n<30000: s=o.modifiers.new('sub','SUBSURF'); s.levels=1; bpy.ops.object.modifier_move_to_index(modifier='sub',index=0); bpy.ops.object.modifier_apply(modifier='sub')
    n=len(me.vertices); rc=np.empty(n*3,np.float32); me.vertices.foreach_get('co',rc); rc=rc.reshape(-1,3); at=me.attributes.new('rc','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',rc.ravel())
    if os.path.exists(cache) and len(d:=np.load(cache))==n: pass
    else:
        sc=bpy.context.scene; bpy.context.view_layer.update(); ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); P0=np.empty(n*3,np.float32); ev.data.vertices.foreach_get('co',P0); P0=P0.reshape(-1,3); E=np.array(o.matrix_world); A=(P0@E[:3,:3].T+E[:3,3]).astype(np.float32)
        def dup(nm,co): q=bpy.data.objects.new(nm,me.copy()); q.data.vertices.foreach_set('co',co.ravel()); q.data.update(); sc.collection.objects.link(q); return q
        nr=np.empty(n*3,np.float32); t=dup('t',A); t.data.vertex_normals.foreach_get('vector',nr); nr=nr.reshape(-1,3); bpy.data.objects.remove(t); bd=dup('bd',A-nr*.010); cm=bd.modifiers.new('c','COLLISION'); bd.collision.thickness_outer=.003; bd.collision.cloth_friction=12
        q=dup('cl',A); vg=q.vertex_groups.new(name='pin'); ax=np.abs(rc[:,0]); hard=(ax>.395)|(rc[:,2]<.13)|(rc[:,2]>1.47); vg.add(np.nonzero(hard)[0].tolist(),1.,'REPLACE'); c=q.modifiers.new('cl','CLOTH'); k=c.settings; k.quality=7; k.mass=.25; k.vertex_group_mass='pin'; k.tension_stiffness=k.compression_stiffness=18; k.shear_stiffness=6; k.bending_stiffness=.35; k.shrink_min=-grow; k.air_damping=3; c.collision_settings.collision_quality=3; c.collision_settings.distance_min=.003; c.collision_settings.use_self_collision=False
        c.point_cache.frame_start=1; c.point_cache.frame_end=frames; cur=sc.frame_current
        for f in range(1,frames+1): sc.frame_set(f)
        ev=q.evaluated_get(bpy.context.evaluated_depsgraph_get()); P1=np.empty(n*3,np.float32); ev.data.vertices.foreach_get('co',P1); P1=P1.reshape(-1,3); dw=(P1-A); L=np.linalg.norm(dw,axis=1,keepdims=True); print('しわの大きさ mm 中央/最大',np.median(L)*1e3,L.max()*1e3); dw*=np.minimum(1,.05/np.maximum(L,1e-6)); dl=dw@np.linalg.inv(E[:3,:3]).T
        names=[g.name for g in o.vertex_groups]; W=np.zeros((n,len(names)),np.float32)
        for v in me.vertices:
            for g_ in v.groups: W[v.index,g_.group]=g_.weight
        W/=np.maximum(W.sum(1,keepdims=True),1e-6); B=np.stack([np.array((r.pose.bones[x].matrix@r.pose.bones[x].bone.matrix_local.inverted()))[:3,:3] if x in r.pose.bones else np.eye(3) for x in names]); Mv=np.einsum('vb,bij->vij',W,B)+np.eye(3)*1e-6; d=np.linalg.solve(Mv,dl[...,None])[...,0].astype(np.float32); sc.frame_set(cur); bpy.data.objects.remove(q); bpy.data.objects.remove(bd); np.save(cache,d)
    me.vertices.foreach_set('co',(rc+d).ravel()); me.update()
def helmet(H,HM,VI,ACC,CB,BK):
    """ヘルメットの細部: 開口の縁ゴム、回転軸、あごの空気穴、首を守る輪"""
    def e(a,b,k=1.): y=math.cos(a)*math.cos(b); return (k*.128*math.cos(a)*math.sin(b),k*(.158*y+(.022*y*(a<0)*min(1,-a*2) if y>0 else 0)),k*.145*math.sin(a))
    L=[car.tube('trim',[e(a,b,1.018) for b in np.linspace(-1.3,1.3,40)],.0032,BK,8) for a in(-.165,.425)]
    for s in(-1,1): q=car.obj('pv',[(s*(.1245+h),.035+r*math.cos(t),.018+r*math.sin(t)) for h,r in((.0,.021),(.0045,.0195),(.0055,.014),(.0055,.0001)) for t in np.linspace(0,2*math.pi,24,endpoint=False)],[(i*24+j,i*24+(j+1)%24,(i+1)*24+(j+1)%24,(i+1)*24+j) for i in range(3) for j in range(24)],CB); L.append(q)
    for b in(-.42,-.25,.25,.42):
        for a in(-.48,-.56): L.append(car.tube('vent',[e(a,b+d,1.012) for d in np.linspace(-.065,.065,7)],.0042,BK,8,.6))
    L.append(car.tube('lip',[e(-.80,b,1.012) for b in np.linspace(-1.9,1.9,40)],.004,CB,8)); L.append(car.tube('ts',[(x,-.10-.02*(1-(x/.06)**2),.118) for x in np.linspace(-.06,.06,9)],.006,HM,8,.5))
    L.append(car.tube('hans',[(.103*math.sin(t),.0+.110*math.cos(t)*(1 if math.cos(t)<0 else .8),-.135+.03*max(0,-math.cos(t))) for t in np.linspace(.5,2*math.pi-.5,36)],.020,CB,10,.55))
    for q in L: q.parent=H; q.cycles.use_motion_blur=True
def crumbs(AS):
    """路面のゴムかす・砂利。走行線の外に多い"""
    rng=np.random.default_rng(8); v=[];f=[];ic=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]; fc=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    for (y0,y1,n) in((-9,8,5200),(-62,-36,8000)):
        for _ in range(n):
            x=rng.uniform(-6,6)
            if min(abs(x+1.15),abs(x-.8))<.5 and rng.random()<.8: continue
            s=.0016*math.exp(rng.normal(0,.55))*(1+(rng.random()<.03)*1.6); a=rng.uniform(0,6.28); st=rng.uniform(.8,2.6); c=(x,rng.uniform(y0,y1),s*.5); k=len(v)
            for p in ic: q=np.array(p)*rng.uniform(.6,1.2)*s*np.array([st,1,.7]); v.append((c[0]+q[0]*math.cos(a)-q[1]*math.sin(a),c[1]+q[0]*math.sin(a)+q[1]*math.cos(a),c[2]+q[2]))
            f+=[tuple(k+i for i in t) for t in fc]
    car.obj('crumbs',v,f,car.mat('crumb',(.03,.029,.028),.9),False)
def apply(N,T,CA):
    """N=anim.py の変数一式、T=livery.py の出力、CA=しわの保存先"""
    M=bpy.data.materials; AS=N['AS']; os.makedirs(CA,exist_ok=True)
    for o in list(bpy.data.objects):
        if o.name.startswith('rub') and not o.name.startswith('rubber'): bpy.data.objects.remove(o)
    col=lambda m:tuple(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)[:3]; A0=(.80,.085,.012)
    paint(M['car_body'],(.80,.80,.785),A0,T); [paint(M[f'r{i}_body'],col(M[f'r{i}_body']),col(M[f'r{i}_acc']),T,.8) for i in range(4)]; carbon(M['carbon']); rubber(M['rubber'],T); road(M['asphalt'],AS); crumbs(AS)
    g=G(M['rim']); g.set(Base_Color=(.20,.20,.21,1),Roughness=.32); G(M['hub']).set(Base_Color=(.75,.10,.02,1),Roughness=.3)
    for n,a in(('curbr',.55),('line',.45)): worn(M[n],col(M[n]),5.,a,(.06,.055,.05))
    for i in range(4): worn(M[f'panel{i}'],col(M[f'panel{i}']),1.6,.35)
    worn(M['wall'],(.42,.41,.39),1.2,.6,(.16,.145,.13)); g=G(M['grass']); p=g.n('NewGeometry').outputs['Position']; c=g.mix(g.noise(p,1.2,6,.65),(.035,.045,.014),(.17,.15,.065)); g.set(Base_Color=c); g.l(g.bump(g.noise(p,38.,6,.75),1.,.06),g.b.inputs['Normal'])
    g=G(M['glove']); p=g.n('TexCoord').outputs['Object']; g.set(Roughness=.72,Base_Color=(.022,.022,.025,1)); g.l(g.bump(g.noise(p,160.,3),.3,.002),g.b.inputs['Normal'])
    g=G(M['helmet']); p=g.n('TexCoord').outputs['Object']; x,y,z=g.sep(p); k=g.m_('MAXIMUM',g.rng(g.m_('ABSOLUTE',g.m_('ADD',z,g.m_('MULTIPLY',y,.35))),.0,.0),g.m_('MULTIPLY',g.rng(g.m_('SUBTRACT',g.m_('ABSOLUTE',x),g.m_('MULTIPLY',y,-.5)),.030,.0305),g.rng(z,-.034,-.035))); g.set(Base_Color=g.mix(k,(.82,.82,.80),A0),Roughness=.25,Coat_Weight=1.,Coat_Roughness=.03)
    g=G(M['visor']); g.set(Base_Color=(.012,.010,.016,1),Roughness=.07,Coat_Weight=1.,Coat_Roughness=.02); g.b.inputs['Thin Film Thickness'].default_value=420.; g.b.inputs['Thin Film IOR'].default_value=1.45
    cloth(M['suit'],(.74,.74,.72),A0); BK=car.mat('dark',(0,0,0)); acc=car.mat('car_acc',(0,0,0)); G(acc).set(Base_Color=(*A0,1),Coat_Roughness=.05)
    for D,nm in((N['DC'],'chair'),(N['DD'],'drive')):
        drape(D[0],f'{CA}/wrinkle_{nm}.npy'); helmet(D[1],M['helmet'],M['visor'],acc,M['carbon'],BK)
        for o in D[0].children_recursive:
            if o.type=='MESH' and 'rc' in o.data.attributes:
                for f in o.data.polygons:
                    if f.material_index==2 or f.center.z<.3: f.material_index=0      # 帯と靴は布の絵で描く
    w=bpy.context.scene.world.node_tree; e=next(n for n in w.nodes if n.type=='TEX_ENVIRONMENT'); big=AS+'/hdri/zwartkops_straight_sunset_8k.hdr'; e.image=bpy.data.images.load(big) if os.path.exists(big) and not os.environ.get('SMALL') else e.image
    w.nodes['Background'].inputs[1].default_value=.8
    az,el=math.radians(-36.1),math.radians(float(os.environ.get('SUNEL','7'))); d=Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el))); l=bpy.data.lights.new('sun','SUN'); l.energy=float(os.environ.get('SUN','16')); l.angle=math.radians(.8); l.color=(1,.56,.27); s=bpy.data.objects.new('sun',l); bpy.context.scene.collection.objects.link(s); s.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    cy=bpy.context.scene.cycles; cy.max_bounces=7; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.015
def focus(cam,dist,fstop): d=cam.data.dof; d.use_dof=True; d.focus_distance=dist; d.aperture_fstop=fstop; d.aperture_blades=8
