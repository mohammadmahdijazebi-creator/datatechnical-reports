"""Build cards and posters from one market-data snapshot."""
import os, math, json, requests
from pathlib import Path
from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from PIL import Image, ImageDraw, ImageFont
from reference_poster import render

OUT=Path(__file__).parent/'output'; OUT.mkdir(exist_ok=True)
asof=datetime.now(timezone.utc); stamp=asof.strftime('%Y-%m-%d %H:%M UTC')
contracts={'Gold':'GC=F','Silver':'SI=F','Copper':'HG=F','Aluminum':'ALI=F','WTI Crude':'CL=F','Dow Jones':'^DJI','S&P 500':'^GSPC','Nasdaq Composite':'^IXIC','DAX':'^GDAXI','Nikkei 225':'^N225','Brent Crude':'BZ=F'}
cards={'Gold':'USD/troy oz','Silver':'USD/troy oz','Copper':'USD/lb','Zinc':'USD/tonne','Lead':'USD/tonne','Aluminum':'USD/tonne','WTI Crude':'USD/bbl'}
board=['Gold','Silver','Dow Jones','S&P 500','Nasdaq Composite','DAX','Nikkei 225','WTI Crude','Brent Crude']
def get(s,interval,period):
    for host in ('query1','query2'):
        try:
            r=requests.get(f'https://{host}.finance.yahoo.com/v8/finance/chart/{quote(s,safe="")}',params={'interval':interval,'range':period},headers={'User-Agent':'Mozilla/5.0'},timeout=12);r.raise_for_status();return r.json()['chart']['result'][0]
        except Exception:
            if host=='query2':raise

def bars(q):
    return sorted((t,float(v)) for t,v in zip(q['timestamp'],q['indicators']['quote'][0]['close']) if t<=asof.timestamp() and v is not None and math.isfinite(v) and v>0)
def session(t,s,z):
    if s in ('GC=F','SI=F','HG=F','ALI=F','CL=F'):
        local=datetime.fromtimestamp(t,ZoneInfo('America/Chicago'));return local.date()+timedelta(days=int(local.hour>=17))
    local=datetime.fromtimestamp(t,z);return local.date()+timedelta(days=int(s=='BZ=F' and local.hour>=23))
def benchmarks(rows,day):
    from dateutil.relativedelta import relativedelta
    def base(cut):return next((v for d,v in reversed(rows) if d<=cut),None)
    return dict(month=base(day-relativedelta(months=1)),year=base(day-relativedelta(years=1)))

def settlement(n):
    from bs4 import BeautifulSoup
    field={'Lead':'Pb','Zinc':'Zn'}[n];url=f'https://www.westmetall.com/en/markdaten.php?action=table&field=LME_{field}_cash';res=requests.get(url,timeout=18);res.raise_for_status();rows={}
    for tr in BeautifulSoup(res.content,'html.parser').select('tr'):
        c=tr.select('td')
        if len(c)<2:continue
        try:d=datetime.strptime(c[0].get_text(strip=True),'%d. %B %Y').date();v=float(c[1].get_text(strip=True).replace(',',''))
        except ValueError:continue
        if d<=asof.date() and math.isfinite(v) and v>0:rows[d]=v
    rows=sorted(rows.items());day=rows[-1][0];return dict(points=[(int(datetime.combine(d,time(),timezone.utc).timestamp()),v) for d,v in rows[-22:]],prev=rows[-2][1],source='Westmetall / LME cash settlement',day=str(day),settlement=True,**benchmarks(rows,day))

def fetch(n):
    if n in ('Lead','Zinc'):return settlement(n)
    s=contracts[n];q=get(s,'5m','5d'); hist=get(s,'1d','2y');m=q['meta'];z=ZoneInfo('Europe/London' if s=='BZ=F' else m['exchangeTimezoneName']);p=bars(q);day=session(p[-1][0],s,z);p=[v for v in p if session(v[0],s,z)==day];monday=day-timedelta(days=day.weekday()); t,v=m.get('regularMarketTime'),m.get('regularMarketPrice');
    if t and v and math.isfinite(v) and v>0 and p[-1][0]<=t<=asof.timestamp() and session(t,s,z)==day:
        if t==p[-1][0]:p.pop()
        p.append((t,v))
    daily=[(datetime.fromtimestamp(t,ZoneInfo(hist['meta']['exchangeTimezoneName'])).date(),v) for t,v in bars(hist)];prev=next(v for d,v in reversed(daily) if d<day);week=next(v for d,v in reversed(daily) if d<monday);return dict(points=p,prev=prev,week=week,**benchmarks(daily,day),source='Yahoo Finance / '+s,day=str(day))

