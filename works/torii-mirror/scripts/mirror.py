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
def setframe(i):
    t=i/24; p=Vector((0,CAMY0+.25*t,CAMZ+.006*math.sin(2*math.pi*t/1.75))); cam.location=p
    cam.rotation_euler=(math.pi/2-math.atan((.5-HORIZON)*36/LENS),0,0); cd.lens=LENS; cd.dof.focus_distance=GATE-p.y; cd.dof.aperture_fstop=4
    G['FO'].data.vertices.foreach_set('co',G['cull'](G['flakes'](t+3),p).ravel()); G['FO'].data.update()
    for l,h in G['LAMPS']: l.energy=G['CFG']['lamp']*(1+.10*math.sin(7*t+h)+.06*math.sin(17.3*t+h*2))
    for sock,k in G['WAVE']: sock.default_value=t*k
# ---------- 水の材質を、反射とそれ以外に分ける ----------
wt=G['WATER'].node_tree; nd=wt.nodes
gl=next(n for n in nd if n.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC')); fogmix=next(l.to_node for l in wt.links if l.from_node.type=='EMISSION'); fog=next(n for n in nd if n.type=='EMISSION')
V=S.view_layers[0]; BLACK=(0,0,0,1)
if MODE=='base':
    gl.inputs[0].default_value=BLACK
    a=V.aovs.add(); a.name='WATER'; a.type='VALUE'; n=nd.new('ShaderNodeOutputAOV'); n.aov_name='WATER'; n.inputs['Value'].default_value=1
else:
    fog.inputs[0].default_value=BLACK                                   # 霧で弱まる分だけ残す(霧の色は base 側にある)
    top=next(l.from_node for l in wt.links if l.to_node==fogmix and l.from_node.type=='MIX_SHADER')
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
