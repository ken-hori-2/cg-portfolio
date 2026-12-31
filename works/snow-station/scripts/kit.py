"""完成例 seasons.py から流用した共通部品(PBR・雪・霧・ノイズ)"""
import bpy, sys, math, os, numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); AS=HERE+'/assets'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; COL=S.collection; rng=np.random.default_rng(7)
SE='winter'; WIN=True; CFG=dict(fd=190); FOG=(.0135,.029,.066)
def mesh(name,v,f,mat=None,smooth=True,link=True):
    m=bpy.data.meshes.new(name); v=np.asarray(v,np.float32); f=np.asarray(f,np.int32)
    k=f.shape[1]; m.vertices.add(len(v)); m.vertices.foreach_set('co',v.ravel())
    m.loops.add(f.size); m.loops.foreach_set('vertex_index',f.ravel())
    m.polygons.add(len(f)); m.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    m.update(calc_edges=True); m.validate()
    m.polygons.foreach_set('use_smooth',np.full(len(m.polygons),smooth))
    if mat: m.materials.append(mat)
    if not link: return m
    o=bpy.data.objects.new(name,m); COL.objects.link(o); return o

# ---------- materials (距離フォグを全マテリアルに内蔵) ----------
def material(name,build):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear()
    N=t.nodes.new; L=t.links.new
    sh=build(N,L); alpha=None
    if isinstance(sh,tuple): sh,alpha=sh
    cam=N('ShaderNodeCameraData'); geo=N('ShaderNodeNewGeometry'); sep=N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'],sep.inputs[0])
    def M(op,a,b):
        n=N('ShaderNodeMath'); n.operation=op
        for i,x in enumerate((a,b)):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L(x,n.inputs[i])
        return n.outputs[0]
    d=M('DIVIDE',cam.outputs['View Distance'],-float(CFG['fd'])); f=M('SUBTRACT',1.0,M('EXPONENT',d,0.0))
    hz=M('EXPONENT',M('DIVIDE',M('MAXIMUM',sep.outputs['Z'],0.0),-150.0),0.0)
    f=M('MULTIPLY',f,M('ADD',M('MULTIPLY',hz,0.62),0.34))
    low=M('EXPONENT',M('DIVIDE',M('MAXIMUM',sep.outputs['Z'],0.0),-1.6),0.0); lf=M('SUBTRACT',1.0,M('EXPONENT',M('DIVIDE',M('MAXIMUM',M('SUBTRACT',cam.outputs['View Distance'],14.0),0.0),-60.0),0.0))
    f=M('MAXIMUM',f,M('MULTIPLY',M('MULTIPLY',low,lf),0.75))   # 水面に這う霧
    e=N('ShaderNodeEmission'); e.inputs[0].default_value=(*FOG,1)
    mx=N('ShaderNodeMixShader'); L(f,mx.inputs[0]); L(sh,mx.inputs[1]); L(e.outputs[0],mx.inputs[2])
    o=N('ShaderNodeOutputMaterial'); out=mx.outputs[0]
    if alpha: tr=N('ShaderNodeBsdfTransparent'); am=N('ShaderNodeMixShader'); L(alpha,am.inputs[0]); L(tr.outputs[0],am.inputs[1]); L(out,am.inputs[2]); out=am.outputs[0]   # 透過はフォグの後
    L(out,o.inputs[0]); return m
def nz(N,L,scale,detail=6,rough=.55,coord='Object',dim='3D'):
    c=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.noise_dimensions=dim
    n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough
    L(c.outputs[coord],n.inputs['Vector']); return n
def ramp(N,L,src,stops):
    r=N('ShaderNodeValToRGB'); L(src,r.inputs[0]); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for x,(p,c) in zip(e,stops): x.position=p; x.color=(*c,1)
    return r.outputs[0]
