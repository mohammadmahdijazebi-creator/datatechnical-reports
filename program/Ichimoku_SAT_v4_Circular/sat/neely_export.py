"""Additional, independent cash-data export. Labels are heuristic, not NeoWave validation."""
from pathlib import Path
import datetime as dt
import numpy as np
import pandas as pd
import jdatetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter, NullFormatter
import arabic_reshaper
from bidi.algorithm import get_display
from combined_export import parse_date


def fa(text):
    return get_display(arabic_reshaper.reshape(str(text).replace('–','-')))


def prepare(df):
    rows=[]
    for date,r in df.iterrows():
        date=parse_date(date)
        h,l,c=map(float,(r['Adj High'],r['Adj Low'],r['Adj Close']))
        if not all(np.isfinite([h,l,c])) or not 0<l<=c<=h:
            raise ValueError('قیمت نامعتبر برای کش‌دیتای لگاریتمی')
        rows.append(dict(date=date,high=h,low=l,close=c,
                         month=str(jdatetime.date.fromgregorian(date=date))[:7],
                         week=date-dt.timedelta(days=(date.weekday()+2)%7)))
    if not rows or any(a['date']>=b['date'] for a,b in zip(rows,rows[1:])):
        raise ValueError('تاریخ‌ها باید یکتا، صعودی و غیرخالی باشند')
    return pd.DataFrame(rows)


def aggregate(data,key):
    result=[]
    for _,g in data.groupby(key,sort=True):
        h,l=g.high.max(),g.low.min()
        hd=list(g.loc[g.high==h,'date']);ld=list(g.loc[g.low==l,'date'])
        # Repeated extrema are conservative: only non-overlapping occurrence ranges qualify.
        order='LH' if max(ld)<min(hd) else 'HL' if max(hd)<min(ld) else 'flat' if h==l else '?'
        result.append(dict(date=g.date.iloc[0],high=h,low=l,order=order))
    return result


def candidates(weeks,threshold=.25):
    """Directional-change hypothesis using only ordered periods.
    Ambiguous periods are omitted from pivot detection, not guessed.
    Final extreme remains provisional; threshold is not a Neely rule.
    """
    piv=[];last=None;direction=0
    for i,r in enumerate(weeks):
        if r['order']=='?':
            continue
        kinds=['low','high'] if r['order'] in ('LH','flat') else ['high','low']
        for j,k in enumerate(kinds):
            q=(2*i+j,r[k],k)
            if last is None: last=q;continue
            if direction==0:
                if abs(np.log(q[1]/last[1]))>=np.log1p(threshold):
                    piv.append(last);direction=1 if q[1]>last[1] else -1;last=q
            elif (direction==1 and q[1]>=last[1]) or (direction==-1 and q[1]<=last[1]):last=q
            elif (direction==1 and q[1]<=last[1]/(1+threshold)) or (direction==-1 and q[1]>=last[1]*(1+threshold)):
                piv.append(last);last=q;direction*=-1
    points=piv+([last] if last else [])
    for end in range(len(points),3,-1):
        p=points[end-4:end]
        if [q[2] for q in p]==['low','high','low','high'] and p[0][1]<p[2][1]<p[1][1]<p[3][1]:
            return p
    return []


def draw(ax,periods,font,start=0):
    ax.set_yscale('log');ax.set_facecolor('#f5fafb');prev=None
    for i in range(start,len(periods)):
        r=periods[i];opts=[[r['low'],r['high']]] if r['order'] in ('LH','flat') else [[r['high'],r['low']]] if r['order']=='HL' else [[r['low'],r['high']],[r['high'],r['low']]]
        for v in opts:ax.plot([2*i,2*i+1],v,color='#d39426' if len(opts)>1 else '#214964',ls='--' if len(opts)>1 else '-',lw=1)
        if prev:
            ambiguous=len(prev)*len(opts)>1
            for v in prev:
                for u in opts:ax.plot([2*i-1,2*i],[v[-1],u[0]],color='#d39426' if ambiguous else '#214964',ls='--' if ambiguous else '-',lw=.9)
        prev=opts
    ticks=np.unique(np.linspace(start,len(periods)-1,8,dtype=int))
    ax.set_xticks(2*ticks);ax.set_xticklabels([str(jdatetime.date.fromgregorian(date=periods[i]['date'])) for i in ticks],rotation=15)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:,.0f}' if v>=100 else f'{v:g}'));ax.yaxis.set_minor_formatter(NullFormatter());ax.grid(which='both',alpha=.15)
    ax.set_xlim(2*start-1,2*len(periods)+4)


