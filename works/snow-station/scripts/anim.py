"""動画の連番を描く  usage: EKI_ANIM=1 python anim.py OUT W H SPP start end step
前半: ホームへ列車が来る / 後半: 反対側から見た、遠ざかる尾灯(切替は assemble.py の蒸気で隠す)"""
import sys,os; os.environ['EKI_ANIM']='1'
A0,A1,AS_=map(int,sys.argv[5:8]); OUTD=sys.argv[1]; sys.argv=['eki.py',*sys.argv[1:5],'B']
from eki import *; from eki import _plain
import eki
FPS,NF_,C1,C2=24,288,132,204     # C1:線路脇の低い視点へ / C2:尾灯の視点へ(そのまま切替)
shot=lambda i: 0 if i<C1 else 1 if i<C2 else 2
def yt(i):
    t=i/FPS; k=shot(i)
    if k==0: t-=1; return 125-33*t+1.85*t*t
    if k==1: return 13.5-7.2*(t-C1/FPS)
    u=t-C2/FPS; return 39-(8.5*u+1.15*u*u)-17-2*18.6-18
S.render.fps=FPS; S.frame_start,S.frame_end=0,NF_
for i in range(-1,NF_+2):
    consist(yt(i))
    for o in [TR]+CARS: o.keyframe_insert('location',frame=i); o.keyframe_insert('rotation_euler',frame=i)
    key_gear(yt(i),i)
C.volume_biased=True; C.volume_step_rate=2; C.volume_max_steps=64   # 煙の計算を軽くする
R.use_motion_blur=True; R.motion_blur_shutter=.25
train(28.5); 
for o in [TR]+CARS: pass
HAL=[o for o,_ in BB]; TLH=[bill(HALO,(0,0,0),.55,(1,.06,.02),1.5) for _ in range(2)]+[bill(HALO,(0,0,0),2.6,(1,.05,.02),.10) for _ in range(2)]
from mathutils import Matrix
base=[l.energy for l in LAMPS]
r=np.random.default_rng(77); sp=r.uniform(.8,1.45,len(FD0)); ph=r.random(len(FD0))*6.28
PKS=((5.45,.45),(7.0,1.1),(8.9,.5))
def gust(t):   # 列車の通過風で雪が流される(積分値)
    w=lambda q:1.0+sum(4.5*np.exp(-((q-c)/s)**2) for c,s in PKS); q=np.linspace(0,t,120); return float(np.trapezoid(w(q),q)),float(w(t))
K2=light('SPOT',(-7.5,4,5.2),900,(1,.84,.62),spot_size=math.radians(75),spot_blend=.9,shadow_soft_size=.35); K2.rotation_euler=(Vector((7.2,7.5,-4.2))).to_track_quat('-Z','Y').to_euler()   # 線路脇の構内灯
K3=light('AREA',(-5,22,3.5),260,(.50,.70,1),size=3); K3.rotation_euler=(Vector((5,-9,-2.4))).to_track_quat('-Z','Y').to_euler()          # 後ろからの青い縁取り
lk=bpy.data.collections.new('train_only')
def kids(o):
    for c_ in o.children: yield c_; yield from kids(c_)
for e_ in [TR]+CARS:
    for o in kids(e_):
        if o.type=='MESH' and o not in VOLS: lk.objects.link(o)
