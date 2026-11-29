"""Additive daily cash CSV and conditional wave image; no changes to prior exports."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.font_manager import FontProperties
from neely_export import prepare, fa
from cash_algorithms import to_cash, zigzag, find_waves


def daily_data(df):
    d=prepare(df)[['date','high','low','close']].copy()
    op=pd.to_numeric(df.get('Adj Open',pd.Series(np.nan,index=df.index)),errors='coerce').to_numpy(dtype=float,copy=True)
    valid=np.isfinite(op)&(op>=d.low.to_numpy())&(op<=d.high.to_numpy())
    # Recover only from observed raw OHLC with a corroborated adjustment factor.
    # Never substitute Close/previous Close for a missing Open.
    if not valid.all() and all(k in df for k in ['Open','High','Low','Close']):
        raw=df[['Open','High','Low','Close']].apply(pd.to_numeric,errors='coerce').to_numpy(dtype=float)
        adj=d[['high','low','close']].to_numpy(dtype=float)
        with np.errstate(divide='ignore',invalid='ignore'):
            factor=adj[:,2]/raw[:,3]
            scaled=raw[:,1:]*factor[:,None]
            recovered=raw[:,0]*factor
        # Require a common scale; inconsistent/rounded factors are not guessed.
        consistent=np.all(np.isfinite(raw)&(raw>0),axis=1)&np.all(np.isclose(scaled,adj,rtol=1e-9,atol=1e-9),axis=1)
        consistent&=(raw[:,0]>=raw[:,2])&(raw[:,0]<=raw[:,1])
        consistent&=np.isfinite(recovered)&(recovered>=adj[:,1])&(recovered<=adj[:,0])
        use=(~valid)&consistent
        op[use]=recovered[use]
    if not np.isfinite(op).all() or np.any(op<d.low) or np.any(op>d.high):
        raise ValueError('Open هم‌مقیاس معتبر موجود نیست؛ برای تصویر ۶ و CSV، Adj Open معتبر یا OHLC خام با ضریب تعدیل سازگار لازم است؛ قیمت حدس زده نشد')
    d['open']=op
    return d


def export_cash_targets(df,ticker,target):
    target=Path(target)
    d=daily_data(df);c=to_cash(d)
    if len(c)<2:raise ValueError('نقاط کش‌دیتا کافی نیست')
    csv=target.with_name(target.stem+'_06_CashData.csv')
    temp=csv.with_suffix('.pending.csv')
    try:
        c.to_csv(temp,index=False,encoding='utf-8-sig');temp.replace(csv)
    finally:
        if temp.exists():temp.unlink()
    image=target.with_name(target.stem+'_06_Cash_Wave_Targets.jpg')
    fig=None
    try:
        p=c.price.to_numpy();w=find_waves(p,zigzag(p,25))
        fig,ax=plt.subplots(figsize=(16,9));fig.subplots_adjust(bottom=.24,top=.89,left=.07,right=.98)
        font=FontProperties(fname=str(Path(__file__).parent/'fonts'/'Vazir.ttf'))
        lo=max(0,(w[0] if w else len(p))-700);end=len(p)+380
        ax.plot(range(lo,len(p)),p[lo:],color='#173d69',lw=.9);ax.set_yscale('log')
        ax.set_xlim(lo,end)
        notes=['ساختار مناسب برای سناریوی ۰ تا ۳ یافت نشد؛ هدف موج ۴ و ۵ و حد ضرر تعیین نشده است.']
        if w:
            i0,i1,i2,i3=w;s=np.log(p[i2]/p[i0])/(i2-i0);x=np.arange(i0,end)
            b=np.log(p[i0])+s*(x-i0);off=np.log(p[i1]/p[i0])-s*(i1-i0)
            for y in (b,b+off):ax.plot(x,np.exp(y),'--',color='#9653a4',lw=1)
            for k,i in enumerate(w):
                ax.annotate(f'{k}  {p[i]:,.0f}',(i,p[i]),xytext=(0,13 if k%2 else -20),textcoords='offset points',ha='center',color='#bd3333',weight='bold')
            leg=p[i3]-p[i2];zl=p[i3]-.5*leg;zh=p[i3]-.236*leg;mid=p[i3]-.382*leg
            tl=mid+.618*(p[i3]-p[i0]);th=mid+p[i3]-p[i0]
            ax.axhspan(zl,zh,color='#efa62c',alpha=.18);ax.axhspan(tl,th,color='#50b76b',alpha=.17)
            ax.text(len(p)+25,(zl*zh)**.5,f'W4: {zl:,.0f} - {zh:,.0f}\n38.2%: {mid:,.0f}',fontsize=12)
            ax.text(len(p)+25,(tl*th)**.5,f'W5: {tl:,.0f} - {th:,.0f}\nAssuming W4 = {mid:,.0f}',fontsize=12)
            ax.axhline(p[i1],color='#bf3333',ls=':')
            ax.text(len(p)+25,p[i1]*1.02,f'Overlap boundary: {p[i1]:,.0f}',fontsize=10)
            ax.set_ylim(min(p[lo:])*.85,max(th,max(p[lo:]))*1.15)
            status='قیمت وارد محدوده هم‌پوشانی موج ۱ شده است' if d.close.iloc[-1]<=p[i1] else 'پایان موج ۳ و شروع موج ۴ تأیید نشده است'
            notes=[f'آخرین پایانی فایل {d.close.iloc[-1]:,.0f}؛ {status}؛ با فرض سقف موج ۳ در {p[i3]:,.0f}، محدوده موج ۴: {zl:,.0f} تا {zh:,.0f}.',
                   f'با فرض پایان موج ۴ در {mid:,.0f}، اهداف موج ۵: {tl:,.0f} تا {th:,.0f}؛ {p[i1]:,.0f} مرز ابطال ایمپالس معمولی است، نه حد ضرر معاملاتی.']
        ax.set_title(fa(f'{ticker} | کش‌دیتای روزانه و اهداف مشروط موجی'),fontproperties=font,fontsize=18)
        ax.set_xlabel('Compressed H/L index | Future spacing is NOT a time forecast');ax.set_ylabel('Source price units (log)')
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:,.0f}'));ax.yaxis.set_minor_formatter(FuncFormatter(lambda v,_:f'{v:,.0f}'))
        ax.grid(which='both',alpha=.15)
        for i,text in enumerate(notes):fig.text(.98,.155-i*.04,fa(text),ha='right',fontproperties=font,fontsize=11)
        fig.text(.98,.06,fa('شمارش فرضی؛ ترتیب درون‌روزی از رنگ کندل تخمین زده شده؛ فیبوناچی بر اختلاف خطی قیمت و محور قیمت لگاریتمی است.'),ha='right',fontproperties=font,fontsize=10,color='#a33333')
        fig.text(.98,.025,fa(f'آخرین تاریخ فایل: {d.date.iloc[-1]} | داده زنده و تعدیل مستقل تأیید نشده؛ پیوت پایانی قابل جابه‌جایی است.'),ha='right',fontproperties=font,fontsize=10)
        pending=image.with_name(image.stem+'.pending.jpg')
        try:
            fig.savefig(pending,dpi=170);pending.replace(image)
        finally:
            if pending.exists():pending.unlink()
    finally:
        if fig is not None:plt.close(fig)
    return csv,image
