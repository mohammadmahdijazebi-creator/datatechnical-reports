from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,PngImagePlugin
from datetime import date
import jdatetime
from adaptive_waves import fa
ROOT=Path(__file__).resolve().parent
HANDLE='@CharsooyeBazarBourse'
def jalali(s):return jdatetime.date.fromgregorian(date=date.fromisoformat(str(s)[:10])).strftime('%Y/%m/%d')
def font(size):return ImageFont.truetype(str(ROOT/'Vazir.ttf'),size,layout_engine=ImageFont.Layout.BASIC)
def badge(d,x,y,r,color):
    d.ellipse((x-r,y-r,x+r,y+r),fill=color)
    d.polygon([(x+r*a/15,y+r*b/15) for a,b in [(-10,0),(10,-8),(7,8),(0,4),(-3,7),(-3,2),(6,-5),(-5,1)]],fill='white')
def mark(im):
    s=im.width/1785; w=Image.new('RGBA',(int(813*s),int(100*s)));d=ImageDraw.Draw(w)
    badge(d,47*s,50*s,36*s,'#326879');d.text((98*s,48*s),HANDLE,font=font(round(58*s)),anchor='lm',fill='#326879')
    w=w.rotate(16,expand=True,resample=Image.Resampling.BICUBIC);w.putalpha(w.getchannel('A').point(lambda a:a*.13))
    im.paste(w,(int(im.width*.47-w.width/2),int(im.height*.33-w.height/2)),w)
def efg(path,day,close,edited=False):
    with Image.open(path) as src:im=src.convert('RGB');meta=src.info
    mark(im);d=ImageDraw.Draw(im);ink='#173e4b';x=im.width*.077
    badge(d,x+26,44,25,'#249dcf');d.text((x+67,43),HANDLE,font=font(41),fill=ink,anchor='lm',stroke_width=1)
    y=min(117,round(im.height*.064))
    for dx,word in [(0,'تاریخ ویرایش' if edited else 'تاریخ تحلیل'),(370,'آخرین کندل')]:d.text((x+dx,y),fa(word),font=font(30),fill=ink,anchor='lm')
    d.text((x+172,y),jalali(date.today()),font=font(31),fill=ink,anchor='lm');d.text((x+526,y),f'{close:,.0f}   |   {jalali(day)}',font=font(33),fill=ink,anchor='lm')
    info=PngImagePlugin.PngInfo()
    for k,v in meta.items():
        if isinstance(v,str):info.add_text(k,v)
    im.save(path,pnginfo=info,dpi=(200,200))