K2.light_linking.receiver_collection=lk; K3.light_linking.receiver_collection=lk; K5=light('AREA',(-3.6,7.5,.75),75,(1,.86,.66),size=1.6); K5.rotation_euler=(Vector((3,2.2,.05))).to_track_quat('-Z','Y').to_euler(); K5.data.light_linking if 0 else None; K5.light_linking.receiver_collection=lk; K5.visible_camera=False; K5.visible_glossy=True; K4=light('POINT',(-5.2,11.5,1.9),150,(1,.80,.56),shadow_soft_size=.3)
# 車輪が巻き上げる粉雪
NS=9000; r=np.random.default_rng(19); sa=r.random(NS); sk=r.integers(0,17,NS); sw=np.array([.95,3.9,5.5,7.1,8.85,11.2,12.75,14.1,15.5]+[17+c_*18.6+d_ for c_,d_ in((1,1.8),(1,16.2),(2,1.8),(2,3.9),(2,14.1),(2,16.2),(2,17.5),(2,17.8))])[sk]; sx0=np.where(r.random(NS)<.5,-1,1); sv=r.normal(0,1,(NS,3)); sr=r.uniform(.0012,.0042,NS)*(1+1.5*(r.random(NS)<.03))
SPR=mesh('spray',np.tile(eki.v,(NS,1)),(eki.f_flake[None]+np.arange(NS)[:,None,None]*len(eki.v)).reshape(-1,4),FL.data.materials[0]); SPR.visible_shadow=False
def spray(t,y0):
    life=.75; a=((t/life+sa)%1)*life; x=sx0*(.72+(.55+.45*np.abs(sv[:,0]))*a*1.5+.05*sv[:,1]); z=.17+(1.3+.9*np.abs(sv[:,2]))*a-3.6*a*a; y=y0+sw+.4*sv[:,1]*.5+6.0*a-3.2*a*a*.5
    vel=np.stack([sx0*1.1,np.full(NS,-4.5),1.3-7.2*a],1); w=eki.v[None]*sr[:,None,None]+eki.v[None,:,2:3]*vel[:,None]*(.5/48)*.45; SPR.data.vertices.foreach_set('co',(w+np.stack([x,y,np.maximum(z,-.3)],1)[:,None]).reshape(-1,3).astype(np.float32).ravel()); SPR.data.update()
# 排雪板がはね飛ばす雪の塊
NG=26000; r=np.random.default_rng(23); ga=r.random(NG); gs=np.where(r.random(NG)<.5,-1,1); gv=r.random((NG,3)); gn=r.normal(0,1,(NG,3)); gr=.0022+.012*r.random(NG)**5; gl=r.uniform(.55,1.15,NG); gw=np.where(r.random(NG)<.62,-.25,r.choice([.95,3.9,5.5,7.1,11.2,14.1],NG))
GRT=mesh('grit',np.tile(eki.v,(NG,1)),(eki.f_flake[None]+np.arange(NG)[:,None,None]*len(eki.v)).reshape(-1,4),SNOW); GRT.visible_shadow=False
def grit(t,y0,sp_):
    f=min(1.25,sp_/11); a=((t/gl+ga)%1)*gl; pl_=gw<0; out_=gs*(.7+(4.2*gv[:,0]+.9)*f*np.where(pl_,1.,.45)); up=(.7+5.2*gv[:,1]**1.6)*f*np.where(pl_,1.,.95)
    x=gs*(.55+.75*gv[:,2])*np.where(pl_,1,.9)+out_*a; z=.10+.30*gv[:,2]*pl_+up*a-4.9*a*a; y=y0+gw+.25*gn[:,0]+sp_*.62*a-.25*sp_*a*a; z=np.where(z<-.02,-5.,z); c_=cam.location; z=np.where((x-c_.x)**2+(y-c_.y)**2+(z-c_.z)**2<1.7**2,-5.,z)      # レンズの直前の粒は大きな塊に見えるので外す
    vel=np.stack([out_,np.full(NG,-sp_*.38),up-9.8*a],1); w=eki.v[None]*gr[:,None,None]+eki.v[None,:,2:3]*vel[:,None]*(.5/48)*.42; GRT.data.vertices.foreach_set('co',(w+np.stack([x,y,z],1)[:,None]).reshape(-1,3).astype(np.float32).ravel()); GRT.data.update()
