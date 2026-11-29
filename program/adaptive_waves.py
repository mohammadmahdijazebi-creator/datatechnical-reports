from pathlib import Path
import numpy as np,csv,json,sys,datetime as dt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter,NullFormatter
from bidi.algorithm import get_display
import arabic_reshaper
ROOT=Path(__file__).resolve().parent
FONT=next(x for x in [ROOT/'Vazir.ttf',Path.cwd()/'AhromStudioV3_3/program/Vazir.ttf',ROOT/'AhromStudioV3_3/program/Vazir.ttf'] if x.exists());F=FontProperties(fname=FONT);fa=lambda s:get_display(arabic_reshaper.reshape(s));nav='#193753';teal='#007d73';red='#bc4251';vio='#794897';gold='#a87020';blue='#374f9b'
names=dict(AHROM='اهرم',SHASTA='شستا',TEPIX='شاخص کل',BOURSE='بورس',KALA='کالا',FEMELI='فملی',FEOLAD='فولاد',FEOLAY='فولای',FARABOURSE='فرابورس',TALA='طلا',Tala18Geram='طلای ۱۸ عیار',Tala24Geram='طلای ۲۴ عیار');fmt=lambda x:f'{x:,.0f}' if abs(x)>=100 else f'{x:,.2f}'
def swings(h,l,t):
 # Alternating extrema; confirmation requires reversal on a later bar.
 z=[];hi=lo=0;s=0
 for i in range(1,len(h)):
  if s>=0 and h[i]>=h[hi]:hi=i
  if s<=0 and l[i]<=l[lo]:lo=i
  if s>=0 and i>hi and l[i]<=h[hi]/(1+t):z.append((hi,h[hi],1));s=-1;lo=i
  elif s<=0 and i>lo and h[i]>=l[lo]*(1+t):z.append((lo,l[lo],-1));s=1;hi=i
 return z
