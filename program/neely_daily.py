"""Two-panel daily chart. Extrema are selected by a reversal filter, not proof of a Neely pattern."""
from datetime import date
from io import BytesIO
from neely_paths import structure,compose
from pathlib import Path
import numpy as np
from adaptive_waves import swings, names, fa, plt
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter, MaxNLocator
from channel_efg import jal, DIGITS

FILE='30_Neely_Daily.png'
ROOT=Path(__file__).resolve().parent
INK='#14354b'; BLUE='#194e88'; TEAL='#008778'; GRAY='#536c80'; RED='#aa3c46'; GOLD='#b9580a'

def render(rows,symbol,out,*,intraday=False):
    if intraday:
        from datetime import datetime
        times=[datetime.strptime(f'{r[0]} {r[1]}','%Y.%m.%d %H:%M') for r in rows]
        unit='کندل'
    else:
        unit='جلسه'
    dates=[date.fromisoformat(str(r[0])[:10].replace('/','-').replace('.','-')) for r in rows]
    h,l,c=np.array([r[3:6] for r in rows],float).T
    if intraday and (len(c)<15 or not np.isfinite([h,l,c]).all() or np.any(l<=0) or np.any(h<l)):
        raise ValueError('Invalid M15 history')
    n=len(c)-1
    label=names.get(symbol, 'کلید' if symbol.upper()=='KELID' else symbol)
    for f in ['BZAR.TTF','BZARBOLD.TTF']:
        font_manager.fontManager.addfont(str(ROOT/f))
    zar=['B Zar','DejaVu Sans']
    pct,piv,e=structure(h,l,c,intraday=intraday)
    if piv:
        d,base,sg=piv[-1]; direction=-sg
        series=h if direction==1 else l
    start=max(0,piv[0][0]-5) if piv else max(0,n-119)
    def num(v):return f'{v:,.0f}' if abs(v)>=100 else f'{v:,.2f}'
    def rtl(s):return fa(s.translate(DIGITS))
    fig=plt.figure(figsize=(16,13.5),facecolor='white')
    def txt(x,y,s,size=19,col=INK,bold=False,left=False):
        fig.text(x,y,rtl(s),ha='left' if left else 'right',va='center',fontfamily=zar,fontsize=size,color=col,weight='bold' if bold else 'normal')
    def panel(begin,bottom,height,future):
        ax=fig.add_axes([.102,bottom,.86,height]);idx=np.arange(begin,n+1);span=max(1,n-begin)
        ax.set_facecolor('#f2f8f9');ax.axvspan(n,n+span*future+1,color='#fff6e6',zorder=0)
        ax.vlines(idx,l[begin:],h[begin:],color='#86b6c9',lw=1.45 if begin else .8)
        ax.plot(idx,c[begin:],color=BLUE,lw=1.8 if begin else 1.3,marker='.' if span<5 else None)
        ax.set_xlim(begin-span*.022,n+span*future);lo=min(l[begin:]);hi=max(h[begin:]);rng=max(hi-lo,abs(hi)*.01,.001)
        ax.set_ylim(lo-.18*rng,hi+.22*rng);ax.grid(alpha=.18);ax.set_axisbelow(True)
        ticks=np.unique(np.linspace(begin,n,min(8,n-begin+1),dtype=int))
        ticks_text=[jal(dates[i])[5:]+'\n'+times[i].strftime('%H:%M') if intraday and begin else jal(dates[i]) for i in ticks]
        ax.set_xticks(ticks,ticks_text,fontfamily=zar,fontsize=13 if intraday else 15)
        ax.yaxis.set_major_locator(MaxNLocator(7));ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:num(v)))
        ax.tick_params(length=0,pad=7,colors=GRAY);ax.spines[:].set_visible(False)
        return ax
    def annotate(ax,points,tags):
        placed=[];fig.canvas.draw();renderer=fig.canvas.get_renderer()
        for (i,p,sg),tag in reversed(list(zip(points,tags))):
            ax.plot(i,p,'o',ms=4,color=INK,zorder=5)
            for delta in [9,24,39,54]:
                a=ax.annotate((tag+'  ' if tag else '')+num(p),(i,p),xytext=(0,sg*delta),textcoords='offset points',ha='center',va='bottom' if sg>0 else 'top',color=INK,weight='bold',size=11,bbox=dict(fc='#f2f8f9',alpha=.86,ec='none',pad=.5))
                box=a.get_window_extent(renderer).expanded(1.06,1.25)
                if not any(box.overlaps(old) for old in placed) and ax.bbox.y0<box.y0 and box.y1<ax.bbox.y1:
                    placed.append(box);break
                a.remove()
    try:
        title='۱۵ دقیقه‌ای به سبک گلن نیلی' if intraday else 'روزانه به روش گلن نیلی'
        txt(.96,.965,label+' ـ تحلیل موجی '+title,27,INK,True)
        fig.text(.10,.96,('M15' if intraday else 'D1')+'     /     '+dates[-1].isoformat(),color=TEAL,size=17,weight='bold')
        txt(.96,.92,f'تاریخچه کامل ـ {n+1} {unit} تا '+jal(dates[-1]),21,TEAL,True)
        txt(.10,.92,'خط آبی: قیمت بسته شدن   ـ   میله روشن: دامنه '+unit,17,GRAY,left=True)
        top=panel(0,.639,.25,.035)
        major=swings(h,l,min(.5,pct*1.55)) if min(l)>0 else []
        selected=[]
        for t in major[::-1]:
            if n-t[0]>n*.04 and all(abs(t[0]-u[0])>n*.065 or t[2]!=u[2] for u in selected):selected.append(t)
            if len(selected)>=11:break
        pts=selected[::-1]+[(n,c[n],1)];annotate(top,pts,['']*len(pts))
        txt(.96,.57,'شمارش محلی از '+jal(dates[start if not piv else piv[0][0]]),20,TEAL,True)
        txt(.10,.57,f'آستانه برگشت برای انتخاب نقاط: {100*pct:.1f} درصد',17,GRAY,left=True)
        ax=panel(start,.225,.31,.205)
        notes=['برای تعیین پنج نقطه متناوب معتبر، شواهد کافی در داده فعلی وجود ندارد.',f'آخرین قیمت بسته شدن: {num(c[n])}   ـ   سقف و کف قاب اخیر: {num(max(h[start:]))} و {num(min(l[start:]))}', 'تا مشخص شدن نقاط برگشت، کانال و هدف موجی ترسیم نشده است.']
        if piv:
            (_,origin,_),(_,a,_),(ib,b,_),(ic,k,_),_=piv
            slope=(base-b)/(d-ib);end=n+.205*(n-start)
            edge=k+slope*(n-ic);floor=base+slope*(n-d)
            status='دو مرز موازی معتبر تشکیل نشده است.'
            if direction*(edge-floor)>0:
                xx=np.array([ib,end]);
                for i,p in [(ib,b),(ic,k)]:ax.plot(xx,p+slope*(xx-i),color=TEAL,lw=1.5)
                status='قیمت بالای سقف کانال است.' if c[n]>max(edge,floor) else 'قیمت زیر کف کانال است.' if c[n]<min(edge,floor) else 'قیمت داخل کانال است.'
            tip=series[e];length=abs(tip-base);goal=base+1.618*(k-b)
            recent=l if direction==1 else h
            candidates=[i for i in range(d+2,n-1) if direction*recent[i]==min(direction*recent[i-2:i+3])]
            levels=[(k,RED)];description=f'سطح مرجع موج سوم: {num(k)}'
            if candidates:
                p=recent[candidates[-1]];levels.append((p,RED));description+=f'   ـ   آخرین برگشت داخلی: {num(p)}'
            if not intraday and goal>0 and direction*(goal-tip)>0:
                description+=f'   ـ   امتداد مشروط ۱۶۱٫۸ درصدی: {num(goal)}';levels.append((goal,GOLD))
            low,high=ax.get_ylim();used=[]
            for v,color in levels:
                if low<v<high and all(abs(v-z)>.044*(high-low) for z in used):
                    used.append(v);ax.hlines(v,n+.05*(n-start),end,color=color,lw=1.1,ls='--');ax.text(end,v,num(v),ha='right',va='center',color=color,weight='bold',size=11,bbox=dict(fc='#fff6e6',ec='none',pad=2))
            annotate(ax,piv+[(e,tip,direction)],['0','A','B','C','D','E?'])
            trend='صعودی' if direction==1 else 'نزولی'
            notes=[status+f' حرکت {trend} از {num(base)} تا {num(tip)} در {e-d} {unit} طی شده است. پایان حرکت هنوز قطعی نیست.',description,f'دامنه حرکت اخیر {num(length)} و دامنه حرکت اول {num(abs(a-origin))} است. این شمارش به تنهایی دیامتریک یا سیمتریکال را تأیید نمی‌کند.']
        txt(.96,.16,'تحلیل '+label+' ـ وضعیت آخرین حرکت',24,INK,True)
        for i,s in enumerate(notes):txt(.96,.123-.034*i,s,17)
        txt(.96,.019,'مقیاس خطی بر حسب '+unit+' معاملاتی ـ ناحیه کرم خارج از داده است.',15,GRAY)
        fig.text(.085,.016,'@CharsooyeBazarBourse',size=12,color=TEAL)
        lower=BytesIO();fig.savefig(lower,dpi=150,format='png')
    finally:plt.close(fig)
    if intraday:
        from intraday_paths import draw
        return draw(lower,out,label,times,h,l,c,num)
    compose(lower,out,symbol,label,dates,h,l,c,piv,e,num,pct)
