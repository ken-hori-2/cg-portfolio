"""絵コンテ用の灰色模型。usage: python block.py 素材フォルダ 人体.blend 出力先 幅 高さ サンプル [カット名…]
カメラは「車に付ける(car)」か「道に置く(road)」。速さは 1コマの移動とシャッター180度のぶれで見せる"""
import sys,os,math,bpy,numpy as np
from mathutils import Vector,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import car,driver
AS,HB,OUT=map(os.path.abspath,sys.argv[1:4]); W,H,SPP=map(int,sys.argv[4:7]); ONLY=sys.argv[7:]; os.makedirs(OUT,exist_ok=True)
S=bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; C=S.collection; mat=car.mat; V=80.       # m/s = 時速288km
def empty(n): o=bpy.data.objects.new(n,None); C.objects.link(o); return o
# ---- 道: 幅12m。前(+Y)へまっすぐ
def road():
    m=mat('asphalt',(.1,.1,.1),.85); nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; b=nt.nodes['Principled BSDF']; tc=N('ShaderNodeTexCoord'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.33,.33,.33); L(tc.outputs['Object'],mp.inputs[0])
    for f,s,cs in(('diff','Base Color','sRGB'),('rough','Roughness','Non-Color')):
        t=N('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{AS}/tex/asphalt_track/{f}.jpg'); t.image.colorspace_settings.name=cs; L(mp.outputs[0],t.inputs[0])
        if f=='diff': g=N('ShaderNodeBrightContrast'); g.inputs[1].default_value=.03; g.inputs[2].default_value=.12; L(t.outputs[0],g.inputs[0]); L(g.outputs[0],b.inputs[s])
        else: L(t.outputs[0],b.inputs[s])
    def q(n,x0,x1,y0,y1,z,ma): return car.obj(n,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],ma,False)
    q('road',-7.5,7.5,-500,900,0,m); q('grass',-300,300,-600,1000,-.03,mat('grass',(.06,.075,.025),.95)); wh=mat('line',(.75,.75,.74),.7)
    for x in(-6,6): q('ln',x-.08,x+.08,-500,900,.004,wh)
    rd=mat('curbr',(.62,.03,.02),.6); v={0:[],1:[]}
    for y in range(-120,300):
        for s in(-1,1): v[y%2].append((s*6.85,y+.5))
    for k,ma in((0,rd),(1,wh)): car.obj('curb',[(x+a*.55,y+b*.5,.01+(.05 if a*x>0 else 0)) for x,y in v[k] for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],[tuple(range(4*i,4*i+4)) for i in range(len(v[k]))],ma,False)
    for y in range(0,0 if os.environ.get('LOOK') else 8):      # スタートの格子(本番は路面の絵に描く)
        for s in(-1,1): q('grid',s*2.6-1.2,s*2.6+1.2,y*16+(8 if s>0 else 0),y*16+(8 if s>0 else 0)+.14,.005,wh)
    wl=mat('wall',(.55,.55,.54),.8); pc=[mat(f'panel{i}',c,.5) for i,c in enumerate(((.75,.06,.03),(.9,.9,.88),(.03,.12,.35),(.9,.55,.04)))]; po=mat('post',(.3,.3,.32),.4,.8)
    for s in(-1,1): 
        car.box('wallbox',(s*10.5,150,.5),(.3,700,1.),wl)
        for i in range(-25,60): car.box('pn',(s*10.33,i*6.+3,.55),(.03,5.2,.7),pc[(i*7+(s>0))%4],0); car.box('ps',(s*10.5,i*6.,2.4),(.07,.07,3.),po,0)
        for z in(1.6,2.4,3.2,3.8): car.box('wire',(s*10.5,150,z),(.018,700,.018),po,0)
    st=mat('stand',(.20,.21,.23),.8); rng=np.random.default_rng(3); cr=[mat(f'cr{i}',c,.9) for i,c in enumerate(((.5,.5,.5),(.45,.05,.04),(.05,.08,.25),(.6,.4,.1),(.05,.05,.05)))]
    for k in range(10): car.box('tier',(16+k*.9,90,1.2+k*.55),(.9,160,.55),st,0)
    car.box('roof',(21,90,9.5),(12,160,.25),st,0); pts=[[] for _ in cr]
    for k in range(10):
        for y in np.arange(12,168,.62):
            if rng.random()<.8: pts[rng.integers(5)].append((16+k*.9,y+rng.normal(0,.08),1.5+k*.55+.45))
    for ma,ps in zip(cr,pts): car.obj('crowd',[(x+a*.2,y+b*.2,z+c*.42) for x,y,z in ps for a,b,c in((0,-1,-1),(0,1,-1),(0,.8,.5),(0,-.8,.5))],[tuple(range(4*i,4*i+4)) for i in range(len(ps))],ma,False)
    gt=mat('gantry',(.05,.05,.06),.4,.6); car.box('g1',(-9.6,62,3.2),(.4,.4,6.4),gt); car.box('g2',(9.6,62,3.2),(.4,.4,6.4),gt); car.box('g3',(0,62,6.3),(19.6,.5,1.1),gt)
    for i in range(5): car.box('lamp',(-2+i,61.7,6.3),(.5,.1,.5),mat('lampred',(1,.03,.02),.4,em=10.),.1)
