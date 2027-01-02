"""雪の鳥居。水面の中だけ別の季節 — 1つの季節について、合成用の絵を1枚ずつ描く
四季の鳥居(works/four-seasons-torii)の seasons.py を読み込み、水辺とカメラだけを変えて使う。

usage: python mirror.py base|reflect 季節 出力先 幅 高さ サンプル 開始 終了 間隔
  base     その季節の景色。水面の反射だけを消し、水の範囲を別に書き出す
  reflect  その季節が水面に映った反射だけ
できた2つを combine.py で足す。環境変数 TORII で seasons.py のフォルダを変えられる。"""
import sys,os,math,time
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.abspath(os.environ.get('TORII',HERE+'/../../four-seasons-torii/scripts'))
MODE,SEASON,OUT=sys.argv[1:4]; W,H,SPP,A0,A1,AS_=map(int,sys.argv[4:10])
assert MODE in('base','reflect')
CAMY0,CAMZ,LENS,HORIZON,GATE=4.6,.62,24.,.40,27.      # 位置は reflection_check.py で決めた
def rep(s,a,b):
    assert s.count(a)==1,('seasons.py の書き方が変わった',a); return s.replace(a,b)
src=open(SRC+'/seasons.py').read()
src=rep(src,'TY=22.;',f'TY={GATE};')                                  # 鳥居を離し、反射を強くする
src=rep(src,'1.55*ss(1.5,11.2+w,y)','1.55*ss(-1.3,9.5+.5*w,y)')          # 岸を手前へ寄せ、低いカメラを水際に置く
src=rep(src,'(STEPS if WIN else [])','[]')                               # 手前の足跡は穴に見えるので消す
src=rep(src,'((.9,.03,.30),(5,.005,.30),(17,.0012,.35))','((.9,.03,.07),(5,.005,.07),(17,.0012,.10))')   # 波を静める
src=rep(src,"M('MULTIPLY',low,lf),0.75)","M('MULTIPLY',low,lf),0.30)")   # 水面の霧を薄く
src=rep(src,"(HERO[1],7.4,14.4))","(HERO[1],7.4,14.4),(HERO[1],-7.6,24.5),(HERO[0],7.9,25.5))")    # 鳥居の横の木(冬は裸木、春は桜)
src=rep(src,'fr=rng.uniform(.006,.0135,NFk)','fr=rng.uniform(.006,.0135,NFk)*(1+1.0*(depth>16))')   # 遠い雪だけ大きめに(近くを大きくすると米粒に見える)
src=rep(src,'dict(summer=4.2).get(SE,1.5)','dict(summer=4.2).get(SE,6.)')                                  # 6mより近い雪は消す
src=rep(src,'spring=[(.80,.42,.52),(.90,.62,.70),(.95,.80,.84)]','spring=[(.90,.60,.68),(.95,.77,.82),(.97,.90,.92)]')   # 桜は淡い色。濃いと、ただのピンクの木に見える
sys.argv=['seasons.py',SEASON,OUT,str(W),str(H),str(SPP),'0','0','1']
G={'__file__':SRC+'/seasons.py','__name__':'seasons'}; exec(compile(src,SRC+'/seasons.py','exec'),G)
bpy,S,R,C,cam,cd,np=(G[k] for k in('bpy','S','R','C','cam','cd','np'))
from mathutils import Vector
# ---------- 手前の水際: 飛び石を消し、小さな岩と草を足す(両方の季節で同じ位置) ----------
for o in S.objects:
    if o.name.startswith('step'): o.hide_render=True                     # 春だけにあり、水面が石の中を映して黒い塊になる
rr=np.random.default_rng(12); put=G['put']; hz=lambda x,y: float(G['height'](np.array(float(x)),np.array(float(y))))   # seasons.py の hz は後で配列に上書きされる
for x,y,sc in((-.60,5.95,.17),(-.44,6.12,.09),(-.78,6.35,.13),(-.33,5.98,.05),(.55,6.30,.10),(.68,6.15,.15),(.43,6.16,.05),(.80,6.6,.10),(.12,6.1,.035)):
    put(G['RK'][rr.integers(len(G['RK']))],x,y,max(hz(x,y),-.10)-.12*sc,sc,rr.random()*6.28,.12)
