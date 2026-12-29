"""Animation layer. Replace draw() to change the look; the pipeline stays the same."""
import math
from PIL import ImageFont
from pathlib import Path
_C=[Path(__file__).with_name("Poppins-Bold.ttf"),Path("C:/Windows/Fonts/arialbd.ttf"),Path("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf")]
FONT=str(next(p for p in _C if p.exists()))
F=lambda s:ImageFont.truetype(FONT,s)
RED,WHITE,TEAL,YEL=(235,64,70),(245,245,245),(45,200,180),(255,214,60)
def text(d,y,s,size,col=WHITE): d.text((540,y),s,font=F(size),fill=col,anchor="mm",stroke_width=6,stroke_fill=(0,0,0))
def airway(d,gap):
    for side in (-1,1):
        pts=[(540+side*(gap+170*(abs(y-850)/400)**2),y) for y in range(450,1251,20)]
        d.line(pts,fill=(255,120,130),width=60,joint="curve")
def draw(d,sc,p,lt):
    e=1-(1-min(p,1))**3; pulse=1+.06*math.sin(lt*12)
    if sc=="throat": airway(d,180-145*e); text(d,330,"AIRWAY",70)
    elif sc=="open": airway(d,35+145*e); text(d,330,"AIRWAY OPENS",70,TEAL)
    elif sc=="clock":
        d.ellipse((240,550,840,1150),outline=WHITE,width=30); a=lt*7-math.pi/2
        d.line((540,850,540+240*math.cos(a),850+240*math.sin(a)),fill=RED,width=28); text(d,330,"MINUTES",100,RED)
    elif sc=="alarm":
        r=260*pulse
        for i in range(3):
            q=r+60+((lt*300+i*110)%330); d.ellipse((540-q,850-q,540+q,850+q),outline=(130,40,55),width=10)
        d.ellipse((540-r,850-r,540+r,850+r),fill=RED); text(d,850,"PANIC",110)
    elif sc in("bp_down","bp_up"):
        up=sc=="bp_up"; c=TEAL if up else RED; level=.2+.7*(e if up else 1-e)
        d.rounded_rectangle((420,450,660,1200),60,outline=WHITE,width=18)
        d.rounded_rectangle((450,1170-level*690,630,1170),35,fill=c); text(d,330,"BLOOD PRESSURE",70,c)
    elif sc=="pen":  # generic auto-injector, no brand design
        d.rounded_rectangle((650,500,1010,1300),150,fill=(196,142,112))
        x=80+330*e
        d.rounded_rectangle((x,810,x+210,900),40,fill=(150,110,230)); d.rectangle((x+210,835,x+250,875),fill=WHITE)
        if p>.6: text(d,650,"CLICK!",110,YEL)
        text(d,330,"OUTER THIGH",80)
    elif sc=="three":
        n=min(3,1+int(p*3)); d.arc((240,550,840,1150),-90,-90+360*min(p,1),fill=YEL,width=45); text(d,850,str(n),300,YEL); text(d,330,"HOLD",100)
    elif sc=="warn":
        s=pulse; d.polygon([(540,850-330*s),(540-340*s,850+260*s),(540+340*s,850+260*s)],fill=YEL)
        d.rounded_rectangle((510,700,570,930),25,fill=(20,20,20)); d.ellipse((505,965,575,1035),fill=(20,20,20))
    elif sc=="call":
        r=300*pulse; d.ellipse((540-r,850-r,540+r,850+r),fill=RED); text(d,800,"CALL",130); text(d,940,"NOW",130)
        text(d,330,"911 · 999 · 112",80)
