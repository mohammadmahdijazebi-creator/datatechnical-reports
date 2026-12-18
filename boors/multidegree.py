"""Independent daily multidegree swing illustration. Never modifies Classic."""
import math, numpy as np
from .common import analysis_day
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache

from .common import jalali,ROOT,fa as shape,Path
from .common import names
@lru_cache(None)
def F(n,b,fa):
 path=ROOT/'Vazir.ttf' if fa else Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans'+('-Bold' if b else '')+'.ttf')
 return ImageFont.truetype(str(path),n,layout_engine=ImageFont.Layout.BASIC)
def piv(h,l,p):
 z=[];t=1;j=0
 for k in range(len(h)):
  if t==1:
   if h[k]>=h[j]:j=k
   elif l[k]<h[j]/(1+p):z.append((j,h[j]));t=-1;j=k
  else:
   if l[k]<=l[j]:j=k
   elif h[k]>l[j]*(1+p):z.append((j,l[j]));t=1;j=k
 return z+[(j,(h if t==1 else l)[j])]
def dash(d,x,y,X,Y,col,w=2,z=12):
 n=math.hypot(X-x,Y-y)
 for a in np.arange(0,n,z*1.7):
  b=min(n,a+z);d.line((x+(X-x)*a/n,y+(Y-y)*a/n,x+(X-x)*b/n,y+(Y-y)*b/n),col,w)
ink='#17232a';grey='#637581';green='#08744c';red='#b13d42';blue='#155677'
# Reviewed historical scenarios. Only used when all anchor dates are available.
ANCHORS={'AHROM': (['2025-08-26', '2026-10-24', '2026-12-16', '2026-07-19', '2026-01-13'], [('2025-08-26', '0'), ('2026-01-13', '1'), ('2026-05-20', '2'), ('2026-12-16', '3*')], [('2025-09-15', 'i'), ('2025-09-24', 'ii'), ('2025-11-03', 'iii'), ('2025-11-11', 'iv'), ('2026-02-01', 'a'), ('2026-02-08', 'b'), ('2026-07-08', 'i'), ('2026-07-19', 'ii'), ('2026-09-16', 'iii'), ('2026-10-24', 'iv'), ('2026-12-16', 'v*'), ('2026-01-13', 'v'), ('2026-05-20', 'c')]), 'KALA': (['2025-08-31', '2026-10-25', '2026-12-07', '2026-05-19', '2025-12-29'], [('2025-08-31', '0'), ('2025-12-29', '1'), ('2026-05-19', '2'), ('2026-10-11', '3'), ('2026-10-25', '4'), ('2026-12-16', '5*')], [('2025-09-15', 'i'), ('2025-09-21', 'ii'), ('2025-11-03', 'iii'), ('2025-11-10', 'iv'), ('2026-02-01', 'a'), ('2026-02-08', 'b'), ('2026-06-20', 'i'), ('2026-06-29', 'ii'), ('2026-09-19', 'iii'), ('2026-09-26', 'iv'), ('2026-10-28', 'i'), ('2026-11-02', 'ii'), ('2026-12-07', 'iii'), ('2026-12-15', 'iv'), ('2026-12-16', 'v*'), ('2025-12-29', 'v'), ('2026-05-19', 'c'), ('2026-10-11', 'v')]), 'ZOB': (['2025-08-26', '2026-10-28', '2026-12-16', '2026-02-24', '2026-01-07'], [('2025-08-26', '0'), ('2026-01-07', '1'), ('2026-02-24', '2'), ('2026-12-16', '3*')], [('2025-09-15', 'i'), ('2025-09-27', 'ii'), ('2025-11-01', 'iii'), ('2025-11-12', 'iv'), ('2026-02-01', 'a'), ('2026-02-08', 'b'), ('2026-06-27', 'i'), ('2026-07-19', 'ii'), ('2026-09-15', 'iii'), ('2026-10-28', 'iv'), ('2026-12-16', 'v*'), ('2026-01-07', 'v'), ('2026-02-24', 'c')])}

