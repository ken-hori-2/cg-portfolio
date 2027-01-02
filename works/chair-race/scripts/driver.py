"""座った人(レーシングスーツとヘルメット)を作る。顔は見せないので、表情や髪の手戻りがない
体: Blender公式 Human Base Meshes (CC0)。骨は関節の位置から自動で作り、姿勢は「ひざ・手首の行き先」で決める
前は +Y、右は +X、上は +Z。原点は腰の真下の床"""
import bpy,math,numpy as np
from mathutils import Vector,Matrix
J={'hip':(.085,0,.905),'knee':(.115,-.005,.495),'ankle':(.135,.03,.085),'toe':(.16,-.13,.02),'shoulder':(.165,.015,1.39),'elbow':(.30,.03,1.135),'wrist':(.405,-.02,.915),'hand':(.45,-.05,.80)}
SP=[(0,.0,.93),(0,0,1.13),(0,.02,1.41),(0,-.005,1.49),(0,-.01,1.72)]   # 腰 胸 首の付け根 頭
def body(path,mat):
    with bpy.data.libraries.load(path) as (a,b): b.objects=['GEO-body_male_realistic']
    o=b.objects[0]; bpy.context.scene.collection.objects.link(o); o.modifiers.clear(); o.location=(0,0,0); o.data.materials.clear(); o.data.materials.append(mat); o.data.shade_smooth(); return o
def rig(o):
    bpy.ops.object.select_all(action='DESELECT'); ar=bpy.data.armatures.new('rig'); r=bpy.data.objects.new('rig',ar); bpy.context.scene.collection.objects.link(r)
    bpy.context.view_layer.objects.active=r; r.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E=ar.edit_bones
    def bone(n,h,t,p=None): b=E.new(n); b.head=h; b.tail=t; b.parent=E.get(p) if p else None; b.use_connect=False
    for n,i,p in(('pelvis',0,None),('chest',1,'pelvis'),('neck',2,'chest'),('head',3,'neck')): bone(n,SP[i],SP[i+1],p)
    for s,g in(('L',1),('R',-1)):      # L=+X側
        q={k:(v[0]*g,v[1],v[2]) for k,v in J.items()}
        bone('thigh'+s,q['hip'],q['knee'],'pelvis'); bone('shin'+s,q['knee'],q['ankle'],'thigh'+s); bone('foot'+s,q['ankle'],q['toe'],'shin'+s)
        bone('arm'+s,q['shoulder'],q['elbow'],'chest'); bone('fore'+s,q['elbow'],q['wrist'],'arm'+s); bone('hand'+s,q['wrist'],q['hand'],'fore'+s)
    bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(True); bpy.context.view_layer.objects.active=r; bpy.ops.object.parent_set(type='ARMATURE_AUTO'); return r
def ik(a,b,c,target,pole):
    """2本の骨(長さ a,b)で、根元cから行き先へ。曲がる向きはpole"""
    d=target-c; L=min(d.length,(a+b)*.999); u=d.normalized(); x=(a*a-b*b+L*L)/(2*L); h=math.sqrt(max(a*a-x*x,0)); p=(pole-u*pole.dot(u)).normalized(); return c+u*x+p*h, c+u*L
def pose(r,lean,hipz,knees,feet,hands,look=0.,hipy=0.,palm=0.,hdir=(-.03,0,-.02)):
    """lean=上体を後ろへ倒す角度(度)。knees=足首の行き先(左右対称の x,y,z)、hands=手首の行き先。モデルは-Y向きなので最後に180度回す"""
    bpy.context.view_layer.update(); P=r.pose.bones
    def aim(n,head,tail,roll=None):
        b=P[n]; rest=b.bone.matrix_local; y0=(b.bone.tail_local-b.bone.head_local).normalized(); q=y0.rotation_difference((Vector(tail)-Vector(head)).normalized()); m=((Matrix.Rotation(roll or 0.,3,(Vector(tail)-Vector(head)).normalized())@q.to_matrix())@rest.to_3x3()).to_4x4(); m.translation=Vector(head); b.matrix=m; bpy.context.view_layer.update()
    a=math.radians(lean); R=Matrix.Rotation(-a,3,'X'); hip=Vector((0,-hipy,hipz)); off=Vector((0,0,.93)); S=lambda v:hip+R@(Vector(v)-off)        # 腰を軸に上体を倒す
    for i,n in enumerate(('pelvis','chest','neck')): aim(n,S(SP[i]),S(SP[i+1]))
    h=S(SP[3]); aim('head',h,h+Matrix.Rotation(-a*.25+look,3,'X')@Vector((0,0,.2)))
    for s,g in(('L',1),('R',-1)):
        q={k:Vector((v[0]*g,v[1],v[2])) for k,v in J.items()}; mir=lambda v:Vector((v[0]*g,-v[1],v[2]))
        H=S(q['hip']); K,A=ik((q['knee']-q['hip']).length,(q['ankle']-q['knee']).length,H,mir(knees),Vector((g*.10,-.3,1))); aim('thigh'+s,H,K); aim('shin'+s,K,A); aim('foot'+s,A,A+mir(feet))
        C=S(q['shoulder']); E,W=ik((q['elbow']-q['shoulder']).length,(q['wrist']-q['elbow']).length,C,mir(hands),Vector((g*.7,.2,-1))); aim('arm'+s,C,E); pr=math.radians(palm)*g; aim('fore'+s,E,W,pr*.35); aim('hand'+s,W,W+((W-E).normalized()*.1+mir(hdir)).normalized()*.1,pr)      # palm=手のひらを下へ向ける角度
    r.rotation_euler=(0,0,math.pi); bpy.context.view_layer.update(); return r.matrix_world@S(SP[3])
