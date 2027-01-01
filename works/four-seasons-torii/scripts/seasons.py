"""同じ鳥居の四季 — すべてコードで生成する Blender(Cycles) シーン
v2: 実写PBRテクスチャ / スキャンモデル / HDRI / 浸食地形
usage: python seasons.py winter|spring|summer|autumn outdir W H SPP start end step"""
import bpy, sys, math, os, numpy as np
from mathutils import Vector, noise
HERE=os.path.dirname(os.path.abspath(__file__)); AS=HERE+'/assets'; sys.path.insert(0,HERE)
rng=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; COL=S.collection
FPS=24; NF=336   # 14秒
CAMY=lambda i:-2.6+10.0*i/NF   # 一定の速さで前進し続ける(約0.7m/秒)
SE=sys.argv[1]; WIN=SE=='winter'
CFG=dict(
 winter=dict(fog=(.050,.108,.235),sky=((.066,.130,.265),(.036,.082,.200),(.012,.034,.105)),sun=.20,suncol=(.55,.72,1),sunrot=(52,-38),ang=.35,exp=1.0,lamp=85,fd=210),
 spring=dict(fog=(.56,.45,.50),sky=((.78,.58,.60),(.42,.52,.76),(.16,.30,.60)),sun=5.5,suncol=(1,.80,.64),sunrot=(-47,62),ang=.05,exp=.5,lamp=45,fd=480),
 summer=dict(fog=(.013,.040,.056),sky=((.022,.060,.092),(.010,.030,.070),(.004,.012,.038)),sun=.32,suncol=(.6,.82,1),sunrot=(48,-35),ang=.1,exp=1.9,lamp=60,fd=230),
 autumn=dict(fog=(.46,.31,.23),sky=((.86,.42,.17),(.46,.36,.38),(.10,.18,.38)),sun=8,suncol=(1,.60,.31),sunrot=(-47,-62),ang=.04,exp=.4,lamp=70,fd=520))[SE]
FOG=CFG['fog']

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
SNOW=material('snow',snow)
def _ground(N,L):
    A,B=dict(spring=('leafy_grass','forest_ground_04'),summer=('sparse_grass','forest_ground_04'),autumn=('leaves_forest_ground','forest_ground_04')).get(SE,('forest_ground_04',)*2)
    a=pbr(N,L,A,1.5,val=.9); b=pbr(N,L,B,1.8,val=.45); q=nz(N,L,.8,6,.6); f=ramp(N,L,q.outputs[0],[(.40,(0,0,0)),(.56,(1,1,1))])
    return surf(N,L,[mixc(N,L,f,y,x) for x,y in zip(a,b)],.05,1,True).outputs[0]
GROUND=SNOW if WIN else material('ground',_ground)
def foliage(name,cols,trans=.45,byobj=False):
    """葉・花びら: 1枚ごとに色を変え、光を透かす"""
    def f(N,L):
        g=N('ShaderNodeNewGeometry'); src=g.outputs['Random Per Island']
        if byobj:
            oi=N('ShaderNodeObjectInfo'); mm=N('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; L(src,mm.inputs[0]); mm.inputs[1].default_value=.45; m2=N('ShaderNodeMath'); m2.operation='MULTIPLY'; L(oi.outputs['Random'],m2.inputs[0]); m2.inputs[1].default_value=.55; L(m2.outputs[0],mm.inputs[2]); src=mm.outputs[0]
        c=ramp(N,L,src,[(i/(len(cols)-1),x) for i,x in enumerate(cols)])
        d=N('ShaderNodeBsdfDiffuse'); t=N('ShaderNodeBsdfTranslucent'); L(c,d.inputs[0]); L(c,t.inputs[0]); m=N('ShaderNodeMixShader'); m.inputs[0].default_value=trans; L(d.outputs[0],m.inputs[1]); L(t.outputs[0],m.inputs[2])
        gl=N('ShaderNodeBsdfAnisotropic') if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.38; gl.inputs[0].default_value=(1,1,1,1); k=N('ShaderNodeMixShader'); k.inputs[0].default_value=.02 if SE=='spring' else .05; L(m.outputs[0],k.inputs[1]); L(gl.outputs[0],k.inputs[2]); return k.outputs[0]   # 葉の表面の照り
    return material(name,f)
LEAFC=dict(winter=[(.1,.1,.1)]*2,spring=[(.80,.42,.52),(.90,.62,.70),(.95,.80,.84)],summer=[(.018,.055,.012),(.04,.11,.02),(.08,.16,.03)],autumn=[(.38,.012,.008),(.62,.045,.010),(.78,.17,.015),(.80,.36,.03)])[SE]
LEAF=foliage('leaf',LEAFC,.5,SE=='autumn'); GRASS=foliage('grass',dict(winter=[(.1,.1,.1)]*2,spring=[(.05,.10,.015),(.12,.20,.03)],summer=[(.018,.055,.012),(.05,.11,.02)],autumn=[(.20,.12,.03),(.34,.20,.05),(.16,.13,.03)])[SE],.4)
def _verm(N,L):
    """朱塗り: 漆喰の退色ムラ×木目の凹凸×剥げた下地×水際の黒ずみ"""
    c,ro,h=pbr(N,L,'red_plaster_weathered',1.7,sat=1.0,val=1.0); wc,wr,wh=pbr(N,L,'hinoki_planks',1.1,rot=(0,math.pi/2,0),sat=.5,val=.45,vary=False)
    bw=N('ShaderNodeRGBToBW'); L(c,bw.inputs[0]); paint=ramp(N,L,bw.outputs[0],[(.10,(.20,.018,.008)),(.24,(.46,.050,.014)),(.40,(.60,.10,.032)),(.6,(.62,.20,.09))])
    a=nz(N,L,3.2,12,.72); chip=ramp(N,L,a.outputs[0],[(.62,(0,0,0)),(.655,(1,1,1))]); col=mixc(N,L,chip,paint,wc); rr=mixc(N,L,chip,mixc(N,L,.6,ro,(.36,)*3),(.85,)*3)
    g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0]); q=nz(N,L,2.5,6); u=N('ShaderNodeMath'); u.operation='MULTIPLY_ADD'; L(q.outputs[0],u.inputs[0]); u.inputs[1].default_value=-1.6; L(sp.outputs[2],u.inputs[2]); gr=ramp(N,L,u.outputs[0],[(0,(.75,)*3),(.7,(0,0,0))]); col=mixc(N,L,gr,col,(.035,.030,.018))
    inv=N('ShaderNodeInvert'); L(chip,inv.inputs[1])
    p=surf(N,L,[col,rr,wh],.007,.7,False,[(h,.004,.6),(inv.outputs[0],.003,.8)]); p.inputs['Coat Weight'].default_value=.12; p.inputs['Coat Roughness'].default_value=.3; return snowcap(N,L,p.outputs[0],.62,.8)
