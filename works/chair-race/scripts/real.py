"""実写の舞台での静止画。usage: python real.py 素材(hdr/ と人体) CarConcept.gltf 出力先 幅 高さ サンプル 場面…"""
import sys,os,math,bpy,numpy as np
from mathutils import Vector,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import stage,car,driver,look
A,CC,OUT=map(os.path.abspath,sys.argv[1:4]); W,H,SPP=map(int,sys.argv[4:7]); SH=sys.argv[7]; os.makedirs(OUT,exist_ok=True); S=bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
GR=stage.build(A+('/hdr/c16.hdr' if W>800 else '/hdr/c8.hdr'),A+'/hdr/c2.hdr'); show=lambda o,on:[setattr(c,'hide_render',not on) for c in [o]+o.children_recursive]
def person(p,cache):
    """前と同じ、しわのある布のスーツとヘルメット"""
    A0=(.30,.008,.008); suit=car.mat('suit',(.8,.8,.78),.75); gl=car.mat('glove',(.02,.02,.022),.72); hm=car.mat('helmet',(.8,.8,.78),.25,0,1.); vi=car.mat('visor',(.012,.010,.016),.07,.3,1.); ac=car.mat('car_acc',A0,.3,0,1.); D=driver.suit_up(A+'/body.blend',suit,gl,hm,vi,ac,p); look.cloth(suit,(.050,.052,.058),A0); look.carbon(car.mat('carbon',(.02,.02,.02))); look.drape(D[0],f'{A}/cache/real_{cache}.npy'); look.helmet(D[1],hm,vi,ac,car.mat('carbon',(0,0,0)),car.mat('dark',(.004,.004,.005),.6))
    for o in D[0].children_recursive:
        if o.type=='MESH' and 'rc' in o.data.attributes:
            for f in o.data.polygons:
                if f.material_index==2 or f.center.z<.3: f.material_index=0
    return D
