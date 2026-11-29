"""Fibonacci overview from the same saved daily closes as the chart engines."""
from pathlib import Path
from datetime import date, timedelta
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont
from bidi.algorithm import get_display
import arabic_reshaper
import sys
PROG=Path(__file__).resolve().parent/'program'
sys.path.insert(0,str(PROG))
from build_report import zigzag, fib_groups

DASH=('—',)

def cells(target):
    path,=target.glob('*_Dashboard_Final.xlsx');wb=load_workbook(path,read_only=True,data_only=True)
    try:
        data=[]
        for t,_,o,h,l,c in wb['روزانه'].iter_rows(min_row=2,max_col=6,values_only=True):
            if t is None:break  # dashboard appends empty formatted rows
            data.append((date.fromisoformat(str(t)[:10]),float(c)))
        data.sort()
    finally:wb.close()
    cutoff=data[-1][0]-timedelta(days=1460);y=[c for d,c in data if d>=cutoff];close=y[-1]
    def piv(t,n):
        z=zigzag(y,t);seq=[z[i:i+n] for i in range(len(z)-n+1) if z[i][1]=='low'];return [y[i] for i,_ in seq[-1]] if seq else []
    abc=piv(.12,3);p=[]
    for t in (.12,.1,.08,.06,.04,.03,.02,.01,.005):
        p=piv(t,7)
        if p:break
    if not p or not abc: return [(f'{close:,.0f}',),*([DASH]*6)]
    a,b,c=abc
    lev,groups=fib_groups(*p,close,.0075)
    def fmt(g):
        lo,hi=g[0]['price'],g[-1]['price']; price=f'{lo:,.0f}' if round(lo)==round(hi) else f'{lo:,.0f} – {hi:,.0f}'
        return (price,*(r['family']+(f" {r['ratio']:g}" if r['ratio'] else '') for r in g))
    supports=[g for g in groups if g[-1]['price']<=close]; sing=[]
    for r in reversed(lev.to_dict('records')):
        if r['price']>close or any(abs(r['price']/q['price']-1)<.0075 for g in supports+sing for q in g):continue
        sing.append([r]);
        if len(supports+sing)>=3:break
    support=sorted((supports+sing)[:3],key=lambda g:-g[-1]['price']);res=[];prev=0
    for ratio in (1.272,1.68,2.68):
        value=c+ratio*(b-a); choices=[g for g in groups if max(prev,close)<=g[0]['price'] and g[-1]['price']<=value and g[0]['price']>prev]
        res.append(DASH if close>value or close<=c else fmt(min(choices,key=lambda g:g[0]['price'])) if choices else (f'{value:,.0f}',f'فیبوی ساختار {ratio:g}'))
        prev=value
    return [(f'{close:,.0f}',),*res,*[fmt(g) for g in support],*([DASH]*(3-len(support)))]

WIDTHS=(64,155,145,245,245,245,245,245,245)
HEAD=('ردیف','نماد','آخرین کلوز','مقاومت ۱','مقاومت ۲','مقاومت ۳','حمایت ۱','حمایت ۲','حمایت ۳')

def render(folder,rows):
    data=[[(t.name.split('-',1)[0].lstrip('0') or '0',),(s,),*cells(t)] for s,t in rows]
    font=ImageFont.truetype(str(PROG/'Vazir.ttf'),24,layout_engine=ImageFont.Layout.BASIC); small=ImageFont.truetype(str(PROG/'Vazir.ttf'),19,layout_engine=ImageFont.Layout.BASIC)
    def visual(s):return get_display(arabic_reshaper.reshape(s)) if any('\u0600'<=c<='\u06ff' for c in s) else s
    def draw(records):
        hs=[max(66,12+max(map(len,r))*28) for r in records];W=sum(WIDTHS);im=Image.new('RGB',(W,120+sum(hs)), '#f1f5f8');d=ImageDraw.Draw(im)
        def line(s,x,y,f,ink,width):
            text=visual(s)
            while f.getlength(text)>width-8 and f.size>10:f=f.font_variant(size=f.size-1)
            d.text((x,y),text,font=f,fill=ink,anchor='mm')
        line(f'کلوز، مقاومت و حمایت | {len(records)} نماد | ردیف {records[0][0][0]} تا {records[-1][0][0]}',W//2,32,font,'#17374b',W)
        y=65
        for i,(r,h) in enumerate(zip([[ (v,) for v in HEAD]]+records,[55]+hs)):
            x=W
            for j,(content,w) in enumerate(zip(r,WIDTHS)):
                color=('#16394a' if j<3 else '#823e43' if j<6 else '#17665c') if i==0 else ('white' if i%2 else '#edf4f5');d.rectangle((x-w,y,x-1,y+h-1),fill=color,outline='#c8d7d9')
                for k,text in enumerate(content):line(text,x-w//2,y+h/2+(k-(len(content)-1)/2)*28,small if k else font,'white' if not i else '#193447',w)
                x-=w
            y+=h
        return im
    for i in range(0,len(data),12):
        page=data[i:i+12];path=folder/f'000-Market-Overview-{i//12+1:03d}-{len(page)}-symbols.png'
        with draw(page) as im: im.save(path)
        yield path
