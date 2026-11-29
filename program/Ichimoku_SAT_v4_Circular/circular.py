from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

class ShiftedSheet:
    """Keep the approved formula dashboard intact, only move its rows down."""
    def __init__(self,sheet,offset):self.sheet=sheet;self.offset=offset
    def __getattr__(self,name):
        fn=getattr(self.sheet,name)
        if name not in {'write_blank','write_formula','merge_range','set_row','conditional_format'}:return fn
        def shifted(*args,**kwargs):
            a=list(args);a[0]+=self.offset
            if name in {'merge_range','conditional_format'}:a[2]+=self.offset
            return fn(*a,**kwargs)
        return shifted

def render_circles(report,datasets,symbol,folder,daily=False):
    P=Path(folder)
    font=Path(__file__).parent/'assets'/'Vazir.ttf'
    dates=' • '.join(str(rows[-1][0])+' '+str(rows[-1][1]) for rows in datasets.values() if rows)
    dates=' | '.join(dict.fromkeys(dates.split(' • ')))
    specs=[('T','تنکن‌سن',9,'tenkan.png'),('I','کیجون‌سن',26,'kijun.png'),('H','اسپن‌بی',52,'spanb.png')]
    if daily:specs=[('H','روزانه',52,'daily.png')]
    paths=[]
    from PIL import features
    rtl_options={'direction':'rtl','language':'fa'} if features.check_feature('raqm') else {}
    def shape(t):
        if rtl_options:return t
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(t))
    colors={1:'#65C78A',2:'#EF8585',3:'#C3CA78',4:'#EEAA79',5:'#E2E8F0'}
    labels={1:'صعودی',2:'نزولی',3:'ثابت صعودی',4:'ثابت نزولی',5:'خنثی'}
    names=['اسپن‌بی ۵۲','کیجون‌سن ۲۶','تنکن‌سن ۹'] if daily else [s for s in ['روزانه','یک ساعته','۳۰ دقیقه','۱۵ دقیقه','۵ دقیقه'] if any(r['sheet']==s for r in report)]
    fa=lambda s:str(s).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    S=2; W=1800; H=2100
    for col,title,period,out in specs:
     im=Image.new('RGB',(W*S,H*S),'#EDF2F7');d=ImageDraw.Draw(im)
     def text(x,y,t,size=30,fill='#16324F'):
      d.text((int(x*S),int(y*S)),shape(t),font=ImageFont.truetype(str(font),size*S),fill=fill,anchor='mm',**rtl_options)
     def box(b):return tuple(round(v*S) for v in b)
     d.rounded_rectangle(box((45,35,1755,220)),radius=30*S,fill='#16324F')
     text(900,82,f'{symbol} | نقشهٔ حلقوی {title} - علی جاذبی',52,'white')
     text(900,141,'آغاز از ساعت ۱۲ • حرکت ساعت‌گرد' if daily else f'هر حلقه: {fa(period)} مقدار • آغاز از ساعت ۱۲ • حرکت ساعت‌گرد',29,'#D8E5EF')
     text(900,192,'آخرین داده: '+dates,22,'#D8E5EF')
     cx,cy=900,950
     def point(r,a):return (cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a)))
     # Arrow indicating the actual direction of increasing index.
     d.arc(box((cx-704,cy-704,cx+704,cy+704)),start=-88,end=-61,fill='#16324F',width=5*S)
     tip=point(704,-61); a=math.radians(29)
     back=(tip[0]-23*math.cos(a),tip[1]-23*math.sin(a))
     d.polygon([tuple(v*S for v in tip),((back[0]+10*math.sin(a))*S,(back[1]-10*math.cos(a))*S),((back[0]-10*math.sin(a))*S,(back[1]+10*math.cos(a))*S)],fill='#16324F')
     for idx,name in enumerate(names):
      if daily: col,period=[('H',52),('I',26),('T',9)][idx]
      ro=650-(95 if len(names)==5 else 120)*idx;ri=ro-(80 if len(names)==5 else 98);rm=(ro+ri)/2
      rec=next((r for r in report if r['sheet']==('روزانه' if daily else name)),None)
      if rec is None:continue
      groups=rec[col]['runs'];assert sum(g[1] for g in groups)==period
      for code,count,start in groups:
       a0=-90+360*start/period;a1=-90+360*(start+count)/period
       n=max(3,int((a1-a0)*3))
       angles=[a0+(a1-a0)*j/n for j in range(n+1)]
       pts=[point(ro,a) for a in angles]+[point(ri,a) for a in reversed(angles)]
       d.polygon([(round(x*S),round(y*S)) for x,y in pts],fill=colors[code])
       p1=point(ri,a0);p2=point(ro,a0)
       d.line([(round(x*S),round(y*S)) for x,y in [p1,p2]],fill='white',width=2*S)
       x,y=point(rm,(a0+a1)/2)
       text(x,y,fa(count),27 if count==1 else 32,'#172B3A')
      # Only internal state transitions; the circular seam is not a future transition.
      for code,count,start in groups[1:]:
       angle=-90+360*start/period
       if daily or name=='روزانه': caption=fa(start)+' روز'
       else:
        minutes={'یک ساعته':60,'۳۰ دقیقه':30,'۱۵ دقیقه':15,'۵ دقیقه':5}[name]*start
        caption=fa(minutes)+' د'
       tile=Image.new('RGBA',(94*S,23*S),(0,0,0,0));td=ImageDraw.Draw(tile)
       td.rounded_rectangle((0,0,94*S-1,23*S-1),radius=5*S,fill=(255,255,255,238))
       td.text((47*S,11.5*S),shape(caption),font=ImageFont.truetype(str(font),15*S),fill='#16324F',anchor='mm',**rtl_options)
       rotation=-angle
       if math.cos(math.radians(angle))<0:rotation+=180
       tile=tile.rotate(rotation,resample=Image.Resampling.BICUBIC,expand=True)
       x,y=point(rm,angle)
       im.paste(tile,(round(x*S-tile.width/2),round(y*S-tile.height/2)),tile)
      d.ellipse(box((cx-ro,cy-ro,cx+ro,cy+ro)),outline='white',width=2*S)
      d.ellipse(box((cx-ri,cy-ri,cx+ri,cy+ri)),outline='white',width=2*S)
      # Number each ring on its start boundary without covering segment counts.
      y=cy-rm
      d.ellipse(box((cx-18,y-18,cx+18,y+18)),fill='#16324F')
      text(cx,y,fa(idx+1),22,'white')
     d.ellipse(box((cx-165,cy-165,cx+165,cy+165)),fill='#16324F')
     text(cx,cy-30,symbol,68,'white')
     text(cx,cy+45,title,31,'#D8E5EF')
     text(900,1668,'ترتیب حلقه‌ها از بیرون به داخل',32)
     for idx,name in enumerate(names):
      x=1515-idx*410 if len(names)<5 else 1550-idx*325
      d.rounded_rectangle(box((x-190,1710,x+190,1782)),radius=18*S,fill='white')
      text(x,1746,fa(idx+1)+'  |  '+name,30)
     for idx,code in enumerate([1,3,2,4,5]):
      x=1555-idx*330
      d.rounded_rectangle(box((x-150,1824,x+150,1884)),radius=13*S,fill=colors[code])
      text(x,1854,labels[code],25)
     text(900,1930,'عدد هر بخش: تعداد مقادیر متوالی • طول کمان متناسب با تعداد',29)
     text(900,2065,'بر پایهٔ داده‌های ورودی این اجرا؛ نمودارها تصویر ثابت زمان تولید هستند.',24,'#64748B')
     text(900,1980,'برچسب مرزها: زمان معاملاتی پس از آخرین کندل همان حلقه؛ «د» یعنی دقیقه.',24,'#16324F')
     text(900,2020,'وقفه‌ها و تعطیلی بازار لحاظ نشده‌اند؛ این امتداد، پیش‌بینی زمان قطعی تغییر نیست.',23,'#64748B')
     im.resize((W,H),Image.Resampling.LANCZOS).save(P/out,optimize=True)
     paths.append(P/out)
    return paths
