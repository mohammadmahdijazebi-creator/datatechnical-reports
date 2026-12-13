"""Conditional swing projections, not a classifier of complete NeoWave patterns."""
from datetime import timedelta
from pathlib import Path
from io import BytesIO
import math
import numpy as np
import jdatetime
from PIL import Image, PngImagePlugin
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator
from adaptive_waves import plt, F, fa, swings
from channel_efg import DIGITS, jal

NAVY='#14354b'; GREEN='#007c70'; RED='#b84432'; GRAY='#50697e'

def sessions(day, count):
    # Gregorian weekdays: Thursday and Friday are closed on the Tehran equity market.
    source=Path(__file__).with_name('market_closed.txt')
    closed=set(source.read_text(encoding='utf-8-sig').split())
    days=[day]; incomplete=False
    while len(days)<=count:
        day+=timedelta(days=1)
        if day.weekday() in (3,4): continue
        j=jdatetime.date.fromgregorian(date=day)
        incomplete |= j.year!=1405
        if j.strftime('%Y/%m/%d') not in closed: days.append(day)
    return days,incomplete


def structure(h,l,c,*,intraday=False):
    pct=float(np.clip(4*np.median((h[-150:]-l[-150:])/np.maximum(c[-150:],1e-12)),.001 if intraday else .045,.24))
    turns=swings(h,l,pct) if min(l)>0 else []
    if len(turns)>=5:
        d,base,sg=turns[-1]; s=-sg
        side=h if s==1 else l
        e=d+1+int(np.argmax(s*side[d+1:]))
        if s*(side[e]-base)>0 and min(s*((l if s==1 else h)[d+1:]-base))>=0:
            return pct,turns[-5:],e
    return pct,[],None


def diagnostics(h,l,c,piv,e,pct):
    if not piv:return 'درجه و تناوب حرکت قابل ارزیابی نیست.'
    (i,o,_),(ia,a,_),(ib,b,_),(ic,k,_),(d,base,sg)=piv
    s=-sg
    micro=swings(h[d:e+1],l[d:e+1],pct*.5)
    if a==b or ib==ia or d==ib:return 'نسبت اصلاح‌ها قابل اندازه‌گیری نیست.'
    balance=abs((base-k)/(b-a)); timing=(d-ic)/(ib-ia)
    line=base+(base-b)/(d-ib)*(np.arange(e+1,len(c))-d)
    broken=np.flatnonzero(s*(c[e+1:]-line)<0)
    test='شکست خط دوم تا چهارم دیده نشد'
    if len(broken):
        test='شکست خط دوم تا چهارم در '+str(int(broken[0])+1)+' جلسه'
    return f'ریزچرخش‌های حرکت آخر: {len(micro)}   |   نسبت اصلاح چهارم به دوم: قیمت {balance:.2f}، زمان {timing:.2f}   |   '+test


def project(h,l,c,piv,e):
    if not piv: return [],'پنج نقطه برگشت معتبر در دسترس نیست.'
    n=len(c)-1
    (i0,o,_),(i1,a,_),(ib,b,_),(ic,k,_),(d,base,sg)=piv
    s=-sg; tip=(h if s>0 else l)[e]; size=s*(tip-base); duration=e-d
    if duration<4 or size<=0 or min(ib-i1,ic-ib,d-ic,i1-i0)<1 or k==b or a==b:
        return [],'حرکت اخیر برای تخمین زمان هنوز کوتاه است.'
    if not (0.20<=size/abs(k-b)<=5 and 0.125<=duration/(ic-ib)<=8):
        return [],'دامنه یا زمان حرکت با موج مرجع متناسب نیست.'
    opposite=l if s>0 else h
    refs=[i for i in range(d+2,e-1) if s*opposite[i]==min(s*opposite[i-2:i+3]) and 0<s*(tip-opposite[i])<size]
    trigger=opposite[refs[-1]] if refs else tip-s*.236*size
    adverse=max(s*(tip-opposite[e+1:]),default=0)
    line=base+(base-b)/(d-ib)*(np.arange(e+1,n+1)-d)
    if any(s*(c[e+1:]-line)<0):
        return [],'شکست خط دوم تا چهارم پس از انتهای موقت؛ ساختار باید بازبینی شود.'
    crossed=any(s*(c[e+1:]-trigger)<0)
    if adverse>=.382*size:
        return [],'قیمت به ناحیه اصلاح رسیده یا از آن عبور کرده است؛ منتظر چرخش تازه می‌مانیم.'
    paths=[]
    # Both windows are pinned to the extreme, never rolled forward with each run.
    for extend in (False,True):
        price=base+1.618*(k-b) if extend else tip
        delta=s*(price-tip)
        if extend and (crossed or price<=0 or not 0<delta<=size*.618): continue
        steps=max(1,round(delta*duration/size)) if extend else 0
        peak=e+steps
        if extend and peak<=n: continue
        span=peak-d
        left=round(span*.5); right=max(left+1,round(span*.618))
        if peak+right<=n or peak+2*right-n>120: continue
        low,high=sorted(price-(price-base)*r for r in (.382,.5))
        paths.append(dict(extend=extend,peak=peak,price=price,tip=tip,sign=s,trigger=trigger,crossed=crossed,
                          low=low,high=high,start=max(n+1,peak+left),end=peak+right,
                          first=max(n+2,peak+2*left),last=peak+2*right))
    return paths,'' if paths else 'پنجره معتبر آینده در افق ۱۲۰ جلسه باقی نمانده است.'


