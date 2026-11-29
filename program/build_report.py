"""Offline Fibonacci charts and RTL Word report. See README_FA.md."""
from pathlib import Path
import argparse, json, itertools, zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as md
from matplotlib.ticker import FuncFormatter, FixedLocator
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from matplotlib.collections import LineCollection
import arabic_reshaper
from bidi.algorithm import get_display
import jdatetime
from docx import Document
from docx.shared import Cm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

NAVY='#11184e'; RED='#b01926'; GREEN='#228978'
def fa(s): return get_display(arabic_reshaper.reshape(s.replace('—','-').replace('–','-')))
def jal(t): return jdatetime.date.fromgregorian(date=pd.Timestamp(t).date()).strftime('%Y/%m/%d')
def zigzag(v,t):
    out=[];hi=lo=ext=0;trend=0
    for i in range(1,len(v)):
        if trend==0:
            if v[i]>v[hi]:hi=i
            if v[i]<v[lo]:lo=i
            if i>lo and v[i]>=v[lo]*(1+t):out.append((lo,'low'));trend=1;ext=i
            elif i>hi and v[i]<=v[hi]*(1-t):out.append((hi,'high'));trend=-1;ext=i
        elif trend==1:
            if v[i]>v[ext]:ext=i
            elif v[i]<=v[ext]*(1-t):out.append((ext,'high'));trend=-1;ext=i
        else:
            if v[i]<v[ext]:ext=i
            elif v[i]>=v[ext]*(1+t):out.append((ext,'low'));trend=1;ext=i
    return out # Unconfirmed endpoint is deliberately excluded.

