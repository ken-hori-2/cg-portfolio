"""base と reflect を、光の量のまま足して1枚にする(bpy の入った Python で動かす)
usage: python combine.py 元の季節の.exr 反射の季節の.exr 出力.png [反射の強さ=1] [露出=1] [反射の彩度=1] [出力の幅 高さ]
反射の強さ1が物理どおり。上げすぎると水でなく画面に見える。"""
import sys,os,numpy as np,bpy,OpenEXR
from PIL import Image,ImageFilter
SRC=os.path.abspath(os.environ.get('TORII',os.path.dirname(os.path.abspath(__file__))+'/../../four-seasons-torii/scripts')); sys.path.insert(0,SRC)
import grade
def load(p):
    with OpenEXR.File(p) as f: ch={k:np.array(v.pixels) for q in f.parts for k,v in q.channels.items()}
    k=next(k for k in ch if k.endswith('Combined')) if any(k.endswith('Combined') for k in ch) else None
    if k: return ch[k][...,:3].astype(np.float32),ch
    g=lambda c:next(v for n,v in ch.items() if n.endswith('Combined.'+c)); return np.stack([g(c) for c in 'RGB'],-1).astype(np.float32),ch
a,ca=load(sys.argv[1]); b,_=load(sys.argv[2]); out=os.path.abspath(sys.argv[3]); o=[float(x) for x in sys.argv[4:]]; gain,ex,sat=(o+[1,1,1][len(o):])[:3]
m=next(v for n,v in ca.items() if 'WATER' in n).astype(np.float32); m=m[...,0] if m.ndim==3 else m
m=np.clip((grade.blur(np.clip(m,0,1)[...,None],.7*m.shape[0]/1280)[...,0]-.22)/.78,0,1)   # 範囲の縁はサンプルが少なくギザつくので、ならして半画素ほど内側へ寄せる
# 水底に透ける石は、物理どおりでも画面では汚れに見える。手前の水面だけ、水底の明るさを大きくならして消す(水の範囲の中だけを平均する)
k=m[...,None]; s0=60*m.shape[0]/1280; q=grade.blur(a*k,s0)/np.maximum(grade.blur(k,s0),.02); y=np.clip((np.linspace(0,1,m.shape[0],dtype=np.float32)-.58)/.08,0,1)[:,None,None]; y=y*y*(3-2*y)*k**4; a=a*(1-y)+q*y
l=(b@np.array([.2126,.7152,.0722],np.float32))[...,None]; b=np.maximum(l+(b-l)*sat,0)
c=a+b*np.clip(m,0,1)[...,None]*gain; h,w,_=c.shape
S=bpy.context.scene; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=ex; S.render.image_settings.file_format='PNG'
im=bpy.data.images.new('c',w,h,float_buffer=True,is_data=False); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.dstack([c,np.ones((h,w),np.float32)])[::-1].astype(np.float32).ravel()); im.save_render(out,scene=S)
p=Image.open(out).convert('RGB')
if len(o)>4: p=p.resize((int(o[3]),int(o[4])),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,45,2))
grade.grade(p,0).save(out); print('水の範囲',f'{float(m.mean()):.0%}','保存',out)