VERM=material('vermilion',_verm)
def _stone(aid,size,dist=.03,tint=None,val=1,sat=.8,cap=True):
    def f(N,L):
        p=surf(N,L,pbr(N,L,aid,size,tint=tint,val=val,sat=sat),dist,1,True); return snowcap(N,L,p.outputs[0]) if cap else p.outputs[0]
    return f
def _lantern(N,L):
    """苔・雨だれ・地衣で古びた石"""
    a=pbr(N,L,'rock_boulder_dry',.9,val=.50,sat=.7); b=pbr(N,L,'mossy_rock',.7,val=.62,sat=.95); q=nz(N,L,2.6,10,.7); f=ramp(N,L,q.outputs[0],[(.44,(0,0,0)),(.60,(1,1,1))]); mp=[mixc(N,L,f,x,y) for x,y in zip(a,b)]
    c=N('ShaderNodeTexCoord'); m=N('ShaderNodeMapping'); m.inputs['Scale'].default_value=(9,9,.7); L(c.outputs['Object'],m.inputs[0]); st=N('ShaderNodeTexNoise'); st.inputs['Scale'].default_value=1.5; st.inputs['Detail'].default_value=6; L(m.outputs[0],st.inputs['Vector']); mp[0]=mixc(N,L,.8,mp[0],ramp(N,L,st.outputs[0],[(.38,(.35,.34,.31)),(.6,(1.1,1.1,1.1))]),'MULTIPLY')
    p=surf(N,L,mp,.028,1,True); return snowcap(N,L,p.outputs[0],.38,.62)
STONE=material('stone',_lantern); ROCK=material('rock',_stone('mossy_rock',1.3,.03,val=.8)); BLACK=material('black',_stone('rock_boulder_dry',.7,.012,(.09,.085,.085),.8))
def _glow(N,L):
    e=N('ShaderNodeEmission'); e.inputs[0].default_value=(1,.33,.065,1) if WIN else (1,.27,.035,1); e.inputs[1].default_value=1.15*2**(1-CFG['exp'])*dict(winter=.62,spring=1.0,summer=.55,autumn=1.0)[SE]; tc=N('ShaderNodeTexCoord'); sz=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sz.inputs[0]); mr=N('ShaderNodeMapRange'); L(sz.outputs[2],mr.inputs[0]); mr.inputs[1].default_value=1.43; mr.inputs[2].default_value=1.79
    cr=ramp(N,L,mr.outputs[0],[(0,(.75,.62,.45)),(.32,(1.5,1.6,1.9)),(.7,(.70,.58,.42)),(1,(.35,.25,.15))]); pn=nz(N,L,16,6,.7); cr=mixc(N,L,.35,cr,ramp(N,L,pn.outputs[0],[(.3,(.4,.4,.4)),(.7,(1.4,1.4,1.4))]),'MULTIPLY'); L(mixc(N,L,1.0,cr,tuple(e.inputs[0].default_value)[:3],'MULTIPLY'),e.inputs[0])   # 和紙越しの炎
    return e.outputs[0]
GLOW=material('glow',_glow)
def _plain(c,r=.8):
    def f(N,L):
        p=N('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r; return p.outputs[0]
    return f
NEEDLE=material('needle',_plain((.016,.036,.024) if WIN or SE=='summer' else (.035,.065,.028),.6)); BARK=material('bark',_stone('sakura_bark',.7,.03,val=.6,sat=.8)); ROPE=material('rope',_plain((.42,.31,.16))); PAPER=material('paper',_plain((.8,.8,.78)))
WAVE=[]
def _water(N,L):
    """浅瀬は底が透け、沖は暗く空を映す"""
    c=N('ShaderNodeTexCoord'); out=[]
    for sc,ds,st in ((.9,.03,.30),(5,.005,.30),(17,.0012,.35)):
        mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.55,1.5,1); L(c.outputs['Object'],mp.inputs[0])
        n=N('ShaderNodeTexNoise'); n.noise_dimensions='4D'; n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=3; L(mp.outputs[0],n.inputs['Vector']); WAVE.append((n.inputs['W'],.35 if sc<2 else .9)); out.append((n.outputs[0],ds,st))
    nm=bump(N,L,out); fr=N('ShaderNodeFresnel'); fr.inputs[0].default_value=1.33; L(nm,fr.inputs['Normal']); gl=N('ShaderNodeBsdfAnisotropic') if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.02; gl.inputs[0].default_value=(1,1,1,1); L(nm,gl.inputs['Normal'])
    at=N('ShaderNodeAttribute'); at.attribute_name='depth'; tr=N('ShaderNodeBsdfTransparent'); L(ramp(N,L,at.outputs['Fac'],[(0,(.95,.96,.95)),(.5,(.42,.52,.48)),(1,(.10,.17,.17))]),tr.inputs[0])
    dk=N('ShaderNodeBsdfDiffuse'); dk.inputs[0].default_value=(.004,.011,.014,1); b=N('ShaderNodeMixShader'); L(ramp(N,L,at.outputs['Fac'],[(.25,(0,0,0)),(1,(.96,)*3)]),b.inputs[0]); L(tr.outputs[0],b.inputs[1]); L(dk.outputs[0],b.inputs[2])
    m=N('ShaderNodeMixShader'); L(fr.outputs[0],m.inputs[0]); L(b.outputs[0],m.inputs[1]); L(gl.outputs[0],m.inputs[2]); return m.outputs[0]
WATER=material('water',_water)
def _mount(N,L):
    """崖の実写テクスチャを3つの縮尺で重ね、傾斜で雪/草紅葉を載せる"""
    a=pbr(N,L,'rock_face_03',46,sat=.35,val=.40); b=pbr(N,L,'marble_cliff_01',120,sat=.12,val=.30); q=nz(N,L,.02,5); f=ramp(N,L,q.outputs[0],[(.42,(0,0,0)),(.58,(1,1,1))]); col,ro,h=[mixc(N,L,f,x,y) for x,y in zip(a,b)]
    g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sp.inputs[0]); pz=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],pz.inputs[0])
    n1=nz(N,L,.11,10,.72)
    def cover(c0,c1,lo,hi,zk):   # 傾斜+ノイズ+標高
        u=N('ShaderNodeMath'); u.operation='MULTIPLY_ADD'; L(n1.outputs[0],u.inputs[0]); u.inputs[1].default_value=.42; L(sp.outputs[2],u.inputs[2]); w=N('ShaderNodeMath'); w.operation='MULTIPLY_ADD'; L(pz.outputs[2],w.inputs[0]); w.inputs[1].default_value=zk; L(u.outputs[0],w.inputs[2])
        m=N('ShaderNodeMapRange'); L(w.outputs[0],m.inputs[0]); m.inputs[1].default_value=lo; m.inputs[2].default_value=hi; return mixc(N,L,m.outputs[0],c0,c1)
    if SE!='winter': col=cover(col,dict(spring=(.075,.085,.045),summer=(.028,.055,.026),autumn=(.24,.095,.03))[SE],.74,.92,-.0008)
    lo=dict(winter=.55,spring=.92,summer=9,autumn=1.12)[SE]
    if lo<5: col=cover(col,(.84,.87,.92),lo,lo+.13,.0 if WIN else .0014)
    n2=nz(N,L,.045,14,.7); n3=nz(N,L,.35,6,.7); col=mixc(N,L,.75,col,ramp(N,L,n2.outputs[0],[(.36,(.45,.46,.50)),(.62,(1.25,1.2,1.15))]),'MULTIPLY'); p=surf(N,L,[col,ro,h],5.0,1,False,[(n2.outputs[0],14,.8),(n3.outputs[0],1.6,.8)]); p.inputs['Specular IOR Level'].default_value=.2; return p.outputs[0]
