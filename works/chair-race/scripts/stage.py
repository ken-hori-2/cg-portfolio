"""実写の舞台: 1枚の全天写真(HDRI)を、背景・光・路面のすべてに使う。CGで足すのは車と人と影だけ
路面は、撮影した三脚の高さから地面へ写真を投影する。+Y=車の進む向き、原点=撮影した場所"""
import bpy,math,numpy as np
from mathutils import Vector
ROT=math.radians(-79.2-90)      # 写真の横位置 .72 を +Y に合わせる(コーナーの接線)。太陽は左前43度・高さ5度
SUN=math.radians(90+43)
CAMH=1.62                      # 撮影した高さ(m)。影と石の大きさが決まる
E=(1.99,2.21,2.49)             # 上向きの面が受ける光。写真の明るさを、影を受けられる材質に直すのに使う
def env(nt,path,vec):
    N=nt.nodes.new; L=nt.links.new; mp=N('ShaderNodeMapping'); mp.vector_type='POINT'; mp.inputs['Rotation'].default_value=(0,0,ROT); L(vec,mp.inputs[0]); e=N('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(path,check_existing=True); L(mp.outputs[0],e.inputs[0]); return e.outputs[0]
def build(big,small):
    """big=背景と路面に見える細かい写真、small=光だけに使う小さい写真"""
    S=bpy.context.scene; w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes.new; L=nt.links.new; tc=N('ShaderNodeTexCoord').outputs['Generated']; bg=nt.nodes['Background']; b2=N('ShaderNodeBackground'); L(env(nt,small,tc),bg.inputs[0]); L(env(nt,big,tc),b2.inputs[0]); lp=N('ShaderNodeLightPath'); mx=N('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'],mx.inputs[0]); L(bg.outputs[0],mx.inputs[1]); L(b2.outputs[0],mx.inputs[2]); L(mx.outputs[0],nt.nodes['World Output'].inputs[0])
    m=bpy.data.materials.new('ground'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; P=nt.nodes['Principled BSDF']; g=N('ShaderNodeNewGeometry').outputs['Position']; s=N('ShaderNodeVectorMath'); s.operation='SUBTRACT'; L(g,s.inputs[0]); s.inputs[1].default_value=(0,0,CAMH); c=env(nt,big,s.outputs[0]); k=N('ShaderNodeVectorMath'); k.operation='MULTIPLY'; L(c,k.inputs[0]); k.inputs[1].default_value=[math.pi/e for e in E]; L(k.outputs[0],P.inputs['Base Color']); P.inputs['Roughness'].default_value=.85; P.inputs['Specular IOR Level'].default_value=.0
    bw=N('ShaderNodeRGBToBW'); L(c,bw.inputs[0]); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.0; L(bw.outputs[0],bp.inputs['Height']); L(bp.outputs[0],P.inputs['Normal'])
    x=N('ShaderNodeSeparateXYZ'); L(g,x.inputs[0]); M=lambda op,a,b:(lambda q:(setattr(q,'operation',op),[L(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v) for i,v in enumerate((a,b))],q.outputs[0])[2])(N('ShaderNodeMath')); R=lambda v,a,b:(lambda q:(setattr(q,'interpolation_type','SMOOTHSTEP'),L(v,q.inputs[0]),setattr(q.inputs[1],'default_value',a),setattr(q.inputs[2],'default_value',b),setattr(q.inputs[3],'default_value',1.),setattr(q.inputs[4],'default_value',0.),q.outputs[0])[-1])(N('ShaderNodeMapRange'))
    a=R(M('SQRT',M('ADD',M('MULTIPLY',x.outputs[0],x.outputs[0]),M('MULTIPLY',x.outputs[1],x.outputs[1])),0.),22.,34.); t=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); L(a,mx.inputs[0]); L(t.outputs[0],mx.inputs[1]); L(P.outputs[0],mx.inputs[2]); L(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
    me=bpy.data.meshes.new('ground'); me.from_pydata([(-36,-36,0),(36,-36,0),(36,36,0),(-36,36,0)],[],[(0,1,2,3)]); me.materials.append(m); o=bpy.data.objects.new('ground',me); S.collection.objects.link(o)
    l=bpy.data.lights.new('sun','SUN'); l.energy=3.2; l.angle=math.radians(.9); l.color=(1,.60,.30); q=bpy.data.objects.new('sun',l); S.collection.objects.link(q); el=math.radians(6.); q.rotation_euler=Vector((math.cos(SUN)*math.cos(el),math.sin(SUN)*math.cos(el),math.sin(el))).to_track_quat('Z','Y').to_euler(); return o
def car(path):
    """CarConcept(CC BY 4.0、ロゴは対象外なので外す)。前を+Yへ向け、タイヤの底を路面に合わせる。返り値: 親empty, {名前:部品}"""
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); O={o.name:o for o in bpy.data.objects if o not in a}; h=bpy.data.objects.new('car',None); bpy.context.scene.collection.objects.link(h)
    for n in('License Plate','InteriorSteeringEmblem'): O[n].hide_render=True
    for o in O.values():
        if o.parent is None: o.parent=h
    import look; M=bpy.data.materials
    for m in list(M):      # 塗装・ガラス・タイヤ・布を、近くで見ても持つ材質へ
        if not m.use_nodes or not any(n.type=='BSDF_PRINCIPLED' for n in m.node_tree.nodes): continue
        k=m.name.split('.')[0]
        if k.startswith('Paint 1'): paint(look.G(m))
        elif k.startswith('Paint 2'): satin(look.G(m))
        elif k=='Glass': glass(m)
        elif k=='Tireside': tire(look.G(m),True)
        elif k=='Tiretread': tire(look.G(m),False)
    bpy.context.view_layer.update(); W={}
    for n in('WheelFrontL','WheelFrontR','WheelRearL','WheelRearR'):      # 親(舵)と、回る部分を分ける。ブレーキの締め具は回さない
        o=O[n]; l=o.location.copy(); st=bpy.data.objects.new(n+'Steer',None); bpy.context.scene.collection.objects.link(st); st.parent=o.parent; st.matrix_parent_inverse=o.matrix_parent_inverse.copy(); st.location=l; o.parent=st; o.matrix_parent_inverse.identity(); o.location=(0,0,0); o.rotation_mode='XYZ'; o.rotation_euler=(0,0,0); p=O[n+'BrakePad']; p.parent=st; p.matrix_parent_inverse.identity(); W[n]=(st,o)
    return h,O,W
