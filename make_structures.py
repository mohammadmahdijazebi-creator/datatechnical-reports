"""Independent monochrome conditional structure charts; supplied closes only."""
from pathlib import Path
import json, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter
from build_report import zigzag,fa,jal
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
FP=FontProperties(fname=str(ROOT/'Vazir.ttf'))
from input_config import inputs, NAMES
summaries=[]
for symbol,path in inputs().items():
    name=NAMES.get(symbol,symbol)
    raw=pd.read_csv(path,skiprows=1,header=None)
    d=raw.iloc[:,:8].copy();d.columns=['ticker','period','date','time','open','high','low','close']
    assert d.ticker.nunique()==1 and str(d.ticker.iloc[0]).split('_')[0]==symbol
    d.date=pd.to_datetime(d.date.astype(str),format='%Y%m%d');d=d.sort_values('date')
    d=d[d.date>=d.date.max()-pd.Timedelta(days=1460)].reset_index(drop=True)
    y=d.close.to_numpy(float);n=len(y);last=float(y[-1]);assert np.isfinite(y).all() and (y>0).all() and not d.date.duplicated().any()
    z=zigzag(y,.12)
    triples=[z[i:i+3] for i in range(len(z)-2) if z[i][1]=='low']
    if not triples:raise ValueError(f'{symbol}: insufficient confirmed low-high-low pivots at 12%')
    base=triples[-1];(a,_),(b,_),(c,_)=base
    A,B,C=y[[a,b,c]];ratios=(1,1.272,1.68,2.68,3.68,4.68,5.68)
    targets=[float(C+r*(B-A)) for r in ratios]
    support=[float(C),float(C+.236*(B-C))]
    valid=last>C;trigger=max(float(B),support[1]);active=valid and last>trigger
    status='بالای مقاومت مرجع؛ حفظ شکست لازم است' if active else ('سناریوی صعودی مشروط به شکست مقاومت' if valid else 'سناریوی صعودی این ساختار ابطال شده است')
    if valid and max(y[c:])>=targets[3]:
        status='چهار هدف نخست این ساختار قبلاً لمس شده‌اند؛ ادامهٔ مسیر مشروط است'
    selected=[p for p in z if p[0]<=c][-7:]
    fig,ax=plt.subplots(figsize=(16,10),facecolor='white');fig.subplots_adjust(left=.075,right=.76,top=.85,bottom=.265)
    ax.plot(np.arange(n),y,color='#171717',lw=.85,zorder=3)
    ax.set_yscale('log');ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p:f'{v:,.0f}'));ax.yaxis.set_minor_formatter(FuncFormatter(lambda v,p:''))
    ax.yaxis.tick_left();ax.tick_params(axis='both',labelsize=11,length=3,color='#bbb')
    for side in ['top','left']:ax.spines[side].set_visible(False)
    for side in ['bottom','right']:ax.spines[side].set_color('#ccc')
    ax.set_xlim(0,n*1.30)
    # Observed pivots, not a claimed Elliott/Neely wave count.
    for j,(i,kind) in enumerate(selected):
        ax.annotate(chr(65+j),(i,y[i]),xytext=(0,11 if kind=='high' else -17),textcoords='offset points',ha='center',fontsize=13,fontstyle='italic')
    # Preserve the base channel. Continue its labels only from observed reversals.
    confirmed=[(i,k) for i,k in z if i>c]
    for j,(i,k) in enumerate(confirmed,len(selected)):
        ax.annotate(chr(65+j),(i,y[i]),xytext=(-10,14 if k=='high' else -18),textcoords='offset points',weight='bold',fontsize=14)
    i,k=(confirmed or [(c,'low')])[-1]
    if i+1<n:
        p=i+int((np.argmax if k=='low' else np.argmin)(y[i:]))
        if p>i:ax.annotate(chr(65+len(selected)+len(confirmed))+'?',(p,y[p]),xytext=(-29,22),textcoords='offset points',weight='bold',fontsize=14,color='#264d68',arrowprops=dict(arrowstyle='-',color='#264d68'))
    for kind in ['low','high']:
        points=[i for i,k in selected if k==kind]
        if len(points)>1:ax.plot(points,y[points],color='#555',lw=.9,ls='--',alpha=.85)
    ax.plot([a,b,c],[A,B,C],color='#aaa',lw=.8,ls=':')
    ax.fill_between([c,n*1.10],support[0],support[1],color='#ddd',alpha=.55,zorder=1)
    ax.hlines(C,c,n*1.13,color='#222',lw=1)
    ax.hlines(trigger,b,n*1.13,color='#777',lw=.8,linestyle=':')
    levels=[(C,'INVALIDATION'),(trigger,'BREAKOUT'),*[(t,f'T{i+1} / {r:.3f}') for i,(t,r) in enumerate(zip(targets,ratios))]]
    # Label collision avoidance in logarithmic screen coordinates.
    # Fixed, separated label slots avoid collisions even after ylim expansion.
    positions=np.linspace(.12,.94,len(levels))
    lo=min(y.min(),C)*.85;hi=max(y.max(),*targets)*1.22
    ax.set_ylim(lo,hi)
    levels.sort(key=lambda p:p[0])
    for (price,label),pos in zip(levels,positions):
        reached=' [touched]' if label.startswith('T') and max(y[c:])>=price else ''
        ax.plot([n*1.02,n*1.10],[price,price],color='#333',lw=.9)
        ax.annotate(f'{label}{reached}\n{price:,.0f}',xy=(n*1.10,price),xytext=(1.045,pos),textcoords=ax.transAxes,ha='left',va='center',fontsize=13,weight='bold',annotation_clip=False,arrowprops=dict(arrowstyle='-',color='#aaa',lw=.6))
    if valid:
        future=[t for t in targets if t>max(last,trigger)]
        if future:
            # Illustrative path only: x spacing is not a time forecast.
            ax.plot([n-1,n*1.08,n*1.15,n*1.25],[last,max(last,trigger)*1.02,max(trigger,support[1]),future[-1]],ls=':',lw=1.1,color='#888')
    ax.axvline(n-1,color='#ccc',lw=.6,ls=':')
    ax.scatter([n-1],[last],s=15,color='black',zorder=5)
    ticks=np.linspace(0,n-1,6).astype(int);ax.set_xticks(ticks);ax.set_xticklabels([jal(d.date.iloc[i]) for i in ticks],rotation=20,ha='right')
    ax.text(.5,.48,'@CharsooyeBazarBourse',transform=ax.transAxes,fontsize=38,color='#000',alpha=.035,ha='center',weight='bold')
    name='اهرم' if name=='AHROM' else name
    rtl=any('\u0600'<=ch<='\u06ff' for ch in name)
    bold=FontProperties(family='DejaVu Sans',weight='bold')
    fig.text(.96 if rtl else .055,.935,fa(name),ha='right' if rtl else 'left',fontproperties=bold,fontsize=26)
    fig.text(.055,.891,fa(f'{symbol}  |  {jal(d.date.iloc[-1])}  |  CLOSE {last:,.0f}'),fontproperties=FP,fontsize=13,color='#555')
    def listed(values):return ' و '.join(f'{v:,.0f}' for v in values) or 'سطحی در این مدل نیست'
    lower=listed(v for v in (C-.236*(B-A),C-.382*(B-A)) if v>0)
    upper=listed(sorted({v for v in [trigger,*targets] if v>last})[:2])
    lines=[status,
           f'حمایت ساختاری: {C:,.0f} تا {support[1]:,.0f} | ابطال با بسته‌شدن زیر {C:,.0f} | حمایت‌های برآوردی بعدی: {lower}',
           f'مقاومت ساختاری: {trigger:,.0f} | مقاومت‌های محاسباتی بعد از قیمت پایانی: {upper}']
    for j,line in enumerate(lines):
        t=fig.text(.96,.175-j*.059,fa(line),ha='right',fontproperties=bold,fontsize=17,color=('#162831','#264d68','#12645c')[j]);width=t.get_window_extent(fig.canvas.get_renderer()).width
        if width>fig.bbox.width*.92:t.set_fontsize(17*fig.bbox.width*.92/width)
    fig.savefig(OUT/f'{symbol}_Structure.png',dpi=190,facecolor='white',bbox_inches='tight',pad_inches=.2);plt.close(fig)
    d.to_csv(OUT/f'{symbol}_data.csv',index=False)
    pd.DataFrame([{'id':chr(65+j),'date':str(d.date.iloc[i].date()),'close':y[i],'kind':kind} for j,(i,kind) in enumerate(selected)]).to_csv(OUT/f'{symbol}_pivots.csv',index=False)
    summaries.append(dict(symbol=symbol,name=name,start=str(d.date.iloc[0].date()),end=str(d.date.iloc[-1].date()),observations=n,close=last,support=support,trigger=trigger,invalidation=float(C),targets=targets,touched=[bool(max(y[c:])>=t) for t in targets],status=status,anchors=[dict(date=str(d.date.iloc[i].date()),close=float(y[i])) for i in [a,b,c]]))