GR_=G['scans']('grass_medium_01',(1.5,1.15,.75) if G['WIN'] else (1,1,1),.55 if G['WIN'] else 1,.8,.3,False)
for x,y,sc in((-.62,5.72,.55),(-.52,5.80,.42),(-.74,5.95,.6),(.66,5.90,.5),(.76,6.02,.6),(.58,6.02,.35)): put(GR_[rr.integers(len(GR_))],x,y,hz(x,y)-.03,sc,rr.random()*6.28,.1)
# ---------- 左右から水の上へ伸びる枝(形は全季節で同じ。春だけ花が付く) ----------
def bough(root,aim,seed):
    r=np.random.default_rng(seed); V,F,tips=[],[],[]; n=[0]
    def limb(p,d,l,rad,dep):
        m=7; k=max(5,9-dep); pts=[p]; q,dd=p.copy(),d/np.linalg.norm(d)
        for _ in range(m-1):
            dd=dd+r.normal(0,.13,3)+np.array([0,0,-.035*dep]); dd/=np.linalg.norm(dd); q=q+dd*l/(m-1); pts.append(q)
        u=np.cross(dd,[.3,.5,.8]); u/=np.linalg.norm(u); w=np.cross(dd,u); th=np.arange(k)*2*np.pi/k; ring=np.cos(th)[:,None]*u+np.sin(th)[:,None]*w
        for j,q in enumerate(pts): V.append(q+ring*rad*(1-.55*j/(m-1)))
        for j in range(m-1):
            for e in range(k): F.append((n[0]+j*k+e,n[0]+j*k+(e+1)%k,n[0]+(j+1)*k+(e+1)%k,n[0]+(j+1)*k+e))
        n[0]+=m*k
        if dep>=2: tips.extend(pts[2:])
        if dep<4:
            for c in range(3 if dep<2 else 2):
                nd=dd+r.normal(0,.50,3); limb(pts[-1] if c==0 else pts[r.integers(2,m-1)],nd,l*r.uniform(.58,.80),rad*.55,dep+1)
    limb(np.array(root,float),np.array(aim,float),1.7,.055,0); return np.concatenate(V),np.array(F),np.array(tips)
