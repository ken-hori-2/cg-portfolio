"""冒頭に一言だけ入れた版を作る。頭から出し、3秒で消え、ループの直前に戻る
usage: python caption.py 字幕なし.mp4 音.wav 出力.mp4 書体.ttf [言葉]   (pillow と ffmpeg が必要)"""
import sys,subprocess,tempfile,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
V,A,O,FONT=sys.argv[1:5]; TXT=sys.argv[5] if len(sys.argv)>5 else '水面の中だけ、春。'
W,H=1080,1920; f=ImageFont.truetype(FONT,64); sp=10; ws=[f.getlength(c) for c in TXT]; x=(W-sum(ws)-sp*(len(TXT)-1)+ws[-1]*.5)/2; y=285   # 上14%の下、鳥居の上
m=Image.new('L',(W,H)); d=ImageDraw.Draw(m)
for c,w in zip(TXT,ws): d.text((x,y),c,255,font=f); x+=w+sp
sh=m.filter(ImageFilter.GaussianBlur(16)).point(lambda v:min(255,int(v*1.1))); im=Image.new('RGBA',(W,H),(8,18,34,0)); im.putalpha(sh.point(lambda v:int(v*.6)))
t=Image.new('RGBA',(W,H),(246,248,252,0)); t.putalpha(m); im=Image.alpha_composite(im,t); p=os.path.join(tempfile.mkdtemp(),'t.png'); im.save(p)
# 出だしは1コマ目から読める。終わりの0.4秒で戻して、輪にする
fc=("[1:v]format=rgba,split[a][b];[a]fade=t=out:st=2.5:d=0.5:alpha=1[a];[b]fade=t=in:st=7.58:d=0.4:alpha=1[b];"
    "[0:v][a]overlay=0:0:enable='lt(t,3.05)'[v];[v][b]overlay=0:0:enable='gte(t,7.55)',format=yuv420p[v]")
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',V,'-loop','1','-framerate','24','-t','8','-i',p,'-i',A,'-filter_complex',fc,'-map','[v]','-map','2:a','-c:v','libx264','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-t','8','-movflags','+faststart',O],check=True)