def fib_groups(A,B,C,D,E,F,G,close,tolerance):
    levels=[]
    for r in [.236,.382,.5,.618,.786]:levels.append(('RET E-F',r,F-r*(F-E)))
    for r in [1.272,1.618,2,2.618]:levels.append(('EXT F-G',r,G+r*(F-G)))
    for name,x,y,z in [('ABC',A,B,C),('EFG',E,F,G)]:
        for r in [.382,.618,1,1.272,1.618]+([1.68] if name=='EFG' else []):levels.append(('APP '+name,r,z+r*(y-x)))
    levels.append(('Pivot G',0,G))
    lev=pd.DataFrame(levels,columns=['family','ratio','price']);lev=lev[lev.price>0].sort_values('price')
    groups=[]
    for row in lev.to_dict('records'):
        p=row['price'];first=groups[-1][0]['price'] if groups else 0
        if not groups or (p-first)/((p+first)/2)>tolerance:groups.append([])
        groups[-1].append(row)
    groups=[g for g in groups if len({r['family'] for r in g})>=2]
    groups=sorted(groups,key=lambda g:abs(np.mean([r['price'] for r in g])-close))[:3]
    return lev,sorted(groups,key=lambda g:g[0]['price'],reverse=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input');ap.add_argument('--symbol');ap.add_argument('--out',default='output')
    ap.add_argument('--reversal',type=float,default=.12);ap.add_argument('--pivots',help='CSV: pivot,date,price; seven alternating A-G pivots')
    ap.add_argument('--horizon',type=int,default=150);ap.add_argument('--zone-tolerance',type=float,default=.0075)
    ap.add_argument('--history-days',type=int,default=1460,help='Analysis window in calendar days ending at last supplied observation; 0 uses all history.')
    ap.add_argument('--font',default=str(Path(__file__).with_name('Vazir.ttf')))
    a=ap.parse_args()
    if a.history_days<0:ap.error('--history-days must be nonnegative')
    if not 0<a.reversal<1 or a.horizon<1 or not 0<a.zone_tolerance<.1:ap.error('Invalid ratio/horizon')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True);fp=FontProperties(fname=a.font)
    raw=pd.read_csv(a.input,skiprows=1,header=None)
    if raw.shape[1]<8:raise ValueError('Expected Ticker,Per,Date,Time,Open,High,Low,Close,...')
    d=raw.iloc[:,:8].copy();d.columns=['ticker','per','date','time','open','high','low','close']
    if d.ticker.nunique()!=1:raise ValueError('One symbol per file is required')
    d.date=pd.to_datetime(d.date.astype(str),format='%Y%m%d');d=d.sort_values('date').reset_index(drop=True)
    for c in ['open','high','low','close']:d[c]=pd.to_numeric(d[c],errors='raise')
    if d.date.duplicated().any() or not np.isfinite(d[['open','high','low','close']]).all().all() or (d.close<=0).any():raise ValueError('Invalid dates/prices')
    source_rows=len(d);source_start=str(d.date.iloc[0].date())
    cutoff=d.date.iloc[-1]-pd.Timedelta(days=a.history_days) if a.history_days else d.date.iloc[0]
    d=d[d.date>=cutoff].reset_index(drop=True)
    if len(d)<3:raise ValueError('Insufficient observations in analysis window')
    d.to_csv(out/'analysis_input.csv',index=False)
    source_ticker=str(d.ticker.iloc[0])
    def canonical(s):
        s=s.upper()
        for suffix in ['_SHARE_D','_SHARE','_D']:
            if s.endswith(suffix):return s[:-len(suffix)]
        return s
    symbol=a.symbol or canonical(source_ticker)
    if canonical(symbol)!=canonical(source_ticker):raise ValueError(f'Symbol mismatch: {symbol} != source ticker {source_ticker}')
    labels_fa={'AHROM':'اهرم','BOURSE':'بورس','KALA':'کالا','RAFZA':'رافزا','FARABOURSE':'فرابورس','DEHAVI':'دحاوی','DEFARA':'دفارا','DEFRA':'دفرا'}
    display_symbol=labels_fa.get(canonical(source_ticker),source_ticker)
    last=d.date.iloc[-1];close=d.close.iloc[-1]
    bad=(d.high<d[['open','low','close']].max(axis=1))|(d.low>d[['open','high','close']].min(axis=1))
    d[bad].to_csv(out/'inconsistent_ohlc.csv',index=False)
    for n in [100,200]:d[f'SMA{n}']=d.close.rolling(n).mean()
    if a.pivots:
        p=pd.read_csv(a.pivots,parse_dates=['date']).set_index('pivot').loc[list('ABCDEFG')]
        if not p.date.is_monotonic_increasing or p.date.duplicated().any() or not p.date.isin(d.date).all():raise ValueError('Pivot dates must be distinct, ordered, and present in data')
        p['field']=['low','high','low','high','low','high','low'];mode='manual'
    else:
        # Preserve the standard result when available; use the same
        # short-history fallback for ZIP, file import, and exchange data.
        thresholds=[a.reversal]+[v for v in (.10,.08,.06,.04,.03,.02,.01,.005) if v<a.reversal]
        for threshold in thresholds:
            z=zigzag(d.close.to_numpy(),threshold)
            choices=[z[i:i+7] for i in range(len(z)-6) if z[i][1]=='low']
            if choices:
                a.reversal=threshold
                break
        if not choices:raise ValueError('داده برای هفت پیوت تأییدشده کافی نیست؛ پیوت دستی یا سابقهٔ بیشتری لازم است')
        p=pd.DataFrame([dict(pivot=k,date=d.date.iloc[i],price=d.close.iloc[i],field=f) for k,(i,f) in zip('ABCDEFG',choices[-1])]).set_index('pivot');mode='confirmed close ZigZag'
    pv=p.price.to_numpy(float)
    if not all((pv[i+1]>pv[i]) if i%2==0 else (pv[i+1]<pv[i]) for i in range(6)):raise ValueError('Expected low-high-low-high-low-high-low A-G structure')
    p.to_csv(out/'pivots.csv');A,B,C,D,E,F,G=pv
    def dt(k):return p.loc[k,'date']
    def pr(k):return float(p.loc[k,'price'])
    # Fixed, documented families; no unbounded combinatorial search.
    lev,clusters=fib_groups(*pv,close,a.zone_tolerance);lev.to_csv(out/'price_levels.csv',index=False)
    # Calendar days and observed-bar projections are exported separately.
    events=[];bars=[]
    for method,anchors in [('TCR','AB'),('TCR','CD'),('TCR','EF'),('TCR','FG'),('ATP','ABC'),('ATP','CDE'),('ATP','EFG')]:
        x,y=anchors[:2];origin=anchors[-1] if method=='ATP' else x
        ix,iy,io=[int(d.index[d.date==dt(k)][0]) for k in [x,y,origin]]
        for r in [.618,1,1.272,1.618,2,2.618,3.618]:
            target=dt(origin)+pd.Timedelta(days=round(r*(dt(y)-dt(x)).days))
            events.append(dict(method=method,anchors=anchors,ratio=r,date=target,jalali=jal(target)))
            bi=io+round(r*(iy-ix));bars.append(dict(method=method,anchors=anchors,ratio=r,target_row_zero_based=bi,remaining_observed_bars=bi-(len(d)-1)))
    ev=pd.DataFrame(events).sort_values('date');ev.to_csv(out/'calendar_projections.csv',index=False);pd.DataFrame(bars).to_csv(out/'bar_projections.csv',index=False)
    future=ev[(ev.date>last)&(ev.date<=last+pd.Timedelta(days=a.horizon))];windows=[];g=[]
    for row in future.to_dict('records'):
        if g and (row['date']-g[0]['date']).days>3:
            if len(g)>=2:windows.append(g)
            g=[]
        g.append(row)
    if len(g)>=2:windows.append(g)
    windows=sorted(sorted(windows,key=lambda g:(-len(g),g[0]['date']))[:4],key=lambda g:g[0]['date'])
    winrows=[dict(window=i+1,start=g[0]['date'],end=g[-1]['date'],constructions=len(g)) for i,g in enumerate(windows)]
    pd.DataFrame(winrows,columns=['window','start','end','constructions']).to_csv(out/'time_clusters.csv',index=False)
    # Observed dates have equal spacing; future positions use median observed calendar cadence.
    dn=md.date2num(d.date);ix=np.arange(len(d));cad=float(np.median(np.diff(dn)))
    def xpos(t):
        nums=np.asarray(md.date2num(pd.to_datetime(t)));return np.interp(nums,dn,ix)+np.maximum(nums-dn[-1],0)/cad
    # Analysis, indicators, pivots and regression all use the same bounded data.
    start=0;end=last+pd.Timedelta(days=a.horizon);xe=float(xpos(end))
    ymax=max(d.high.iloc[start:][~bad.iloc[start:]].max(),close,max(pv))*1.17
    ymin=max(0,min(d.close.iloc[start:].min(),min(pv))*.8)
    # Preserve the original confluences and add nearest distinct outer targets.
    extra_levels=[]
    for side in ['above','below']:
        candidates=lev[lev.price>close].sort_values('price') if side=='above' else lev[lev.price<close].sort_values('price',ascending=False)
        chosen=[]
        for row in candidates.to_dict('records'):
            if any(abs(row['price']/r['price']-1)<a.zone_tolerance for g in clusters for r in g):continue
            if any(abs(row['price']/r['price']-1)<a.zone_tolerance for r in chosen):continue
            chosen.append(row)
            if len(chosen)==2:break
        extra_levels.extend(chosen)
    # Explicit requested extension, in addition to unchanged standard ratios.
    requested=lev[(lev.family=='APP EFG') & (lev.ratio==1.68)].to_dict('records')
    for row in requested:
        if not any(r['family']==row['family'] and r['ratio']==row['ratio'] for g in clusters for r in g) and not any(r['family']==row['family'] and r['ratio']==row['ratio'] for r in extra_levels):
            extra_levels.append(row)
    pd.DataFrame(extra_levels).to_csv(out/'additional_price_targets.csv',index=False)
    displayed=[r['price'] for g in clusters for r in g]+[r['price'] for r in extra_levels]
    if displayed:ymax=max(ymax,max(displayed)*1.08);ymin=min(ymin,min(displayed)*.9)
    q=d.iloc[start:];xx=np.arange(len(q));yy=q.close.to_numpy();coef=np.polyfit(xx,yy,1);fit=np.polyval(coef,xx)
    rss=np.sum((yy-fit)**2);sigma=np.sqrt(rss/(len(q)-2));tss=np.sum((yy-yy.mean())**2);r2=1-rss/tss if tss else 0
    highs=np.where(bad.iloc[start:],q.close,q.high);lows=np.where(bad.iloc[start:],q.close,q.low)
    upper=max(0.,float(np.max(highs-fit)));lower=min(0.,float(np.min(lows-fit)))
    assert np.all(highs<=fit+upper+1e-8) and np.all(lows>=fit+lower-1e-8)
    ymin=min(ymin,float(np.min(fit+lower))*.98);ymax=max(ymax,float(np.max(fit+upper))*1.02)
    span=ymax-ymin
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':16,'axes.spines.top':False,'axes.spines.left':False})
    def ticks(ax):
        ts=pd.date_range(d.date.iloc[start],end,freq='2MS');keep=[]
        for t in ts:
            if not keep or float(xpos(t))-float(xpos(keep[-1]))>(xe-start)*.065:keep.append(t)
        ax.set_xticks(xpos(keep));ax.set_xticklabels([jal(t) for t in keep],rotation=25,ha='right')
    def base(ax):
        q=d.iloc[start:];ok=q[~bad.iloc[start:]];broken=q[bad.iloc[start:]];xx=ok.index.to_numpy()
        ax.vlines(xx,ok.low,ok.high,color='#252525',lw=.7)
        for idx,row in ok.iterrows():
            color=GREEN if row.close>=row.open else RED
            ax.add_patch(Rectangle((idx-.32,min(row.open,row.close)),.64,max(abs(row.close-row.open),1),facecolor=color,edgecolor=color,lw=.5,zorder=4))
        ax.scatter(broken.index,broken.close,s=7,c='#777')
        for n,c in [(100,'#d3860a'),(200,'#1378bf')]:ax.plot(q.index,q[f'SMA{n}'],color=c,lw=1.7,label=fa(f'میانگین {n}: {d[f"SMA{n}"].iloc[-1]:,.0f}'))
        ax.plot(xpos(p.date),pv,color=GREEN,lw=1)
        for k,r in p.iterrows():ax.annotate(k,(float(xpos(r.date)),r.price),xytext=(0,12 if r.field=='high' else -17),textcoords='offset points',ha='center',color=NAVY,weight='bold')
        xs=q.index.to_numpy();center=np.polyval(coef,xs-start)
        ax.fill_between(xs,center+lower,center+upper,color='#8557cb',alpha=.10)
        for ys in [center+lower,center+upper]:ax.plot(xs,ys,color=NAVY,lw=1.6)
        ax.plot(xs,center,color='#8557cb',lw=1.4,ls='--')
        ax.axvline(len(d)-1,color='#888',ls=':',lw=1);ax.set_xlim(start,xe);ax.set_ylim(ymin,ymax);ticks(ax)
        ax.yaxis.tick_right();ax.yaxis.set_label_position('right');ax.yaxis.set_major_formatter(FuncFormatter(lambda y,_:f'{y:,.0f}'));ax.grid(axis='y',alpha=.08)
        legend_fp=fp.copy();legend_fp.set_size(18)
        ax.legend(loc='upper left',frameon=False,ncol=2,prop=legend_fp)
        ax.text(1.005,close,f'{close:,.0f}',transform=ax.get_yaxis_transform(),bbox=dict(facecolor='#fff34e',edgecolor='none'),weight='bold')
        ax.text(.98,.87,fa('کانال پوشاننده کندل‌ها حول رگرسیون؛ فقط در بازه داده'),ha='right',fontproperties=fp,transform=ax.transAxes,color=NAVY,fontsize=9)
    def shade(ax):
        for w in winrows:
            ax.axvspan(float(xpos(w['start']))-.5,float(xpos(w['end']))+.5,color=RED,alpha=.14)
            ax.axvline(float(xpos(w['start'])),color=RED,lw=2.6,alpha=.65)
            ax.text(float(xpos(w['start'])),ymax-.04*span,f'W{w["window"]}',color=RED,fontsize=16,weight='bold')
    def pricezones(ax):
        groups=sorted([(g,True) for g in clusters]+[([r],False) for r in extra_levels],key=lambda t:np.mean([r['price'] for r in t[0]]),reverse=True)
        for i,(g,confluence) in enumerate(groups):
            l,h=g[0]['price'],g[-1]['price'];mid=(l+h)/2
            ax.fill_between([float(xpos(dt('G'))),xe-5],l,h,color=RED,alpha=.25)
            ax.hlines([l,h] if h!=l else [l],float(xpos(dt('G'))),xe-5,color=RED,lw=4.1 if confluence else 1.9,linestyles='solid' if confluence else 'dashed')
            label=('هدف / مقاومت احتمالی' if mid>close else 'حمایت احتمالی')+('؛ هم‌پوشانی' if confluence else '')
            numbers=f'{l:,.0f} - {h:,.0f}' if h!=l else f'{l:,.0f}'
            text=fa(label)+'\n'+numbers+'\n'+' | '.join(f'{r["family"]} {r["ratio"]:.3f}' for r in g)
            ax.annotate(text,xy=(xe-5,mid),xytext=(1.32,.96-i*.90/max(1,len(groups)-1)),ha='right',va='top',fontproperties=fp,textcoords='axes fraction',color=RED,fontsize=17 if confluence else 15,weight='bold' if confluence else 'normal',arrowprops=dict(arrowstyle='-',color=RED,lw=1.8 if confluence else 1.1),annotation_clip=False)
        ax.hlines(F,float(xpos(dt('F'))),len(d)+10,color='#777',ls='--',lw=1)
    best=max(windows,key=len) if windows else None
    timing=(f'پنجره منتخب: {jal(best[0]["date"])} تا {jal(best[-1]["date"])}؛ {len(best)} ساختار زمانی، نه شواهد آماری مستقل.' if best else 'در افق انتخابی، پنجره هم‌پوشانی زمانی با حداقل دو ساختار یافت نشد.')
    price_text='؛ '.join(f'{"مقاومت" if g[0]["price"]>close else "حمایت"}: {g[0]["price"]:,.0f} تا {g[-1]["price"]:,.0f}' for g in clusters) or 'در تلورانس انتخابی، هم‌پوشانی معتبر قیمت یافت نشد.'
    def header(fig,title,sub):
        labels={'COMBINED TIME PROJECTIONS':'فیبوناچی زمانی دو و سه نقطه‌ای','PRICE CONFLUENCE':'هم‌پوشانی فیبوناچی قیمت','TCR TIME PROJECTIONS':'فیبوناچی زمانی دو نقطه‌ای','ATP TIME PROJECTIONS':'فیبوناچی زمانی سه نقطه‌ای','REGRESSION + FIBONACCI':'رگرسیون و فیبوناچی'}
        fig.suptitle(fa(f'{display_symbol} | {labels.get(title,title)} | علی جاذبی'),x=.95,y=.96,ha='right',fontproperties=fp,fontsize=23,color=NAVY)
        fig.text(.95,.918,fa('داده‌های ارسالی | زمان تقویمی مستقل از تعداد کندل | کانال پوشاننده بدون تغییر قیمت'),ha='right',fontproperties=fp,fontsize=11,color='#555')
    def save(fig,name):
        fig.text(.95,.055,fa(price_text),ha='right',fontproperties=fp,fontsize=14,color=NAVY)
        fig.text(.95,.028,fa(timing+' زمان به‌تنهایی جهت حرکت را تعیین نمی‌کند.'),ha='right',fontproperties=fp,fontsize=13,color=NAVY)
        bottom_ax=fig.axes[-1]
        bottom_ax.text(.985,.018,'Ali Jazebi',transform=bottom_ax.transAxes,ha='right',va='bottom',fontsize=16,color=NAVY,bbox=dict(facecolor='white',edgecolor='none',alpha=.85,pad=2))
        fig.savefig(out/(name+'.png'),dpi=190,facecolor='white');plt.close(fig)
    names=['01_Price_Confluence','02_Combined_Time_Confluence','03_Regression_Fibonacci']
    fig=plt.figure(figsize=(19,12));ax=fig.add_axes([.06,.22,.66,.65]);base(ax);pricezones(ax)
    header(fig,'PRICE CONFLUENCE',f'RET / EXT / APP | tolerance {a.zone_tolerance:.2%} | {mode} | linear price scale')
    fig.text(.95,.14,fa('پیوت‌های منتخب: ')+ '  |  '.join(f'{k}: {r.price:,.0f}' for k,r in p.iterrows()),ha='right',fontproperties=fp,fontsize=12,color=NAVY)
    fig.text(.95,.10,fa(f'سقف مرجع F: {F:,.0f} | ردیف ناسازگار: {bad.sum()} | شکست نیازمند تأیید قیمت است'),ha='right',fontproperties=fp,fontsize=12,color='#555');save(fig,names[0])
    for name in names[1:2]:
        selected=[]
        for method in ['TCR','ATP']:
            rows=[dict(r,window=i+1) for i,g in enumerate(windows) for r in g if r['method']==method]
            if not rows:rows=[dict(r,window=0) for r in future[future.method==method].head(8).to_dict('records')]
            selected.extend(rows)
        selected.sort(key=lambda r:(r['date'],r['method'],r['anchors'],r['ratio']))
        pd.DataFrame(selected).to_csv(out/'combined_time_display.csv',index=False)
        fig=plt.figure(figsize=(19,max(17,11+len(selected)*.64)));ax=fig.add_axes([.075,.55,.66,.32]);base(ax);shade(ax);pricezones(ax);plt.setp(ax.get_xticklabels(),visible=False)
        at=fig.add_axes([.075,.22,.66,.29],sharex=ax);at.set_ylim(-.8,max(1,len(selected))-.1);at.set_yticks([]);at.spines[['left','right','top']].set_visible(False)
        for w in winrows:at.axvspan(float(xpos(w['start']))-.5,float(xpos(w['end']))+.5,color=RED,alpha=.14)
        for i,r in enumerate(selected):
            method=r['method']
            y=len(selected)-1-i;x,z=r['anchors'][:2];origin=r['anchors'][-1] if method=='ATP' else x
            xa,xb,xc,xt=[float(xpos(t)) for t in [dt(x),dt(z),dt(origin),r['date']]]
            at.plot([xa,xb],[y+.18,y+.18],color='#999');at.vlines([xa,xb],y+.08,y+.28,color='#999')
            at.annotate('',xy=(xt,y-.1),xytext=(xc,y-.1),arrowprops=dict(arrowstyle='->',color=NAVY,lw=2));at.vlines(xt,y-.25,y+.12,color=RED,lw=3)
            at.text(-.018,y,r['anchors'],transform=at.get_yaxis_transform(),ha='right',color=NAVY)
            at.text(1.31,y,f'{r["method"]} | {r["anchors"]} | {r["ratio"]:.3f} | W{r["window"]}\n{r["jalali"]}',transform=at.get_yaxis_transform(),ha='right',fontsize=18,weight='bold',color=RED,va='center')
        if not selected:at.text(.98,.5,fa('در افق انتخابی تصویر زمانی آینده یافت نشد'),fontproperties=fp,transform=at.transAxes,ha='right')
        ticks(at);header(fig,'COMBINED TIME PROJECTIONS','TCR: tA + r × (tB − tA) | ATP: tC + r × (tB − tA)')
        for i,w in enumerate(winrows):fig.text(.95-i*.235,.14,fa(f'پنجره {w["window"]} | {w["constructions"]} ساختار')+f'\n{jal(w["start"])} - {jal(w["end"])}',ha='right',fontproperties=fp,color=RED,fontsize=14)
        fig.text(.95,.09,fa('حداکثر پهنای پنجره: چهار روز تقویمی | ساختارها شواهد احتمالاتی مستقل نیستند'),ha='right',fontproperties=fp,fontsize=12,color='#555');save(fig,name)
    # Regression was fitted once on the entire displayed historical interval.
    fig=plt.figure(figsize=(19,12));ax=fig.add_axes([.06,.22,.66,.65]);base(ax);pricezones(ax);shade(ax)
    points=np.array([q.index,fit]).T.reshape(-1,1,2);lc=LineCollection(np.concatenate([points[:-1],points[1:]],axis=1),cmap='plasma',linewidth=3.8,zorder=7);lc.set_array(xx[:-1]);ax.add_collection(lc)
    # The same OHLC envelope is already drawn by base().
    header(fig,'REGRESSION + FIBONACCI','Colored OLS on observed closes from C | price confluence + calendar windows')
    fig.text(.95,.14,fa(f'رگرسیون: {len(q)} مشاهده | شیب: {coef[0]:,.2f} | ضریب تعیین: {r2:.4f} | آخرین برازش: {fit[-1]:,.0f}'),ha='right',fontproperties=fp,color=NAVY)
    fig.text(.95,.10,fa('مرزهای کانال از بیشترین فاصله سقف و کف واقعی تا رگرسیون؛ نه فاصله اطمینان و نه پیش‌بینی'),ha='right',fontproperties=fp,fontsize=12,color='#555');save(fig,names[2])
    # OOXML RTL at section, paragraph and run levels, with RTL default styles.
    doc=Document();sec=doc.sections[0];sec.page_width=Cm(29.7);sec.page_height=Cm(42);sec.top_margin=Cm(2);sec.bottom_margin=Cm(1.6);sec.left_margin=sec.right_margin=Cm(1.8)
    el=OxmlElement('w:bidi');sec._sectPr.append(el)
    for sty in ['Normal','Header']:
        st=doc.styles[sty];st.font.name='Vazir';st.font.size=Pt(12);st.element.get_or_add_rPr().rFonts.set(qn('w:cs'),'Vazir');st.element.get_or_add_pPr().append(OxmlElement('w:bidi'))
    def rtl(p):
        p.alignment=2
        ppr=p._p.get_or_add_pPr();bidi=OxmlElement('w:bidi');bidi.set(qn('w:val'),'1');ppr.append(bidi)
        p.paragraph_format.left_indent=Cm(0);p.paragraph_format.right_indent=Cm(0)
        p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.space_after=Pt(8)
        for r in p.runs:
            r.font.name='Vazir';r.font.size=Pt(14);rp=r._r.get_or_add_rPr();rt=OxmlElement('w:rtl');rt.set(qn('w:val'),'1');rp.append(rt);rp.rFonts.set(qn('w:cs'),'Vazir')
            sz=OxmlElement('w:szCs');sz.set(qn('w:val'),'28');rp.append(sz)
    h=sec.header.paragraphs[0];h.add_run(f'{display_symbol} | تحلیل فیبوناچی قیمت و زمان | علی جاذبی');rtl(h)
    def para(s,bold=False):
        s=s.translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
        p=doc.add_paragraph();p.add_run('\u200f'+s).bold=bold;rtl(p)
    methodtext=(f'پیوت‌ها به‌صورت خودکار با زیگزاگ قیمت بسته‌شدن و آستانه برگشت {a.reversal*100:g}٪ انتخاب شده‌اند؛ آخرین دنباله تأییدشده کف–سقف تا G استفاده شده و نقطه انتهایی تأییدنشده کنار گذاشته شده است.' if not a.pivots else 'پیوت‌ها از فایل دستی کاربر دریافت شده‌اند.')
    common=f'نماد منبع: {source_ticker} ({display_symbol}). بازه نمایش: {jal(q.date.iloc[0])} تا {jal(last)}؛ {len(q)} مشاهده. منبع صرفاً فایل {Path(a.input).name} است. آخرین تاریخ {jal(last)}، آخرین بسته‌شدن {close:,.0f}. تعداد {bad.sum()} ردیف OHLC ناسازگار فقط به‌صورت نقطه بسته‌شدن نمایش یافته‌اند. فاصله تاریخ‌های فاقد داده در نمایش حذف شده، اما هیچ داده یا قیمت اصلاحی ساخته نشده است.'
    texts=[[
        methodtext,price_text,
        f'ناحیه‌ها فقط با حداقل دو خانواده محاسباتی و پهنای حداکثر {a.zone_tolerance:.2%} تشکیل شده‌اند؛ سه ناحیه نزدیک‌تر به آخرین قیمت نمایش داده می‌شود. تعداد سطوح به معنی احتمال موفقیت نیست. سقف مرجع F برابر {F:,.0f} است؛ '+('قیمت فعلی بالاتر از آن قرار دارد، اما پایداری شکست هنوز نیازمند پایش است.' if close>F else 'فعال‌شدن سناریوی ادامه صعود به عبور و تثبیت بالای آن نیاز دارد.'),
        'میانگین‌ها روی ۱۰۰ و ۲۰۰ ردیف موجود محاسبه می‌شوند، نه روز تقویمی. در تمام نمودارها یک کانال رگرسیون مشترک رسم شده است؛ مرز بالا برابر بیشترین فاصله سقف‌ها از خط برازش و مرز پایین برابر کمترین فاصله کف‌ها از آن است. تمام کندل‌های معتبر بازه نمایش در این کانال قرار دارند؛ کانال به آینده تعمیم داده نشده است.'
    ],[
        'در روش دو نقطه‌ای، فاصله واقعی تقویمی بین دو پیوت در ضریب ضرب شده و از پیوت آغازین به جلو منتقل می‌شود. ردیف‌های پایین نمودار مبدأ، نسبت و تاریخ نهایی هر ساختار را نشان می‌دهند.',timing,
        'سایه‌های زمانی از مجموعه دو روش به‌دست می‌آیند. بازه‌ها حداکثر چهار روز تقویمی دارند و ممکن است شامل روز بدون معامله باشند. هیچ جهت صعود یا نزول از این تاریخ‌ها استنتاج نمی‌شود.'
    ],[
        'در روش سه نقطه‌ای، فاصله واقعی تقویمی دو پیوت اول، پس از ضرب در نسبت، از پیوت سوم منتقل می‌شود. خانواده‌های انتخابی ABC و CDE و EFG ثابت و قابل بازتولید هستند.',timing,
        'محور تاریخی بر حسب مشاهدات موجود فشرده است؛ فاصله‌های آینده صرفاً با میانه فاصله تاریخ‌های گذشته نمایش داده می‌شوند، نه تقویم پیش‌بینی‌شده معاملات. جدول شمارش کندل جداست و به تاریخ آینده تبدیل نشده است.'
    ],[
        f'رگرسیون از ابتدای بازه نمایش تا آخرین ردیف بر {len(q)} مشاهده برازش شده است. شیب {coef[0]:,.2f} واحد به‌ازای مشاهده و ضریب تعیین {r2:.4f} است. مقدار پایانی برازش {fit[-1]:,.0f} و فاصله آخرین قیمت از آن {close-fit[-1]:,.0f} واحد است.',
        f'انحراف استاندارد باقیمانده {sigma:,.0f} واحد است، اما عرض کانال از آن محاسبه نمی‌شود. فاصله مرز بالا {upper:,.0f} و فاصله مرز پایین {abs(lower):,.0f} واحد از خط برازش است؛ این مرزها از سقف و کف واقعی کندل‌ها استخراج شده‌اند. پوشش کامل گذشته نتیجه تعریف کانال است، نه تضمین آینده؛ این کانال فاصله اطمینان یا پیش‌بینی نیست.',price_text,timing
    ]]
    extra_text='سطوح تکمیلی فیبوناچی قیمت (خط‌چین، بدون ادعای هم‌پوشانی): '+ '؛ '.join(f'{r["family"]} با نسبت {r["ratio"]:.3f}: {r["price"]:,.0f}' for r in extra_levels)
    for parts in texts:
        parts.append(extra_text)
        parts.append('ATP و TCR برآورد زمانی‌اند و هدف قیمت نیستند. خطوط عمودی ضخیم پنجره‌های زمانی و خطوط افقی ضخیم هم‌پوشانی قیمت را نشان می‌دهند؛ سایر اهداف و حمایت‌های بالقوه با خط‌چین مشخص‌اند. رنگ‌بندی رگرسیون و اصول نسخه قبل حفظ شده است.')
    texts=[texts[0],list(dict.fromkeys(texts[1]+texts[2])),texts[3]]
    titles=['۲. هم‌پوشانی فیبوناچی قیمت','۳. فیبوناچی زمانی دو و سه نقطه‌ای',f'۱. رگرسیون رنگی و فیبوناچی — {display_symbol}']
    for i,k in enumerate([2,0,1]):
        name,title,parts=names[k],titles[k],texts[k]
        if i:doc.add_page_break()
        para(title,True);pp=doc.add_paragraph();pp.alignment=2;pp._p.get_or_add_pPr().append(OxmlElement('w:bidi'));pp.add_run().add_picture(str(out/(name+'.png')),width=Cm(26))
        for text in parts:para(text)
        para(common)
        para('انتخاب پیوت و نسبت‌ها بر نتیجه اثر دارد. این نسخه ادعای تأیید الیوت یا الگوی هارمونیک ندارد؛ خروجی توصیفی است و توصیه معامله نیست.')
    for pp in doc.paragraphs:
        if not pp.text:rtl(pp)
    word=out/f'{symbol}_Ali_Jazebi_Report.docx';doc.save(word)
    from fix_rtl import fix_document
    fix_document(word, word)
    metrics=dict(source_rows=source_rows,analysis_cutoff=str(cutoff.date()),source_ticker=source_ticker,display_symbol=display_symbol,history_days_requested=a.history_days,source_start=source_start,display_start=str(q.date.iloc[0].date()),display_days=int((last-q.date.iloc[0]).days),symbol=symbol,last_date=str(last.date()),last_close=float(close),rows=len(d),bad_ohlc=int(bad.sum()),pivot_mode=mode,reversal=a.reversal,regression_start=str(q.date.iloc[0].date()),channel_upper_offset=upper,channel_lower_offset=lower,channel_covers_all_displayed=True,regression_n=len(q),slope=float(coef[0]),r_squared=float(r2),last_fit=float(fit[-1]),residual_s=float(sigma))
    (out/'metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False),encoding='utf-8')
    with zipfile.ZipFile(out/f'{symbol}_Four_Outputs.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in [out/(n+'.png') for n in names]+[word]:z.write(f,f.name)
    print(json.dumps(metrics,ensure_ascii=False,indent=2));print('Output:',out.resolve())
if __name__=='__main__':main()
