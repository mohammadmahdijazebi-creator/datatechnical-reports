"""Observed Ichimoku geometry; no simulated prices or fabricated heatmap."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

SUFFIXES = ['09_Ichimoku_Regression', '10_Divergence_Heatmap']

def calculate(df):
    h,l,c=[df[k].astype(float) for k in ('Adj High','Adj Low','Adj Close')]
    if len(c)<78 or not np.isfinite(np.column_stack([h,l,c])).all() or (l<=0).any() or (h<l).any() or ((c<l)|(c>h)).any():
        raise ValueError('حداقل ۷۸ ردیف OHLC معتبر و هم‌مقیاس لازم است')
    mid=lambda n:(h.rolling(n).max()+l.rolling(n).min())/2
    t,k,b=mid(9),mid(26),mid(52);a=(t+k)/2
    n=len(c); x=np.arange(n); count=min(120,n)
    slope,intercept=np.polyfit(x[-count:],c.iloc[-count:],1)
    fit=slope*x[-count:]+intercept
    sigma=float(np.std(c.iloc[-count:].to_numpy()-fit,ddof=2))
    # At time t, cloud plotted at t+j uses source t+j-26, already observed.
    heat=np.array([100*(c/b.shift(26-j)-1) for j in range(1,27)])
    future=heat[:,-1]
    return dict(c=c,h=h,l=l,t=t,k=k,a=a,b=b,heat=heat,future=future,slope=slope,fit=fit,sigma=sigma,count=count)

def describe(df):
    d=calculate(df);p=float(d['c'].iloc[-1]);f=d['future'];idx=int(np.argmin(abs(f)))+1
    common=' فاصله برابر ۱۰۰ × (قیمت / اسپن B − ۱) است. ابر با انتقال ۲۶ جلسه رسم شده؛ ابر جلوتر از امروز از داده موجود محاسبه شده، نه از قیمت آینده. فاصله آینده با فرض ثابت ماندن آخرین قیمت محاسبه می‌شود؛ کمینه آن زمان قطعی برگشت نیست. رنگ‌ها شدت فاصله‌اند، نه احتمال یا درجه قطعی ریسک معامله.'
    return [f'آخرین پایانی {p:,.2f}؛ تنکنسن {d["t"].iloc[-1]:,.2f} و کیجونسن {d["k"].iloc[-1]:,.2f}. شیب رگرسیون {d["count"]} جلسه‌ای {d["slope"]:,.2f} واحد در جلسه است. کانال ±۲ انحراف معیار باقیمانده‌هاست، نه فاصله اطمینان پیش‌بینی. فاصله مشروط در جلسه +۱ برابر {f[0]:.2f}% و +۲۶ برابر {f[-1]:.2f}% است؛ کمترین قدرمطلق فاصله در +{idx} رخ می‌دهد.'+common,
    'هیت‌مپ تاریخی: هر ستون یک جلسه مشاهده‌شده و هر ردیف افق ۱ تا ۲۶ جلسه است. هر سلول قیمت همان ستون را با اسپن B قابل محاسبه در همان زمان برای آن افق مقایسه می‌کند؛ از قیمت‌های بعدی استفاده نشده است. خانه‌های فاقد سابقه کافی خالی‌اند. نوار جداگانه پایین، فقط افق‌های آخرین جلسه را نمایش می‌دهد. بافت تصادفی یا مسیر ساختگی آینده ندارد.'+common]

def export_dashboards(df,ticker,target):
    d=calculate(df);target=Path(target);n=len(df);start=max(0,n-240);x=np.arange(n)
    bg='#06182b';fg='#e2efff'
    with plt.rc_context({'figure.facecolor':bg,'axes.facecolor':'#0b2137','text.color':fg,'axes.labelcolor':fg,'xtick.color':fg,'ytick.color':fg,'axes.edgecolor':'#38526c','font.size':10}):
        for mode,suffix in enumerate(SUFFIXES):
            fig,grid=plt.subplots(3,2,figsize=(21,16),gridspec_kw={'height_ratios':[3,1.8,1.2], 'width_ratios':[3.1,1.55]},layout='constrained')
            axes=grid[:,0];panels=grid[:,1]
            try:
                ax=axes[0];c=d['c'].to_numpy();o=df['Adj Open'].astype(float).to_numpy() if 'Adj Open' in df else None
                for i in range(start,n):
                    color='#20dba5' if i==0 or c[i]>=c[i-1] else '#ff617f'
                    ax.vlines(i,d['l'].iloc[i],d['h'].iloc[i],color=color,lw=.8)
                    if o is not None and np.isfinite(o[i]) and d['l'].iloc[i]<=o[i]<=d['h'].iloc[i]:
                        ax.add_patch(Rectangle((i-.32,min(o[i],c[i])),.64,max(abs(c[i]-o[i]),c[i]*.0001),color=color))
                ax.plot(x,c,color='white',lw=.6,label='Close (observed)')
                for key,color,label in [('t','#42caff','Tenkan 9'),('k','#ffd36b','Kijun 26')]:ax.plot(x,d[key],color=color,lw=1,label=label)
                a,b=d['a'].to_numpy(),d['b'].to_numpy();xx=x+26
                ax.plot(xx,a,color='#b5a0ff',lw=.8,label='Span A (+26)');ax.plot(xx,b,color='#3dc9ed',lw=.8,label='Span B (+26)')
                ax.fill_between(xx,a,b,where=a>=b,color='#20dba5',alpha=.2);ax.fill_between(xx,a,b,where=a<b,color='#ff617f',alpha=.2)
                rx=x[-d['count']:];ax.plot(rx,d['fit'],'--',color='#fff296',label='OLS trend')
                for sign in [-1,1]:ax.plot(rx,d['fit']+sign*2*d['sigma'],':',color='#fff296',lw=.8)
                ax.axvline(n-1,color='white',ls=':',alpha=.6);ax.set_xlim(start,n+26);ax.grid(alpha=.12);ax.legend(loc='upper left',ncol=4,fontsize=8)
                ticks=np.linspace(start,n-1,6,dtype=int);ax.set_xticks(ticks,[str(df.index[i])[:10] for i in ticks]);ax.set_ylabel('Input price units')
                fig.suptitle(f'{ticker} | ICHIMOKU '+('REGRESSION DASHBOARD' if mode==0 else 'DIVERGENCE HEATMAP'),fontsize=21,weight='bold')
                if mode==0:
                    data=abs(d['future'])[None,:];extent=(.5,26.5,.5,1.5)
                    axes[1].set_yticks([1],['|Distance %|'])
                else:
                    data=abs(d['heat'][:,start:]);extent=(start-.5,n-.5,.5,26.5)
                    axes[1].set_ylabel('Horizon (sessions)')
                im=axes[1].imshow(data,origin='lower',aspect='auto',extent=extent,cmap='turbo',vmin=0,vmax=max(1,float(np.nanmax(abs(d['heat'][:,start:])))))
                fig.colorbar(im,ax=axes[1],label='Absolute distance % (not risk probability)')
                axes[1].set_title('Conditional distance | latest close held constant' if mode==0 else 'Historical as-of distance | no future prices used')
                axes[1].set_xlabel('Forward trading sessions' if mode==0 else 'Observed session index')
                axes[2].plot(np.arange(1,27),d['future'],'o-',color='#42caff',ms=3);axes[2].axhline(0,color='white',lw=.6)
                axes[2].set(xlabel='Latest session: forward horizon (1–26)',ylabel='Signed distance %')
                axes[2].grid(alpha=.15)
                from dashboard_annotations import annotate_dashboard, fa
                annotate_dashboard(fig,axes,panels,d,mode,n)
                fig.suptitle(fa(str(ticker)+' | '+('داشبورد ایچیموکو و رگرسیون' if mode==0 else 'داشبورد ایچیموکو و هیت‌مپ فاصله')),fontfamily='DejaVu Sans',fontsize=22,weight='bold')
                fig.savefig(target.with_name(target.stem+'_'+suffix+'.jpg'),dpi=150)
            finally:plt.close(fig)
    return describe(df)
