"""動画の連番を描く  usage: EKI_ANIM=1 python anim.py OUT W H SPP start end step
前半: ホームへ列車が来る / 後半: 反対側から見た、遠ざかる尾灯(切替は assemble.py の蒸気で隠す)"""
import sys,os; os.environ['EKI_ANIM']='1'
A0,A1,AS_=map(int,sys.argv[5:8]); OUTD=sys.argv[1]; sys.argv=['eki.py',*sys.argv[1:5],'B']
from eki import *; from eki import _plain
import eki
FPS,NF_,CUT=24,240,131     # CUT 以降が後半の視点
def y1(t): return 125-33*t+1.85*t*t
def y2(t): u=t-CUT/FPS; return 39-(8.5*u+1.15*u*u)-17-2*18.6-18
def yt(i): t=i/FPS; return y1(t) if i<CUT else y2(t)
S.render.fps=FPS; S.frame_start,S.frame_end=0,NF_
for i in range(-1,NF_+2):
    consist(yt(i))
    for o in [TR]+CARS: o.keyframe_insert('location',frame=i); o.keyframe_insert('rotation_euler',frame=i)
C.volume_biased=True; C.volume_step_rate=2; C.volume_max_steps=64   # 煙の計算を軽くする
R.use_motion_blur=True; R.motion_blur_shutter=.5
train(28.5); 
for o in [TR]+CARS: pass
HAL=[o for o,_ in BB]; TLH=[bill(HALO,(0,0,0),.55,(1,.06,.02),1.5) for _ in range(2)]+[bill(HALO,(0,0,0),2.6,(1,.05,.02),.10) for _ in range(2)]
from mathutils import Matrix
base=[l.energy for l in LAMPS]
r=np.random.default_rng(77); sp=r.uniform(.8,1.45,len(FD0)); ph=r.random(len(FD0))*6.28
def gust(t):   # 列車の通過風で雪が流される(積分値)
    a=np.linspace(0,t,80); g=1.0+5.5*np.exp(-((a-5.0)/.55)**2); return float(np.trapezoid(g,a)),1.0+5.5*math.exp(-((t-5.0)/.55)**2)
def setframe(i):
    S.frame_set(i); t=i/FPS; y0=yt(i); near=math.exp(-((y0-9.7)/9)**2) if i<CUT else math.exp(-(t-CUT/FPS)/.35)
    j=.010*near; sh=lambda f,p: j*(math.sin(f*t+p)+.6*math.sin(2.3*f*t+p*2))
    if i<CUT: e=t/5.4; e=e*e*(3-2*e); p=Vector((2.36,9.62+.6*e,2.44+.06*e)); q=Vector((2.05-.25*e,32,2.82)); cd.lens=30; cd.dof.focus_distance=17
    else: u=(t-CUT/FPS)/4.6; p=Vector((2.42,33.7-.5*u,2.46)); q=Vector((1.62,11,2.80)); cd.lens=30; cd.dof.focus_distance=22
    cd.dof.aperture_fstop=3.2; cam.location=p; q=q+Vector((sh(41,0)*8,0,sh(53,1)*8)); cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()
    M=np.array(cam.rotation_euler.to_matrix()); fd,fr_=FD0,FR0*.62; hv=36/cd.lens; G,g=gust(t)
    sx=1 if i<CUT else -1; vx=-.28*g*sx; X_=np.mod(fu+.5+(-.28*G*sx+.10*np.sin(ph+1.7*t))/(fd*hv*.62),1)-.5; Y_=np.mod(fv+.5-sp*t/(fd*hv*1.1),1)-.5
    ctr=np.array(p)[:,None]+M@np.stack([X_*fd*hv*.62,Y_*fd*hv*1.1,-fd]); vel=np.stack([np.full_like(sp,vx)*M[0,0],np.full_like(sp,vx)*M[1,0],-sp],1)
    v=eki.v; w=v[None]*fr_[:,None,None]+v[None,:,2:3]*vel[:,None]*(.5/48)*1.1   # 落下方向に流れるブレ
    FL.data.vertices.foreach_set('co',(w+ctr.T[:,None]).reshape(-1,3).astype(np.float32).ravel()); FL.data.update()
    for k,sock in enumerate(FLOW): sock.default_value=((-.5*t,-7.*t,-1.1*t) if k==0 else (-.6*t,-4.*t,-.9*t))
    for l,b in zip(LAMPS,base): l.energy=b
    m=TR.matrix_world
    for o in HAL: o.location=m@Vector((0,.7,3.34)); o.hide_render=i>=CUT
    m=CARS[2].matrix_world
    for k,o in enumerate(TLH): o.location=m@Vector(((-1.1,1.1)[k%2],18.25,1.42)); o.hide_render=i<CUT
    for o,_ in BB: o.rotation_euler=(cam.location-o.location).to_track_quat('Z','Y').to_euler()
if __name__=='__main__':
    for i in range(A0,A1,AS_):
        fp=os.path.abspath(f'{OUTD}/f_{i:04d}.png')
        if os.path.exists(fp): continue
        t0=time.time(); setframe(i); R.filepath=fp; C.seed=i+1; bpy.ops.render.render(write_still=True); print(f'FRAME {i} {time.time()-t0:.1f}s',flush=True)