def draw(rows,sym):
 # The reference uses automatic wave counting for both spellings.
 if sym.upper() == 'AHROM': sym = 'اهرم'
 rows=rows[-330:];D=[str(r[0])[:10] for r in rows];end=len(D)-1
 o,h,l,c=np.array([r[2:6] for r in rows],float).T
 if end<10 or not np.isfinite([o,h,l,c]).all() or min(map(min,[o,h,l,c]))<=0:raise ValueError('Invalid daily bars')
 idx={day:k for k,day in enumerate(D)};ref=ANCHORS.get(sym.upper());pivs=dict(piv(h,l,.045))
 date=lambda k:jalali(D[k])
 def encode(items):return ' '.join(f'{k}:{label}' for k,label in items)
 if ref and all(day in idx for day in ref[0]+[t for t,v in ref[1]+ref[2]]):
  start,base,peak,rail,top=[idx[t] for t in ref[0]]
  main,mid=[encode([(idx[t],v) for t,v in seq]) for seq in ref[1:]]
  # Extend the provisional terminal swing on subsequent sessions.
  last=idx[ref[1][-1][0]];tip=last+int(np.argmax(h[last:]))
  if tip>last:
   main=main.replace(f'{last}:',f'{tip}:');mid=mid.replace(f'{last}:',f'{tip}:')
  peak=peak+int(np.argmax(h[peak:]))
  if tip<end:mid+=' '+str(tip+int(np.argmin(l[tip:])) )+':a*'
  slope=math.log(l[rail]/l[start])/(rail-start);width=max(.01,math.log(h[top]/l[start])-slope*(top-start));origin=math.log(l[start])
 else:
  # Three independent reversal thresholds; label swings, not confirmed impulses.
  begin=max(0,end-269);start=begin+int(np.argmin(l[begin:begin+max(2,(end-begin)//4)]))
  def swings(a,b,p):
   return [(a+j,val) for j,val in piv(h[a:b+1],l[a:b+1],p) if j>0]
  major=swings(start,end,.24)
  if not major:major=[(end,h[end])]
  seq=[(start,'0')];internal=[]
  for j,(k,v) in enumerate(major):
   a=seq[-1][0];up=v==h[k];seq.append((k,'12345ABC'[j%8]+('*' if j==len(major)-1 else '')))
   marks=['i','ii','iii','iv','v'] if up else ['a','b','c']
   inner=[m for m,w in swings(a,k,.105) if m<k]+[k]
   internal.extend((m,marks[u%len(marks)]) for u,m in enumerate(inner))
  main,mid=map(encode,[seq,internal]);look=max(start,end-64)
  base=look+int(np.argmin(l[look:end]));peak=base+int(np.argmax(h[base:]))
  if peak==base:
   peak=look+1+int(np.argmax(h[look+1:]));base=look+int(np.argmin(l[look:peak]))
  x=np.arange(end-start+1);slope=float(np.polyfit(x,np.log(c[start:]),1)[0]);origin=float(min(np.log(l[start:])-slope*x));width=max(.01,float(np.quantile(np.log(h[start:])-slope*x,.85))-origin)
 def txt(x,y,t,n=28,col='#172631',a='mm',b=False,halo=0):
  fa=any('\u0600'<=q<='\u06ff' for q in t);t=shape(t) if fa else t
  d.text((x,y),t,font=F(n,b,fa),fill=col,anchor=a,stroke_width=halo,stroke_fill='white')
 A=l[base];B=h[peak];R=max(B-A,A*.001)
 fib=lambda f:A+R*f
 zones=[('T2',1.618,2,green,'#dcf4e6'),('T1',1.272,1.414,green,'#c8edda'),('C',None,None,grey,'#e5e9ec'),('S1',.618,.764,red,'#f9dadd'),('S2',.382,.5,red,'#fce6e7')]
 im=Image.new('RGB',(3200,2000),'white');d=ImageDraw.Draw(im)
 X=lambda k:round(110+2200*(k-start)/(end-start));lo=min(l[start:])*.82;hi=max(fib(2),max(h[start:]),math.exp(origin+max(0,slope*(end-start))+2*width))*1.09
 Y=lambda p:round(1860-1640*math.log(p/lo)/math.log(hi/lo));fmt=lambda p:f'{p:,.0f}'
 txt(81,72,{**names,'ZOB':'ذوب','VARENA':'ورنا'}.get(sym,sym),76,a='lm');d.ellipse((82,140,146,204),'#269ed6');d.polygon([(92,170),(137,152),(129,190),(115,179),(110,184),(110,174),(130,159),(106,175)],'white');txt(165,172,'@CharsooyeBazarBourse',40,ink,'lm',True)
 for yy,title,value in [(256,'تاریخ تحلیل',jalali(analysis_day())),(319,'آخرین کندل',date(-1)),(390,'قیمت بسته شدن',fmt(c[-1]))]:txt(85,yy,title,34,grey,'lm');txt(407,yy,value,44 if yy==390 else 34,green if yy==390 else ink,'lm',True)
 txt(3110,72,sym+'    /    D1    +    LOG',34,ink,'rm',True);d.line((2210,125,3110,125),'#bbc8cd',2)
 def ch(k,f):return Y(math.exp(origin+slope*(k-start)+f*width))
 layer=Image.new('RGB',im.size,'white');d=ImageDraw.Draw(layer)
 for a,b in [(0,.08),(.382,.618),(.92,1),(1.382,1.618),(1.92,2)]:
  d.polygon([(X(k),ch(k,f)) for k,f in [(start,a),(end,a),(end,b),(start,b)]],'#eff1f2' if a in (.382,1.382) else '#e7ebed')
 for f in [0,.382,.618,1,1.382,1.618,2]:
  dash(d,X(start),ch(start,f),X(end),ch(end,f),'#94a2a9',2,18)
 im.paste(layer.crop((0,450,730,1850)),(0,450));im.paste(layer.crop((730,140,2320,1850)),(730,140));layer.close();d=ImageDraw.Draw(im)
 for k in range(start,end,40):
  txt(X(k),1910,date(k),26,grey);d.line((X(k),1855,X(k),1872),grey,2)
 d.line((80,1855,3110,1855),'#b9c5ca',2);txt(3110,1910,date(end),28,ink,'rm',True)
 for k in range(start,end+1):
  x=X(k);d.line((x,Y(h[k]),x,Y(l[k])),ink,2);y1,y2=sorted([Y(o[k]),Y(c[k])]);d.rectangle((x-3,y1,x+3,max(y1+2,y2)),fill='white' if c[k]>o[k] else ink,outline=ink,width=2)
 used=[]
 # Enumerate internal swings within each larger leg, resetting at each boundary.
 bounds=sorted({int(t.split(':')[0]) for t in (main+' '+mid).split()});micro=[]
 for left,right in zip(bounds,bounds[1:]):
  keys=[k for k in pivs if left<k<right]
  if not keys:continue
  for j,k in enumerate(keys,1):micro.append(f'{k}:{j}')
  micro.append(f'{right}:{len(keys)+1}')
 sub=' '.join(micro)
 for rank,data in enumerate([main,mid,sub]):
  pts=[]
  for j,p in enumerate(data.split()):
   k,v=p.split(':');k=int(k);up=(j%2==1) if rank==0 else (pivs.get(k,h[k])==h[k]);up=True if k==end else up
   if v=="a*":up=False
   x=X(k);y=Y((h if up else l)[k]);pts.append((x,y));r=[7,5,3][rank];color=[ink,blue,grey][rank];d.ellipse((x-r,y-r,x+r,y+r),color)
   lab=['('+v+')',v,v][rank];sz=[43,34,25][rank];w=F(sz,True,False).getlength(lab)/2+7
   for offset in range([56,41,33][rank],300,17):
    yy=y+(-offset if up else offset);xx=min(x,2340-w)
    if all(abs(xx-a)>w+b or abs(yy-u)>sz/2+v0 for a,u,b,v0 in used) and all(yy+sz/2<Y(h[m])-4 or yy-sz/2>Y(l[m])+4 for m in range(max(start,k-int(w/8)-1),min(end+1,k+int(w/8)+2))):break
   used.append((xx,yy,w,sz/2+7));
   if offset>56 and not any(abs(x-a)<12 and min(yy,y)<u<max(yy,y) for a,u,_,_ in used):d.line((x,y,xx,yy+(sz*.6 if up else -sz*.6)),'#96a5ab',2)
   txt(xx,yy,lab,sz,color,b=True,halo=3)
  if rank==0:
   for a,b in zip(pts,pts[1:]):dash(d,*a,*b,'#748790',2,13)
 for k in [peak,base]:
  p=h[k] if k==peak else l[k];dash(d,X(k),Y(p),2585,Y(p),grey,2);txt(2594,Y(p),fmt(p),22,grey,'lm',True,2) if k==base else None
 last=0
 for name,f,g,col,bg in zones:
  a,b=(min(l[-2:]),max(h[-2:])) if f is None else (fib(f),fib(g));y1,y2=Y(b),Y(a);cy=(y1+y2)//2
  d.rectangle((2370,y1,2680,y2),bg,outline=col,width=2)
  ty=max(last+84,cy);last=ty;d.line((2680,cy,2700,ty,2720,ty),col,2);txt(2740,ty-17,name,23,col,'lm',True);txt(2740,ty+18,fmt(a)+' – '+fmt(b),32,ink,'lm',True)

 if fib(1.82)>c[-1]:dash(d,2310,Y(c[-1]),2630,Y(fib(1.82)),green,3,12);d.polygon([(2630,Y(fib(1.82))),(2604,Y(fib(1.82))+6),(2622,Y(fib(1.82))+25)],green)
 if fib(.69)<c[-1]:dash(d,2310,Y(c[-1]),2540,Y(fib(.69)),red,2,9)
 return im