MOUNT=material('mount',_mount)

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
def height(x,y):
    w=2.2*(fbm(x*.16+3,y*.05,3)-.45)
    h=1.05-1.55*ss(1.5,11.2+w,y)
    bank=ss(6.2,13,np.abs(x)-1.5*(fbm(y*.12+9,x*0+4.,3)-.45)-.02*np.clip(y,0,60)); h=np.maximum(h,-.5+3.0*bank+.05*np.maximum(np.abs(x)-10,0))
    h=np.maximum(h,-.5+4*ss(68,84,y+5*fbm(x*.06,y*0+2.,3)))
    h=h+ss(-.25,.3,h)*(.38*(fbm(x*.55,y*.55,5)-.48)+.05*(fbm(x*2.6,y*2.6,3)-.45)+.022*(fbm(x*9,y*9,4)-.45))
    for sx,sy in (STEPS if WIN else []):   # 足跡
        dx=(x-sx)/.095; dy=(y-sy)/.19; r=np.sqrt(dx*dx+dy*dy); h=h-.17*(1-ss(.8,1.08,r+.18*(vn(x*17,y*17)-.5)))+.035*np.exp(-((r-1.3)/.2)**2)*(.4+1.2*vn(x*23,y*23))
    return h
def grid(xs,ys):
    X,Y=np.meshgrid(xs,ys); nx,ny=len(xs),len(ys); i=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)).ravel()
    return X,Y,np.stack([i,i+1,i+nx+1,i+nx],1)
X,Y,F=grid(np.linspace(-4.5,4.5,751),np.linspace(-3,13,1301)); mesh('shore',np.stack([X,Y,height(X,Y)],-1).reshape(-1,3),F,GROUND)
X,Y,F=grid(np.linspace(-90,90,601),np.linspace(-6,150,521)); H=height(X,Y); H=np.where((abs(X)<4.3)&(Y<12.7),H-.6,H); mesh('land',np.stack([X,Y,H],-1).reshape(-1,3),F,GROUND)
X,Y,F=grid(np.linspace(-60,60,601),np.concatenate([np.linspace(2,30,281),np.linspace(30.2,130,160)])); wo=mesh('water',np.stack([X,Y,0*X],-1).reshape(-1,3),F,WATER)
at=wo.data.attributes.new('depth','FLOAT','POINT'); at.data.foreach_set('value',np.clip(-height(X,Y)/.42,0,1).astype(np.float32).ravel())
from erosion import erode
mx_,my_=np.linspace(-470,470,880),np.linspace(228,860,592); X,Y,F=grid(mx_,my_); cp=f'{AS}/mountain.npy'
if os.path.exists(cp): Hm=np.load(cp)
else:
    wx=X+60*(fbm(X*.009+7,Y*.009,4)-.5); wy=Y+60*(fbm(X*.009,Y*.009+9,4)-.5)
    Hm=ss(215,660,Y)*(330*fbm(wx*.0042+2.3,wy*.0042+5,8,True)**1.55+55*np.exp(-((X-70)/170)**2))+16*ss(250,330,Y)*(fbm(X*.03,Y*.03,5)-.4)-6
    Hm=erode(Hm,1.07,90000,ero=.18,dep=.2,maxd=.25,cap=3.); np.save(cp,Hm)
cp2=f'{HERE}/mountain2.npy'
if os.path.exists(cp2): Hm=np.load(cp2)
else:
    from erosion import talus
    Hm=talus(Hm,1.07,49,700); dk=np.clip(Hm/60,0,1); Hm=Hm+dk*(13*(fbm(X*.045,Y*.045,6,True)-.62)+3.2*(fbm(X*.21,Y*.21,4,True)-.6)); Hm=talus(Hm,1.07,60,40); np.save(cp2,Hm)
mesh('mount',np.stack([X,Y,Hm],-1).reshape(-1,3),F,MOUNT)
def mheight(x,y): return float(Hm[int(np.clip((y-228)/632*591,0,591)),int(np.clip((x+470)/940*879,0,879))])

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
hz=lambda x,y: float(height(np.array(float(x)),np.array(float(y))))
GT=dict(winter=(1,1,1),spring=(1,1,1),summer=(.62,.80,.6),autumn=(1.25,.92,.55))[SE]

# ---------- shape helpers ----------
def lathe(prof,n=32,power=None,rot=0):
    v=[];f=[]
    for r,z in prof:
        for k in range(n):
            a=2*math.pi*k/n+rot; v.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(prof)-1):
        for k in range(n): f.append((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k))
    return np.array(v),np.array(f)
def add(name,parts,mat,loc=(0,0,0),bevel=0,smooth=True):
    v=[];f=[];o=0
    for a,b in parts: v.append(a); f.append(np.asarray(b)+o); o+=len(a)
    ob=mesh(name,np.concatenate(v),np.concatenate(f),mat,smooth); ob.hide_render=(mat==SNOW and not WIN); ob.location=loc
    if bevel: b=ob.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=3
    return ob
def beam(xs,zc,hw,hh,y=0,flare=0):
    """x方向に反りのある角材。zc: 中心高さ関数"""
    v=[];f=[]
    for x in xs:
        z=zc(x)
        for dy,dz in ((-1,-1),(1,-1),(1,1),(-1,1)): v.append((x+(flare*dz*np.sign(x) if abs(x)==abs(xs[0]) else 0),y+dy*hw,z+dz*hh))
    n=len(xs)
    for i in range(n-1):
        for k in range(4): f.append((i*4+k,(i+1)*4+k,(i+1)*4+(k+1)%4,i*4+(k+1)%4))
    f+=[(0,1,2,3),((n-1)*4+3,(n-1)*4+2,(n-1)*4+1,(n-1)*4)]
    return np.array(v,float),np.array(f)