def clear(g):
    for l in list(g.t.links):
        if l.to_node==g.b: g.t.links.remove(l)
def paint(g,c=(.23,.004,.006)):
    """深い赤のメタリック: 下地+細かい粒+厚いクリア。反射はわずかに波打ち、下ほど砂がのる"""
    clear(g); p=g.n('TexCoord').outputs['Object']; w=g.sep(g.n('NewGeometry').outputs['Position']); fl=g.noise(p,1400.,1,.5); d=g.m_('MULTIPLY',g.rng(w[2],.60,.0),g.rng(g.noise(p,22.,7,.75,(1,1,.6)),.30,.85)); d=g.m_('MULTIPLY',d,.22); lw=g.n('LayerWeight'); lw.inputs[0].default_value=.35
    k=g.mix(lw.outputs['Facing'],c,tuple(v*.25 for v in c)); k=g.mix(g.m_('MULTIPLY',g.rng(fl,.55,.75),.35),k,tuple(min(v*2.6+.01,1) for v in c)); k=g.mix(d,k,(.20,.165,.13)); g.set(Base_Color=k,Metallic=g.m_('SUBTRACT',.75,g.m_('MULTIPLY',d,1.2),cl=True),Roughness=g.m_('ADD',.33,g.m_('MULTIPLY',d,.6)),Coat_Weight=g.m_('SUBTRACT',1.,g.m_('MULTIPLY',d,1.5),cl=True),Coat_Roughness=g.m_('ADD',.015,g.m_('MULTIPLY',g.rng(g.noise(p,3.,6,.7),.45,.75),.07)),Coat_IOR=1.5)
    g.l(g.bump(fl,.10,.0006),g.b.inputs['Normal']); g.l(g.bump(g.noise(p,55.,2,.4),.05,.0012),g.b.inputs['Coat Normal'])
