import sys; OUTS,w,h,spp,*FRS=sys.argv[1:]; sys.argv=['x',OUTS,w,h,spp,'0','0','1']
from anim import *
R.motion_blur_shutter=float(os.environ.get('SHUTTER','.25')); os.makedirs(OUTS,exist_ok=True)
for i in map(int,FRS): t0=time.time(); setframe(i); R.filepath=os.path.abspath(f'{OUTS}/s_{i:04d}.png'); bpy.ops.render.render(write_still=True); print(f'FRAME {i} {time.time()-t0:.1f}s',flush=True)
