"""リールの表紙。左=制作画面、右=完成。usage: python3 mk/cover.py OUT.jpg [コマ番号]
プロフィール一覧で見える中央の3:4(y=240〜1680)に、題名と機関車を収める"""
import sys; OUT=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 145
import numpy as np; from PIL import Image,ImageDraw
from reel import F,W,H,film,viz
X=392; CROP=(0,0,1010,1796)      # 分割線は除煙板の右端。完成側に顔と前照灯が丸ごと入る
fit=lambda a:a.crop(CROP).resize((W,H),Image.LANCZOS); WHITE=(250,250,250); im=fit(film(N)); im.paste(fit(viz('D',N)).crop((0,0,X,H)),(0,0))
m=np.clip((np.arange(H)-1180)/380,0,1); m=(m*m*(3-2*m)*.88*255).astype(np.uint8); im=Image.composite(Image.new('RGB',(W,H),(6,8,14)),im,Image.fromarray(np.repeat(m[:,None],W,1)))
d=ImageDraw.Draw(im); d.rectangle([X-2,0,X+2,1330],fill=WHITE); d.text((W/2,1450),'STEAM & SNOW',font=F('BebasNeue-Regular.ttf',222),fill=WHITE,anchor='mm')
f=F('Montserrat.ttf',38,500); s='BLENDER  ×  CLAUDE'; w=sum(d.textlength(c,font=f)+6 for c in s)-6; x=(W-w)/2
for c in s: d.text((x,1590),c,font=f,fill=WHITE,anchor='lm'); x+=d.textlength(c,font=f)+6
im.save(OUT,quality=94)