def export_neely_image(df,ticker,target):
    data=prepare(df);months=aggregate(data,'month');weeks=aggregate(data,'week');points=candidates(weeks)
    target=Path(target);output=target.with_name(target.stem+'_05_Neely_Channel.jpg')
    font=FontProperties(fname=str(Path(__file__).parent/'fonts'/'Vazir.ttf'))
    fig,axs=plt.subplots(2,1,figsize=(18,13))
    try:
        draw(axs[0],months,font)
        axs[0].set_title(fa(f'{ticker} | کل کش‌دیتای ماهانه | بدون شمارش بلندمدت تأییدشده'),fontproperties=font,fontsize=18)
        start=max(0,len(weeks)-100)
        if points:start=max(0,points[0][0]//2-8)
        a=axs[1];draw(a,weeks,font,start)
        if points:
            p0,pa,pb,pc=points
            for (x,y,_),label,dy in zip(points,['0?','A?','B?','C?'],[-30,22,-30,22]):
                a.scatter(x,y,color='#a53876');a.annotate(f'{label}\n{y:,.2f}',(x,y),xytext=(0,dy),textcoords='offset points',ha='center',color='#86285e')
            a.plot([p[0] for p in points],[p[1] for p in points],ls='--',color='#a53876',alpha=.6)
            slope=np.log(pb[1]/p0[1])/(pb[0]-p0[0]);xx=np.arange(p0[0],2*len(weeks)+4)
            lo=p0[1]*np.exp(slope*(xx-p0[0]));hi=pa[1]*np.exp(slope*(xx-pa[0]))
            a.plot(xx,lo,color='#15836c',label='0–B (log)');a.plot(xx,hi,color='#15836c',ls='--',label='Parallel through A');a.fill_between(xx,lo,hi,color='#15836c',alpha=.06);a.legend(loc='upper left')
            title='کانال فرضی ۰–B و موازی از A | نقاط خودکار، نه شمارش تأییدشدهٔ نیلی'
        else:
            title='کش‌دیتای هفتگی | نقاط کافی و بدون ابهام برای کانال فرضی یافت نشد'
        a.set_title(fa(title),fontproperties=font,fontsize=17)
        bottom,top=a.get_ylim();a.set_ylim(bottom/1.12,top*1.18)
        if points:a.set_yticks(sorted(set([p[1] for p in points]+[float(data.close.iloc[-1])])) )
        close=data.close.iloc[-1];a.scatter(2*len(weeks)-1,close,color='black');a.annotate(f'Close: {close:,.2f}',(2*len(weeks)-1,close),xytext=(-80,12),textcoords='offset points')
        unknown=sum(r['order']=='?' for r in weeks)
        notes=[
            'هر سقف/کف یک فاصلهٔ افقی؛ محور قیمت لگاریتمی | نارنجی: هر دو ترتیب ممکن، نه مسیر قطعی',
            f'نقاط فرضی: برگشت ۲۵٪، نه قاعدهٔ نیلی؛ با نگاه به آینده | {unknown} هفتهٔ مبهم از انتخاب نقاط کنار گذاشته شده‌اند',
            f'انتهای داده: {jdatetime.date.fromgregorian(date=data.date.iloc[-1])} | وضعیت تعدیل و تازگی مستقل تأیید نشده؛ دورهٔ آخر ممکن است ناقص باشد',
            'ساختار داخلی و شروط زمانی تأیید نشده‌اند؛ کانال اثبات الگو یا سیگنال معامله نیست؛ قیمت‌ها در واحد ورودی هستند']
        for y,text in zip([.095,.07,.045,.02],notes):fig.text(.5,y,fa(text),ha='center',fontproperties=font,fontsize=12)
        fig.tight_layout(rect=(0,.12,1,1),h_pad=3)
        tmp=output.with_suffix('.pending.jpg');fig.savefig(tmp,dpi=160);tmp.replace(output)
    finally:plt.close(fig)
    return output