def satin(g):
    clear(g); p=g.n('TexCoord').outputs['Object']; d=g.rng(g.noise(p,26.,7,.75),.30,.90); g.set(Base_Color=g.mix(g.m_('MULTIPLY',d,.22),(.012,.012,.013),(.13,.11,.09)),Metallic=0.,Roughness=g.m_('ADD',.34,g.m_('MULTIPLY',d,.35)),Coat_Weight=.25,Coat_Roughness=.15)
def glass(m):
    nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; t=N('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.42,.46,.45,1); g=N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; f=N('ShaderNodeFresnel'); f.inputs[0].default_value=1.52; x=N('ShaderNodeMixShader'); o=N('ShaderNodeOutputMaterial'); L=nt.links.new; L(f.outputs[0],x.inputs[0]); L(t.outputs[0],x.inputs[1]); L(g.outputs[0],x.inputs[2]); L(x.outputs[0],o.inputs[0])
def tire(g,side):
    for l in list(g.t.links):
        if l.to_node==g.b and (side or l.to_socket.name!='Normal'): g.t.links.remove(l)      # 側面は文字(ロゴ)ごと外す
    p=g.n('TexCoord').outputs['Object']; n=g.noise(p,11.,6,.7); f=g.noise(p,140.,4,.6); g.set(Base_Color=g.mix(g.rng(n,.40,.75),(.012,.012,.012),(.060,.053,.045)),Roughness=g.m_('ADD',.66,g.m_('MULTIPLY',f,.25)),Metallic=0.)
    if side: g.l(g.bump(f,.25,.0015),g.b.inputs['Normal'])
# ---- 集まる部品。名前: (元の位置からのずれ m, 回転 rad)。車の座標で、前が -Y、上が +Z
OUT={'BodyHood':((.10,-.25,1.80),(.06,.10,.06)),'BodyDoorLColor1':((1.15,.25,.50),(.10,.35,.30)),'BodyDoorRColor1':((-1.10,.35,.35),(-.10,-.30,-.25)),'BodyRearPanelsColor1':((.10,1.55,.95),(-.25,.08,-.08)),'BodyRoofPanel':((-.15,.1,2.25),(.12,.20,.20)),'BodyWindshield':((-.15,.85,1.55),(.10,-.10,.10)),'BodyPillars':((.0,.35,.0),(.0,.0,.0)),'BodyPanelsColor2':((.0,.0,.0),(0,0,0)),'WheelFrontLSteer':((.75,-.45,.0),(0,0,0)),'WheelFrontRSteer':((-.65,-.75,.0),(0,0,0)),'WheelRearLSteer':((.9,.45,.0),(0,0,0)),'WheelRearRSteer':((-.85,.35,.0),(0,0,0)),'BodyWindshieldGasket':((-.15,.85,1.55),(.10,-.10,.10)),'BodyWindshieldWipers':((-.55,-.1,2.05),(.5,.4,.3)),'InteriorCage':((0,.0,.0),(0,.0,0)),'InteriorDashSides':((0,.0,.0),(.0,0,0))}
def spread(h,k=1.):
    """部品を周りへ広げる。k=1で広がり、0で完成"""
    from mathutils import Matrix,Euler
    bpy.context.view_layer.update(); D=bpy.data.objects; todo=[(D[n],D[n].matrix_world.copy(),t,r) for n,(t,r) in OUT.items()]; H=h.matrix_world
    for o,m,t,r in todo:
        c=sum(((o.matrix_world@Vector(b)) for b in o.bound_box),Vector())/8 if o.type=='MESH' else m.translation.copy(); c=H.inverted()@c; X=H@Matrix.Translation(c+Vector(t)*k)@Euler([v*k for v in r]).to_matrix().to_4x4()@Matrix.Translation(-c)@H.inverted(); o.matrix_world=X@m; bpy.context.view_layer.update()
