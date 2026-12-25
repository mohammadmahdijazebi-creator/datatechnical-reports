"""Daily, conditional channel illustration; no forward candles are generated."""
from datetime import date, timedelta
from pathlib import Path
import io
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Polygon
from matplotlib.ticker import FuncFormatter, NullFormatter, FixedLocator, NullLocator
import numpy as np
import jdatetime
from adaptive_waves import swings, names, fa

FILE = '29_Channel_EFG.png'
ROOT = Path(__file__).resolve().parent
# Prior manual scenarios: reuse only with matching anchors and unbroken levels.
REFERENCES = {
    'اهرم': (('2026-07-19','2026-10-13','2026-10-24'), (36906,80356,66031),134721),
    'شاخص کل': (('2026-07-19','2026-09-16','2026-11-21'), (4731893.76,7648388.67,8228538.07),13000000),
}
DIGITS=str.maketrans('0123456789,','۰۱۲۳۴۵۶۷۸۹٬')
def jal(day):
    return jdatetime.date.fromgregorian(date=day).strftime('%Y/%m/%d').translate(DIGITS)

def scenario(label, dates, h, l, c):
    n=len(c)-1
    if n<89:return None
    def candidate(b,k,d,goal=None,strict=False):
        if not 0<=b<k<d<n:return None
        slope=math.log(l[d]/l[b])/(d-b)
        if slope<=0 or min(l[d+1:],default=l[d])<l[d]:return
        width=math.log(h[k]/l[b])-slope*(k-b)
        if width<=0 or slope*(n-d)>5:return
        # Test the moving boundaries, not just the horizontal D price.
        residual=np.log(c[b:]/l[b])-slope*np.arange(n-b+1)
        outside=np.maximum(-residual,residual-width)
        if strict:
            if outside.max()>1e-8:return
        else:
            breach=outside>math.log(1.01)
            if outside.max()>math.log(1.03) or np.any(breach[1:] & breach[:-1]):return
        def support(x):return l[d]*math.exp(slope*(x-d))
        def ceil(x):return support(x)*math.exp(width)
        floor=support  # Lower boundary through the observed B and D lows.
        if c[-1]<support(n) or (goal is None and c[-1]>ceil(n)):return
        e=n+20 if goal is None else k+math.log(goal/h[k])/slope
        if not n+3<e<=n+100 or (goal and max(h[d+1:],default=0)>=goal):return
        f,g=e+20,e+40
        if slope*(g-d)>5:return
        if floor(f)>=ceil(e):return
        return b,k,d,floor,ceil,[(e,ceil(e)),(f,floor(f)),(g,ceil(g))]
    if label in REFERENCES:
        ds,prices,t=REFERENCES[label]
        if all(day in dates for day in ds):
            b,k,d=map(dates.index,ds)
            if np.allclose([l[b],h[k],l[d]],prices,rtol=.0001):
                prior=candidate(b,k,d,t)
                if prior is not None:return prior
    pct=np.clip(np.median((h-l)/c)*6,.08,.30)
    turns=swings(h,l,pct)
    if turns and turns[-1][2]==1:turns=turns[:-1]
    if len(turns)>=3:
        b,k,d=[p[0] for p in turns[-3:]]
        primary=candidate(b,k,d)
        if primary is not None:return primary
    # Refit only after the original setup fails. Use confirmed reversals
    # at several scales, most recent D first. C must touch the upper rail.
    lows=set();highs=set()
    for level in (pct,max(.06,pct/2),.08,.12,.18,.24):
        for i,_,side in swings(h,l,level):
            if n-i<=325:(lows if side<0 else highs).add(i)
    ordered=sorted(lows,reverse=True)
    for d in ordered:
        if n-d>100:break
        if min(l[d:])<l[d]:continue
        for b in ordered:
            if d-b<20 or l[b]>=l[d]:continue
            slope=math.log(l[d]/l[b])/(d-b)
            k=b+int(np.argmax(np.log(h[b:d+1])-slope*np.arange(d-b+1)))
            if k not in highs or min(k-b,d-k)<3 or h[k]<=l[d]:continue
            fit=candidate(b,k,d,strict=True)
            if fit is not None:return fit
    # Preserve every successful legacy fit. Search a longer history only
    # after failure, keeping the same channel geometry and close checks.
    for level in (pct,max(.06,pct/2),.08,.12,.18,.24,.05,.04,.03,.02):
        for i,_,side in swings(h,l,level):
            if n-i<=500:(lows if side<0 else highs).add(i)
    ordered=sorted(lows,reverse=True)
    best=None
    for d in ordered:
        if n-d>150:break
        if min(l[d:])<l[d]:continue
        for b in ordered:
            if d-b<20 or l[b]>=l[d]:continue
            slope=math.log(l[d]/l[b])/(d-b)
            k=b+int(np.argmax(np.log(h[b:d+1])-slope*np.arange(d-b+1)))
            if k not in highs or min(k-b,d-k)<3 or h[k]<=l[d]:continue
            fit=candidate(b,k,d)
            if fit is None:continue
            r=np.log(c[b:]/l[b])-slope*np.arange(n-b+1)
            width=math.log(h[k]/l[b])-slope*(k-b)
            error=float(np.maximum(-r,r-width).max())
            if error<=1e-8:return fit
            if best is None or error<best[0]:best=(error,fit)
    return best[1] if best else None