def review(h,l,c):
    if len(c)<3:return ''
    _,p,e=structure(h[:-1],l[:-1],c[:-1]); old,_=project(h[:-1],l[:-1],c[:-1],p,e)
    if not old:return 'جلسه قبل: مسیر فعالی نبود.'
    s=old[0]['sign']; extreme=h[-1] if s>0 else l[-1]; opposite=l[-1] if s>0 else h[-1]
    states=[]
    for r in old:
        if s*(opposite-p[-1][1])<=0: state='نقض مبدأ'
        elif r['extend']:
            if s*(extreme-r['price'])>=0: state='لمس هدف امتداد'
            elif s*(c[-1]-r['trigger'])<0: state='نقض شرط امتداد'
            elif len(c)-1>=r['peak']: state='انقضای امتداد'
            else: state='امتداد مشروط'
        elif s*(extreme-r['tip'])>0:state='نقض انتهای قبلی'
        elif l[-1]<=r['high'] and h[-1]>=r['low']:state='لمس ناحیه اصلاح'
        elif s*(opposite-(r['low'] if s>0 else r['high']))<0:state='عبور از اصلاح'
        elif len(c)-1>=r['end']:state='انقضای اصلاح'
        else:state='اصلاح مشروط'
        states.append(state)
    return 'جلسه قبل: '+'، '.join(states)