def font(n):return ImageFont.truetype('DejaVuSans.ttf',n)
def drawcard(n,r):
    im=Image.new('RGB',(1000,560),'white');d=ImageDraw.Draw(im)
    def text(x,y,msg,size=18,color='#233952'):d.text((x,y),msg,font=font(size),fill=color)
    d.rectangle((0,0,1000,60),fill='#4675a8');text(20,12,n+('  |  Daily settlements' if r.get('settlement') else '  |  Intraday'),31,'white');p=r.get('points',[])
    if not p:text(35,180,'Intraday series unavailable',32);text(35,235,'No daily settlement or token substituted.')
    else:
        price=p[-1][1];delta=price-r['prev'];pct=lambda b: f'{100*(price/b-1):+.2f}%' if b else 'N/A'
        boxes=[('Actual',f'{price:,.3f}'),('Daily change',f'{delta:+,.3f} ({pct(r["prev"])})'),('Monthly',pct(r['month'])),('Yearly',pct(r['year'])),('Q4 forecast','N/A')]
        for i,(label,value) in enumerate(boxes):
            x=[0,190,470,650,830,1000];d.rectangle((x[i],65,x[i+1]-1,152),fill='#fafbfd',outline='#dbe1e6');text(x[i]+12,74,label);text(x[i]+12,108,value,22,'#ad3d43' if value.startswith('-') else '#177751' if value.startswith('+') else '#233952')
        text(28,157,r['source']+'   |   '+cards[n]+'   |   '+r['day'],16);lo=min(v for t,v in p);hi=max(v for t,v in p);span=hi-lo or 1
        xy=[(36+840*(t-p[0][0])/max(1,p[-1][0]-p[0][0]),386-192*(v-lo)/span) for t,v in p];d.polygon([(36,420)]+xy+[(xy[-1][0],420)],fill='#dceaff');
        if len(xy)>1:d.line(xy,fill='#396ddd',width=3)
        x,y=xy[-1];d.ellipse((x-4,y-4,x+4,y+4),fill='#396ddd');text(881,y-10,f'{price:,.3f}',16)
        for x,i in [(36,0),(770,-1)]:text(x,427,datetime.fromtimestamp(p[i][0],timezone.utc).strftime('%Y-%m-%d' if r.get('settlement') else '%H:%M UTC'))
        text(28,469,'Settlement date: '+r['day']+'   |   Daily publication, not intraday' if r.get('settlement') else 'Last observation: '+datetime.fromtimestamp(p[-1][0],timezone.utc).strftime('%Y-%m-%d %H:%M UTC')+'   |   Feed may be delayed')
    text(28,513,'Retrieved: '+stamp);im.save(OUT/(n+'.png'))

def safe(n):
    try:return n,fetch(n)
    except Exception as e:print(n,type(e).__name__,flush=True);return n,{}
with ThreadPoolExecutor(4) as pool:data=dict(pool.map(safe,[*contracts,'Lead','Zinc']))
if not all(data.values()):raise SystemExit('Incomplete feed: no album will be sent')
for n in cards:drawcard(n,data.get(n,{}))
(OUT/'snapshot.json').write_text(json.dumps({'retrieved':stamp,'markets':{n:data.get(n,{}) for n in dict.fromkeys([*cards,*board])}},indent=2));
if not all(data[n] for n in board):raise SystemExit('Incomplete board: refusing to publish a misleading market direction')
for n in board:
    r=data[n];t,v=r['points'][-1];r['rows']=[(r['day'],v)];r['time']=datetime.fromtimestamp(t,timezone.utc).strftime('%m-%d %H:%MZ')
for title,base in [('Daily','prev'),('Weekly','week')]:
    changes={n:round(100*(data[n]['rows'][-1][1]/data[n][base]-1),2) for n in board};render(title,board,data,changes,stamp).save(OUT/(title+'.png'))