def snowstrip(xs,top,hw,thick,seed):
    """梁の上に積もった丸い雪"""
    m=17; v=[];f=[]
    for x in xs:
        e=min(1,(xs[-1]-abs(x))/.18); e=math.sqrt(max(e,0.0))
        for j in range(m):
            t=-1+2*j/(m-1); wob=.75+.5*float(fbm(np.array(x*1.4+seed),np.array(t*.8+3.),4))
            ov=.05*float(fbm(np.array(x*3+seed),np.array(9.),3))
            v.append((x,t*(hw+ov),top(x)-.015-.05*abs(t)**8+thick*e*wob*(1-abs(t)**3.5)))
    n=len(xs)
    for i in range(n-1):
        for j in range(m-1): f.append((i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1))
    return np.array(v),np.array(f)

# ---------- torii (y=22, 水中) ----------
TY=22.; T=(0,TY,0); xs=np.linspace(-3.75,3.75,61); cur=lambda x:.30*(abs(x)/3.75)**2.6
pil=[]
for s in(-1,1):
    v,f=lathe([(.27,-.8),(.265,.6),(.25,3),(.235,5.35)],40); v[:,0]+=s*(2.28-.045*v[:,2]); pil.append((v,f))
add('pillars',pil,VERM,T)
nem=[]
for s in(-1,1):
    v,f=lathe([(.33,-.8),(.33,.62),(.30,.66),(.2,.66)],40); v[:,0]+=s*2.27; nem.append((v,f))
add('nemaki',nem,BLACK,T)
add('nuki',[beam(np.linspace(-2.85,2.85,21),lambda x:4.32,.10,.17),beam(np.array([-.16,.16]),lambda x:4.92,.07,.44)],VERM,T,.015,False)
add('shimaki',[beam(xs*.95,lambda x:5.46+cur(x),.19,.14,0,.05)],VERM,T,.015,False)
add('kasagi',[beam(xs,lambda x:5.74+cur(x),.29,.14,0,.08)],BLACK,T,.015,False)
add('snowtop',[snowstrip(np.linspace(-3.8,3.8,170),lambda x:5.88+cur(x),.33,.34,1),snowstrip(np.linspace(-2.85,2.85,120),lambda x:4.49,.11,.15,8)],SNOW,T)
# しめ縄と紙垂
rp=[]
for ph in range(3):
    n=260;k=8;v=[];f=[]
    for i in range(n):
        t=i/(n-1);x=-2.02+4.04*t;z=4.02-.42*(1-(2*t-1)**2);r=.045+.05*math.sin(math.pi*t);a=ph*2*math.pi/3+t*62
        for j in range(k): b=2*math.pi*j/k; v.append((x,-.32+r*.75*math.cos(a)+r*.8*math.cos(b),z+r*.75*math.sin(a)+r*.8*math.sin(b)))
    for i in range(n-1):
        for j in range(k): f.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
    rp.append((np.array(v),np.array(f)))
add('rope',rp,ROPE,T)
pp=[]
for x0 in(-1.2,-.4,.4,1.2):
    z=3.60+.42*(x0/2.02)**2-.07
    for i in range(4):
        a=x0+(.075 if i%2 else -.03)+.02*i; y=-.36-.02*i; pp.append((np.array([(a-.075,y,z-.17*i),(a+.075,y-.015,z-.17*i),(a+.075,y-.03,z-.17*i-.2),(a-.075,y-.01,z-.17*i-.2)]),np.array([(0,1,2,3)])))
add('shide',pp,PAPER,T,0,False)

# ---------- stone lanterns ----------
LAMPS=[]
def lantern(x,y,s,rot):
    z0=max(float(height(np.array(x),np.array(y))),-.25)-.08; q=math.pi/6
    body=[lathe([(0,0),(.40,0),(.40,.16),(.33,.24),(.2,.28),(0,.28)],6,rot=q),lathe([(.15,.26),(.135,.7),(.15,.72),(.15,.78),(.135,.8),(.145,1.2)],24),
          lathe([(0,1.18),(.18,1.18),(.35,1.32),(.35,1.42),(0,1.42)],6,rot=q),lathe([(0,1.80),(.29,1.80),(.29,1.86),(0,1.86)],6,rot=q),
          lathe([(0,1.86),(.52,1.88),(.54,1.95),(.36,2.04),(.2,2.16),(.1,2.24),(0,2.24)],6,rot=q),lathe([(.06,2.22),(.1,2.28),(.11,2.36),(.06,2.45),(0,2.52)],16)]
    for k in range(6):
        a=k*math.pi/3+q; v,f=lathe([(.045,1.40),(.045,1.82)],8); v[:,0]+=.24*math.cos(a); v[:,1]+=.24*math.sin(a); body.append((v,f))
    o=add('lantern',body,STONE,(x,y,z0),.01,False); o.scale=(s,)*3; o.rotation_euler=(rng.normal(0,.02),rng.normal(0,.02),rot)
    g=add('glow',[lathe([(0,1.43),(.185,1.43),(.185,1.79),(0,1.79)],6,rot=q)],GLOW,(x,y,z0),0,False); g.scale=(s,)*3; g.rotation_euler=(0,0,rot); g.visible_shadow=False
    v=[];f=[];nr,na=12,36
    for i in range(nr):
        r=i/(nr-1)
        for j in range(na):
            a=2*math.pi*j/na; hexr=.60*(1-.03*math.cos(6*a)**2)*(1+.08*(float(fbm(np.array(3+a),np.array(x+y),2))-.4))
            top=2.27-(2.27-1.985)*min(1,r*1.02)**.8; v.append((r*hexr*math.cos(a),r*hexr*math.sin(a),top+.15*max(1-r**4,0)**.6*(.8+.4*float(vn(np.array(r*3*math.cos(a)+x*5),np.array(r*3*math.sin(a)+y*3))))-.03*(r>.97)))
    for i in range(nr-1):
        for j in range(na): f.append((i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na))
    c=add('cap',[(np.array(v),np.array(f))],SNOW,(x,y,z0)); c.scale=(s,)*3; c.rotation_euler=(0,0,rot)
    l=bpy.data.lights.new('lamp','POINT'); l.color=(1,.42,.13); l.energy=CFG['lamp']; l.shadow_soft_size=.13; lo=bpy.data.objects.new('lamp',l); lo.location=(x,y,z0+1.6*s); COL.objects.link(lo); LAMPS.append((l,rng.random()*50))
for y,xo in((6.6,1.95),(10.4,2.15),(14.2,2.3),(18.0,2.42)):
    for s in(-1,1): lantern(s*xo+rng.normal(0,.04),y+rng.normal(0,.12),.92,rng.random())
for s in(-1,1): lantern(s*3.1,30,.95,.3)