def compose(lower,out,symbol,label,dates,h,l,c,piv,e,num,pct):
    paths,reason=project(h,l,c,piv,e); n=len(c)-1
    days,partial=sessions(dates[-1],max((p['last']-n for p in paths),default=0))
    fig=plt.figure(figsize=(16,13 if len(paths)==2 else 8),facecolor='white')
    def text(y,s,size=14,color=NAVY,x=.96):
        obj=fig.text(x,y,fa(s.translate(DIGITS)),fontproperties=F,ha='right',va='center',fontsize=size,color=color)
        width=obj.get_window_extent(fig.canvas.get_renderer()).width
        if width>fig.bbox.width*.88:obj.set_fontsize(size*fig.bbox.width*.88/width)
    def stamp(i):return jal(days[i-n])[5:]
    def interval(i,j):return stamp(i) if i==j else stamp(i)+' تا '+stamp(j)
    two=len(paths)==2
    try:
        text(.953,label+' | مسیرهای احتمالی سقف و کف بعدی',24)
        fig.text(.09,.945,'BD18    /    D1     '+dates[-1].isoformat(),weight='bold',size=15,color=GREEN)
        text(.906 if two else .882,'آخرین داده: '+jal(dates[-1])+'   •   خط پیوسته: قیمت ثبت‌شده   •   فلش خط‌چین: مسیر فرضی   •   کادر: محدوده قیمت و زمان',15,GRAY)
        for index,r in enumerate(paths or [None]):
            y=.598-.345*index if two else .345; height=.224 if two else .393
            ax=fig.add_axes([.105,y,.848,height]);ax.set_facecolor('#eff6f8')
            future=r['last']-n if r else 0
            start=max(0,n-max(20,round(future*.83))) if r else max(0,n-60)
            x=np.arange(start,n+1)-n
            ax.vlines(x,l[start:],h[start:],color='#79a3b9',lw=1.4);ax.plot(x,c[start:],color=NAVY,lw=2,marker='.' if n==0 else None)
            ax.spines[:].set_visible(False);ax.tick_params(length=0,pad=6,colors=GRAY,labelsize=11)
            ax.grid(alpha=.18);ax.set_axisbelow(True);ax.yaxis.set_major_locator(MaxNLocator(6));ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:num(v)))
            ticks=np.unique(np.linspace(start-n,future,8,dtype=int)).tolist()
            ax.set_xticks(ticks,[jal(dates[n+j] if j<=0 else days[j])[5:] for j in ticks],fontfamily=['B Zar','DejaVu Sans'],fontsize=14)
            if not r:
                text(.795,'بدون فلش: '+reason,17,RED); continue
            s=r['sign']; up=s>0; t=r['peak']-n; target=r['price']; tip=r['tip']
            low=r['low']; high=r['high']; left=r['start']-n;right=r['end']-n
            first=r['first']-n;last=r['last']-n
            way='بالای ' if up else 'زیر ';other='زیر ' if up else 'بالای '
            if r['extend']:
                title='ادامه حرکت | در صورت تثبیت '+way+num(tip)+' و رسیدن به '+num(target)+' حوالی '+stamp(r['peak'])
            else:
                title='اصلاح | با حفظ '+('سقف ' if up else 'کف ')+num(tip)+' و بسته شدن '+other+num(r['trigger'])
                if r['crossed']:title+='   •   شرط قیمت دیده شد'
            text(y+height+(.035 if two else .05),title,17,GREEN if r['extend'] else RED)
            bottom=min(min(l[start:]),low,target);top=max(max(h[start:]),high,target);scale=top-bottom
            ax.set_ylim(bottom-.26*scale,top+.28*scale);ax.set_xlim(x[0]-1,future+.16*(future-x[0]))
            ax.axvspan(0,future*2+10,color='#fff9ee',zorder=0);ax.axvline(0,ls=':',color=GRAY)
            def arrow(a,b):
                ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',mutation_scale=18,lw=2.4,linestyle='--',color=GREEN if b[1]>a[1] else RED))
            def box(a,b,lo,hi,col):
                ax.add_patch(Rectangle((a-.25,lo),b-a+.5,hi-lo,facecolor=col+'22',ec=col,lw=1.8))
            def tag(xx,yy,st,col):
                ax.text(xx,yy,st,ha='center',va='center',size=12,weight='bold',color=col,bbox=dict(fc='white',alpha=.8,ec='none',pad=1))
            ax.scatter([0],[c[n]],s=35,color=NAVY,zorder=5);tag(-.16*(n-start),c[n]+s*.105*scale,num(c[n]),NAVY)
            if t>0:arrow((0,c[n]),(t,target));tag(t+future*.06,target+s*.135*scale,num(target)+' ?',GREEN)
            mid=((left+right)/2,(low+high)/2);end=((first+last)/2,target)
            arrow((t,target) if t>0 else (0,c[n]),mid);arrow(mid,end)
            box(left,right,low,high,RED);box(first,last,target-.022*scale,target+.022*scale,GREEN)
            tag(mid[0],(low if up else high)-s*.101*scale,num(low)+' – '+num(high),RED)
            tag(end[0],target+s*.126*scale,num(target)+' ?',GREEN)
            text(y-(.047 if two else .074),('کف' if up else 'سقف')+' اصلاحی: '+interval(r['start'],r['end'])+'     •     بازآزمایی مشروط '+('سقف' if up else 'کف')+': '+interval(r['first'],r['last']),15,NAVY)
        calendar='تقویم ناقص؛ فقط تعطیلات ثبت‌شده لحاظ شده‌اند.' if partial else 'پنجشنبه، جمعه و تعطیلات ثبت‌شده حذف شده‌اند.'
        text(.171 if two else .214,review(h,l,c)+'     |     '+calendar,14,GRAY)
        text(.136 if two else .166,diagnostics(h,l,c,piv,e,pct),14,NAVY)
        text(.101 if two else .118,'فرض مدل: اصلاح ۳۸٫۲ تا ۵۰ درصد قیمت در ۵۰ تا ۶۱٫۸ درصد زمان حرکت؛ بازآزمایی با فرض تقارن زمانی و برگشت از ناحیه اصلاح.',14)
        text(.066,'زمان امتداد بر اساس سرعت متوسط حرکت است. تاریخ‌ها برآورد شمسی‌اند؛ توقف نماد یا تعطیلی پیش‌بینی‌نشده می‌تواند آن‌ها را تغییر دهد.',13,GRAY)
        text(.029,'برآورد مشروط به سبک نیلی، نه تأیید الگو یا پیش‌بینی قطعی',13,GREEN)
        fig.text(.08,.022,'@CharsooyeBazarBourse',size=12,color=GREEN)
        top=BytesIO();fig.savefig(top,dpi=150)
    finally:plt.close(fig)
    with Image.open(top) as a, Image.open(lower) as b:
        canvas=Image.new('RGB',(a.width,a.height+b.height),'white');canvas.paste(a);canvas.paste(b,(0,a.height))
        meta=PngImagePlugin.PngInfo()
        for key,value in [('Layout','neely-daily-v18'),('Symbol',symbol),('AsOf',dates[-1].isoformat()),('Paths',str(len(paths)))]:meta.add_text(key,value)
        canvas.save(out,format='PNG',pnginfo=meta)
