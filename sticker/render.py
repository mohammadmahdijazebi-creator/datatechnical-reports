import json, math, os, subprocess, sys
from datetime import date
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, features

ROOT=Path(__file__).resolve().parent
DAY=date.fromisoformat(sys.argv[1]).isoformat()
assert features.check('raqm'), 'Persian text shaping unavailable'
js="""const d=new Date(process.argv[1]+'T12:00:00Z');function parts(locale,calendar){return Object.fromEntries(new Intl.DateTimeFormat(locale,{calendar,timeZone:'Asia/Tehran',weekday:'long',day:'numeric',month:'long',year:'numeric'}).formatToParts(d).map(p=>[p.type,p.value]))};console.log(JSON.stringify([parts('fa-IR','persian'),parts('en-US','gregory'),parts('fa-IR','islamic-umalqura')]))"""
p,g,h=json.loads(subprocess.check_output(['node','-e',js,DAY]))
font='/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf'; bg=ImageOps.fit(Image.open(ROOT/'brand.jpg').convert('RGBA'),(512,512),method=Image.Resampling.LANCZOS)
# Leave the original lettering, bull and bear visible. Darken only the calendar area.
veil=Image.new('RGBA',bg.size); v=ImageDraw.Draw(veil)
for y in range(250,512):
 alpha=round(235*min(1,(y-250)/115)); v.line((0,y,511,y),fill=(5,20,23,alpha))
bg=Image.alpha_composite(bg,veil); d=ImageDraw.Draw(bg)
ink='#f8f1db'; brass='#e7bf78'; muted='#b3d3cb'
def text(x,y,s,n,color=ink,bold=False):
 f=ImageFont.truetype(font,n);d.text((x,y),s,font=f,anchor='mm',fill=color)
text(128,352,p['day'],67,brass,True);text(128,402,p['month']+' '+p['year'],24,ink,True)
text(379,352,p['weekday'],32,ink,True);text(379,397,g['weekday'],20,muted)
d.line((256,343,256,402),fill='#907b50',width=1)
text(128,455,f"{g['day']} {g['month']} {g['year']}",20);text(379,455,f"{h['day']} {h['month']} {h['year']}",21)
text(256,494,'t.me/CharsooyeBazarBourse',17,brass,True)
# Animate a market sparkline and a soft opening pulse; hold the calendar legible.
out=sys.argv[2]; cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','512x512','-r','24','-i','-','-an','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','0','-crf','38','-auto-alt-ref','0','-threads','2',out]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);pts=[(40,429),(107,426),(170,430),(235,421),(296,425),(359,419),(421,423),(472,416)]
for i in range(72):
 frame=bg.copy(); dr=ImageDraw.Draw(frame); pos=min(7,i/4); k=int(pos); end=pts[k] if k==7 else tuple(round(a+(b-a)*(pos-k)) for a,b in zip(pts[k],pts[k+1]));dr.line(pts[:k+1]+[end],fill='#66cea4',width=3);x,y=end;r=3+round(1.4*math.sin(i*math.pi/18));dr.ellipse((x-r,y-r,x+r,y+r),fill=brass);proc.stdin.write(frame.tobytes());
 if i==48 and len(sys.argv)>3:frame.save(sys.argv[3])
proc.stdin.close();assert proc.wait()==0 and 0<Path(out).stat().st_size<=256*1024