# ---------- rocks ----------
def ico(sub):
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1); v=np.array([p.co for p in b.verts]); f=np.array([[q.index for q in p.verts] for p in b.faces]); b.free(); return v,f
IV,IF=ico(5)
RK=scans('rock_moss_set_01',(1,1,1) if not WIN else (.75,.78,.82),1,.9)+scans('boulder_01',(.8,.82,.8),.7,.8)
for i in range(64):   # 汀線に沿って岩を並べ、水際の直線を崩す
    s_=rng.choice([-1,1]); y=rng.uniform(5,27); x=s_*(rng.uniform(2.75,4.6) if y<12.5 else rng.uniform(3.9,7.5)+.03*y); sc=rng.uniform(.06,.22)*(1+.02*y); put(RK[rng.integers(len(RK))],x,y,max(hz(x,y),-.16)-.18*sc,sc,rng.random()*6.28,.12)
for i in range(70):
    x=rng.uniform(-2.6,2.6); y=10.6+rng.normal(0,.55); sc=rng.uniform(.02,.075); put(RK[rng.integers(len(RK))],x,y,max(hz(x,y),-.1)-.1*sc,sc,rng.random()*6.28,.15)

# ---------- conifers ----------
SV,SF=ico(2)
def tree(seed,hgt):
    r=np.random.default_rng(seed); base,tips,sn,sr=[],[],[],[]; tv=[];tf=[]
    nw=int(hgt*3.4)
    A=[];D=[];Ln=[]
    for i in range(nw):
        t=(i+r.random()*.6)/nw; z=hgt*(.07+.93*t); L=(1-t)**.85*hgt*.235*(.75+.4*r.random())+.12
        for k in range(r.integers(5,8)):
            a=r.random()*6.283; l=L*r.uniform(.65,1.12); droop=r.uniform(.28,.5)*(1-.6*t); m=max(5,int(l/.13))
            u=np.linspace(0.06,1,m); px=np.cos(a)*l*u; py=np.sin(a)*l*u; pz=z+l*(.12*u-droop*u*u*1.15)
            C=np.stack([px,py,pz],1); side=np.array([-math.sin(a),math.cos(a),0]); fw=np.array([math.cos(a),math.sin(a),-.35*droop*2])
            for sgn in(-1,1):
                tl=(.10+.34*l*.42*np.sin(np.pi*np.clip(u*.8+.12,0,1)))*r.uniform(.7,1.2,m)
                dv=sgn*side*.8+fw*.6; dv=dv/np.linalg.norm(dv); q=max(2,int(.42*l/.09))
                for w in np.linspace(.1,1,min(q,6)):
                    A.append(C+dv*(tl*w)[:,None]+np.array([0,0,-.10])*(w*w*tl[:,None]/.3)); D.append(np.repeat(dv[None],m,0))
            A.append(C); D.append(np.repeat(fw[None]/np.linalg.norm(fw),m,0))
            ns=max(2,int(l/.24)); us=np.linspace(.22,1.0,ns)
            sn.append(np.stack([np.cos(a)*l*us,np.sin(a)*l*us,z+l*(.12*us-droop*us*us*1.15)+.045],1)+r.normal(0,.03,(ns,3))); sr.append(np.stack([np.full(ns,.17+.04*l),(.09+.15*l*.42*np.sin(np.pi*np.clip(us*.8+.12,0,1)))*r.uniform(.8,1.3,ns),np.full(ns,.055)*r.uniform(.7,1.5,ns),np.full(ns,a)],1))
    A=np.concatenate(A);D=np.concatenate(D);n=4 if WIN else 7
    A=np.repeat(A,n,0)+r.normal(0,.018,(len(A)*n,3)); D=np.repeat(D,n,0)+r.normal(0,.62,(len(D)*n,3))*np.array([1,1,.7]); D/=np.linalg.norm(D,axis=1)[:,None]
    W=np.cross(D,r.normal(0,1,D.shape)); W/=np.linalg.norm(W,axis=1)[:,None]; ln=r.uniform(.09,.17,(len(A),1))
    V=np.stack([A-W*.008,A+W*.008,A+D*ln],1).reshape(-1,3); Fc=np.arange(len(V)).reshape(-1,3)
    P0=np.concatenate(sn);R=np.concatenate(sr)
    if not WIN: P0=P0[:1];R=R[:1]*.01
    M=len(P0); sv=np.repeat(SV[None],M,0)*(1+.22*r.normal(0,1,(M,len(SV),1)).clip(-1,1)*.6)
    q=sv*R[:,None,:3]; c,s=np.cos(R[:,3])[:,None],np.sin(R[:,3])[:,None]; q=np.stack([q[...,0]*c-q[...,1]*s,q[...,0]*s+q[...,1]*c,q[...,2]-.12*(sv[...,0]**2+sv[...,1]**2)*R[:,None,1]],-1)+P0[:,None]
    Fs=(SF[None]+np.arange(M)[:,None,None]*len(SV)).reshape(-1,3)
    tvv,tff=lathe([(.028*hgt**.95,-.6),(.02*hgt**.95,hgt*.2),(.012*hgt,hgt*.6),(.01,hgt)],12); tri=np.concatenate([tff[:,[0,1,2]],tff[:,[0,2,3]]])
    m=mesh('tree',np.concatenate([V,q.reshape(-1,3),tvv]),np.concatenate([Fc,Fs+len(V),tri+len(V)+M*len(SV)]),None,True,False)
    for x in(NEEDLE,SNOW,BARK): m.materials.append(x)
    m.polygons.foreach_set('material_index',np.concatenate([np.zeros(len(Fc)),np.ones(len(Fs)),np.full(len(tri),2)]).astype(np.int32)); return m
