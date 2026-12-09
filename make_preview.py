from PIL import Image, ImageDraw, ImageFont
import random, math

W,H=1600,1000
im=Image.new('RGB',(W,H),(13,16,22)); d=ImageDraw.Draw(im)
random.seed(7)
try:
    regular=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
    bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    big=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34)
    small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
except:
    regular=bold=big=small=None

def rr(box,r,fill,outline=None,w=1): d.rounded_rectangle(box,r,fill=fill,outline=outline,width=w)
def txt(x,y,s,font=regular,fill=(220,224,234)): d.text((x,y),s,font=font,fill=fill)

# faint circuit background
for _ in range(75):
    x=random.randint(300,W-30); y=random.randint(70,H-20); ln=random.randint(40,180)
    col=(30,38,48)
    if random.random()<.5:
        d.line((x,y,x+ln,y),fill=col,width=2); d.line((x+ln,y,x+ln,y+random.choice([-1,1])*22),fill=col,width=2)
    else:
        d.line((x,y,x,y+ln),fill=col,width=2); d.line((x,y+ln,x+22,y+ln),fill=col,width=2)
    d.ellipse((x-4,y-4,x+4,y+4),fill=(100,91,210))

# top bar
d.rectangle((0,0,W,72),fill=(18,22,30)); d.line((0,72,W,72),fill=(49,58,72),width=1)
txt(28,21,'MIO',big,(151,143,255)); txt(111,27,'KITCHEN',bold,(238,240,248)); txt(280,29,'TECH EDITION  •  V6.2',small,(112,126,148))
rr((1345,18,1570,53),17,(26,34,43),(76,89,107)); d.ellipse((1362,29,1374,41),fill=(82,232,172)); txt(1386,27,'SYSTEM READY',small,(170,244,213))

# sidebar
d.rectangle((0,72,260,H),fill=(17,21,28)); d.line((260,72,260,H),fill=(42,50,62),width=2)
items=[('⌂','Overview'),('◈','ROM Workspace'),('↗','Unpack / Repack'),('⚙','Image Tools'),('✦','Plugins'),('▣','Terminal')]
for i,(ico,label) in enumerate(items):
    y=126+i*64
    if i==0: rr((16,y-12,244,y+38),12,(45,42,76),(103,92,215))
    txt(35,y,ico,bold,(158,148,255) if i==0 else (124,139,157)); txt(72,y,label,bold if i==0 else regular,(240,242,248) if i==0 else (169,179,193))
txt(30,850,'WORKSPACE',small,(88,105,125)); txt(30,884,'SaneHyuke / MIO-KITCHEN',small,(153,163,177)); txt(30,920,'Linux • x86_64',small,(101,231,183))

# main header
txt(305,116,'ROM WORKSPACE',big,(239,242,249)); txt(306,160,'Build, inspect and patch your Android images.',regular,(139,151,169))
rr((1260,108,1568,156),12,(28,32,44),(72,82,101)); txt(1282,121,'DEVICE PROFILE',small,(115,130,151)); txt(1282,136,'Pixel 8 Pro  •  Android 15',small,(218,223,234))

# hero card
rr((305,205,1568,405),18,(23,28,38),(62,73,91))
rr((335,235,690,375),14,(31,36,49),(74,65,143))
txt(365,260,'DROP A ROM IMAGE',bold,(234,235,246)); txt(365,300,'Drag boot.img, super.img or',regular,(151,162,181)); txt(365,330,'payload.bin here to begin.',regular,(151,162,181)); rr((365,352,560,376),12,(91,78,193)); txt(394,354,'＋  CHOOSE FILE',small,(255,255,255))
txt(740,243,'ACTIVE PIPELINE',small,(128,141,161)); txt(740,276,'Ready for your next build',bold,(228,232,243)); txt(740,321,'Automatic context + fs_config patching enabled',regular,(156,167,184));
for i,(label,sub) in enumerate([('1  IMPORT','select image'),('2  INSPECT','analyze partitions'),('3  EXPORT','build output')]):
    x=740+i*240; d.ellipse((x,350,x+28,378),fill=(106,92,226)); txt(x+9,353,str(i+1),small,(255,255,255)); txt(x+42,347,label,small,(225,229,238)); txt(x+42,368,sub,small,(116,131,150))

# cards
txt(305,450,'QUICK ACTIONS',bold,(226,231,240))
cards=[('UNPACK','Extract Android images','↙',(104,91,226)),('REPACK','Create production image','↗',(56,190,197)),('PATCH','Apply safe modifications','✦',(228,127,93))]
for i,(a,b,ic,c) in enumerate(cards):
    x=305+i*335; rr((x,490,x+305,625),16,(24,30,40),(57,68,84)); d.ellipse((x+22,516,x+68,562),fill=c); txt(x+35,525,ic,bold,(255,255,255)); txt(x+85,512,a,bold,(236,239,247)); txt(x+85,548,b,small,(145,157,173)); txt(x+22,592,'OPEN TOOL  →',small,c)

# bottom panels
rr((305,670,1010,938),16,(21,27,36),(55,66,82)); txt(332,700,'RECENT WORKSPACES',bold,(225,230,240));
rows=[('lineage-os-22.1','super.img','Ready','2 min ago'),('pixel_boot_test','boot.img','Patched','Yesterday'),('vendor_debug','vendor.img','Exported','Dec 07')]
for i,row in enumerate(rows):
    y=750+i*57; d.line((332,y-13,980,y-13),fill=(43,52,66),width=1); txt(332,y,row[0],regular,(221,225,234)); txt(605,y,row[1],small,(139,153,171)); txt(752,y,row[2],small,(105,229,177) if row[2]=='Ready' else (173,153,255)); txt(875,y,row[3],small,(118,132,149))
rr((1040,670,1568,938),16,(21,27,36),(55,66,82)); txt(1068,700,'SYSTEM TELEMETRY',bold,(225,230,240));
stats=[('CPU','18%','1040,770'),('MEMORY','3.2 / 16 GB','1040,828'),('TOOLS','42 ready','1040,886')]
for label,val,pos in stats:
    x,y=map(int,pos.split(',')); txt(x,y-5,label,small,(119,136,154)); txt(x+270,y-7,val,regular,(218,224,235)); d.line((x,y+26,x+450,y+26),fill=(50,61,75),width=6)
    d.line((x,y+26,x+random.randint(100,380),y+26),fill=(115,101,232),width=6)
txt(305,968,'MIO-KITCHEN  •  ALWAYS FREE, USERS FIRST',small,(93,106,123))
im.save('/home/sanehyuke/MIO-KITCHEN/mio-kitchen-tech-preview.png')