def blossoms(tips,seed,num=1500):
    """5枚の花びら(先に切れ込み)の花。中心ほど濃い"""
    r=np.random.default_rng(seed); c=tips[r.integers(0,len(tips),num//5)]; c=np.repeat(c,5,0)+r.normal(0,.045,(num//5*5,3)); n=len(c)
    P=[(0,.10,.0,0),(-.42,.62,.16,.6),(-.24,1.0,.22,1),(0,.86,.20,1),(.24,1.0,.22,1),(.42,.62,.16,.6)]; v,f,t=[],[],[]
    for k in range(5):
        a=2*math.pi*k/5; o=len(v)
        for x,y,z,q in P: v.append((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z)); t.append(q)
        f+=[(o,o+1,o+2),(o,o+2,o+3),(o,o+3,o+4),(o,o+4,o+5)]
    v,f,t=np.array(v),np.array(f),np.array(t); R3=G['rot'](r.normal(0,1.1,n),r.normal(0,1.1,n),r.random(n)*6.28); sz=r.uniform(.026,.036,n)
    Q=(np.einsum('nij,kj->nki',R3,v)*sz[:,None,None]+c[:,None]).reshape(-1,3); return Q,(f[None]+np.arange(n)[:,None,None]*len(v)).reshape(-1,3),np.tile(t,n)
def _petal(N,L):
    a=N('ShaderNodeAttribute'); a.attribute_name='edge'; c=G['ramp'](N,L,a.outputs['Fac'],[(0,(.72,.16,.28)),(.45,(.95,.68,.76)),(1,(.98,.90,.93))])
    d=N('ShaderNodeBsdfDiffuse'); t=N('ShaderNodeBsdfTranslucent'); m=N('ShaderNodeMixShader'); L(c,d.inputs[0]); L(c,t.inputs[0]); m.inputs[0].default_value=.55; L(d.outputs[0],m.inputs[1]); L(t.outputs[0],m.inputs[2]); return m.outputs[0]
if SEASON=='spring': PETAL=G['material']('petal',_petal)
for sd,root,aim in((31,(-4.3,12.6,2.9),(1,-.05,.16)),(44,(4.5,12.9,3.1),(-1,-.08,.14)),(52,(-4.4,14.5,3.9),(1,-.1,.05)),(63,(4.6,15.0,4.0),(-1,-.1,.05))):
    v,f,tips=bough(root,aim,sd); G['mesh']('bough',v,f,G['BARK'])
    if SEASON=='spring':
        v,f,q=blossoms(tips,sd,3600); o=G['mesh']('blossom',v,f,PETAL,False); at=o.data.attributes.new('edge','FLOAT','POINT'); at.data.foreach_set('value',q.astype(np.float32))
if SEASON=='spring':                                                       # 水面は花の影の側を映すので、手前の下から淡く照らす(影ありだと地面に遮られて届かない)
    fl=bpy.data.lights.new('fill','SUN'); fl.energy=3.0; fl.color=(1,.90,.92); fl.use_shadow=False; fo=bpy.data.objects.new('fill',fl); fo.rotation_euler=(math.radians(112),0,0); S.collection.objects.link(fo)
    only=bpy.data.collections.new('flowers_only'); fo.light_linking.receiver_collection=only                          # 石や鳥居まで白く飛ばさない
    for o in S.objects:
        if o.type=='MESH' and (o.data in G['HERO'] or o.data in G['BROAD'] or o.name.startswith('blossom')): only.objects.link(o)
# ---------- 波紋(水面の傾きに足す。base と reflect で同じ形) ----------
wt=G['WATER'].node_tree; _n,_l=wt.nodes.new,wt.links.new; RIP=(.06,6.45); RIP2=(-.05,7.09)
def mth(op,a,b=None):
    n=_n('ShaderNodeMath'); n.operation=op
    for k,x in enumerate((a,b)):
        if x is None: continue
        if isinstance(x,(int,float)): n.inputs[k].default_value=x
        else: _l(x,n.inputs[k])
    return n.outputs[0]
ge=_n('ShaderNodeNewGeometry'); sx=_n('ShaderNodeSeparateXYZ'); _l(ge.outputs['Position'],sx.inputs[0])
CX,CY=(_n('ShaderNodeValue') for _ in 'xy'); dist=mth('SQRT',mth('ADD',mth('POWER',mth('SUBTRACT',sx.outputs[0],CX.outputs[0]),2.),mth('POWER',mth('SUBTRACT',sx.outputs[1],CY.outputs[0]),2.)))
RT=_n('ShaderNodeValue'); RA=_n('ShaderNodeValue'); off=mth('SUBTRACT',dist,RT.outputs[0])                          # RT=輪の半径(m) RA=高さ
env=mth('EXPONENT',mth('MULTIPLY',mth('POWER',mth('ABSOLUTE',mth('DIVIDE',off,.13)),2.),-1.)); wav=mth('MULTIPLY',mth('MULTIPLY',mth('COSINE',mth('MULTIPLY',off,2*math.pi/.095)),env),RA.outputs[0])
bp=_n('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; _l(wav,bp.inputs['Height'])
old=[l for l in wt.links if l.to_socket.name=='Normal' and l.to_node.type in('FRESNEL','BSDF_GLOSSY','BSDF_ANISOTROPIC')]; _l(old[0].from_socket,bp.inputs['Normal'])
for q in [l.to_socket for l in old]: _l(bp.outputs[0],q)
DROPS=((2.0,RIP),(7.85,RIP2))      # 雪(水面の中では花びら)が水面に着く時刻(秒)と場所。2粒目の波紋は assemble.py が画面全体へ広げ、冒頭へ戻す
# ---------- 落ちてくる1粒。現実では雪、反射の中では花びら。水面で出会う ----------
def lit(name,col,power,grad=None):
    def f(N,L):
        if grad: g=N('ShaderNodeAttribute'); g.attribute_name='len'; r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*grad[0],1); r.color_ramp.elements[1].color=(*grad[1],1); L(g.outputs['Fac'],r.inputs[0])
        d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*col,1); e=N('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=power; a=N('ShaderNodeAddShader'); L(d.outputs[0],a.inputs[0]); L(e.outputs[0],a.inputs[1])
        if grad: L(r.outputs[0],d.inputs[0]); L(r.outputs[0],e.inputs[0])
        return a.outputs[0]
    return G['material'](name,f)
if G['WIN']:
    q0=np.random.default_rng(8); v0,f0=G['ico'](1); V,F=[],[]                 # 細い結晶が絡まった雪片。丸い粒を寄せるとポップコーンに見える
    hub=q0.normal(0,1,(7,3))*np.array([.009,.006,.008])
    for c in range(260):
        rot=np.linalg.qr(q0.normal(0,1,(3,3)))[0]; F.append(f0+len(V)*len(v0)); V.append((v0*np.array([.0011,.0011,.0046])*q0.uniform(.6,1.5))@rot+hub[c%7]*q0.uniform(.5,1.1)+q0.normal(0,.0042,3))
    one=G['mesh']('one',np.concatenate(V),np.concatenate(F),lit('one_snow',(.80,.90,1),.13))
elif SEASON=='spring':
    nu,nv=22,15; U,VV=np.meshgrid(np.linspace(0,1,nu),np.linspace(-1,1,nv),indexing='ij')   # なめらかな輪郭、先の切れ込み、ゆるい反り
    sm=lambda x:x*x*(3-2*x); wd=.05+.34*sm(np.clip(U/.62,0,1))-.13*np.clip((U-.62)/.38,0,1)**2; tip=.90+.10*np.exp(-((np.abs(VV)-.48)/.30)**2)-.17*np.exp(-(VV/.17)**2)-.10*np.abs(VV)**4
    P=np.stack([VV*wd,U*(1+(tip-1)*U**4),.16*U**2+.30*wd*VV**2+.02*np.sin(5*U+3*VV)],-1).reshape(-1,3)
    fa=[(a*nv+b,a*nv+b+1,(a+1)*nv+b+1,(a+1)*nv+b) for a in range(nu-1) for b in range(nv-1)]
    one=G['mesh']('one',(P-[0,.5,.08])*.072,fa,lit('one_petal',(1,.62,.74),1.0,((1,.40,.56),(1,.80,.87))))
    at=one.data.attributes.new('len','FLOAT','POINT'); at.data.foreach_set('value',(U*(1-.25*VV**2)).ravel().astype(np.float32))
else: one=None
def setframe(i):
    t=i/24; p=Vector((0,CAMY0+.11*t,CAMZ+.006*math.sin(2*math.pi*t/1.75))); cam.location=p
    cam.rotation_euler=(math.pi/2-math.atan((.5-HORIZON)*36/LENS),0,0); cd.lens=LENS; cd.dof.focus_distance=GATE-p.y; cd.dof.aperture_fstop=4
    G['FO'].data.vertices.foreach_set('co',G['cull'](G['flakes'](t+3),p).ravel()); G['FO'].data.update()
    for l,h in G['LAMPS']: l.energy=G['CFG']['lamp']*(1+.10*math.sin(7*t+h)+.06*math.sin(17.3*t+h*2))
    for sock,k in G['WAVE']: sock.default_value=t*k
    if one:
        td,at=next(((a,b) for a,b in DROPS if t<a+.04),(1e9,RIP)); q=max(td-t,0); one.hide_render=q>3.2
        one.location=(at[0]+.10*math.sin(2.6*q)*min(q,1),at[1]+.05*math.sin(1.9*q),.55*q+.002); one.rotation_mode='ZYX'
        one.rotation_euler=(.9*math.sin(2.3*q),.8*math.sin(1.7*q),1.5*q) if G['WIN'] else (2.0+.30*math.sin(2.3*q),.40*math.sin(1.7*q),.9*q)   # 花びらは面を水面越しの見る人へ向ける
    u,at=next(((t-a,b) for a,b in DROPS[::-1] if t>=a),(0,RIP)); CX.outputs[0].default_value,CY.outputs[0].default_value=at; RT.outputs[0].default_value=.34*u; RA.outputs[0].default_value=.0011*math.exp(-u/1.4) if u>0 else 0
# ---------- 水の材質を、反射とそれ以外に分ける ----------
nd=wt.nodes
gl=next(n for n in nd if n.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC')); fogmix=next(l.to_node for l in wt.links if l.from_node.type=='EMISSION'); fog=next(n for n in nd if n.type=='EMISSION')
V=S.view_layers[0]; BLACK=(0,0,0,1)
if MODE=='base':
    gl.inputs[0].default_value=BLACK
    a=V.aovs.add(); a.name='WATER'; a.type='VALUE'; n=nd.new('ShaderNodeOutputAOV'); n.aov_name='WATER'; n.inputs['Value'].default_value=1
else:
    fog.inputs[0].default_value=BLACK                                   # 霧で弱まる分だけ残す(霧の色は base 側にある)
    top=next(l.from_node for l in wt.links if l.to_node==fogmix and l.from_node.type=='MIX_SHADER')
    dc=nd.new('ShaderNodeCameraData'); mr=nd.new('ShaderNodeMapRange'); wt.links.new(dc.outputs['View Distance'],mr.inputs[0])   # 遠くの水面は現実側のもやに溶かす(白い境目を防ぐ)
    for a_,b_ in((1,22.),(2,70.),(3,1.),(4,.35)): mr.inputs[a_].default_value=b_
    wt.links.new(mr.outputs[0],gl.inputs[0])
    k=nd.new('ShaderNodeEmission'); k.inputs[0].default_value=BLACK; wt.links.new(k.outputs[0],top.inputs[1])   # 水の中は黒
    for o in S.objects:
        if o.type=='MESH' and o.name!='water': o.visible_camera=False
    S.world.cycles_visibility.camera=False
    for o in S.objects:
        if o.name.startswith('fallen'): o.hide_render=True               # 水に浮く花びらは出さない(異常は反射の中だけ)
# 後で足せるよう、色の仕上げをかける前の光の量で保存する
im=R.image_settings; 
if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.color_mode='RGBA'; R.use_persistent_data=True; os.makedirs(OUT,exist_ok=True)
for i in range(A0,A1,AS_):
    fp=os.path.abspath(f'{OUT}/{MODE}_{SEASON}_{i:04d}.exr')
    if os.path.exists(fp): continue
    t0=time.time(); setframe(i); C.seed=i+1000; R.filepath=fp; bpy.ops.render.render(write_still=True); print(f'FRAME {MODE} {SEASON} {i} {time.time()-t0:.1f}s',flush=True)