def broad(seed,hgt,lean,nl,ls):
    """枝分かれする広葉樹(桜/楓)。骨格は四季で共通、葉だけ変わる"""
    r=np.random.default_rng(seed); tv,tf,tips=[],[],[]; cnt=[0]
    def limb(p,d,l,rad,dep):
        m=6; pts=[p]; q=p.copy(); dd=d.copy()
        for i in range(m-1):
            dd=dd+r.normal(0,.13,3)+np.array([0,0,.05 if dep<3 else -.03]); dd/=np.linalg.norm(dd); q=q+dd*l/(m-1); pts.append(q)
        k=max(5,12-2*dep); a=np.cross(dd,[.3,.5,.8]); a/=np.linalg.norm(a); b=np.cross(dd,a); th=np.arange(k)*2*np.pi/k
        ring=np.cos(th)[:,None]*a+np.sin(th)[:,None]*b; o=cnt[0]
        for i,pt in enumerate(pts): tv.append(pt+ring*rad*(1-.38*i/(m-1))*(1.35 if dep==0 and i==0 else 1))
        for i in range(m-1):
            for j in range(k): u=(o+i*k+j,o+i*k+(j+1)%k,o+(i+1)*k+(j+1)%k,o+(i+1)*k+j); tf.append(u[:3]); tf.append((u[0],u[2],u[3]))
        cnt[0]+=m*k
        if dep>=3: tips.extend(pts[1:])
        if dep==5: return
        for c in range(r.integers(2,4) if dep else 4):
            st=pts[-1] if c<2 else pts[r.integers(2,m-1)]
            nd=dd+r.normal(0,.62,3)*np.array([1,1,.55])+np.array([lean*.12,-.03,.04]); nd/=np.linalg.norm(nd); limb(st,nd,l*r.uniform(.66,.86),rad*.60,dep+1)
    limb(np.array([0,0,-.3]),np.array([lean*.28,-.05,1.]),hgt*.30,hgt*.026,0)
    T=np.array(tips); V=np.concatenate(tv); Fc=np.array(tf); nb=len(Fc)
    if not WIN:
        nc=nl//(16 if SE=='spring' else 9); C0=T[r.integers(0,len(T),nc)]+r.normal(0,.15*hgt/8,(nc,3)); c=C0[r.integers(0,nc,nl)]+r.normal(0,1,(nl,3))*(np.array([.055,.055,.05]) if SE=='spring' else np.array([.11,.11,.035]))*(1 if ls<.06 else 1.9)
        a=r.normal(0,1,(nl,3)); a[:,2]*=(1 if SE=='spring' else .35); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,r.normal(0,1,(nl,3))); b/=np.linalg.norm(b,axis=1)[:,None]; z=(ls*r.uniform(.7,1.3,nl))[:,None]
        if SE=='autumn' : sh=[(0,-.8),(.9,-.2),(.32,.1),(.6,.8),(0,1.15),(-.6,.8),(-.32,.1),(-.9,-.2)]; tr=[(0,1,2),(0,2,6),(0,6,7),(2,3,4),(2,4,6),(6,4,5)]
        else: sh=[(0,-1),(.40,-.45),(.50,.12),(.27,.66),(0,1.15),(-.27,.66),(-.50,.12),(-.40,-.45),(0,0)]; tr=[(8,k,(k+1)%8) for k in range(8)]
        if ls>.05 and SE!='autumn': sh=[(0,-1),(.6,0),(0,1),(-.6,0)]; tr=[(0,1,2),(0,2,3)]   # 遠景用は軽い形
        elif SE=='spring': sh=[(0,-1),(.72,-.2),(.45,.85),(-.45,.85),(-.72,-.2)]; tr=[(0,1,2),(0,2,3),(0,3,4)]
        nn=np.cross(a,b); Q=np.stack([c+a*z*u+b*z*v+nn*z*(.45*abs(u)-.10*v*v) for u,v in sh],1).reshape(-1,3); Lf=(np.array(tr)[None]+np.arange(nl)[:,None,None]*len(sh)).reshape(-1,3)+len(V); V=np.concatenate([V,Q]); Fc=np.concatenate([Fc,Lf])
    m=mesh('broad',V,Fc,None,True,False); m.materials.append(BARK); m.materials.append(LEAF); mi=np.ones(len(Fc),np.int32); mi[:nb]=0; m.polygons.foreach_set('material_index',mi); return m
NL=dict(spring=260000,summer=250000).get(SE,210000)
HERO=[broad(5,8.6,.35,NL,.024 if SE=='spring' else .036),broad(9,9.0,-.35,NL,.024 if SE=='spring' else .036)]; BROAD=[broad(21+i,8.5,0,36000,.066) for i in range(3)]
for m_,x,y in((HERO[0],-6.5,13.6),(HERO[1],7.4,14.4)):
    o=bpy.data.objects.new('hero',m_); o.location=(x,y,float(height(np.array(x),np.array(y)))-.1); COL.objects.link(o)
TREES=(lambda q:[q[0],q[1],q[2],q[0],q[1]])(scans('fir_sapling_medium',dict(winter=(.62,.72,.70),spring=(.85,.95,.8),summer=(.6,.75,.65),autumn=(.85,.85,.65))[SE],.9,.85,.25))
pos=[(-7.6,18.5,1.1),(7.9,20,1.2),(-8.4,25,1.2),(8.8,28,1.15)]
for i in range(620):
    y=rng.uniform(16,128); x=rng.uniform(-48,48)
    if height(np.array(x),np.array(y))<.45 or (abs(x)<8.5+.03*y and y<72): continue
    if any((x-a)**2+(y-b)**2<4.5 for a,b,_ in pos): continue
    pos.append((x,y,rng.uniform(.8,1.75)))
for x,y,s in pos:
    o=bpy.data.objects.new('t',(lambda k,q:BROAD[k%3] if q<.5 and y>20 else TREES[k])(rng.integers(5),rng.random())); o.location=(x,y,float(height(np.array(x),np.array(y)))-.1); o.scale=(s,s,s*rng.uniform(.95,1.15)); o.rotation_euler=(rng.normal(0,.02),rng.normal(0,.02),rng.random()*6.28); COL.objects.link(o)

for i in range(2600):   # 山裾の針葉樹林(縮尺の手がかり)
    x=rng.uniform(-260,260); y=rng.uniform(232,520); z=mheight(x,y)
    if z<95 and z<30+90*rng.random()**2: put(BROAD[rng.integers(3)] if rng.random()<.35 and not WIN else TREES[rng.integers(5)],x,y,z-.4,rng.uniform(1.0,2.0),rng.random()*6.28)
# ---------- 飛び石・草・落ち花/落ち葉 ----------
maple=np.array([(math.sin(a)*q,math.cos(a)*q,0) for a,q in zip(np.linspace(0,2*math.pi,15)[:-1],[1.1,.42,.95,.38,.8,.3,.55,.22,.55,.3,.8,.38,.95,.42])]); mapF=np.array([(14,k,(k+1)%14) for k in range(14)]); maple=np.vstack([maple,[(0,0,.08)]])
petal=np.array([(0,-1,.0),(.6,-.1,.12),(.42,.75,.2),(0,.6,.1),(-.42,.75,.2),(-.6,-.1,.12)]); petF=np.array([(0,1,2),(0,2,3),(0,3,4),(0,4,5)])
PV,PF,PS=(maple,mapF,.062) if SE=='autumn' else (petal,petF,.026)
def rot(ax,ay,az):
    ca,sa,cb,sb,cc,sc=np.cos(ax),np.sin(ax),np.cos(ay),np.sin(ay),np.cos(az),np.sin(az)
    return np.stack([np.stack([cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],-1),np.stack([sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],-1),np.stack([-sb,cb*sa,cb*ca],-1)],-2)