CHAIR=dict(lean=4,hipz=.53,knees=(.15,.46,.085),feet=(.03,.16,-.05),hands=(.175,.265,.665),palm=75.,hdir=(-.02,.10,.015))      # ふつうの椅子。手はひざの上
DRIVE=dict(lean=38,hipz=.24,knees=(.10,.88,.24),feet=(.01,.06,.14),hands=(.15,.44,.60),look=.25,palm=0.,hdir=(-.03,0,-.02))   # 寝かせた運転姿勢
def suit_up(path,suit,glove,helmet,visor,accent,p):
    """スーツ(体を滑らかにして少し膨らませる)・手袋・靴・ヘルメット。返り値: 動かすための親"""
    o=body(path,suit); me=o.data
    for m in(glove,): me.materials.append(m)
    me.materials.append(accent); n=len(me.vertices); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); E=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
    keep=(np.abs(co[:,0])>.40)[:,None]; deg=np.bincount(E.ravel(),minlength=n)[:,None]
    for _ in range(28):
        s=np.zeros_like(co); np.add.at(s,E[:,0],co[E[:,1]]); np.add.at(s,E[:,1],co[E[:,0]]); co=np.where(keep,co,co*.45+s/np.maximum(deg,1)*.55)
    me.vertices.foreach_set('co',co.ravel()); me.update(); nr=np.empty(n*3,np.float32); me.vertex_normals.foreach_get('vector',nr); co+=nr.reshape(-1,3)*np.where(keep,.006,.020); me.vertices.foreach_set('co',co.ravel()); me.update()
    import bmesh; from mathutils.bvhtree import BVHTree      # 靴: 足を包む凸の形へ寄せて、指の形を消す
    for g in(-1,1):
        ix=[v.index for v in me.vertices if v.co.z<.125 and v.co.x*g>0]; b=bmesh.new(); [b.verts.new(me.vertices[i].co) for i in ix if me.vertices[i].co.z<.095]; bmesh.ops.convex_hull(b,input=b.verts); tr=BVHTree.FromBMesh(b); b.free(); Q=np.array([me.vertices[i].co for i in ix]); ym,yM=Q[:,1].min()+.05,Q[:,1].max()-.05
        for i in ix:
            c=me.vertices[i].co; near=Q[np.abs(Q[:,1]-c.y)<.02]; o_=Vector(((near[:,0].min()+near[:,0].max())/2,min(max(c.y,ym),yM),.035)); d=c-o_; h=tr.ray_cast(o_,d.normalized()) if d.length>1e-4 else (None,); k=min(max((.125-c.z)/.04,0),1)
            if h[0]: me.vertices[i].co=c.lerp(h[0]+d.normalized()*.004,k)
    bm=bmesh.new(); bm.from_mesh(me); fv=[v for v in bm.verts if v.co.z<.11]; [bmesh.ops.smooth_vert(bm,verts=fv,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True) for _ in range(14)]
    for v in fv: v.co.z=max(v.co.z,.004) if v.co.z>.012 else .004      # 靴底を平らに
    bm.to_mesh(me); bm.free(); b=bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z>1.575],context='VERTS'); b.to_mesh(me); b.free()      # 顔はヘルメットの中で見えない。残すと、のけぞった時にバイザーを突き抜ける
    for f in me.polygons:
        c=f.center; a=abs(c.x); f.material_index=1 if a>.405 or c.z<.14 else 2 if (.10<a<.135 and c.z>1.0 and a<.2) else 0
    r=rig(o); head=pose(r,**p); par=bpy.data.objects.new('driver',None); bpy.context.scene.collection.objects.link(par); r.parent=par
    import car; L=[]; c=Vector((0,0,0)); H=bpy.data.objects.new('helm',None); bpy.context.scene.collection.objects.link(H); H.parent=par; H.location=head+Vector((0,.015,.094)); H.rotation_euler=(0,0,0)
    def shell(n,ma,rr,a0,a1,b0,b1):    # 前に開口のある卵形。aは高さ方向、bは左右
        v=[];f=[];na,nb=22,40
        for a in np.linspace(a0,a1,na):
            for b in np.linspace(b0,b1,nb): y=math.cos(a)*math.cos(b); v.append((rr*.128*math.cos(a)*math.sin(b),rr*(.158*y+(.022*y*(a<0)*min(1,-a*2) if y>0 else 0)),rr*.145*math.sin(a)))
        for i in range(na-1):
            for j in range(nb-1): f.append((i*nb+j,i*nb+j+1,(i+1)*nb+j+1,(i+1)*nb+j))
        q=car.obj(n,v,f,ma,solid=.006); q.parent=H; return q
    pi=math.pi; shell('hs1',helmet,1,.38,pi/2,-pi,pi); shell('hs2',helmet,1,-1.15,-.12,-pi,pi); shell('hs3',helmet,1,-.13,.39,1.25,2*pi-1.25); shell('stripe',accent,1.012,.62,.80,-pi,pi); vs=shell('visor',visor,1.01,-.16,.42,-1.3,1.3)
    return par,H,vs
