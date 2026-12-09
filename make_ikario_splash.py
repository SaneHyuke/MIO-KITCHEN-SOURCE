from PIL import Image, ImageDraw, ImageFont
import random

W,H=1200,800
im=Image.new('RGB',(W,H),(10,12,18)); d=ImageDraw.Draw(im)
random.seed(42)
for _ in range(120):
    x=random.randint(20,W-20); y=random.randint(20,H-20); ln=random.randint(25,150)
    c=random.choice([(35,40,54),(44,48,68),(57,50,91)])
    if random.random()<.5:
        d.line((x,y,x+ln,y),fill=c,width=2); d.line((x+ln,y,x+ln,y+random.choice([-1,1])*20),fill=c,width=2)
    else:
        d.line((x,y,x,y+ln),fill=c,width=2); d.line((x,y+ln,x+20,y+ln),fill=c,width=2)
    if random.random()<.55: d.ellipse((x-4,y-4,x+4,y+4),fill=(141,126,255))

cx,cy=600,320
for r in range(170,130,-8): d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=(25,24,49),width=3)
d.rounded_rectangle((cx-125,cy-125,cx+125,cy+125),34,outline=(145,130,255),width=11)
d.rounded_rectangle((cx-105,cy-105,cx+105,cy+105),26,outline=(55,48,105),width=3)
vio=(160,145,255); cyan=(76,218,211)
d.line((540,390,540,245),fill=vio,width=15); d.line((660,245,660,390),fill=vio,width=15)
d.line((562,295,660,245),fill=vio,width=15); d.line((562,295,660,390),fill=cyan,width=15)
d.line((540,245,600,320),fill=vio,width=15)
try:
    f1=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',58)
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
except: f1=f2=None
name='IKARIO KITCHEN'; b=d.textbbox((0,0),name,font=f1); d.text(((W-(b[2]-b[0]))/2,480),name,font=f1,fill=(238,238,250))
tag='ANDROID ROM ENGINEERING SUITE'; b=d.textbbox((0,0),tag,font=f2); d.text(((W-(b[2]-b[0]))/2,560),tag,font=f2,fill=(141,151,177))
d.line((455,530,745,530),fill=(104,91,226),width=3)
d.text((520,660),'UNPACK  •  PATCH  •  REBUILD',font=f2,fill=(103,219,195))
im.save('/home/sanehyuke/MIO-KITCHEN/ikario-kitchen-splash-preview.png')
