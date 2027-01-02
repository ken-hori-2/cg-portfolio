"""12カットを動かす。usage: python anim.py 素材 人体.blend 出力先 幅 高さ サンプル 開始 終了 間隔   (描けたコマは飛ばす)"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); F0,F1,ST=map(int,sys.argv[7:10])
_s=open(HERE+'/block.py').read(); exec(compile(_s[:_s.index('# 名前:')],HERE+'/block.py','exec'))       # 場面は絵コンテと共通
import time,fx; from timeline import *; fx.init(); from mathutils import noise
lin=lambda a,b,k:a+(b-a)*k; sm=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1))
IMP=[(land(q[0]),{'f':.5,'w':.8,'c':1.3,'n':1.,'p':.7,'r':.7,'h':1.5}.get(n[0],.3)) for n,q in car.FLY.items()]; WH={n for n in P if n.startswith('wheel')}
def parts(f):
    """組み上がり途中の、各部品の位置・回転・見えるか"""
    o={}
    for n,(u0,d,dist,rot) in car.FLY.items():
        u=(f-t0(u0))/DUR; h=Vector(home[n]); d=Vector(d).normalized()
        if n in WH:
            L_=land(u0); q=max(L_-f,0)/FPS; s=ROLL[n][1]*q*min(1,q/.45)**.9; lane=ROLL[n][0]*min(1,s/9)**1.3; o[n]=(h+Vector((lane,math.copysign(s,d.y),0)),(math.copysign(s,d.y)/car.TR,0,0),s<48)
        else: k=reach(u); p=h+d*dist*k; p.z=max(p.z,h.z); o[n]=(p,tuple(q*k for q in rot),u>0)
    return o
ROLL={'wheelBL':(.9,23.),'wheelBR':(-.7,21.),'wheelFL':(-1.5,20.),'wheelFR':(1.3,20.)}      # 横へのずれ(m)、転がる速さ(m/s)
def herox(f):    # 主役の車の進んだ距離(カットごとに置き直す)
    c=cutof(f); a,b=CUT[c]
    if c=='visor': q=max(f-LAUNCH,0)/FPS; return .5*60*q*q
    if c in('chase','wheel'): return {'chase':-105,'wheel':-78}[c]+V*(f-a)/FPS      # 観客席の影に入らない区間(夕日は右後ろから)
    if c in('onboard','drone'): return 25+V*(f-a)/FPS
    if c=='pan': return 60+V*(f-(a+10))/FPS
    if c=='under': return -40+V*(f-(b-2.2))/FPS
    return 0.
def cutof(f): return next((k for k,(a,b) in CUT.items() if a<=f<b),'empty' if f>=N else 'chair')
def rv(c,i,k):   # ライバルの、主役から見た位置(x,y)。kはカットの進み 0〜1
    T={'chase':((2.9,-4.5+2.*k),(-2.6,-11+3*k),None,None),'wheel':(None,None,(2.3,7.2-3.*k),(-3.,20)),'onboard':((-3.2,16-2*k),None,(2.35,9.-10.5*k),(-.6,27-3*k)),'pan':((3.1,-10.5+1.5*k),None,(2.9,12.5),None),'drone':((2.9,-4-3*k),(-2.7,-9-2*k),(2.2,5.-4.5*k),(-2.9,13-2*k)),'under':((3.1,-7),(-2.4,-13),None,None)}
    return T.get(c,(None,)*4)[i]
def camera(f):
    c=cutof(f); a,b=CUT[c]; k=(f-a)/(b-a); e=sm(k); y=herox(f); L=lambda p,q,e=e:Vector(tuple(lin(i,j,e) for i,j in zip(p,q)))
    if c=='chair': r=(L((.45,4.5,.42),(.43,3.8,.42),k),Vector((0,0,.66)),44,0)
    elif c=='wheels': r=(L((1.75,3.3,.24),(.62,3.5,.80)),L((-.1,-.1,.60),(0,.05,.56)),lin(25,24,e),lin(-9,-4,e))
    elif c=='wrap': g=lin(-.35,-1.05,e); r=(Vector((3.9*math.sin(g),3.9*math.cos(g)-.2,lin(1.0,1.8,e))),Vector((0,.05,.5)),25,lin(10,3,e))
    elif c=='halo': r=(L((0,3.3,2.0),(0,2.6,2.75)),Vector((0,-.2,.70)),26,0)
    elif c=='visor': q=max(f-LAUNCH,0); j=sm(q/5); r=(L((.17,.44,.82),(.12,.36,.84),min(k*1.6,1))+Vector((0,y+.10*j,.0)),Vector((0,y-.33,.81)),lin(27,17,j),lin(-5,3,j))
    elif c=='chase': r=(L((1.15,5.2,.20),(.55,3.7,.17),k)+Vector((0,y,0)),Vector((.05,y+.2,.50)),27,lin(-11,-6,k))
    elif c=='wheel': r=(L((1.62,-.62,.34),(1.40,-.16,.22),k)+Vector((0,y,0)),Vector((.80,y+1.75,.44)),17,lin(6,11,k))
    elif c=='onboard': r=(Vector((.0,y-.68,1.21)),Vector((.25*math.sin(k*3),y+3.4,.43)),15,4*math.sin(k*3.1))
    elif c=='pan': p=Vector((-9.3,60,.9)); d=Vector((0,y+.3,.55)); r=(p,d,lin(70,38,sm(1-abs(k-.55)/.55)),-8)
    elif c=='drone': r=(L((-3.2,-9.,5.4),(-1.2,-5.6,2.6))+Vector((0,y,0)),L((.3,5.,.1),(.1,2.4,.3))+Vector((0,y,0)),21,lin(-16,-3,e))
    elif c=='under': r=(Vector((1.22,-40,.12)),Vector((.25,-50,.58)),lin(62,30,sm(k)),9)
    else: r=(L((.45,4.5,.42),(.45,4.5,.42)),Vector((0,0,.66)),44,0)
    p,tg,l,ro=r; sh=0.
    if f<LAUNCH: sh=sum(w*.55*math.exp(-(f-t)/3.2) for t,w in IMP if f>=t)       # 部品が着くたびに揺れる
    amp={'visor':.16+.30*sm((f-144)/8)+2.6*math.exp(-abs(f-LAUNCH-.5)/2.2)+.9*sm((f-LAUNCH)/4),'chase':.45,'wheel':.6,'onboard':.55,'pan':.25,'drone':.25}.get(c,0)
    if c=='under': amp=2.6*math.exp(-abs(f-(b-2.2))/5)
    if c=='empty': amp=2.4*math.exp(-(f-a)/4.)
    nz=lambda s:noise.noise(Vector((f*.47,s,0)))+.6*noise.noise(Vector((f*1.13,s+9,0))); g=math.radians(sh+amp); q=(tg-p).to_track_quat('-Z','Y').to_matrix()@Euler((nz(1)*g,nz(5)*g,math.radians(ro)+nz(8)*g*.8)).to_matrix(); return p,q.to_euler(),l
def keys(o,path,vals):
    for f,v in zip((0,1,2),vals): setattr(o,path,v); o.keyframe_insert(path,frame=f)
def unwrap(e): r=[e[0]]; [r.append(x.to_matrix().to_euler('XYZ',r[-1])) for x in e[1:]]; return r
def set_mix(k):
    p={q:lp(driver.CHAIR.get(q,0.),driver.DRIVE[q],k) for q in driver.DRIVE}; par,H,_=DC; r=next(c for c in par.children if c.type=='ARMATURE'); r.rotation_euler=(0,0,0); hd=driver.pose(r,**p); H.location=hd+Vector((0,.015,.094))
S.render.engine='CYCLES'; cy=S.cycles; cy.samples=SPP; cy.use_denoising=True; cy.max_bounces=5; cy.glossy_bounces=3; S.render.resolution_x=W; S.render.resolution_y=H; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.motion_blur_shutter=.5; S.render.use_motion_blur=True; S.render.use_persistent_data=False
for o in SK: o.hide_render=True
LOOK=os.environ.get('LOOK')
if LOOK: import look; look.apply(globals(),AS+'/livery',AS+'/cache')
show(DM[0],False); allo=[HERO,cam,chair]+list(P.values())+[r[0] for r in RV]+[q for r in RV for n,q in r[2].items() if n.startswith('wheel')]
HD0=DD[1].location.copy()
for f in range(F0,F1,ST):
    out=f'{OUT}/{f:04d}.png'
    if os.path.exists(out): continue
    tt=time.time(); c=cutof(f); a,b=CUT[c]; T=(f-1,f,f+1); T=tuple(min(max(x,a),b-1e-3) if x!=f else x for x in T); act1=f<CUT['visor'][0]; race=c not in('chair','wheels','wrap','halo','visor','empty')
    for o in allo: o.animation_data_clear()
    for r in RV: r[0].location=(0,-400,0)
    if c=='visor':      # アクセルの振動 → 発進でのけぞる
        q=max(f-LAUNCH,0); hb=.20*sm(q/2.5)*math.exp(-q/16)+.012*math.sin(f*2.9); DD[1].rotation_euler=(hb-.10*sm((f-142)/7)*(q==0),.012*math.sin(f*2.3),0); DD[1].location=HD0+Vector((0,-.045*sm(q/2.5)*math.exp(-q/16),.003*math.sin(f*3.1)))
    else: DD[1].rotation_euler=(0,0,.02*math.sin(f*.9)); DD[1].location=HD0
    k=sm((f-t0(.30))/26); show(DC[0],act1); show(DD[0],not act1 and c!='empty'); act1 and set_mix(k); show(chair,c=='empty' or act1 and k<.75)
    wob=(lambda x:6.*math.exp(-(x-a)/7.)*math.sin((x-a)*1.25)) if c=='empty' else lambda x:0.
    keys(chair,'location',[(0,-.03,-.55*sm((x-t0(.30))/26) if act1 else 0) for x in T]); keys(chair,'rotation_euler',[(math.radians(wob(x)),0,math.pi+math.radians(wob(x)*.4)) for x in T])
    keys(HERO,'location',[(0,herox(x),.004*math.sin(x*2.1) if race or c=='visor' else 0) for x in T])
    PP=[parts(x) if act1 else {n:(v if n in WH else (v[0],v[1],False)) for n,v in parts(x-N).items()} if c=='empty' else {n:(Vector(home[n]),(-herox(x)/car.TR if n in WH else 0,0,0),c!='empty') for n in P} for x in T]
    for n,o in P.items(): keys(o,'location',[q[n][0] for q in PP]); keys(o,'rotation_euler',[q[n][1] for q in PP]); o.hide_render=not PP[1][n][2]; o.cycles.motion_steps=4 if n in WH and race else 1
    for i,(h,_,q) in enumerate(RV):
        on=race and rv(c,i,0) is not None; show(h,on)
        if on:
            pos=[rv(c,i,(x-a)/(b-a)) for x in T]; keys(h,'location',[(px,herox(x)+py,0) for (px,py),x in zip(pos,T)])
            for n,o in q.items():
                if n.startswith('wheel'): keys(o,'rotation_euler',[(-herox(x)/car.TR,0,0) for x in T]); o.cycles.motion_steps=4
    CC=[camera(x) for x in T]; keys(cam,'location',[x[0] for x in CC]); keys(cam,'rotation_euler',unwrap([x[1] for x in CC])); cam.data.lens=CC[1][2]; cam.data.clip_start=.02
    # ---- 煙・砂ぼこり・火花
    y=herox(f); pf=[]; sk=[]; CP=CC[1][0]
    if act1:
        for t,w in IMP:      # 部品が着いた瞬間に、路面の砂が薄く広がる
            g=f-t
            if 0<=g<16: rr=np.random.default_rng(int(t*10)); pf+=[((math.cos(q)*(.9+.07*g),math.sin(q)*(1.9+.07*g)-.4,.06+.006*g),.20+.045*g,.16*w*math.exp(-g/5.5),fx.DUST) for q in rr.uniform(0,6.28,7)]
    elif c=='visor': pf+=fx.trail(y,f,2.6,16,a=.62,size=.42,start=LAUNCH-5,pos=herox,z=.2)
    elif race:
        pf+=fx.trail(y,f,1.3,13,a=.20,size=.26,col=fx.DUST); burst=lambda t:noise.noise(Vector((t*.31,3.3,0)))>-.05; sk+=fx.sparkle(y,f,n={'under':16,'chase':5}.get(c,10),on=burst)
        for i in range(4):
            if rv(c,i,0): px,py=rv(c,i,(f-a)/(b-a)); pf+=fx.trail(y+py,f,.8,10,a=.15,size=.26,x=(px+.78,px-.78),seed=i*50+9,col=fx.DUST); sk+=fx.sparkle(y+py,f,n=16 if c=='wheel' else 5,on=burst,seed=i*91) if i==2 and c in('onboard','wheel') else []
    if c=='empty':       # 通り過ぎた車の砂ぼこりが、椅子を横切って流れて消える
        rr=np.random.default_rng(3); g=f-a
        for _ in range(46): x0,y0,z0,sz,sp=rr.uniform(-2.6,2.6),rr.uniform(-7,2.6),rr.uniform(.05,.55),rr.uniform(.35,.95),rr.uniform(.5,1.5); pf.append(((x0+.09*g*sp*math.exp(-g/30),y0-.10*g,z0+.008*g),sz*(1+.03*g),.34*math.exp(-g/8.)*sp*.8,fx.DUST))
    fx.puffs(pf,CP); fx.sparks(sk)
    for o in allo:
        if o.animation_data:
            for fc in curves(o):
                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    if LOOK: S.view_settings.exposure={'wheel':-.85,'chase':-.1}.get(c,-.1); look.focus(cam,{'chair':3.6,'wheels':3.2,'wrap':3.,'halo':2.9,'visor':.62,'chase':3.9,'wheel':1.6,'onboard':2.2,'pan':9.4,'drone':7.,'under':9.,'empty':4.3}[c],{'chair':2.4,'empty':2.4,'visor':4.,'onboard':5.6,'under':4.}.get(c,2.8))
    S.render.motion_blur_shutter=.32 if c=='under' else .5; S.frame_set(1); S.render.filepath=out; bpy.ops.render.render(write_still=True); print('FRAME',f,c,f'{time.time()-tt:.1f}s',flush=True)
