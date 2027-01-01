"""検品用に複数画像を横に並べる。usage: python contact_sheet.py out.png HEIGHT img1 img2 ..."""
import sys
from PIL import Image
h=int(sys.argv[2]); im=[Image.open(p).convert('RGB') for p in sys.argv[3:]]; im=[i.resize((i.width*h//i.height,h)) for i in im]
c=Image.new('RGB',(sum(i.width for i in im),h)); x=0
for i in im: c.paste(i,(x,0)); x+=i.width
c.save(sys.argv[1])
