"""煙・砂ぼこり・火花。毎コマ、時刻だけから位置を計算して置き直す(シミュレーションなし。どのコマからでも描ける)"""
import bpy,math,numpy as np
from mathutils import Vector
import car
POOL=[]; SP=None
def puffmat():
    m=bpy.data.materials.new('puff'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    def mt(op,a,b): q=N('ShaderNodeMath'); q.operation=op; q.use_clamp=True; [L(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v) for i,v in enumerate((a,b))]; return q.outputs[0]
    tc=N('ShaderNodeTexCoord'); oi=N('ShaderNodeObjectInfo'); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0]); nz=N('ShaderNodeTexNoise'); nz.noise_dimensions='4D'; nz.inputs['Scale'].default_value=1.5; nz.inputs['Detail'].default_value=5; nz.inputs['Roughness'].default_value=.58; L(tc.outputs['Object'],nz.inputs['Vector']); w=N('ShaderNodeMath'); w.operation='MULTIPLY'; L(oi.outputs['Random'],w.inputs[0]); w.inputs[1].default_value=90; L(w.outputs[0],nz.inputs['W'])
    r=mt('SUBTRACT',1.,ln.outputs['Value']); r=mt('MULTIPLY',r,1.5); q=mt('SUBTRACT',nz.outputs['Fac'],.36); q=mt('MULTIPLY',q,3.4); d=mt('MULTIPLY',r,q); d=mt('MULTIPLY',d,oi.outputs['Alpha']); ge=N('ShaderNodeNewGeometry'); sx=N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'],sx.inputs[0]); d=mt('MULTIPLY',d,mt('MULTIPLY',sx.outputs['Z'],3.2))      # 地面との切れ目を出さない
    e=N('ShaderNodeEmission'); L(oi.outputs['Color'],e.inputs[0]); e.inputs[1].default_value=1.; t=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); L(d,mx.inputs[0]); L(t.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); o=N('ShaderNodeOutputMaterial'); L(mx.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def init(n=90):
    global SP
    me=bpy.data.meshes.new('puff'); me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]); me.materials.append(puffmat())
    for i in range(n): o=bpy.data.objects.new(f'puff{i:03d}',me); bpy.context.scene.collection.objects.link(o); o.visible_shadow=False; o.visible_diffuse=False; o.hide_render=True; POOL.append(o)
    SP=bpy.data.objects.new('sparks',bpy.data.meshes.new('sparks')); bpy.context.scene.collection.objects.link(SP); SP.visible_shadow=False; SP.visible_diffuse=False; bpy.context.scene.cycles.transparent_max_bounces=40
def puffs(items,cam):
    """items=[(位置, 大きさ, 濃さ, 色)]。カメラの方を向いた板に描く。濃さの大きい順に使う"""
    items=sorted((i for i in items if i[2]>.012 and (Vector(i[0])-cam).length>.25),key=lambda i:-i[2]*i[1])[:len(POOL)]
    for o in POOL: o.hide_render=True
    for o,(p,s,a,c) in zip(POOL,items): o.hide_render=False; o.location=p; o.scale=(s,s,s); o.rotation_euler=(cam-Vector(p)).to_track_quat('Z','Y').to_euler(); near=min(1,max(0,((Vector(p)-cam).length-.4)/(s*.9))); o.color=(*c,a*near)
def sparks(S):
    """S=[(位置, 速度, 明るさ)]。1/48秒ぶんの長さの光の線にする"""
    me=SP.data; me.clear_geometry(); SP.hide_render=not S; v=[];f=[]
    for p,u,g in S:
        p=Vector(p); d=Vector(u)/48; x=d.cross(Vector((0,0,1))); x=(x.normalized() if x.length>1e-6 else Vector((1,0,0)))*.0035*(.5+g); z=d.cross(x).normalized()*.0035*(.5+g); k=len(v); v+=[p-x,p+x,p+d+x*.3,p+d-x*.3,p-z,p+z,p+d+z*.3,p+d-z*.3]; f+=[(k,k+1,k+2,k+3),(k+4,k+5,k+6,k+7)]
    if v: me.from_pydata([tuple(q) for q in v],[],f); me.materials.clear(); me.materials.append(car.mat('spark',(1,.42,.10),.5,em=32.)); me.update()
SMOKE=(.50,.48,.47); DUST=(.44,.36,.29)
def trail(y,t,rate=1.6,life=15,V=80.,a=.30,size=.30,z=.12,x=(.78,-.78),back=-2.5,start=-1e9,seed=0,col=SMOKE,pos=None):
    """後輪から出る煙。tはコマ。y=今の車の位置。pos(t)を渡すと、その時刻の車の位置から出す"""
    out=[]
    for j in range(math.ceil((t-life)*rate),math.floor(t*rate)+1):
        te=j/rate; g=t-te
        if te<start: continue
        r=np.random.default_rng(j*7+seed+100000); yy=pos(te) if pos else y-V*g/24
        for s in x: out.append(((s+r.normal(0,.10)+s*g*.035,yy+back+r.normal(0,.25)+V*.10*(1-math.exp(-g/5))*.3,z+.018*g+r.random()*.10),size*(1+g*.16)*r.uniform(.7,1.3),a*math.exp(-g/(life*.42))*min(1,g*.7+.2)*r.uniform(.5,1),col))
    return out
def sparkle(y,t,V=80.,n=10,life=8,on=lambda t:True,seed=0,back=-2.3):
    out=[]
    for j in range(math.ceil(t-life),math.floor(t)+1):
        if not on(j): continue
        r=np.random.default_rng(j*13+seed+5000)
        for _ in range(int(n*r.uniform(.2,1.8))):
            g=(t-j-r.random())/24
            if g<0 or g>life/24*r.uniform(.3,1): continue
            u=np.array([r.normal(0,1.9),V*r.uniform(.45,.9),r.uniform(.6,4.8)]); p=np.array([r.uniform(-.38,.38),y-V*(t-j)/24+back,.03])+u*g; w=u-np.array([0,0,9.8*g]); p[2]+=-4.9*g*g
            if p[2]<0: p[2]=-p[2]*.4; w[2]=abs(w[2])*.4
            out.append((p,w,1-g*24/life))
    return out