def analyze(file,out):
 rows=sorted(list(csv.reader(open(file,encoding='utf-8-sig')))[1:],key=lambda r:r[2]);code=rows[0][0].split('_')[0];dates=[dt.datetime.strptime(r[2],'%Y%m%d').date() for r in rows];o,h,l,c=np.array([r[4:8] for r in rows],float).T;assert len(set(dates))==len(c) and np.all(np.isfinite([o,h,l,c])) and np.min([o,h,l,c])>0
 note='';scale_break=None
 if code=='TALA':
  jumps=np.flatnonzero((o[1:]/c[:-1]>.095)&(o[1:]/c[:-1]<.105))+1
  if len(jumps)==1:
   k=int(jumps[0]);scale_break=str(dates[k]);note='طلا: تاریخچهٔ قبل از '+scale_break+' با فرض تغییر مقیاس ۱۰ به ۱ بازنمایی شده؛ تأیید با دادهٔ تعدیل‌شده لازم است.'
   for arr in (o,h,l,c):arr[:k]/=10
 H=np.maximum.reduce([o,h,l,c]);L=np.minimum.reduce([o,h,l,c]);rep=int(sum((H!=h)|(L!=l)));h,l=H,L;e=len(c)-1;vol=np.median(np.maximum.reduce([h[1:]-l[1:],abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])])[-252:]/c[:-1][-252:]);micro=np.clip(vol*2.5,.022,.14);macro=np.clip(vol*8,.09,.42);z=swings(h,l,micro);m=swings(h,l,macro)
 if min(len(m),len(z))<3:
  out.mkdir(parents=True,exist_ok=True);(out/(code+'.json')).write_text(json.dumps({'status':'insufficient confirmed pivots','micro':len(z),'macro':len(m)}));return
 P,A,B=z[-3:];provisional=False
 if (min(l[B[0]+1:])<=A[1] if B[2]==1 else max(h[B[0]+1:])>=A[1]):
  # Previous reference is invalid: show the live opposite leg explicitly as provisional.
  P,A=A,B;sg=-A[2];i=A[0]+1;i+=int(np.argmax(h[i:]) if sg==1 else np.argmin(l[i:]));B=(i,h[i] if sg==1 else l[i],sg);provisional=True
 p,a,b=[q[0] for q in (P,A,B)];base,peak=A[1],B[1];sg=B[2];D=abs(peak-base);ret=(peak-sg*.382*D,peak-sg*.618*D);targets=[(r,base+sg*r*D) for r in (1.272,1.618,2) if base+sg*r*D>0];invalid=b<e and (min(l[b+1:])<=base if sg==1 else max(h[b+1:])>=base);side='صعودی' if sg==1 else 'نزولی';state='باطل‌شده' if invalid else ('انتهای موج موقت' if provisional else 'مشروط');wins={}
 for typ,org,dur in [('ATP',b,a-p),('TCR',a,b-a)]:
  for r in (.618,1,1.272,1.618,2,2.618):
   x=round(org+r*dur)-e
   if 0<x<=60:wins.setdefault(x,[]).append(f'{typ}:{r}')
 clock=[]
 for x in sorted(wins,key=lambda x:(-len(wins[x]),x)):
  if all(abs(x-y)>=6 for y in clock):clock.append(x)
  if len(clock)==3:break
 clock.sort();day=dates[-1];days=[];week={d.weekday() for d in dates[-120:]}
 while len(days)<60:
  day+=dt.timedelta(days=1)
  if day.weekday() in week:days.append(day)
 fig=plt.figure(figsize=(17,13),facecolor='#fafbfd');u=fig.add_axes([.07,.555,.69,.29]);v=fig.add_axes([.07,.125,.69,.29]);text=lambda x,y,s,n=12,col=nav:fig.text(x,y,fa(s),ha='right',color=col,fontproperties=F,fontsize=n);label=names.get(code,code); latin=next((k for k,vv in names.items() if vv==code),code);latin=latin if latin.isascii() else ''.join(dict(zip('آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیيك','a a b p t s j ch h kh d z r z zh s sh s z t z a gh f gh k g l m n v h y y k'.split())).get(ch,ch if ch.isascii() else '') for ch in latin).upper();text(.95,.95,label+' | ساختار قیمت و اهداف مشروط - علی جاذبی',25);fig.text(.07,.95,latin+'  /  D1',fontsize=18,color=teal,weight='bold')
 for ax in (u,v):ax.spines[:].set_visible(False);ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True);ax.tick_params(labelsize=8,length=0);ax.text(.19,.80,'Ali Jazebi',transform=ax.transAxes,alpha=.09,color=nav,weight='bold',fontsize=31)
 start=max(0,min(e-32,p-5));future=max([18,*clock])+6;u.axvspan(e+.5,e+future,color='#f0f3fb');u.set_xlim(start-2,e+future);u.vlines(np.arange(start,e+1),l[start:],h[start:],color=nav,lw=.8);u.vlines(np.arange(start,e+1),o[start:],c[start:],color=np.where(c[start:]>=o[start:],teal,nav),lw=2.8);u.plot([p,a,b],[P[1],base,peak],'.-',color=blue)
 for tag,(idx,pr,dr) in zip('PAB',[P,A,B]):u.annotate(tag,(idx,pr),xytext=(0,5 if dr>0 else -12),textcoords='offset points',ha='center',color=blue,weight='bold')
 u.fill_between([b,e+future],*ret,color='#beddf8',alpha=.78);u.annotate('38.2–61.8% AB   |   '+fmt(min(ret))+' – '+fmt(max(ret)),(b,np.mean(ret)),xytext=(4,0),textcoords='offset points',va='center',fontsize=10,weight='bold',color='#124779',zorder=8,bbox=dict(fc='#e0efff',ec='none',alpha=.94,pad=1));u.hlines([base,peak],b,e+future,colors=[red,gold],linestyles=['--',':']);text(.95,.815,'سناریوی '+side+' | '+state,15);text(.95,.778,'عبور از نقطهٔ ب: '+fmt(peak),12,gold);text(.95,.745,'ابطال در مبدأ حرکت: '+fmt(base),12,red);text(.95,.708,'اهداف امتداد از مبدأ موج',12,blue)
 for j,(r,t) in enumerate(targets if not invalid else []):
  u.hlines(t,e+.5,e+future,color=blue,lw=1.4);u.annotate(f'T{j+1}   {fmt(t)}',(e+future,t),xytext=(-4,3),textcoords='offset points',ha='right',color=blue,weight='bold');fig.text(.785,.678-j*.032,f'T{j+1}   {fmt(t)}   /   {r:.3f} AB',weight='bold',color=blue,fontsize=11)
 if targets and not invalid:
  pts=[c[-1]]
  if sg*(c[-1]-ret[0])>0:pts.append(ret[0])
  pts.append(peak)
  for j,(r,t) in enumerate(targets):
   pts.append(t)
   if j+1<len(targets):pts.append(t-.382*(t-(peak if j==0 else targets[j-1][1])))
  xs=np.linspace(e,e+.82*future,len(pts));u.plot(xs,pts,'--',color=teal,lw=2);u.plot([xs[0],e+.32*future,e+.48*future],[pts[0],base,base-sg*.1*D if base-sg*.1*D>0 else base],':',color=red,lw=1.5)
 u.margins(y=.12);ticks=[start,e]+[e+x for x in clock if x>=5];u.set_xticks(ticks,[dates[start].isoformat(),dates[e].isoformat()]+[days[x-1].isoformat() for x in clock if x>=5],fontsize=8);u.yaxis.set_major_formatter(FuncFormatter(lambda x,_:fmt(x)))
 for x,ink in zip(clock,('#b12265','#6940bb','#d05a00')):u.axvline(e+x,ls='--',lw=2.4,color=ink);u.annotate(f'+{x}',(e+x,.025),xycoords=('data','axes fraction'),ha='center',color=ink,fontsize=14,weight='bold',bbox=dict(fc='white',ec='none',alpha=.9,pad=1))
 text(.95,.50,'بازهٔ رنگی: اصلاح ۳۸٫۲ تا ۶۱٫۸ درصد حرکت مرجع؛ خطوط زمانی برحسب جلسات تخمینی و بدون تعدیل تعطیلی‌اند.',12)
 from log_wave_panel import draw
 result=draw(v,fig,text,dates,o,h,l,c,m,z,fmt,note);from roomy import expand
 expand(fig,u,v,text,result,m,dates,l,h,c,fmt,note,label,latin);out.mkdir(exist_ok=True,parents=True);fig.savefig(out/(code+'.png'),dpi=185);plt.close(fig)
 info=dict(symbol=code,last=str(dates[-1]),last_close=c[-1],assumed_scale_break=scale_break,log_panel=result)
 (out/(code+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8');print(code,result['count'],flush=True)
if __name__=='__main__':
 for f in sys.argv[1:]:analyze(Path(f),Path('RoomyWaves'))