def bump(N,L,srcs):
    prev=None
    for s,dist,st in srcs:
        b=N('ShaderNodeBump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=st; L(s,b.inputs['Height'])
        if prev: L(prev,b.inputs['Normal'])
        prev=b.outputs[0]
    return prev
def img(N,L,aid,mp,vec):
    """箱投影(UV不要)で画像テクスチャを貼る"""
    t=N('ShaderNodeTexImage'); p=f'{AS}/tex/{aid}/{mp}.jpg'; t.image=bpy.data.images.load(p,check_existing=True); t.projection='BOX'; t.projection_blend=.3
    if mp!='diff': t.image.colorspace_settings.name='Non-Color'
    L(vec,t.inputs[0]); return t.outputs[0]
def mixc(N,L,f,a,b,mode='MIX'):
    m=N('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=mode
    for x,i in((f,0),(a,6),(b,7)):
        if isinstance(x,(int,float)): m.inputs[i].default_value=x
        elif isinstance(x,tuple): m.inputs[i].default_value=(*x,1)
        else: L(x,m.inputs[i])
    return m.outputs[2]
def pbr(N,L,aid,size,rot=(0,0,0),tint=None,sat=1,val=1,vary=True):
    """実写テクスチャ一式。2つの縮尺をノイズで混ぜて繰り返し模様を消す → (色,粗さ,高さ)"""
    c=N('ShaderNodeTexCoord'); out=[]; fac=None
    if vary: q=nz(N,L,.55/size,4,.6); fac=ramp(N,L,q.outputs[0],[(.42,(0,0,0)),(.58,(1,1,1))])
    vs=[]
    for k,a in((1,0),(.43,1.1))[:2 if vary else 1]:
        m=N('ShaderNodeMapping'); m.inputs['Scale'].default_value=(k/size,)*3; m.inputs['Rotation'].default_value=(rot[0],rot[1],rot[2]+a); m.inputs['Location'].default_value=(a*3.1,a*1.7,a); L(c.outputs['Object'],m.inputs[0]); vs.append(m.outputs[0])
    for mp in('diff','rough','disp'):
        x=[img(N,L,aid,mp,v) for v in vs]; out.append(mixc(N,L,fac,*x) if vary else x[0])
    h=N('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; L(out[0],h.inputs['Color']); out[0]=h.outputs[0]
    if tint: out[0]=mixc(N,L,1.0,out[0],tint,'MULTIPLY')
    return out
def wet(N,L,col,rough,lo=.03,hi=.20):
    """水際は濡れて暗く艶が出る"""
    g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0]); n=nz(N,L,6); a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(n.outputs[0],a.inputs[0]); a.inputs[1].default_value=-.16; L(sp.outputs[2],a.inputs[2])
    m=N('ShaderNodeMapRange'); L(a.outputs[0],m.inputs[0]); m.inputs[1].default_value=lo-.08; m.inputs[2].default_value=hi-.08; m.inputs[3].default_value=1; m.inputs[4].default_value=0
    return mixc(N,L,m.outputs[0],col,mixc(N,L,1.0,col,(.38,.36,.34),'MULTIPLY')),mixc(N,L,m.outputs[0],rough,(.13,.13,.13))
def surf(N,L,maps,dist,st=1,wetz=False,extra=()):
    c,ro,h=maps
    if wetz: c,ro=wet(N,L,c,ro)
    p=N('ShaderNodeBsdfPrincipled'); L(c,p.inputs['Base Color']); L(ro,p.inputs['Roughness']); L(bump(N,L,[(h,dist,st),*extra]),p.inputs['Normal']); return p
def snowcap(N,L,base,lo=.45,hi=.7):
    """上を向いた面だけに雪(冬以外は薄い苔)を積もらせる"""
    if SE!='winter' and lo>.6: return base
    g=N('ShaderNodeNewGeometry'); s=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],s.inputs[0])
    n=nz(N,L,5); a=N('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(n.outputs[0],a.inputs[0]); a.inputs[1].default_value=.7; L(s.outputs[2],a.inputs[2])
    r=N('ShaderNodeMapRange'); L(a.outputs[0],r.inputs[0]); r.inputs[1].default_value=lo+.35; r.inputs[2].default_value=hi+.35
    m=N('ShaderNodeMixShader'); L(r.outputs[0],m.inputs[0]); L(base,m.inputs[1])
    if WIN: L(snow(N,L),m.inputs[2])
    else:
        p=N('ShaderNodeBsdfPrincipled'); mc,mr,mh=pbr(N,L,'mossy_rock',.8,sat=1.15,val=.75); L(mc,p.inputs['Base Color']); L(mr,p.inputs['Roughness']); L(bump(N,L,[(mh,.02,.9)]),p.inputs['Normal'])
        r.inputs[4].default_value=.75; L(p.outputs[0],m.inputs[2])
    return m.outputs[0]
def snow(N,L):
    p=N('ShaderNodeBsdfPrincipled'); c,ro,h=pbr(N,L,'snow_02',1.6,sat=.25); L(mixc(N,L,.8,c,(.90,.92,.96)),p.inputs['Base Color'])
    p.inputs['Subsurface Weight'].default_value=.3; p.inputs['Subsurface Radius'].default_value=(.03,.05,.09); p.inputs['Subsurface Scale'].default_value=.6
    a=nz(N,L,7,8,.6); g=nz(N,L,420,2,.6); L(bump(N,L,[(a.outputs[0],.045,.5),(h,.02,.9),(g.outputs[0],.0022,.8)]),p.inputs['Normal'])
    v=N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=260; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],v.inputs['Vector']); sp=N('ShaderNodeSeparateColor'); L(v.outputs['Color'],sp.inputs[0])
    m=N('ShaderNodeMapRange'); L(sp.outputs[0],m.inputs[0]); m.inputs[1].default_value=.90; m.inputs[2].default_value=.93; m.inputs[3].default_value=.62; m.inputs[4].default_value=.16; L(m.outputs[0],p.inputs['Roughness']); return p.outputs[0]   # 氷の粒のきらめき