[car.box('rub',(x,200,.0025),(w_,1400,.001),mat('rub',(.03,.03,.031),.95),0) for x,w_ in((-1.15,.5),(.75,.42),(2.1,.2),(-2.7,.25),(3.6,.35),(-4.3,.3))]
road(); SK=[car.box('skid',(sx*(.80+.03*k),4-k*0,.006),(.26,9.4,.002),mat('skid',(.006,.006,.006),.95),0,(0,0,sx*.006*k)) for sx in(-1,1) for k in(0,)]
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; e=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(AS+'/hdri/zwartkops_straight_sunset.hdr'); w.node_tree.links.new(e.outputs[0],w.node_tree.nodes['Background'].inputs[0])
# ---- 主役の車、運転する人(椅子版・運転版)、椅子、ライバル
HERO=empty('hero'); P=car.build(); home={n:tuple(o.location) for n,o in P.items()}
for o in P.values(): o.parent=HERO
suit=mat('suit',(.80,.80,.78),.75); acc=mat('car_acc',(.85,.10,.03)); gl=mat('glove',(.03,.03,.035),.6); hm=mat('helmet',(.9,.9,.9),.2,0,1.); vi=mat('visor',(.01,.012,.02),.06,.3,1.)
DC=driver.suit_up(HB,suit,gl,hm,vi,acc,driver.CHAIR); DD=driver.suit_up(HB,suit,gl,hm,vi,acc,driver.DRIVE); DD[0].parent=HERO; DD[0].location=(0,.02,0)
lp=lambda a,b,k:tuple(lp(x,y,k) for x,y in zip(a,b)) if isinstance(a,tuple) else a+(b-a)*k; DM=driver.suit_up(HB,suit,gl,hm,vi,acc,{k:lp(driver.CHAIR.get(k,0.),driver.DRIVE[k],.62) for k in driver.DRIVE})      # 腰を沈める途中
a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=AS+'/models/SchoolChair_01/SchoolChair_01.gltf'); chair=empty('chair'); ch=[o for o in bpy.data.objects if o not in a and o is not chair]
for o in ch:
    if o.parent is None: o.parent=chair
bpy.context.view_layer.update(); bb=np.array([o.matrix_world@Vector(c) for o in ch if o.type=='MESH' for c in o.bound_box]); print('椅子の大きさ',bb.min(0).round(2),bb.max(0).round(2))
chair.rotation_euler=(0,0,math.pi); chair.location=(0,-.03,0)
RV=[]
for i,(x,y,b,ac) in enumerate(((2.7,-7.5,(.02,.07,.28),(.9,.9,.9)),(-2.4,-13,(.02,.02,.022),(.95,.62,.03)),(.9,9.5,(.55,.02,.02),(.95,.95,.95)),(-3.,17,(.04,.25,.16),(.9,.85,.3)))):
    for k in('car_body','car_acc'): pass
    h=empty(f'rival{i}'); q=car.build(b,ac,f'r{i}'); d=driver.suit_up(HB,mat('suitb',(.06,.06,.07),.8),gl,mat(f'h{i}',ac,.2,0,1.),vi,acc,driver.DRIVE); d[0].parent=h; d[0].location=(0,.02,0)
    for o in q.values(): o.parent=h
    RV.append((h,(x,y),q))
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); C.objects.link(cam); S.camera=cam; cam.data.sensor_fit='HORIZONTAL'; cam.data.sensor_width=20.25      # 縦長: 横幅基準
def show(o,on):
    o.hide_render=not on
    for c in o.children_recursive: c.hide_render=not on
