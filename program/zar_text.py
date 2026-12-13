"""Paint Persian once, independently of Matplotlib's automatic text shaping."""
from io import BytesIO
from pathlib import Path
from itertools import groupby
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path
from matplotlib.ft2font import FT2Font
import arabic_reshaper
from bidi.algorithm import get_display

ROOT=Path(__file__).resolve().parent
FONTS=[ROOT/'BZAR.TTF',ROOT/'BZARBOLD.TTF']
MAPS=[FT2Font(str(p)).get_charmap() for p in FONTS]
DIGITS=str.maketrans('0123456789,٬٫•|','۰۱۲۳۴۵۶۷۸۹,,.··')

@lru_cache(maxsize=96)
def font(bold,px,latin):
    path=FONTS[bold]
    if latin:
        path=Path(get_data_path())/'fonts/ttf'/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
        px=round(px*.68)
    return ImageFont.truetype(str(path),px,layout_engine=ImageFont.Layout.BASIC)

class Zar:
    def __init__(self): self.lines=[]
    def line(self,x,y,text,size,color,bold=False,align='right',limit=.87):
        visual=get_display(arabic_reshaper.reshape(text.translate(DIGITS)),base_dir='R')
        self.lines.append((x,y,visual,size,color,bold,align,limit))
    def save(self,fig):
        buf=BytesIO();fig.savefig(buf,dpi=150,format='png');buf.seek(0)
        with Image.open(buf) as im:
            draw=ImageDraw.Draw(im)
            for x,y,text,size,color,bold,align,limit in self.lines:
                groups=[(''.join(g),latin) for latin,g in groupby(text,lambda c:ord(c) not in MAPS[bold])]
                px=round(size*150/72*(1.15 if bold else 1.42))
                while True:
                    runs=[(s,font(bold,px,latin)) for s,latin in groups]
                    width=sum(f.getlength(s) for s,f in runs)
                    if width<=limit*im.width or px<=10:break
                    px=max(10,int(px*limit*im.width/width))
                left=x*im.width-width*{'left':0,'right':1,'center':.5}[align]
                baseline=(1-y)*im.height+px*.22
                for s,f in runs:
                    draw.text((round(left),round(baseline)),s,fill=color,font=f,anchor='ls')
                    left+=f.getlength(s)
            result=BytesIO();im.save(result,format='PNG');result.seek(0);return result