def _plain(c,r=.8):
    def f(N,L):
        p=N('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r; return p.outputs[0]
    return f
# ---------- numpy fractal noise ----------
P=rng.random((256,256)).astype(np.float32)
def vn(x,y):
    xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); fx=x-xi; fy=y-yi; fx=fx*fx*fx*(fx*(fx*6-15)+10); fy=fy*fy*fy*(fy*(fy*6-15)+10)
    g=lambda a,b:P[a&255,b&255]
    return (g(xi,yi)*(1-fx)+g(xi+1,yi)*fx)*(1-fy)+(g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx)*fy
def fbm(x,y,o=5,ridge=False):
    r=0;a=.5
    for i in range(o):
        n=vn(x*2**i+17*i,y*2**i+31*i); n=1-abs(2*n-1) if ridge else n; r=r+a*n; a*=.5
    return r
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
STEPS=[(.16*(1 if i%2 else -1)+.12*math.sin(i*.6)-.25,-.2+i*.66) for i in range(13)]
def grid(xs,ys):
    X,Y=np.meshgrid(xs,ys); nx,ny=len(xs),len(ys); i=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)).ravel()
    return X,Y,np.stack([i,i+1,i+nx+1,i+nx],1)
# ---------- スキャンモデルの読み込み(距離フォグ対応に組み直す) ----------
def adapt(old,tint,sat,val,trans,snowy):
    im={}
    for n in old.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            k=os.path.basename(n.image.filepath).lower(); im['nor' if '_nor' in k else 'arm' if('_arm' in k or '_rough' in k) else 'diff']=n.image
    base=bpy.path.abspath(im['diff'].filepath); al=base.replace('_diff_','_alpha_'); dry=base.replace('_diff_','_dry_diff_')
    if os.path.exists(al): im['alpha']=bpy.data.images.load(al,check_existing=True); im['alpha'].colorspace_settings.name='Non-Color'
    if SE=='autumn' and os.path.exists(dry): im['diff']=bpy.data.images.load(dry,check_existing=True)
    def f(N,L):
        def tx(i): t=N('ShaderNodeTexImage'); t.image=i; return t
        d=tx(im['diff']); h=N('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; L(d.outputs[0],h.inputs['Color']); c=mixc(N,L,1.0,h.outputs[0],tint,'MULTIPLY'); ro=None
        p=N('ShaderNodeBsdfPrincipled'); 
        if 'arm' in im: a=tx(im['arm']); sp=N('ShaderNodeSeparateColor'); L(a.outputs[0],sp.inputs[0]); ro=sp.outputs[1]
        if ro and not trans: c,ro=wet(N,L,c,ro)
        L(c,p.inputs['Base Color']); 
        if ro: L(ro,p.inputs['Roughness'])
        if 'nor' in im: t=tx(im['nor']); n=N('ShaderNodeNormalMap'); L(t.outputs[0],n.inputs['Color']); L(n.outputs[0],p.inputs['Normal'])
        o=p.outputs[0]
        if trans: t=N('ShaderNodeBsdfTranslucent'); L(c,t.inputs[0]); m=N('ShaderNodeMixShader'); m.inputs[0].default_value=trans; L(o,m.inputs[1]); L(t.outputs[0],m.inputs[2]); o=m.outputs[0]
        if snowy and WIN: o=snowcap(N,L,o,-.30 if trans else .1,.05 if trans else .4)
        return (o,tx(im['alpha']).outputs[0]) if 'alpha' in im else o
    return material('scan_'+old.name,f)
def scans(aid,tint=(1,1,1),sat=1,val=1,trans=0,snowy=True,pick=None):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/models/{aid}/{aid}.gltf'); new=[o for o in bpy.data.objects if o not in before]; out=[]; done={}
    for o in sorted(new,key=lambda o:o.name):
        if o.type=='MESH' and (not pick or any(k in o.name for k in pick)):
            me=o.data
            for i,m in enumerate(me.materials):
                if m.name not in done: done[m.name]=adapt(m,tint,sat,val,0 if 'branch' in m.name else trans,snowy)
                me.materials[i]=done[m.name]
            me.transform(o.matrix_world); c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); lo=c.min(0); hi=c.max(0); c-=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]); me.vertices.foreach_set('co',c.ravel()); me.update(); out.append(me)
    for o in new: bpy.data.objects.remove(o)
    return out
def put(me,x,y,z,sc,rz,tilt=.03):
    o=bpy.data.objects.new('i',me); o.location=(x,y,z); o.scale=(sc,)*3 if np.isscalar(sc) else sc; o.rotation_euler=(rng.normal(0,tilt),rng.normal(0,tilt),rz); COL.objects.link(o); return o
