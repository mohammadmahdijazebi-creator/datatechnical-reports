"""Descriptive daily technical analysis; not a predictive signal engine."""
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
from combined_engine import rasterize_persian
from combined_engine import plt, fa, jalali, next_date, FontProperties, persian_font

RATIOS=(.382,.5,.618,1,1.272,1.618,2)

def ema(a, n):
    out=np.empty(len(a));out[0]=a[0]
    for i in range(1,len(a)):out[i]=out[i-1]+2/(n+1)*(a[i]-out[i-1])
    return out

def sma(a,n):
    out=np.full(len(a),np.nan)
    if len(a)>=n:out[n-1:]=np.convolve(a,np.ones(n)/n,'valid')
    return out

def rsi(a,n=14):
    out=np.full(len(a),np.nan)
    if len(a)<=n:return out
    delta=np.diff(a);up=np.maximum(delta,0);down=np.maximum(-delta,0)
    u=up[:n].mean();d=down[:n].mean()
    for i in range(n,len(a)):
        if i>n:u=(u*(n-1)+up[i-1])/n;d=(d*(n-1)+down[i-1])/n
        out[i]=50 if u==d==0 else (100 if d==0 else 100-100/(1+u/d))
    return out

def pivots(close):
    start=max(0,len(close)-320);a=close[start:];points=[]
    if np.ptp(a)==0:return []
    for sign,kind in [(1,'H'),(-1,'L')]:
        ix,_=find_peaks(sign*a,distance=8,prominence=np.ptp(a)*.03)
        points.extend((int(i)+start,kind) for i in ix)
    merged=[]
    for i,k in sorted(points):
        if merged and merged[-1][1]==k:
            old=merged[-1][0]
            if (k=='H' and close[i]>close[old]) or (k=='L' and close[i]<close[old]):merged[-1]=(i,k)
        else:merged.append((i,k))
    return merged

def time_windows(points,last):
    events=[]
    if len(points)<4:return []
    selected=points[-4:];origin=selected[-1][0]
    for j in range(3):
        a,b=selected[j][0],selected[j+1][0]
        for ratio in RATIOS:
            x=origin+int(np.floor((b-a)*ratio+.5))
            if last<x<=last+90:events.append((x,j+1,ratio,a,b,origin))
    groups=[]
    for e in sorted(events):
        if groups and e[0]-groups[-1][0][0]<=2:groups[-1].append(e)
        else:groups.append([e])
    return [g for g in groups if len({e[1] for e in g})>=2][:4]