def render(rows,symbol,out):
    for name in ('BZAR.TTF','BZARBOLD.TTF'):font_manager.fontManager.addfont(str(ROOT/name))
    zar=['B Zar','DejaVu Sans'];label=names.get(symbol,symbol); dates=[str(r[0])[:10] for r in rows]
    h,l,c=np.asarray([[float(v) for v in r[3:6]] for r in rows]).T
    valid=np.isfinite([h,l,c]).all() and np.min([h,l,c])>0
    result=scenario(label,dates,h,l,c) if valid else None
    n=len(c)-1;day=date.fromisoformat(dates[-1]);fig,ax=plt.subplots(figsize=(14.5,10.4));fig.subplots_adjust(left=.075,right=.975,bottom=.264,top=.914)
    def text(y,s,size=19,bold=False):fig.text(.95,y,fa(s),ha='right',fontfamily=zar,fontsize=size,weight='bold' if bold else 'normal',color='#21434d')
    try:
        ax.annotate(fa(label),xy=(n,.986),xycoords=ax.get_xaxis_transform(),xytext=(-6,-2),textcoords='offset points',ha='right',va='top',fontfamily=zar,fontsize=29,weight='bold',color='#21434d');ax.set_facecolor('#f4faf9');ax.grid(axis='y',alpha=.16)
        if valid:ax.set_yscale('log')
        start=max(0,n-120) if not result else max(0,result[0]-24)
        anchors={'اهرم':'2026-05-20','شاخص کل':'2026-02-22'}
        ref=result and label in REFERENCES and tuple(dates[i] for i in result[:3])==REFERENCES[label][0] and anchors[label] in dates
        if ref:start=max(0,dates.index(anchors[label])-3)
        pivot=min(start,max(0,n-325));start=0
        end_guess=math.ceil(result[-1][-1][0])+5 if result else n
        factor=min(1.,.15*(end_guess-pivot)/max(1,pivot))
        if factor<1:
            # Redistribute the pre-channel width: expose older sessions, compress the middle.
            join=min(n,max(pivot,dates.index(anchors[label]) if ref else start));mid=.48
            early=factor+(1-mid)*(join-pivot)/max(1,pivot) if pivot else factor
            xxk=np.array([0,pivot,join,n+max(150,end_guess-n+40)],dtype=float);yyk=np.array([0,pivot*early,pivot*early+(join-pivot)*mid,pivot*early+(join-pivot)*mid+n+max(150,end_guess-n+40)-join]);keep=np.r_[True,np.diff(xxk)>0];xxk,yyk=xxk[keep],yyk[keep]
            if label=='شاخص کل':
                lo,hi=[jdatetime.date(1404,m,d).togregorian().isoformat() for m,d in ((2,22),(10,30))];i=np.searchsorted(dates,lo);j=np.searchsorted(dates,hi,side='right')-1
                if 0<i<j<=n and (not result or j<result[0]):
                    knots=np.union1d(xxk,[i,j]);base=np.interp(knots,xxk,yyk);a,b=np.interp([i,j],xxk,yyk)
                    # Halve only this interval; assign the saved width to earlier history.
                    xxk,yyk=knots,base+.5*(b-a)*np.clip(np.minimum(base/a,(b-base)/(b-a)),0,1)
            def scale(v,a,b):return np.interp(v,a,b)+np.minimum(v-a[0],0)*(b[1]-b[0])/(a[1]-a[0])+np.maximum(v-a[-1],0)
            ax.set_xscale('function',functions=(lambda v:scale(v,xxk,yyk),lambda v:scale(v,yyk,xxk)))
        xs=np.arange(n+1)
        ax.vlines(xs,l[start:],h[start:],color='#8199ab',lw=.8);ax.plot(xs,c[start:],color='#193860',lw=1.6)

        ticks=sorted(set([0,pivot//2,pivot,(pivot+n)//2,n]))
        if pivot<40:ticks=np.unique(np.linspace(0,n,5,dtype=int))
        ax.set_xticks(ticks,[jal(date.fromisoformat(dates[t])) for t in ticks],fontfamily=zar,fontsize=14);ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:,.0f}'));ax.yaxis.set_minor_formatter(NullFormatter());ax.spines[['right','top']].set_visible(False)
        text(.143,'تحلیل '+label+' | '+jal(day),21,True)
        if result:
            b,k,d,floor,ceil,pts=result;end=math.ceil(pts[-1][0])+5;xx=np.arange(b,end+1);right=end+max(18,.06*(n-pivot));ax.axvspan(n,right,color='#fff6e5',zorder=-1);ax.set_xlim(start-2,right)
            # Keep channel geometry logarithmic while giving old, lower price levels less space.
            cutoff=floor(b)*.94
            def price_forward(v):
                t=np.log(np.maximum(v,1e-100)/cutoff);return np.maximum(t,0)+.18*np.minimum(t,0)
            def price_inverse(t):return cutoff*np.exp(np.clip(np.maximum(t,0)+np.minimum(t,0)/.18,-650,650))
            if valid:
                ax.set_yscale('function',functions=(price_forward,price_inverse));ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:,.0f}'))
            if ref:
                for tag,dt,series,dy in [('0',anchors[label],l,-18),('A','2026-07-08',h,10)]:
                    if dt in dates:
                        idx=dates.index(dt);ax.annotate(tag,(idx,series[idx]),xytext=(0,dy),textcoords='offset points',ha='center',weight='bold')
            if not ref or '2026-07-08' not in dates:
                # Label only the confirmed peak immediately preceding the selected B.
                pct=np.clip(np.median((h-l)/c)*6,.08,.30)
                for level in (pct,max(.06,pct/2),.08,.12,.18,.24,.05,.04,.03,.02):
                    turns=swings(h,l,level)
                    a=next((peak[0] for peak,low in zip(turns,turns[1:])
                            if peak[2]==1 and low[0]==b and low[2]==-1),None)
                    if a is not None:
                        ax.annotate('A',(a,h[a]),xytext=(0,7),textcoords='offset points',ha='center',weight='bold',color='#193860',fontsize=14,zorder=6)
                        break
            ax.fill_between(xx,[floor(x) for x in xx],[ceil(x) for x in xx],color='#34877c',alpha=.065,zorder=0)
            for fn in (floor,ceil):ax.plot(xx,[fn(x) for x in xx],color='#34877c',lw=1.4)
            for tag,x,y in [('B',b,l[b]),('C',k,h[k]),('D',d,l[d])]:ax.annotate(tag,(x,y),xytext=(0,7 if tag=='C' else -13),textcoords='offset points',ha='center',weight='bold',color='#193860',fontsize=14,zorder=6)
            sessions=[day];cal=day
            while len(sessions)<end-n+3:
                cal+=timedelta(days=1)
                if cal.weekday() not in (3,4):sessions.append(cal)
            a=(n,c[-1]);ax.margins(y=.17)
            for tag,(x,y) in zip('EFG',pts):
                ax.annotate('',(x,y),a,arrowprops=dict(arrowstyle='-|>',color='#cc6719',lw=2.4));a=(x,y);ax.annotate(f'{tag}  {y:,.0f}',a,xytext=(0,-16 if tag=='F' else 7),textcoords='offset points',ha='center',color='#924716',fontsize=13,weight='bold')
                ax.annotate('',xy=a,xytext=(x,0),textcoords=ax.get_xaxis_transform(),arrowprops=dict(arrowstyle='-',ls='--',lw=.6,color='#9b826f'));i=round(x)-n
                ax.text(x,-.046,fa(jal(sessions[i-3])+'\n'+jal(sessions[i+3])),transform=ax.get_xaxis_transform(),fontfamily=zar,fontsize=13,ha={'E':'right','F':'center','G':'left'}[tag],va='top')
            val=lambda v:f'{v:,.0f}'.translate(DIGITS)
            text(.102,'آخرین قیمت بسته‌شدن '+val(c[-1])+' است. در سناریوی صعود از کف D، برخورد E با سقف کانال در '+val(pts[0][1])+' ترسیم شده است.')
            text(.063,'پس از آن، مسیر ترسیم‌شده به کف کانال در '+val(pts[1][1])+' و سپس به سقف بعدی در '+val(pts[2][1])+' می‌رسد.')
            ends=[f'{tag} در {jal(sessions[round(x)-n])} نزدیک {val(y)}' for tag,(x,y) in zip('EFG',pts)]
            text(.025,'پایان احتمالی موج‌ها: '+'؛ '.join(ends)+'.',17)
        else:
            text(.102,'داده‌های فعلی شرایط ترسیم سناریوی صعودی سقف، کف و سقف بعدی را ندارند.')
            text(.063,'فقط مسیر ثبت‌شده نمایش داده شده است؛ هدف قیمتی یا بازهٔ زمانی پیشنهاد نمی‌شود.')
        if valid:
            low,high=float(min(l[start:])),float(max(h[start:]))
            if result: low=min(low,floor(b));high=max(high,ceil(end))
            pad=max(.035,math.log(high/low)*.048);lo,hi=low*math.exp(-pad),high*math.exp(pad if result else max(.15,math.log(high/low)*.14))
            ax.set_ylim(lo,hi);vals=(price_inverse(np.linspace(price_forward(low),price_forward(high),8)) if result else np.geomspace(low,high,7));steps=10**(np.floor(np.log10(vals))-1);ticks=np.unique(np.round(vals/steps)*steps);ax.yaxis.set_major_locator(FixedLocator([v for v in ticks if lo<v<hi]));ax.yaxis.set_minor_locator(NullLocator())
        icon=fig.add_axes([.025,.001,.021,.024]);icon.set(xlim=(0,1),ylim=(0,1),aspect='equal');icon.axis('off');icon.add_patch(Circle((.5,.5),.48,color='#269fd0'));icon.add_patch(Polygon([(.13,.50),(.83,.77),(.69,.23),(.46,.39),(.38,.32),(.38,.46),(.70,.67),(.31,.48)],color='white',lw=0));fig.text(.049,.013,'@CharsooyeBazarBourse',va='center',size=12,color='#206381');fig.savefig(out,dpi=200,metadata={'Layout':'channel-bd-v16'})
        from brand21 import efg
        efg(out,day,c[-1])
    finally:plt.close(fig)

def append_reports(out,symbol,image,stage,classic=None):
    from docx import Document
    from docx.shared import Cm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from PIL import Image
    from pdf_tools import convert
    docpath=out/(symbol+'_Integrated_Report.docx');doc=Document(docpath)
    # Existing reports mark the start of each new page on its first paragraph.
    next_page=next(p for p in doc.paragraphs[1:] if p.paragraph_format.page_break_before)
    p=next_page.insert_paragraph_before();p.paragraph_format.page_break_before=True
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(5)
    sec=doc.sections[0]
    with Image.open(image) as im: w,h=im.size
    width=min(Cm(18),sec.page_width-sec.left_margin-sec.right_margin,
              min(Cm(15.8),sec.page_height-sec.top_margin-sec.bottom_margin-Pt(12))*w/h)
    p.add_run().add_picture(str(image),width=round(width))
    if classic is not None:
        p=doc.add_paragraph();p.paragraph_format.page_break_before=True
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(symbol+' | الیوت کلاسیک و فیبوناچی لگاریتمی').bold=True
        p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        sec=doc.sections[-1]
        p.add_run().add_picture(str(classic),width=min(Cm(24),sec.page_width-sec.left_margin-sec.right_margin))
    ready=stage/docpath.name;doc.save(ready);pdf=convert(ready)
    ready.replace(docpath);pdf.replace(docpath.with_suffix('.pdf'))