def place(p,R3,sz,V=None): return (np.einsum('nij,kj->nki',R3,PV if V is None else V)*sz[:,None,None]+p[:,None]).reshape(-1,3)
def faces(n,F=None,k=None): return ((PF if F is None else F)[None]+np.arange(n)[:,None,None]*(k or len(PV))).reshape(-1,3)
if not WIN:
    for sx,sy in STEPS:
        off=rng.random(3)*40; d=np.array([noise.fractal(Vector(p*1.2+off),1,2,4) for p in IV]); q=IV*(1+.22*d[:,None])*np.array([.33,.25,.075]); q[:,2]=np.minimum(q[:,2],.05); h0=float(height(np.array(sx),np.array(sy)))
        if h0>-.1: mesh('step',q+np.array([sx*1.3,sy,h0+.015]),IF,STONE)
    n=240000; gx=np.concatenate([rng.uniform(-4.6,4.6,n*2//3),rng.choice([-1,1],n//3)*rng.uniform(4,13,n//3)]); gy=np.concatenate([-1.8+13*rng.random(n*2//3)**1.25,rng.uniform(1,34,n//3)]); gz=height(gx,gy); den=fbm(gx*.9,gy*.9,4)
    k=(gz>.03)&((np.abs(gx+.2)>.30+.5*den)|(rng.random(n)<.10))&(rng.random(n)<np.clip((den-.24)*4,.12,1)); gx,gy,gz,den=gx[k],gy[k],gz[k],den[k]; n=len(gx)
    hh=rng.uniform(.05,.13,n)*(.5+1.4*den)*(1.5 if SE=='summer' else 1)*(1+.9*(np.abs(gx)>4)); a=rng.random(n)*6.28; ln=hh*rng.uniform(.1,.8,n); sx_,sy_=np.cos(a),np.sin(a); wd=rng.uniform(.002,.0042,n)*(1+.8*(np.abs(gx)>4))
    B0=np.stack([gx,gy,gz-.01],1); side=np.stack([-sy_,sx_,0*a],1)*wd[:,None]; mid=B0+np.stack([sx_*ln*.3,sy_*ln*.3,hh*.6],1); tip=B0+np.stack([sx_*ln,sy_*ln,hh],1)
    mesh('grass',np.stack([B0-side,B0+side,mid+side*.8,mid-side*.8,tip],1).reshape(-1,3),(np.array([(0,1,2),(0,2,3),(3,2,4)])[None]+np.arange(n)[:,None,None]*5).reshape(-1,3),GRASS,False)
    GR=scans('grass_medium_01',GT,1,.95,.35,False,['large','mid','tall'])+scans('grass_medium_02',GT,1,.95,.35,False); FE=scans('fern_02',GT,1,.9,.35,False)
    for i in range(5200):
        near=rng.random()<.62; x=rng.uniform(-4.4,4.4) if near else rng.choice([-1,1])*rng.uniform(4,12); y=-1.6+12.6*rng.random()**1.3 if near else rng.uniform(1,34); z=hz(x,y)
        if z<.03 or (abs(x+.2)<.42 and rng.random()<.93) or float(fbm(np.array(x*.9),np.array(y*.9),4))<.40+.12*rng.random(): continue
        put(GR[rng.integers(len(GR))],x,y,z-.012,rng.uniform(.6,1.25)*(1 if near else 1.5),rng.random()*6.28,.08)
    for i in range(5600):   # 岸と対岸の草むら
        far=rng.random()<.35; x=rng.uniform(-34,34) if far else rng.choice([-1,1])*rng.uniform(4.5,17); y=rng.uniform(64,96) if far else rng.uniform(4,66); z=hz(x,y)
        if z>.04: put(GR[rng.integers(len(GR))],x,y,z-.03,rng.uniform(2.0,3.6)*(1.6 if far else 1),rng.random()*6.28,.1)
    for i in range(420):
        s_=rng.choice([-1,1]); y=rng.uniform(1.5,34); x=s_*rng.uniform(1.5 if y<9 else 5.0,5 if y<9 else 12); z=hz(x,y)
        if z>.06: put(FE[rng.integers(len(FE))],x,y,z-.02,rng.uniform(.45,.95),rng.random()*6.28,.1)
    if SE!='summer':
        n=26000 if SE=='spring' else 15000; qx=rng.uniform(-6.5,6.5,n)*1.0; qy=-1.5+24*rng.random(n)**1.2; keep=(height(qx,qy)>.02)|(rng.random(n)<np.clip(.02+1.5*(fbm(qx*.5,qy*.35,4)-.42),0,.8)); qx,qy=qx[keep],qy[keep]; n=len(qx); hz=height(qx,qy); wet=hz<.02
        P3=np.stack([qx,qy,np.where(wet,.006,hz+rng.uniform(.012,.05,n))],1); tl=np.where(wet,.03,.45); mesh('fallen',place(P3,rot(rng.normal(0,1,n)*tl,rng.normal(0,1,n)*tl,rng.random(n)*6.28),PS*rng.uniform(.7,1.2,n)),faces(n),LEAF)

# ---------- 空中の粒子: 雪 / 花びら / 蛍 / 紅葉 ----------
def _flake(N,L):
    d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.9,.93,1,1); t=N('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(.9,.93,1,1); m=N('ShaderNodeMixShader'); L(d.outputs[0],m.inputs[1]); L(t.outputs[0],m.inputs[2]); return m.outputs[0]
def _fly(N,L):
    e=N('ShaderNodeEmission'); e.inputs[0].default_value=(.50,1,.05,1); e.inputs[1].default_value=2.2; return e.outputs[0]
KV,KF=ico(1); NFk=dict(winter=17000,spring=2600,summer=260,autumn=720)[SE]
depth=.6+44*rng.random(NFk)**.62; fx=(rng.random(NFk)-.5)*(depth*.72+1.2); box=depth*1.25+2.5; fz=rng.random(NFk)*box; ph=rng.random(NFk)*6.28; ph2=rng.random(NFk)*6.28
if WIN:
    fr=rng.uniform(.006,.0135,NFk); sp=rng.uniform(.75,1.35,NFk)
    def flakes(t):
        z=(fz-sp*t)%box-box*.42+2.2; x=fx+.22*t+.10*np.sin(ph+1.6*t); y=-2.2+depth+.06*np.cos(ph*2+1.3*t)
        st=np.array([1.,1.,2.0]); v=KV[None]*fr[:,None,None]*st; v[...,0]-=v[...,2]*.28; return (v+np.stack([x,y,z],1)[:,None]).reshape(-1,3).astype(np.float32)
    FO=mesh('flakes',flakes(0),(KF[None]+np.arange(NFk)[:,None,None]*len(KV)).reshape(-1,3),material('flake',_flake))
elif SE=='summer':
    fy=rng.uniform(5.5,30,NFk); fxx=rng.normal(0,1,NFk)*(1.6+.12*fy); fzz=.25+2.6*rng.random(NFk)**1.6
    def flakes(t):
        x=fxx+.35*np.sin(ph+.55*t)+.12*np.sin(ph2+1.7*t); y=fy+.3*np.cos(ph2+.5*t); z=np.maximum(fzz+.22*np.sin(ph2*2+.7*t),np.maximum(height(x,y),0)+.08)
        pulse=np.clip(.5+.75*np.sin(ph*3+2.1*t),.03,1)**1.5; rad=(.009+.0005*fy)*pulse; return (KV[None]*rad[:,None,None]+np.stack([x,y,z],1)[:,None]).reshape(-1,3).astype(np.float32)
    FO=mesh('flakes',flakes(0),(KF[None]+np.arange(NFk)[:,None,None]*len(KV)).reshape(-1,3),material('fly',_fly))
else:
    sp=rng.uniform(.45,.85,NFk)*(1 if SE=='spring' else 1.15); w1,w2=rng.uniform(1.2,3.4,(2,NFk)); sz=PS*rng.uniform(.75,1.15,NFk)
    def flakes(t):
        z=(fz-sp*t)%box-box*.42+2.2; x=fx+.38*t+.22*np.sin(ph+1.5*t); y=-2.2+depth+.18*np.cos(ph2+1.2*t)
        return place(np.stack([x,y,z],1),rot(ph+w1*t,ph2+w2*t,ph+.8*t),sz).astype(np.float32)
    FO=mesh('flakes',flakes(0),faces(NFk),LEAF)

# ---------- world / light ----------
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
c=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'],s.inputs[0])
HD,HTINT,HK=dict(winter=('snow_field_puresky',(.42,.72,1.25),1.0),spring=('evening_road_01_puresky',(1.12,.98,1.02),1.0),summer=('qwantani_night_puresky',(.42,.80,1.35),1.3),autumn=('belfast_sunset_puresky',(1.12,.92,.86),1.0))[SE]
im=bpy.data.images.load(f'{AS}/hdri/{HD}.hdr'); iw,ih=im.size; px=np.empty(iw*ih*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(ih,iw,4)
lum=px[...,:3].mean(-1); up=lum[ih//2:]; med=float(np.median(up)); tgt=float(np.mean(CFG['sky'][1]))*HK
az=math.radians(CFG['sunrot'][1])+(0 if CFG['sunrot'][0]<0 else math.pi); sx_,sy_=-math.sin(az),math.cos(az)
if WIN or SE=='summer': sx_,sy_=.45,.9     # 明るい側(天の川/雲の切れ間)を正面右へ
ut=(math.atan2(sy_,-sx_)/(2*math.pi)+.5)%1; us=np.argmax(np.convolve(np.tile(up[:ih//4].mean(0),3),np.ones(161)/161,'same')[iw:2*iw]); px=np.roll(px,int((ut+dict(autumn=.10).get(SE,0))*iw-us),1)
px[...,:3]=np.minimum(px[...,:3]*(tgt/med),tgt*(3.2 if SE=='summer' else 14))   # 太陽の光芒はクリップし、影はSUNライトに任せる
im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
ev=N('ShaderNodeTexEnvironment'); ev.image=im; L(c.outputs['Generated'],ev.inputs[0]); hs=N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=dict(winter=.6,summer=.5).get(SE,1.15); L(ev.outputs[0],hs.inputs['Color'])
sky=mixc(N,L,1.0,hs.outputs[0],HTINT,'MULTIPLY'); hf=N('ShaderNodeMapRange'); L(s.outputs[2],hf.inputs[0]); hf.inputs[1].default_value=0; hf.inputs[2].default_value=.30; sky=mixc(N,L,hf.outputs[0],FOG,sky)
b=N('ShaderNodeBackground'); L(sky,b.inputs[0]); b.inputs[1].default_value=1.0; o=N('ShaderNodeOutputWorld'); L(b.outputs[0],o.inputs[0])
l=bpy.data.lights.new('moon','SUN'); l.energy=CFG['sun']; l.angle=CFG['ang']; l.color=CFG['suncol']; lo=bpy.data.objects.new('moon',l); lo.rotation_euler=(math.radians(CFG['sunrot'][0]),0,math.radians(CFG['sunrot'][1])); COL.objects.link(lo)
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); COL.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=34; cd.clip_end=3000; cd.dof.use_dof=True; cd.dof.aperture_fstop=1.8

def cull(v,p):
    """カメラ直前の粒子は1点に縮めて消す(巨大な塊を防ぐ)"""
    k=len(v)//NFk; q=v.reshape(NFk,k,3); c=q.mean(1,keepdims=True); d=np.linalg.norm(c-np.array(p,np.float32),axis=2,keepdims=True); near=dict(summer=4.2).get(SE,1.5); return (c+(q-c)*np.clip((d-near*.6)/(near*.4),0,1)).astype(np.float32)
for m_ in bpy.data.materials: m_.cycles.emission_sampling='NONE'   # 霧の発光が全ポリゴンを光源にしてしまうのを防ぐ(照らす役はLAMPS)。葉の多い場面で数倍速い
def setframe(i):
    t=i/FPS; u=i/NF; cy=CAMY(i)
    p=Vector((.30*(1-u)**1.5 if u<1 else 0,cy,2.15-.30*float(ss(.25,1.,np.array(u)))+.012*math.sin(2*math.pi*t/1.75))); tgt=Vector((0,TY,3.55-.05*u)); cam.location=p; cam.rotation_euler=(tgt-p).to_track_quat('-Z','Y').to_euler(); cd.dof.focus_distance=(tgt-p).length-1
    FO.data.vertices.foreach_set('co',cull(flakes(t+3),p).ravel()); FO.data.update()
    for l,h in LAMPS: l.energy=CFG['lamp']*(1+.10*math.sin(7*t+h)+.06*math.sin(17.3*t+h*2))
    for sock,k in WAVE: sock.default_value=t*k
R=S.render; R.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.use_adaptive_sampling=True; C.adaptive_threshold=.02
C.max_bounces=5; C.transparent_max_bounces=10; C.diffuse_bounces=2; C.glossy_bounces=2; C.sample_clamp_indirect=3; C.caustics_reflective=False; C.caustics_refractive=False
R.use_persistent_data=True; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=CFG['exp']
out,W_,H_,spp,a,z,st=sys.argv[2],*map(int,sys.argv[3:9]); R.resolution_x,R.resolution_y,C.samples=W_,H_,spp; R.image_settings.file_format='PNG'
C.adaptive_threshold=.06 if spp<40 else .02
for i in range(a,z,st):
    R.filepath=os.path.abspath(f'{out}/{SE}_{i+100:04d}.png')
    if os.path.exists(R.filepath): continue
    import time; t0=time.time(); setframe(i); t1=time.time(); C.seed=i+1000; bpy.ops.render.render(write_still=True); print(f'FRAME {i} set {t1-t0:.1f}s render {time.time()-t1:.1f}s',flush=True)
