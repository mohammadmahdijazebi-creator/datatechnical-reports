import math
import numpy as np
from .common import Image, ImageDraw, fa, font, badge, jalali, HANDLE, names, analysis_day
INK='#122733';TEAL='#00796e';GOLD='#a45719';GRAY='#596f7d'
def snapshot(rows,symbol,classic):
    with Image.open(classic) as im: targets=[float(p) for p in im.info['Targets'].split(',') if p]
    bars=[[str(r[0])[:10],*map(float,r[2:6])] for r in rows[-250:]]
    if min(v for row in bars for v in row[1:])<=0:raise ValueError('Positive daily prices required')
    return dict(symbol=symbol,created=analysis_day().isoformat(),asof=bars[-1][0],bars=bars,targets=targets)
def price(p):return f'{p:,.0f}' if p>=100 else f'{p:,.3f}'
def draw(s):
    im=Image.new('RGB',(2000,1050),'white');d=ImageDraw.Draw(im)
    def text(x,y,t,size=28,color=INK,a='lm',bold=False):d.text((x,y),fa(t) if not t.isascii() else t,font=font(size),anchor=a,fill=color,stroke_width=int(bold))
    label={**names,'ZOB':'ذوب','VARENA':'ورنا'}.get(s['symbol'],s['symbol']);bars=s['bars'][-155:];n=len(bars)-1
    o,h,l,c=np.array([r[1:] for r in bars]).T;T=s['targets']
    text(44,51,label,53,bold=True);badge(d,65,120,21,INK);text(101,119,HANDLE,34,bold=True)
    text(44,179,'تاریخ تحلیل',28);text(225,179,jalali(s['created']),30,bold=True)
    text(44,232,'آخرین کندل',28);text(225,232,price(c[-1]),35,TEAL,bold=True);text(430,232,jalali(s['asof']),27,GRAY)
    title='تحلیل روزانه'
    text(1945,55,title,36,INK,'rm',True)
    text(1945,219,'مقاومت',24,GOLD,'rm');text(1770,219,'حمایت',24,TEAL,'rm')
    d.rectangle((1817,209,1859,229),'#ebc7a5');d.rectangle((1646,209,1688,229),'#9ed5cd')
    d.line((44,272,1956,272),'#ccd9dd',2)
    # Quantile envelopes of log-price deviations. Extend only channel geometry.
    m=min(90,n+1);x=np.arange(n+1-m,n+1);k,b=np.polyfit(x,np.log(c[-m:]),1);fit=k*x+b
    low=np.quantile(np.log(l[-m:])-fit,[.03,.20]);high=np.quantile(np.log(h[-m:])-fit,[.80,.97]);end=n+24
    def rail(i,q):return math.exp(k*i+b+q)
    bounds=[min(l),max(h),*T]+[rail(i,q) for i in [x[0],end] for q in [low[0],high[1]]]
    bot,top=np.log([min(bounds),max(bounds)]);rng=max(top-bot,.01)
    X=lambda i:round(53+i*1470/end);Y=lambda p:round(875-(math.log(p)-bot)*535/rng)
    def dash(x1,y,x2,color):
        for xx in range(x1,x2,20):d.line((xx,y,min(xx+10,x2),y),color,2)
    for q,col,edge in [(low,'#b6dfd9',TEAL),(high,'#f1d2b5',GOLD)]:
        pts=[(X(i),Y(rail(i,v))) for i,v in [(x[0],q[0]),(end,q[0]),(end,q[1]),(x[0],q[1])]];d.polygon(pts,col);d.line(pts[:2],edge,2);d.line(pts[2:],edge,2)
    for i in range(n+1):
        col=INK;xx=X(i);d.line((xx,Y(h[i]),xx,Y(l[i])),col,2)
        a,z=sorted((Y(o[i]),Y(c[i])));d.rectangle((xx-3,a,xx+3,max(a+1,z)),fill='white' if c[i]>=o[i] else col,outline=col,width=2)
    items=[(Y(v),f'{j}    {price(v)}',INK) for j,v in enumerate(T,3)]
    items.append((Y(c[-1]),'C    '+price(c[-1]),TEAL))
    last=265;items.sort()
    for j,(y,t,col) in enumerate(items):
        y2=min(886-49*(len(items)-j-1),max(y,last+49));last=y2
        dash(X(n) if col==TEAL else X(n-35),y,1523,col);d.line((1523,y,1580,y2,1612,y2),col,2);text(1630,y2,t,30,col,bold=True)
    if not T:text(1945,298,'بدون هدف فعال',24,GOLD,'rm')
    else:
        a=np.array([X(n),Y(c[-1])]);
        for i,v in enumerate(T,1):
            z=np.array([X(n+i*7),Y(v)]);length=max(1,np.linalg.norm(z-a));u=(z-a)/length
            for off in range(0,int(length),16):d.line([tuple(a+u*off),tuple(a+u*min(length,off+10))],INK,3)
            d.ellipse((z[0]-5,z[1]-5,z[0]+5,z[1]+5),INK);a=z
    for i in [0,n//3,2*n//3,n]:text(X(i),925,jalali(bars[i][0]),23,GRAY,'mm' if i else 'lm')
    return im.crop((0,0,2000,960))