def smoke(pts,dens=1.,col=(.93,.91,.89)):
    """タイヤの煙: 本物の体積。点(位置,半径,濃さ)のまわりに、ちぎれた雲を作る"""
    P=np.array([p[0] for p in pts]); R=np.array([p[1] for p in pts]); lo=(P-R[:,None]*1.4).min(0); hi=(P+R[:,None]*1.4).max(0); lo[2]=.0; bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)/2); o=bpy.context.object; o.scale=hi-lo; m=bpy.data.materials.new('smoke'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    def mt(op,a,b=0.,c=0.,cl=False): q=N('ShaderNodeMath'); q.operation=op; q.use_clamp=cl; [L(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v) for i,v in enumerate((a,b,c))]; return q.outputs[0]
    pos=N('ShaderNodeNewGeometry').outputs['Position']; nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.1; nz.inputs['Detail'].default_value=2; L(pos,nz.inputs['Vector']); wp=N('ShaderNodeVectorMath'); wp.operation='MULTIPLY_ADD'; L(nz.outputs['Color'],wp.inputs[0]); wp.inputs[1].default_value=(1.3,1.3,1.); wp.inputs[2].default_value=(-.65,-.65,-.5); ad=N('ShaderNodeVectorMath'); L(pos,ad.inputs[0]); L(wp.outputs[0],ad.inputs[1]); acc=0.
    for (c,r,d) in pts: q=N('ShaderNodeVectorMath'); q.operation='DISTANCE'; L(ad.outputs[0],q.inputs[0]); q.inputs[1].default_value=c; acc=mt('ADD',acc,mt('MULTIPLY',mt('POWER',mt('SUBTRACT',1.,mt('DIVIDE',q.outputs['Value'],r),cl=True),1.3),d))
    n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=2.1; n2.inputs['Detail'].default_value=6; n2.inputs['Roughness'].default_value=.62; L(ad.outputs[0],n2.inputs['Vector']); e=mt('MULTIPLY',mt('SUBTRACT',n2.outputs['Fac'],.40,cl=True),5.); den=mt('MULTIPLY',mt('MULTIPLY',acc,e),dens); v=N('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(*col,1); v.inputs['Anisotropy'].default_value=.35; L(den,v.inputs['Density']); out=N('ShaderNodeOutputMaterial'); L(v.outputs[0],out.inputs['Volume']); o.data.materials.append(m); S.cycles.volume_step_rate=3.; S.cycles.volume_max_steps=160; S.cycles.volume_bounces=2; return o
def cam(p,t,l,ro=0.,f=None,fs=4.):
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); S.collection.objects.link(c); S.camera=c; c.data.sensor_fit='HORIZONTAL'; c.data.sensor_width=20.25; c.data.lens=l; c.data.clip_start=.02; c.location=p; c.rotation_euler=((Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_matrix()@Euler((0,0,math.radians(ro))).to_matrix()).to_euler(); d=c.data.dof; d.use_dof=True; d.focus_distance=f or (Vector(t)-Vector(p)).length; d.aperture_fstop=fs; return c
def move(o,path,a,b):      # フレーム0→2で、真ん中(1)が今の値になる等速の動き
    for f,v in((0,a),(2,b)): setattr(o,path,v); o.keyframe_insert(path,frame=f)
    ac=o.animation_data.action
    for fc in([q for l in ac.layers for st in l.strips for cb in st.channelbags for q in cb.fcurves] if hasattr(ac,'layers') else ac.fcurves):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
HERO,O,WH=stage.car(CC); HERO.rotation_euler=(0,0,math.pi); SEAT=dict(driver.DRIVE,lean=30,hipz=.25,knees=(.10,.84,.22),hands=(.15,.44,.63))
def drift(pos,yaw,steer,speed,roll=2.5):
    """車体の向きと進む向きをずらす。前輪は逆へ切る。返り値: 1コマの移動量"""
    HERO.rotation_euler=(math.radians(roll*.25),math.radians(roll),math.pi+math.radians(yaw)); d=Vector((0,speed/24,0)); move(HERO,'location',Vector(pos)-d,Vector(pos)+d)
    for n,(st,o) in WH.items():
        if 'Front' in n: st.rotation_euler=(0,math.radians(steer),0)      # このモデルは部品の内側では Y が上
        sp=speed*(1. if 'Front' in n else 1.5)/24/.384; move(o,'rotation_euler',(sp,0,0),(-sp,0,0)); o.rotation_euler=(0,0,0)
        for c in o.children_recursive: c.cycles.motion_steps=4
    return d
S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.max_bounces=8; c.transparent_max_bounces=24; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; S.render.resolution_x=W; S.render.resolution_y=H; v=S.view_settings; v.view_transform='AgX'; v.look='AgX - Medium High Contrast'; v.exposure=.75; S.render.motion_blur_shutter=.5
if SH=='chair':
    show(HERO,False); D=person(driver.CHAIR,'chair'); a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A+'/models/SchoolChair_01/SchoolChair_01.gltf'); e=bpy.data.objects.new('ch',None); S.collection.objects.link(e)
    for o in set(bpy.data.objects)-a-{e}:
        if o.parent is None: o.parent=e
    e.location=(0,-.03,0); e.rotation_euler=(0,0,math.pi); ang=math.radians(-28)
    for o in(D[0],e): o.rotation_euler.z+=ang
    cam((.9,5.6,.75),(0,0,.74),46,0,None,2.8)
elif SH=='parts':
    D=person(SEAT,'seat'); D[0].location=(0,.40,0); stage.spread(HERO); cam((1.25,6.5,2.0),(.14,.15,1.22),29,0,6.2,5.6)
elif SH=='drift':
    D=person(SEAT,'seat'); D[0].parent=HERO; D[0].rotation_euler=(0,0,math.pi); D[0].location=(0,-.40,0); d=drift((0,0,0),-34,-30,22.); q=cam((2.6,8.6,.62),(.35,.2,.62),40,-4,7.6,4.); p=q.location.copy(); move(q,'location',p-d,p+d); S.render.use_motion_blur=True
    smoke([((.1,-2.0,.35),1.0,2.2),((1.6,-2.3,.55),1.3,2.),((.6,-3.6,.75),1.6,1.5),((-1.3,-3.,.6),1.3,1.4),((1.9,-5.,1.1),2.3,1.3),((-.9,-5.5,1.2),2.5,1.2),((.6,-8.5,1.4),3.0,.9)],1.7)
elif SH=='wheel':
    D=person(SEAT,'seat'); D[0].parent=HERO; D[0].rotation_euler=(0,0,math.pi); D[0].location=(0,-.40,0); d=drift((0,0,0),-30,-28,20.); q=cam((-3.15,1.35,.26),(-1.25,-.55,.52),23,6,2.4,4.); p=q.location.copy(); move(q,'location',p-d,p+d); S.render.use_motion_blur=True
    smoke([((-1.55,-1.15,.2),.70,4.),((-1.7,-2.1,.55),1.15,3.4),((.3,-2.2,.5),1.1,3.),((-1.3,-3.6,.8),1.5,1.7),((.9,-4.2,.9),1.8,1.5),((-.6,-6.,1.2),2.4,.9)],1.5)
bpy.context.view_layer.update(); [print('AXIS',n,[round(x,2) for x in (o.matrix_world.to_3x3()@Vector((1,0,0)))],'ang',[round(math.degrees(x)) for x in st.matrix_world.to_euler()]) for n,(st,o) in WH.items()]; S.frame_set(1); S.render.filepath=f'{OUT}/{SH}.png'; import time; t=time.time(); bpy.ops.render.render(write_still=True); print('SHOT',SH,f'{time.time()-t:.1f}s',flush=True)
