"""Immutable local Classic snapshots, separate from the delivery bundle."""
import json, re, tempfile, shutil, math
from datetime import datetime
import numpy as np
from brand21 import Image,ImageDraw,Path,ROOT,fa,font,badge,jalali,HANDLE
from adaptive_waves import names
INK='#122733';TEAL='#00796e';GOLD='#a45719';GRAY='#596f7d'
def snapshot(rows,symbol,classic,replay=False):
    with Image.open(classic) as im: targets=[float(p) for p in im.info['Targets'].split(',') if p]
    bars=[[str(r[0])[:10],*map(float,r[2:6])] for r in rows[-250:]]
    if min(v for row in bars for v in row[1:])<=0:raise ValueError('Positive daily prices required')
    return dict(symbol=symbol,created=datetime.now().astimezone().isoformat(),asof=bars[-1][0],bars=bars,targets=targets,replay=replay)
def price(p):return f'{p:,.0f}' if p>=100 else f'{p:,.3f}'
def draw(s,old=None):
    im=Image.new('RGB',(2000,1050),'white');d=ImageDraw.Draw(im)
    def text(x,y,t,size=28,color=INK,a='lm',bold=False):d.text((x,y),fa(t) if not t.isascii() else t,font=font(size),anchor=a,fill=color,stroke_width=int(bold))
    label={**names,'ZOB':'ذوب','VARENA':'ورنا'}.get(s['symbol'],s['symbol']);bars=s['bars'][-155:];n=len(bars)-1
    o,h,l,c=np.array([r[1:] for r in bars]).T;T=s['targets'];before=old['targets'] if old else []
    text(44,51,label,53,bold=True);badge(d,65,120,21,INK);text(101,119,HANDLE,34,bold=True)
    text(44,179,'تاریخ تحلیل',28);text(225,179,jalali(s['created']),30,bold=True)
    text(44,232,'آخرین کندل',28);text(225,232,price(c[-1]),35,TEAL,bold=True);text(430,232,jalali(s['asof']),27,GRAY)
    title='بازسازی تاریخی' if s.get('replay') else ('به‌روزرسانی' if old else 'تحلیل روزانه')
    text(1945,55,title,36,INK,'rm',True)
    text(1945,219,'مقاومت',24,GOLD,'rm');text(1770,219,'حمایت',24,TEAL,'rm')
    d.rectangle((1817,209,1859,229),'#ebc7a5');d.rectangle((1646,209,1688,229),'#9ed5cd')
    d.line((44,272,1956,272),'#ccd9dd',2)
    # Quantile envelopes of log-price deviations. Extend only channel geometry.
    m=min(90,n+1);x=np.arange(n+1-m,n+1);k,b=np.polyfit(x,np.log(c[-m:]),1);fit=k*x+b
    low=np.quantile(np.log(l[-m:])-fit,[.03,.20]);high=np.quantile(np.log(h[-m:])-fit,[.80,.97]);end=n+24
    def rail(i,q):return math.exp(k*i+b+q)
    bounds=[min(l),max(h),*T,*before]+[rail(i,q) for i in [x[0],end] for q in [low[0],high[1]]]
    bot,top=np.log([min(bounds),max(bounds)]);rng=max(top-bot,.01)
    X=lambda i:round(53+i*1470/end);Y=lambda p:round(875-(math.log(p)-bot)*535/rng)
    def dash(x1,y,x2,color):
        for xx in range(x1,x2,20):d.line((xx,y,min(xx+10,x2),y),color,2)
    for q,col,edge in [(low,'#b6dfd9',TEAL),(high,'#f1d2b5',GOLD)]:
        pts=[(X(i),Y(rail(i,v))) for i,v in [(x[0],q[0]),(end,q[0]),(end,q[1]),(x[0],q[1])]];d.polygon(pts,col);d.line(pts[:2],edge,2);d.line(pts[2:],edge,2)
    if old:
        cut=next((i for i,r in enumerate(bars) if r[0]==old['asof']),None)
        if cut is not None:
            for yy in range(320,895,15):d.line((X(cut),yy,X(cut),yy+7),GRAY,2)
    for i in range(n+1):
        col=TEAL if old and bars[i][0]>old['asof'] else INK;xx=X(i);d.line((xx,Y(h[i]),xx,Y(l[i])),col,2)
        a,z=sorted((Y(o[i]),Y(c[i])));d.rectangle((xx-3,a,xx+3,max(a+1,z)),fill='white' if c[i]>=o[i] else col,outline=col,width=2)
    items=[(Y(v),f'{j}    {price(v)}',INK) for j,v in enumerate(T,3)]
    items.append((Y(c[-1]),'C    '+price(c[-1]),TEAL))
    if before and before!=T:items.extend((Y(v),f'Old {j}   {price(v)}',GOLD) for j,v in enumerate(before,3))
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

def compare(old,current):
    im=Image.new('RGB',(2000,1940),'#183c46');im.paste(draw(old),(0,0));im.paste(draw(current,old),(0,980));return im

def pair(previous,current,dest):
    with Image.open(previous) as old, Image.open(current) as new:
        if old.size!=new.size:raise ValueError('Incompatible chart sizes')
        w,h=new.size
        with Image.new('RGB',(w,2*h+16),'#183c46') as combined:
            combined.paste(old,(0,0));combined.paste(new,(0,h+16));combined.save(dest)

def save(rows,symbol,classic,base=ROOT.parent/'Analysis-History'):
    from multidegree import draw as waves
    s=snapshot(rows,symbol,classic);folder=base/('S-'+re.sub(r'[^\w.-]','_',symbol));folder.mkdir(exist_ok=True,parents=True)
    dates=[r[0] for r in s['bars']];prior={};wave_prior={}
    for path in sorted(folder.glob('????-??-??_*/snapshot.json')):
        p=json.loads(path.read_text('utf8'));day=p['asof']
        if p['symbol']!=symbol or day not in dates or day>=s['asof']:continue
        idx=dates.index(day);a=p['bars'];b=s['bars'][:idx+1];m=min(30,len(a),len(b))
        if a[-m:]==b[-m:]:
            gap=len(dates)-1-idx;prior[gap]=p
            chart=path.parent/'MultiDegree.png'
            if chart.is_file():wave_prior[gap]=chart
    stage=Path(tempfile.mkdtemp(prefix='.tmp-',dir=folder))
    try:
        (stage/'snapshot.json').write_text(json.dumps(s,ensure_ascii=False),encoding='utf8');draw(s).save(stage/'Trend.png');shutil.copyfile(classic,stage/'Classic.png')
        with waves(rows,symbol) as chart:chart.save(stage/'MultiDegree.png')
        if wave_prior:
            for gap in sorted({min(wave_prior),5,10}&set(wave_prior)):
                pair(wave_prior[gap],stage/'MultiDegree.png',stage/f'WaveCompare-{gap:03d}.png')
        if prior:
            for gap in sorted({min(prior),5,10}&set(prior)):
                compare(prior[gap],s).save(stage/f'Compare-{gap:03d}.png')
        dest=folder/(s['asof']+datetime.now().strftime('_%Y%m%d_%H%M%S_%f'));stage.rename(dest);print('History:',dest,flush=True);return dest
    finally:
        if stage.exists():shutil.rmtree(stage)