def setframe(i):
    S.frame_set(i); t=i/FPS; y0=yt(i); k=shot(i); near=math.exp(-((y0-9.7)/9)**2) if k==0 else .55 if k==1 else math.exp(-(t-C2/FPS)/.35)
    j=.010*near; sh=lambda f,p: j*(math.sin(f*t+p)+.6*math.sin(2.3*f*t+p*2)); spray(t,y0); grit(t,y0,abs(yt(i+.5)-yt(i-.5))*FPS if i not in(C1,C2) else abs(yt(i+1)-yt(i))*FPS); GRT.hide_render=k==2
    if k==0: e=t/6.2; e=e*e*(3-2*e); p=Vector((2.36,9.62+.6*e,2.44+.06*e)); q=Vector((2.05-.25*e,32,2.82)); cd.lens=30; cd.dof.focus_distance=17; fs=3.2
    elif k==1: u=(t-C1/FPS)/3.; p=Vector((-2.95,5.6+.5*u,.66)); q=Vector((-.62,9.5-.2*u,1.78)); cd.lens=20; cd.dof.focus_distance=4.0; fs=4.5
    else: u=(t-C2/FPS)/3.5; p=Vector((2.42,32.5-.5*u,2.46)); q=Vector((1.55,10,2.80)); cd.lens=30; cd.dof.focus_distance=22; fs=3.2
    K2.hide_render=K3.hide_render=K4.hide_render=K5.hide_render=k!=1; eki.VK[0].outputs[0].default_value=.13 if k==1 else 2.6; v_=min(1.,abs(yt(i+.5)-yt(i-.5))*FPS/12); eki.DK[0].outputs[0].default_value=(2.4,2.5-1.75*min(1.,max(0.,(i-150)/9)),1.9)[k]*v_; eki.BK[0].outputs[0].default_value=(.07,.42,.0)[k]; eki.BEAM.hide_render=k==2
    cd.dof.aperture_fstop=fs; cam.location=p; q=q+Vector((sh(41,0)*8,0,sh(53,1)*8)); cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()
    M=np.array(cam.rotation_euler.to_matrix()); fd,fr_=FD0,FR0*.62; hv=36/cd.lens; G,g=gust(t)
    sx=1 if k==0 else -1; vx=-.28*g*sx; X_=np.mod(fu+.5+(-.28*G*sx+.10*np.sin(ph+1.7*t))/(fd*hv*.62),1)-.5; Y_=np.mod(fv+.5-sp*t/(fd*hv*1.1),1)-.5
    ctr=np.array(p)[:,None]+M@np.stack([X_*fd*hv*.62,Y_*fd*hv*1.1,-fd]); vel=np.stack([np.full_like(sp,vx)*M[0,0],np.full_like(sp,vx)*M[1,0],-sp],1)
    v=eki.v; w=v[None]*fr_[:,None,None]+v[None,:,2:3]*vel[:,None]*(.5/48)*1.1   # 落下方向に流れるブレ
    FL.data.vertices.foreach_set('co',(w+ctr.T[:,None]).reshape(-1,3).astype(np.float32).ravel()); FL.data.update()
    for n_,sock in enumerate(FLOW): sock.default_value=((-.5*t,-7.*t,-1.1*t),(-.5*t,-7.*t,-1.1*t),(-.6*t,-4.*t,-.9*t),(0.,-6.5*t,-.8*t),(0.,5.*t,-.4*t))[min(n_,4)]
    for l,b in zip(LAMPS,base): l.energy=b
    m=TR.matrix_world
    for o in HAL: q_=m@Vector((0,1.10,3.34)); o.location=q_+(cam.location-q_).normalized()*.16; o.hide_render=k==2
    m=CARS[2].matrix_world
    for n_,o in enumerate(TLH): o.location=m@Vector(((-1.1,1.1)[n_%2],18.25,1.42)); o.hide_render=k!=2
    for o,_ in BB: o.rotation_euler=(cam.location-o.location).to_track_quat('Z','Y').to_euler()
if __name__=='__main__':
    for i in range(A0,A1,AS_):
        fp=os.path.abspath(f'{OUTD}/f_{i:04d}.png')
        if os.path.exists(fp): continue
        t0=time.time(); setframe(i); R.filepath=fp; C.seed=i+1; bpy.ops.render.render(write_still=True); print(f'FRAME {i} {time.time()-t0:.1f}s',flush=True)
