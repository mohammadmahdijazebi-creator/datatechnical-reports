from pathlib import Path
import sys,numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter,NullFormatter,FixedLocator
from bidi.algorithm import get_display
import arabic_reshaper
sat=Path(__file__).resolve().parent/'Ichimoku_SAT_v4_Circular'/'sat';sys.path.insert(0,str(sat))
from cash_algorithms import zigzag,find_waves
fa=lambda s:get_display(arabic_reshaper.reshape(s));font=FontProperties(fname=str(sat/'fonts/Vazir.ttf'));fmt=FuncFormatter(lambda v,_:f'{v:,.0f}');bg='#edfafa';navy='#19355a';teal='#24847c'
def style(ax):
    ax.set_facecolor(bg);ax.set_yscale('log');ax.grid(alpha=.13);ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=8);ax.yaxis.set_major_formatter(fmt);ax.yaxis.set_minor_formatter(NullFormatter())
def render(out,name,s):
    df=pd.read_csv(out/f'{name}_SAT_06_CashData.csv');p=df.price.to_numpy();x=df.idx.to_numpy();assert np.array_equal(x,np.arange(len(p)));w=find_waves(p,zigzag(p,25))
    if w is None:
        fig,ax=plt.subplots(figsize=(17,11),facecolor=bg);style(ax);ax.plot(x,p,color=navy,lw=1.15);ticks=np.unique(np.linspace(0,len(x)-1,9,dtype=int));ax.set_xticks(ticks,[df.date[i][:7] for i in ticks]);ax.set_title(fa(name+' | تاریخچهٔ کش‌دیتا؛ الگوی موجی تأیید نشد و هدف موج ۵ رسم نشده است.'),fontproperties=font,fontsize=20);fig.savefig(out/f'26_{s}_Cash_Long_Term.png',dpi=175);plt.close(fig);return False
    a,b,c,d=w;n=len(p);mid=p[d]-.382*(p[d]-p[c]);target=np.array([mid+.618*(p[d]-p[a]),mid+p[d]-p[a]])
    fig=plt.figure(figsize=(17,11),facecolor=bg);gs=fig.add_gridspec(2,4,height_ratios=[2.05,1],left=.06,right=.98,bottom=.14,top=.9,hspace=.34,wspace=.34);ax=fig.add_subplot(gs[0,:]);style(ax);ax.plot(x,p,color=navy,lw=1.15);ax.text(.4,.55,'Ali Jazebi',transform=ax.transAxes,fontsize=53,color='#46746e',alpha=.15,rotation=12,ha='center');ax.fill_between([n+25,n+160],*[np.repeat(y,2) for y in target],color='#94c9b4',alpha=.5);ax.annotate('',xy=(n+88,target[0]),xytext=(n-1,p[-1]),arrowprops=dict(arrowstyle='->',color='#c32531',lw=.95));ax.text(n+160,target[1]*1.1,f'{target[0]:,.0f} – {target[1]:,.0f}',ha='right',fontsize=10);ax.set_xlim(0,n+175);ax.set_ylim(p.min()*.8,target[1]*1.55);ticks=np.linspace(0,n-1,9,dtype=int);ax.set_xticks(ticks,[df.date[i][:7] for i in ticks]);ax.set_title(fa(name+' | مسیر بلندمدت کش‌دیتا و هدف مشروط موج ۵ - علی جاذبی'),fontproperties=font,fontsize=22,pad=16)
    for i,t in enumerate(w):
        ax.scatter(t,p[t],s=19,color='#9e3e48');ax.annotate(f'({i})  {p[t]:,.0f}',(t,p[t]),xytext=(-3,12 if i%2 else -17),textcoords='offset points',ha='right',fontsize=10,color='#843946')
    for k,(l,r) in enumerate(zip(w,w[1:]+[n-1])):
        v=fig.add_subplot(gs[1,k]);style(v);xx=x[l:r+1];yy=p[l:r+1];v.plot(xx,yy,color=navy,lw=1.2);pv=[l+i for i in zigzag(yy,12)];bounds=sorted(set([l,r]+pv));
        for u,t in zip(bounds,bounds[1:]):
            z=x[u:t+1];logp=np.log(p[z]);line=np.linspace(logp[0],logp[-1],len(z));res=logp-line;lo=np.exp(line+res.min()-.006);hi=np.exp(line+res.max()+.006);assert ((lo<=p[z])&(p[z]<=hi)).all()
            for plot in (v,ax):
                plot.fill_between(z,lo,hi,color=teal,alpha=.09);plot.plot(z,lo,color=teal,lw=.7);plot.plot(z,hi,color=teal,lw=.7)
        for j,t in enumerate(pv):
            lab='('+str(k)+')' if j==0 else chr(64+j)+('*' if k==3 and j==len(pv)-1 else '');high=(p[t]>p[pv[j-1]]) if j else (len(pv)>1 and p[t]>p[pv[1]]);v.scatter(t,p[t],color='#973e47',s=11);v.annotate(lab,(t,p[t]),xytext=(0,9 if high else -14),textcoords='offset points',ha='center',color='#883c47',fontsize=10,weight='bold')
        v.set_xlim(l-(r-l)*.06,r+(r-l)*.06);v.set_ylim(yy.min()*.83,yy.max()*1.22);v.yaxis.set_major_locator(FixedLocator(np.geomspace(yy.min(),yy.max(),3)));v.set_xticks([l,r],[df.date[l],df.date[r]]);v.set_title(fa(['موج ۱','موج ۲','موج ۳','پس از موج ۳ | باز'][k]),fontproperties=font,fontsize=14)
    fig.text(.98,.077,fa('اعداد: شمارش اصلی  |  حروف: پیوت‌های داخلی با آستانهٔ ۱۲٪  |  ستاره: پیوت انتهایی موقت  |  کانال‌ها پوش هندسی نقاط ثبت‌شده‌اند.'),ha='right',fontproperties=font,fontsize=12);fig.text(.98,.041,fa(f'هدف با فرض پایان موج ۴ در {mid:,.0f}؛ پایان موج ۴ تأیید نشده است. فاصلهٔ افقی ترتیب نقاط است و فلش زمان تحقق را نشان نمی‌دهد.'),ha='right',fontproperties=font,fontsize=12);fig.savefig(out/f'26_{s}_Cash_Long_Term.png',dpi=175);plt.close(fig)
if __name__=='__main__':render(Path(__file__).resolve().parent.parent/'Outputs')
