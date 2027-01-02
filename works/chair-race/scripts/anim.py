"""12カットを動かす。usage: python anim.py 素材 人体.blend 出力先 幅 高さ サンプル 開始 終了 間隔   (描けたコマは飛ばす)"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); F0,F1,ST=map(int,sys.argv[7:10])
_s=open(HERE+'/block.py').read(); exec(compile(_s[:_s.index('# 名前:')],HERE+'/block.py','exec'))       # 場面は絵コンテと共通
import time; from timeline import *; from mathutils import noise
lin=lambda a,b,k:a+(b-a)*k; sm=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1))
IMP=[(land(q[0]),{'f':.5,'w':.8,'c':1.3,'n':1.,'p':.7,'r':.7,'h':1.5}.get(n[0],.3)) for n,q in car.FLY.items()]; WH={n for n in P if n.startswith('wheel')}
def parts(f):
    """組み上がり途中の、各部品の位置・回転・見えるか"""
    o={}
    for n,(u0,d,dist,rot) in car.FLY.items():
        u=(f-t0(u0))/DUR; h=Vector(home[n]); d=Vector(d).normalized()
        if n in WH: k=(1-min(max(u,0),1))**2.4; o[n]=(h+Vector((d.x,d.y,0))*dist*k,(d.y*dist*k/car.TR,0,0),u>0)
        else: k=reach(u); p=h+d*dist*k; p.z=max(p.z,h.z); o[n]=(p,tuple(q*k for q in rot),u>0)
    return o
def herox(f):    # 主役の車の進んだ距離(カットごとに置き直す)
    c=cutof(f); a,b=CUT[c]
    if c=='visor': q=max(f-LAUNCH,0)/FPS; return .5*55*q*q
    if c in('chase','wheel','onboard','drone'): return 25+V*(f-a)/FPS
    if c=='pan': return 60+V*(f-(a+10))/FPS
    if c=='under': return 60+V*(f-(b-2.2))/FPS
    return 0.
def cutof(f): return next((k for k,(a,b) in CUT.items() if a<=f<b),'empty' if f>=N else 'chair')
def rv(c,i,k):   # ライバルの、主役から見た位置(x,y)。kはカットの進み 0〜1
    T={'chase':((2.9,-4.5+2.*k),(-2.6,-11+3*k),None,None),'wheel':(None,None,(2.3,7.2-3.*k),(-3.,20)),'onboard':((-3.2,16-2*k),None,(2.35,9.-10.5*k),(-.6,27-3*k)),'pan':((3.1,-10.5+1.5*k),None,(2.9,12.5),None),'drone':((2.9,-4-3*k),(-2.7,-9-2*k),(2.2,5.-4.5*k),(-2.9,13-2*k)),'under':((3.1,-7),(-2.4,-13),None,None)}
    return T.get(c,(None,)*4)[i]
def camera(f):
    c=cutof(f); a,b=CUT[c]; k=(f-a)/(b-a); e=sm(k); y=herox(f); L=lambda p,q,e=e:Vector(tuple(lin(i,j,e) for i,j in zip(p,q)))
    if c=='chair': r=(L((.45,4.5,.42),(.43,3.8,.42),k),Vector((0,0,.66)),44,0)
    elif c=='wheels': r=(L((1.75,3.3,.24),(2.55,2.0,.62)),L((-.1,-.1,.60),(.05,.05,.58)),lin(25,24,e),lin(-9,-4,e))
    elif c=='wrap': g=lin(-.35,-1.05,e); r=(Vector((3.9*math.sin(g),3.9*math.cos(g)-.2,lin(1.0,1.8,e))),Vector((0,.05,.5)),25,lin(10,3,e))
    elif c=='halo': r=(L((0,3.3,2.0),(0,2.6,2.75)),Vector((0,-.2,.70)),26,0)
    elif c=='visor': q=max(f-LAUNCH,0); r=(L((.16,.42,.83),(.10,.34,.85),k)+Vector((0,y+.004*q,0)),Vector((0,y-.33,.80)),lin(25,21,sm(q/8)),-5)
    elif c=='chase': r=(L((1.15,5.2,.20),(.55,3.7,.17),k)+Vector((0,y,0)),Vector((.05,y+.2,.50)),27,lin(-11,-6,k))
    elif c=='wheel': r=(L((1.50,-.75,.50),(1.36,-.25,.40),k)+Vector((0,y,0)),Vector((.64,y+1.75,.40)),17,lin(6,11,k))
    elif c=='onboard': r=(Vector((.0,y-.68,1.21)),Vector((.25*math.sin(k*3),y+3.4,.43)),15,4*math.sin(k*3.1))
    elif c=='pan': p=Vector((-9.3,60,.9)); d=Vector((0,y+.3,.55)); r=(p,d,lin(70,38,sm(1-abs(k-.55)/.55)),-8)
    elif c=='drone': r=(L((-3.2,-9.,5.4),(-1.2,-5.6,2.6))+Vector((0,y,0)),L((.3,5.,.1),(.1,2.4,.3))+Vector((0,y,0)),21,lin(-16,-3,e))
    elif c=='under': r=(Vector((1.22,60,.12)),Vector((.25,50,.62)),lin(62,26,sm(k*1.15)),9)
    else: r=(L((.45,4.5,.42),(.45,4.5,.42)),Vector((0,0,.66)),44,0)
    p,tg,l,ro=r; sh=0.
    if f<LAUNCH: sh=sum(w*.55*math.exp(-(f-t)/3.2) for t,w in IMP if f>=t)       # 部品が着くたびに揺れる
    amp={'visor':.10+.9*sm((f-LAUNCH+4)/8),'chase':.45,'wheel':.6,'onboard':.55,'pan':.25,'drone':.25}.get(c,0)
    if c=='under': amp=2.6*math.exp(-abs(f-(b-2.2))/5)
    if c=='empty': amp=2.4*math.exp(-(f-a)/4.)
    nz=lambda s:noise.noise(Vector((f*.47,s,0)))+.6*noise.noise(Vector((f*1.13,s+9,0))); g=math.radians(sh+amp); q=(tg-p).to_track_quat('-Z','Y').to_matrix()@Euler((nz(1)*g,nz(5)*g,math.radians(ro)+nz(8)*g*.8)).to_matrix(); return p,q.to_euler(),l
def keys(o,path,vals):
    for f,v in zip((0,1,2),vals): setattr(o,path,v); o.keyframe_insert(path,frame=f)
def unwrap(e): r=[e[0]]; [r.append(x.to_matrix().to_euler('XYZ',r[-1])) for x in e[1:]]; return r
def set_mix(k):
    p={q:lp(driver.CHAIR.get(q,0.),driver.DRIVE[q],k) for q in driver.DRIVE}; par,H,_=DC; r=next(c for c in par.children if c.type=='ARMATURE'); r.rotation_euler=(0,0,0); hd=driver.pose(r,**p); H.location=hd+Vector((0,.015,.105))
S.render.engine='CYCLES'; cy=S.cycles; cy.samples=SPP; cy.use_denoising=True; cy.max_bounces=5; cy.glossy_bounces=3; S.render.resolution_x=W; S.render.resolution_y=H; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.motion_blur_shutter=.5; S.render.use_motion_blur=True; S.render.use_persistent_data=False
for o in SK: o.hide_render=True
show(DM[0],False); allo=[HERO,cam,chair]+list(P.values())+[r[0] for r in RV]+[q for r in RV for n,q in r[2].items() if n.startswith('wheel')]
for f in range(F0,F1,ST):
    out=f'{OUT}/{f:04d}.png'
    if os.path.exists(out): continue
    tt=time.time(); c=cutof(f); a,b=CUT[c]; T=(f-1,f,f+1); T=tuple(min(max(x,a),b-1e-3) if x!=f else x for x in T); act1=f<CUT['visor'][0]; race=c not in('chair','wheels','wrap','halo','visor','empty')
    for o in allo: o.animation_data_clear()
    for r in RV: r[0].location=(0,-400,0)
    k=sm((f-t0(.30))/26); show(DC[0],act1); show(DD[0],not act1 and c!='empty'); act1 and set_mix(k); show(chair,c=='empty' or act1 and k<.75)
    wob=(lambda x:6.*math.exp(-(x-a)/7.)*math.sin((x-a)*1.25)) if c=='empty' else lambda x:0.
    keys(chair,'location',[(0,-.03,-.55*sm((x-t0(.30))/26) if act1 else 0) for x in T]); keys(chair,'rotation_euler',[(math.radians(wob(x)),0,math.pi+math.radians(wob(x)*.4)) for x in T])
    keys(HERO,'location',[(0,herox(x),.004*math.sin(x*2.1) if race or c=='visor' else 0) for x in T])
    PP=[parts(x) if act1 else {n:(Vector(home[n]),(-herox(x)/car.TR if n in WH else 0,0,0),c!='empty') for n in P} for x in T]
    for n,o in P.items(): keys(o,'location',[q[n][0] for q in PP]); keys(o,'rotation_euler',[q[n][1] for q in PP]); o.hide_render=not PP[1][n][2]; o.cycles.motion_steps=4 if n in WH and race else 1
    for i,(h,_,q) in enumerate(RV):
        on=race and rv(c,i,0) is not None; show(h,on)
        if on:
            pos=[rv(c,i,(x-a)/(b-a)) for x in T]; keys(h,'location',[(px,herox(x)+py,0) for (px,py),x in zip(pos,T)])
            for n,o in q.items():
                if n.startswith('wheel'): keys(o,'rotation_euler',[(-herox(x)/car.TR,0,0) for x in T]); o.cycles.motion_steps=4
    CC=[camera(x) for x in T]; keys(cam,'location',[x[0] for x in CC]); keys(cam,'rotation_euler',unwrap([x[1] for x in CC])); cam.data.lens=CC[1][2]; cam.data.clip_start=.02
    for o in allo:
        if o.animation_data:
            for fc in curves(o):
                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    S.frame_set(1); S.render.filepath=out; bpy.ops.render.render(write_still=True); print('FRAME',f,c,f'{time.time()-tt:.1f}s',flush=True)