def key(o,p0,vel):     # フレーム0と2の間で、等速に動かす
    for f in(0,2): o.location=Vector(p0)+Vector((0,vel/24*(f-1),0)); o.keyframe_insert('location',frame=f)
    for fc in curves(o): 
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def curves(o):
    ac=o.animation_data.action; return [fc for l in ac.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves] if hasattr(ac,'layers') else ac.fcurves
def spin(q,vel):
    for n,o in q.items():
        if n.startswith('wheel'):
            for f in(0,2): o.rotation_euler=(-vel/24*(f-1)/car.TR,0,0); o.keyframe_insert('rotation_euler',frame=f)
            for fc in curves(o):
                for k in fc.keyframe_points: k.interpolation='LINEAR'
            o.cycles.use_motion_blur=True; o.cycles.motion_steps=4
# 名前: (状態, 組み上がり, 速さ, カメラの置き場, 位置, 見る点, レンズ, 傾き)
SH={'01_chair':('chair',0,0,'road',(.45,4.0,.42),(0,0,.66),44,0),
'02_wheels':('chair',.20,0,'road',(1.55,3.0,.26),(-.18,-.1,.62),27,-7),
'03_wrap':('mid',.50,0,'road',(-2.5,2.9,1.55),(0,.05,.5),26,8),
'04_halo':('drive',.86,0,'road',(.0,2.9,2.6),(0,-.25,.72),26,0),
'05_visor':('drive',1,0,'car',(.13,.36,.845),(0,-.33,.80),25,-5),
'06_chase':('race',1,V,'car',(.95,4.3,.20),(.05,.2,.52),27,-9),
'07_wheel':('race',1,V,'car',(1.42,-.45,.46),(.62,1.75,.40),17,9),
'08_onboard':('race',1,V,'car',(.0,-.66,1.20),(0,3.4,.42),15,0),
'09_pan':('race',1,V,'pan',(-9.0,4.4,.85),(0,.25,.55),66,-10),
'10_drone':('race',1,V,'car',(-2.3,-7.2,3.7),(.25,3.2,.2),21,-11),
'11_under':('race',1,V,'road',(.95,9.0,.11),(.1,-1.,.70),34,10),
'12_empty':('end',0,0,'road',(.45,4.0,.42),(0,0,.66),44,0)}
S.render.engine='CYCLES'; cy=S.cycles; cy.samples=SPP; cy.use_denoising=True; cy.max_bounces=5; cy.glossy_bounces=3; S.render.resolution_x=W; S.render.resolution_y=H; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.motion_blur_shutter=.5; S.frame_set(1)
import time
for n,(st,t,v,mt,p,tg,l,ro) in SH.items():
    if ONLY and not any(n.startswith(o) for o in ONLY): continue
    for o in[HERO,cam]+[r[0] for r in RV]+[q for r in RV for q in r[2].values()]+list(P.values()): o.animation_data_clear()
    show(DC[0],st=='chair'); show(DM[0],st=='mid'); show(DD[0],st in('drive','race')); show(chair,st in('chair','end')); [setattr(o,'hide_render',st!='end') for o in SK]; show(HERO,st!='chair' and st!='end' or t>0); show(DD[0],st in('drive','race'))
    if st in('chair','mid','drive'): car.assemble(P,t,home)
    elif st=='race':
        for k,o in P.items(): o.location=home[k]; o.rotation_euler=(0,0,0); o.hide_render=False
    else:
        for o in P.values(): o.hide_render=True
    for h,(x,y),q in RV: show(h,st=='race' and not(mt=='road' and y>0)); key(h,(x,y,0),v); v and spin(q,v)
    key(HERO,(0,0,0),v); v and spin(P,v); cv=v if mt in('car','pan') else 0
    cam.rotation_euler=((Vector(tg)-Vector(p)).to_track_quat('-Z','Y').to_matrix()@Euler((0,0,math.radians(ro))).to_matrix()).to_euler(); cam.data.lens=l; cam.data.clip_start=.02; key(cam,p,cv); cam.data.dof.use_dof=False
    S.render.use_motion_blur=v>0; S.frame_set(1); S.render.filepath=f'{OUT}/{n}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print('SHOT',n,f'{time.time()-t0:.1f}s',flush=True)
