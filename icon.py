from PIL import Image,ImageDraw
from pathlib import Path
im=Image.new('RGBA',(1024,1024))
d=ImageDraw.Draw(im)
d.rounded_rectangle((0,0,1023,1023),195,'#0531da')
d.polygon([(105,550),(220,550),(220,450),(260,450),(260,373),(345,373),(345,450),(410,450),(410,550),(745,550),(805,482),(925,482),(775,685),(306,685),(204,644)],'white')
for x in (446,594): d.rectangle((x,435,x+118,524),'white')
for i in range(3):
 x,y=600+i*87,350-i*86
 d.rectangle((x,y,x+51,y+51),'white')
import math
for x in range(95,936):
 t=(x-95)/840
 y=727-38*math.sin(6.28*t)
 w=math.sin(math.pi*t)**.65
 d.line((x,y-54*w,x,y+33*w),'#0531da')
 d.line((x,y-5*w,x,y+44*w),'#00efff')
im.resize((512,512),Image.Resampling.LANCZOS).save('web/icon.png')
im.save('icon.ico')