(OUT/'analysis.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding='utf-8')
text=['# تحلیل ساختاری نمادهای ورودی','این خروجی مستقل از نسخه فیبوناچی تأییدشده است. داده جدید اینترنتی دریافت نشده است.','## روش','پنجره ۱۴۶۰ روز تقویمی تا آخرین رکورد هر فایل؛ نمودار قیمت پایانی با مقیاس لگاریتمی و فاصله مساوی مشاهدات. هیچ OHLC ساخته یا اصلاح نشده است. زیگزاگ ۱۲٪، نقاط برگشت تأییدشده را انتخاب می‌کند؛ این روش پس‌نگر است و آزمون عملکرد معاملاتی نیست. سه لنگر آخر کف–سقف–کف مبنای اهداف C+r×(B−A) با نسبت‌های ۱، ۱٫۲۷۲، ۱٫۶۸، ۲٫۶۸، ۳٫۶۸، ۴٫۶۸ و ۵٫۶۸ هستند. حمایت از C تا C+0.236×(B−C)، مقاومت مرجع سقف B و ابطال بسته‌شدن زیر C است. این سطوح مدل ساده ساختاری‌اند، نه اثبات الگوی نئوویو. touched یعنی قیمت پایانی بعد از C یک بار به آن سطح رسیده؛ نه سود محقق‌شده. واحد قیمت فایل ورودی حفظ شده و ریال/تومان فرض نشده است. خط فرضی آینده تاریخ هدف تعیین نمی‌کند.','']
for s in summaries:
 text += [f"## {s['name']}",f"داده: {s['start']} تا {s['end']}؛ {s['observations']} مشاهده. آخرین قیمت: {s['close']:,.0f}.",s['status'],f"حمایت: {s['support'][0]:,.0f}–{s['support'][1]:,.0f}؛ مقاومت مرجع: {s['trigger']:,.0f}؛ ابطال: {s['invalidation']:,.0f}.", 'اهداف محاسباتی: '+ '، '.join(f'{t:,.0f}' for t in s['targets']), 'در صورت از دست رفتن کف مبنا، مسیر صعودی معتبر نیست؛ هدف نزولی بدون ساختار مستقل تعیین نشده است.','']
(OUT/'ANALYSIS_FA.md').write_text('\n\n'.join(text),encoding='utf-8')
print(json.dumps(summaries,ensure_ascii=False,indent=2))