def render_multi(rows,output,mode='combined',holidays=None,manual=None):
    holidays=holidays or set()
    close=np.array([r[1][3] for r in rows]);last=len(rows)-1;left=max(0,last-220)
    points=pivots(close);groups=time_windows(points,last)
    fp=persian_font()
    titles={'combined':'تحلیل ترکیبی','trend':'روند و حمایت و مقاومت','fib':'فیبوناچی دو نقطه‌ای','indicators':'اندیکاتورها و واگرایی','time':'تحلیل زمانی مستقل','patterns':'الگوهای دوقلو؛ بررسی اولیه'}
    notes=[f'{titles[mode]} | {rows[-1][2]} | آخرین داده: {jalali(rows[-1][0])} / {rows[-1][0]} | قیمت: {close[-1]:,.2f}',
           'تمام محاسبات این داشبورد بر اساس بسته‌شدن و واحد قیمت خود فایل است؛ نوع تعدیل مشخص نیست.']
    fig,axes=plt.subplots(5,1,figsize=(17,14),gridspec_kw={'height_ratios':[4,1,1,1,1.5]},sharex=True)
    fig.subplots_adjust(left=.07,right=.86,top=.92,bottom=.21,hspace=.13)
    ax,ra,ma,va,ta=axes
    x=np.arange(len(rows));ax.plot(x[left:],close[left:],color='#555555',lw=1,label='Close')
    ax.set_title(fa(titles[mode]+' | سبک داینامیک تریدر — برنامه مستقل'),fontproperties=fp,fontsize=18)
    if mode in ('combined','trend','indicators'):
        for n,color in [(20,'#c38b24'),(50,'#4c83aa'),(200,'#8057aa')]:
            ax.plot(x[left:],sma(close,n)[left:],lw=.8,color=color,label=f'SMA {n}')
        state='صعودی' if close[-1]>sma(close,20)[-1]>sma(close,50)[-1] else ('نزولی' if close[-1]<sma(close,20)[-1]<sma(close,50)[-1] else 'مختلط / خنثی')
        notes.append('چینش قیمت و میانگین‌های ۲۰ و ۵۰: '+state)
    support=resistance=None
    if mode in ('combined','trend','patterns'):
        levels=sorted(close[i] for i,k in points[-20:]);merged=[]
        for v in levels:
            if not merged or abs(v-np.mean(merged[-1]))/np.mean(merged[-1])>.015:merged.append([v])
            else:merged[-1].append(v)
        levels=[float(np.mean(g)) for g in merged]
        lower=sorted((v for v in levels if v<close[-1]),reverse=True)[:2];upper=sorted(v for v in levels if v>close[-1])[:2]
        support=lower[0] if lower else None;resistance=upper[0] if upper else None
        for v in lower+upper:
            ax.axhline(v,color='#769078' if v<close[-1] else '#ac7272',lw=.8,ls='--')
            # Numeric nearest levels are printed in the footer and full report.
        notes.append('حمایت‌های خوشه‌ای: '+', '.join(f'{v:,.2f}' for v in lower)+' | مقاومت‌ها: '+', '.join(f'{v:,.2f}' for v in upper))
        xx=x[left:];coef=np.polyfit(xx,close[left:],1);fit=np.polyval(coef,xx);sd=np.std(close[left:]-fit)
        ax.plot(xx,fit,color='#293a5e',lw=1,label='Regression channel ±2 SD')
        ax.fill_between(xx,fit-2*sd,fit+2*sd,color='#8899bb',alpha=.10)
        notes.append('کانال رگرسیون روی حداکثر ۲۲۱ جلسه: شیب '+f'{coef[0]:,.2f}'+' واحد در جلسه؛ پهنا دو انحراف معیار باقیمانده، نه فاصله اطمینان پیش‌بینی.')
    if mode in ('combined','fib'):
        pair=manual if manual is not None else ([p[0] for p in points[-2:]] if len(points)>=2 else None)
        if pair is None:notes.append('موج معتبر برای فیبوناچی پیدا نشد؛ می‌توانید دو تاریخ دستی انتخاب کنید.')
        else:
            a,b=pair
            if not (0<=a<b<=last) or close[a]==close[b]:raise ValueError('Two ordered dates with distinct closing prices required')
            start,end=close[a],close[b];delta=end-start
            fib_labels=[]
            for q in (.382,.5,.618):
                v=end-q*delta;ax.hlines(v,a,last+8,color='#ab7474',lw=.7);fib_labels.append(f'Ret {q}: {v:,.0f}')
            # Extension is measured from the start of the same two-point wave, not APP.
            for q in (1.272,1.618):
                v=start+q*delta
                if v>0:ax.hlines(v,b,last+8,color='#9f5050',lw=.7);fib_labels.append(f'Ext {q}: {v:,.0f}')
            ax.text(1.055,.82,'\n'.join(fib_labels),transform=ax.transAxes,fontsize=8,va='top',color='#995555')
            notes.extend(fib_labels)
            ax.scatter([a,b],[start,end],s=30,color='#273854');ax.annotate('P',(a,start));ax.annotate('Q',(b,end))
            notes.append(f'موج فیبوناچی P={rows[a][0]} ({start:,.2f}) تا Q={rows[b][0]} ({end:,.2f})؛ اصلاح=Q−r(Q−P)، اکستنشن=P+r(Q−P).')
    rr=rsi(close);macd=ema(close,12)-ema(close,26);signal=ema(macd,9)
    ra.plot(x[left:],rr[left:],color='#755f9d');ra.axhline(70,color='#aa7777',lw=.6);ra.axhline(30,color='#77aa77',lw=.6);ra.set_ylim(0,100);ra.set_ylabel('RSI 14')
    ma.plot(x[left:],macd[left:],label='MACD 12/26');ma.plot(x[left:],signal[left:],label='Signal 9');ma.bar(x[left:],(macd-signal)[left:],color='#aaaaaa');ma.legend(fontsize=7,loc='upper left')
    notes.append(f'RSI(14)={rr[-1]:.2f} | MACD={macd[-1]:.2f} | Signal={signal[-1]:.2f}؛ اشباع خرید/فروش به‌تنهایی نشانه برگشت نیست.')
    volume=np.array([r[3] if len(r)>3 else np.nan for r in rows])
    if np.all(np.isfinite(volume)):
        va.bar(x[left:],volume[left:],color='#a1aab3');va.plot(x[left:],sma(volume,20)[left:],color='#ad7777',lw=.8);va.set_ylabel('Volume / MA20')
        baseline=np.mean(volume[-21:-1])
        notes.append('نسبت حجم آخر به میانگین ۲۰ جلسه قبلی: '+(f'{volume[-1]/baseline:.2f}' if baseline>0 else 'نامشخص؛ میانگین صفر'))
    else:
        va.text(.5,.5,fa('حجم ناقص یا ناموجود؛ تحلیل حجم انجام نشد'),fontproperties=fp,transform=va.transAxes,ha='center');va.set_yticks([])
        notes.append('حجم ناقص یا ناموجود است؛ از جایگزینی مقدار ساختگی خودداری شد.')
    if mode in ('combined','indicators'):
        found=False
        for kind in ('H','L'):
            pp=[i for i,k in points if k==kind and np.isfinite(rr[i])][-2:]
            if len(pp)==2:
                a,b=pp
                bearish=kind=='H' and close[b]>close[a] and rr[b]<rr[a]
                bullish=kind=='L' and close[b]<close[a] and rr[b]>rr[a]
                if bearish or bullish:
                    found=True;label='واگرایی منفی' if bearish else 'واگرایی مثبت'
                    notes.append(f'{label} احتمالی RSI در {rows[a][0]} و {rows[b][0]}؛ مقایسه RSI در دو پیوت قیمت، نه تأیید برگشت.')
                    ra.plot([a,b],[rr[a],rr[b]],color='#cc5555',lw=1.3)
        if not found:notes.append('در آخرین دو سقف/کف قیمت، واگرایی معمول RSI یافت نشد.')
    if mode in ('combined','patterns'):
        found=False
        recent=points[-8:]
        for a,b,c in zip(recent,recent[1:],recent[2:]):
            i,k=a;j,k2=b;m,k3=c
            if k==k3 and k!=k2 and abs(close[i]-close[m])/max(close[i],close[m])<=.03 and abs((close[i]+close[m])/2-close[j])/close[j]>=.04:
                found=True;top=k=='H';neck=close[j]
                broken=close[-1]<neck if top else close[-1]>neck
                notes.append(f'نامزد {"سقف" if top else "کف"} دوقلو: {rows[i][0]} و {rows[m][0]}؛ گردن {neck:,.2f}؛ آخرین قیمت {"آن سوی" if broken else "پیش از"} گردن است. تشخیص اکتشافی، بدون تأیید آماری.')
                ax.plot([i,j,m],close[[i,j,m]],color='#b08037',lw=1.2)
        if not found:notes.append('نامزد سقف/کف دوقلو با قواعد این نسخه در پیوت‌های اخیر پیدا نشد.')
    time_details=[]
    ta.set_ylim(0,1);ta.set_yticks([])
    for n,g in enumerate(groups,1):
        lo,hi=g[0][0],g[-1][0];dates=[jalali(next_date(rows[-1][0],v-last,holidays)) for v in (lo,hi)]
        ax.axvspan(lo-.4,hi+.4,color='#c48b8b',alpha=.18)
        label=f'T{n}\n{dates[0]}\n{dates[1]}\n+{lo-last}..{hi-last}'
        # Spread the table across the panel; leader lines preserve date alignment.
        tx=(n-.5)/max(1,len(groups))
        ta.annotate(label,xy=((lo+hi)/2,.98),xycoords='data',xytext=(tx,.43),textcoords='axes fraction',fontsize=8,ha='center',va='center',bbox={'facecolor':'white','edgecolor':'#bb9999'},arrowprops={'arrowstyle':'-','color':'#bb9999','lw':.6})
        ax.text((lo+hi)/2,1.01,f'T{n}',transform=ax.get_xaxis_transform(),fontsize=7,ha='center',rotation=90)
        time_details.append(f'T{n}: {dates[0]} تا {dates[1]} | {lo-last} تا {hi-last} جلسه بعد')
        for _,wave,ratio,a,b,origin in g:time_details.append(f'  W{wave}: {rows[a][0]} → {rows[b][0]} ({b-a} جلسه) × {ratio}؛ مبدأ {rows[origin][0]}')
        time_details.append('  سناریو: شکست معتبر مقاومت = بررسی ادامه صعود؛ شکست حمایت = بررسی افت؛ بدون شکست = انتظار واکنش/نوسان.')
    if not groups:
        ta.text(.5,.5,fa('تا ۹۰ جلسه آینده هم‌پوشانی دو موج یافت نشد'),transform=ta.transAxes,fontproperties=fp,ha='center')
        time_details.append('هم‌پوشانی زمانی یافت نشد؛ بدون ترسیم خط ساختگی.')
    right=max(last+35,max([g[-1][0]+8 for g in groups],default=last+35))
    ax.set_xlim(left,right);ax.legend(loc='upper left',fontsize=8)
    for panel in axes:
        panel.spines[['top','left']].set_visible(False);panel.yaxis.tick_right();panel.grid(alpha=.12)
    ticks=list(np.linspace(left,last,6,dtype=int));ta.set_xticks(ticks);ta.set_xticklabels([jalali(rows[i][0]) for i in ticks],rotation=30,fontsize=8)
    footer=[notes[0],
            'در تمام پنجره‌ها: شکست مقاومت = بررسی صعود؛ شکست حمایت = بررسی افت؛ بدون شکست = انتظار واکنش.',
            ('حمایت نزدیک: '+f'{support:,.2f}' if support is not None else 'حمایت عددی در این حالت تعیین نشده')+' | '+('مقاومت نزدیک: '+f'{resistance:,.2f}' if resistance is not None else 'مقاومت عددی در این حالت تعیین نشده'),
            'زمان از سه موج اخیر و مبدأ آخرین پیوت؛ هم‌پوشانی حداقل دو موج با فاصله حداکثر دو جلسه.',
            'تاریخ‌ها تخمینی با فرض شنبه تا چهارشنبه و حذف تعطیلات واردشده؛ زمان جهت را مشخص نمی‌کند.',
            'پیوت‌ها تاریخی و با نگاه به آینده شناسایی شده‌اند؛ این ابزار بک‌تست یا سیگنال زنده نیست.',
            'گزارش TXT کنار تصویر شامل جزئیات و مبناهاست. خروجی خود داینامیک تریدر یا توصیه معامله نیست.']
    for i,t in enumerate(footer):fig.text(.95,.153-i*.021,fa(t),fontproperties=fp,ha='right',fontsize=14)
    output=Path(output)
    rasterize_persian(fig)
    try:fig.savefig(output,dpi=150,bbox_inches='tight')
    finally:plt.close(fig)
    report='\n'.join(notes+['','زمان:']+time_details+['','پیوت‌های اخیر (بسته‌شدن):']+[f'{k}: {rows[i][0]} | {close[i]:,.2f}' for i,k in points[-12:]]+['']+footer[1:])
    output.with_suffix('.txt').write_text(report,encoding='utf-8-sig')
    return report
