"""リールの表紙(1080x1920)。左=制作画面、右=完成。同じカメラ位置のコマを並べるので、鳥居が中央でつながる
usage: python cover.py 制作過程の連番 四季本編の連番 出力.jpg      (プロフィール一覧で見える中央3:4に題名と鳥居を収める)"""
import sys,numpy as np; from PIL import Image,ImageDraw; OUT=sys.argv[3]; sys.argv=['',sys.argv[1],sys.argv[2]]
import mk_video as M,hud as U
W,H=1080,1920; f=457; c=W//2
im=Image.fromarray(M.season(0,M.K.idx(f),f).clip(0,255).astype(np.uint8)); im.paste(Image.fromarray(M.view(f).astype(np.uint8)).crop((0,0,c,H)),(0,0))
m=np.clip((np.arange(H)-1120)/360,0,1); m=(m*m*(3-2*m)*225).astype(np.uint8); im=Image.composite(Image.new('RGB',(W,H),(6,8,14)),im,Image.fromarray(np.repeat(m[:,None],W,1)))
d=ImageDraw.Draw(im); d.rectangle([c-2,0,c+1,1330],fill=U.WHITE); d.text((c,1450),U.T,font=U.F('BebasNeue-Regular',226),fill=U.WHITE,anchor='mm'); U.tracked(d,1600,'BLENDER  ×  CLAUDE',U.F('ZenKakuGothicNew-Regular',40),6,U.WHITE)
im.save(OUT,quality=95)
