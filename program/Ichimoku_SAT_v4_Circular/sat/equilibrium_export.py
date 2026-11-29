from pathlib import Path
import csv,json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge
from matplotlib.font_manager import FontProperties
import arabic_reshaper
from bidi.algorithm import get_display
f=FontProperties(fname=str(Path(__file__).resolve().parent/'fonts'/'Vazir.ttf'))
def fa(s):return get_display(arabic_reshaper.reshape(s))
def txt(ax,x,y,s,**kw):ax.text(x,y,fa(s),fontproperties=f,**kw)
qs=np.array([0,.1,.3,.5,.7,.9,1]);names=['خیلی ارزان','ارزان','زیر میانه','بالای میانه','گران','خیلی گران'];colors=['#00a85c','#34b74b','#a9dda0','#ffc6bd','#f87570','#ed2333']

def export_equilibrium(df,ticker,target):
 from combined_export import parse_date
 target=Path(target)
 symbol=title=str(ticker)
 rows=[(pd.Timestamp(parse_date(date)),float(value)) for date,value in zip(df.index,df['Adj Close'])]
 if not rows:raise ValueError('تاریخچه خالی است')
 image_path=target.with_name(target.stem+'_07_Equilibrium.png')
 d=pd.DataFrame(rows,columns=['date','close']).sort_values('date').reset_index(drop=True)
 if d.date.duplicated().any() or not np.isfinite(d.close).all() or not d.close.gt(0).all():
  raise ValueError('تاریخ تکراری یا قیمت نامعتبر است')
 for q in qs:d[f'q{int(q*100)}']=d.close.quantile(q)
 d['ratio_percent']=100*d.close/d.q50
 w=d;v=w.close.to_numpy();bounds=np.quantile(v,qs);price=v[-1]
 # Left-inclusive bins; the last bin includes its upper endpoint. Repeated boundaries go right.
 bins=np.searchsorted(bounds[1:-1],v,side='right');counts=np.bincount(bins,minlength=6);shares=counts/len(v)*100
 idx=int(np.searchsorted(bounds[1:-1],price,side='right'))
 rank=100*((v<price).sum()+.5*(v==price).sum())/len(v)
 # Percentile coordinate using value knots. Merge tied knots by their mean percentile.
 knots=pd.DataFrame({'price':bounds,'q':qs}).groupby('price').q.mean()
 position=float(np.interp(price,knots.index.to_numpy(),knots.to_numpy()))
 fig=plt.figure(figsize=(14,15),facecolor='#f3f6fb');gs=fig.add_gridspec(3,1,height_ratios=[1.5,1,.65],hspace=.43,top=.91,bottom=.18)
 fig.text(.5,.966,fa(f'{title} | تعادل آماری شش‌ناحیه‌ای'),ha='center',fontproperties=f,fontsize=24,color='#1d334b')
 fig.text(.5,.938,fa(f'مبنا: تمام {len(d):,} رکورد موجود در فایل | مدل مستقل قیمت‌محور'),ha='center',fontproperties=f,fontsize=13)
 a=fig.add_subplot(gs[0]);a.axis('off');a.set_aspect('equal');a.set_xlim(-1.65,1.65);a.set_ylim(-.62,1.65)
 # Each sector has equal visual width; within it interpolate its percentile interval.
 sectorpos=np.interp(position,qs,np.arange(7))
 for i,(label,c,share) in enumerate(zip(names,colors,shares)):
  a.add_patch(Wedge((0,0),1,180-(i+1)*30,180-i*30,width=.28,facecolor=c,edgecolor='white'))
  ang=np.deg2rad(165-30*i)
  txt(a,.85*np.cos(ang),.85*np.sin(ang),f'{share:.1f}٪',ha='center',va='center',fontsize=12,fontweight='bold')
  txt(a,1.48*np.cos(ang),1.48*np.sin(ang),label,ha='center',va='center',fontsize=10)
 for j,bound in enumerate(bounds):
  ang=np.deg2rad(180-30*j)
  a.plot([1.01*np.cos(ang),1.07*np.cos(ang)],[1.01*np.sin(ang),1.07*np.sin(ang)],color='#4d6176',lw=1)
  label=f'{bound:,.2f}'
  if j==3:label='میانه\n'+label
  txt(a,1.18*np.cos(ang),1.18*np.sin(ang),label,ha='center',va='center',fontsize=11,color='#1d334b')
 angle=np.pi*(1-sectorpos/6);a.plot([0,.7*np.cos(angle)],[0,.7*np.sin(angle)],color='#1d334b',lw=3);a.scatter(0,0,s=100,color='#1d334b')
 txt(a,0,-.15,f'قیمت: {price:,.0f} | وضعیت: {names[idx]} | رتبه تاریخی: {rank:.1f}٪',ha='center',fontsize=13)
 txt(a,0,-.32,f'میانه: {bounds[3]:,.2f} | نسبت قیمت به میانه: {price/bounds[3]*100:.1f}٪',ha='center',fontsize=12)
 txt(a,0,-.5,'عدد داخل هر رنگ = درصد رکوردهای کل تاریخچه فایل در آن محدوده قیمت',ha='center',fontsize=10,color='#4d6176')
 a=fig.add_subplot(gs[1]);a.set_facecolor('white')
 for i,c in enumerate(colors):a.fill_between(w.date,w[f'q{int(qs[i]*100)}'],w[f'q{int(qs[i+1]*100)}'],color=c,alpha=.28)
 a.plot(w.date,w.close,color='#2474cc',lw=2,label=fa('قیمت فایل'));a.plot(w.date,w.q50,color='#202a35',lw=1.6,label=fa('میانه کل تاریخچه'))
 a.legend(prop=f,loc='upper left');a.grid(alpha=.15);a.set_title(fa('کل تاریخچه قیمت و شش محدوده ثابت؛ مرزها بر اساس تمام فایل، نه اطلاعات در دسترس هر روز'),fontproperties=f,fontsize=12)
 a=fig.add_subplot(gs[2]);a.set_facecolor('white');a.plot(w.date,w.ratio_percent,color='#2474cc',lw=1.8);a.axhline(100,color='gray',ls='--');a.grid(alpha=.15);a.set_title(fa('نسبت قیمت به میانه، به درصد | خط ۱۰۰ = برابری با میانه'),fontproperties=f,fontsize=12)
 boundary=' | '.join(f'{int(q*100)}: {b:,.2f}' for q,b in zip(qs,bounds))
 fig.text(.5,.145,fa('مرزهای کل تاریخچه - سطح آماری: قیمت'),ha='center',fontproperties=f,fontsize=11)
 fig.text(.5,.125,boundary,ha='center',fontsize=10)
 notes=[f'تاریخچه موجود: {w.date.iloc[0]:%Y/%m/%d} تا {w.date.iloc[-1]:%Y/%m/%d}؛ تاریخ‌ها میلادی و واحد قیمت همان فایل است.',
 'درصدها از شمارش واقعی رکوردهاست؛ با مرزبندی آماری معمولاً نزدیک ۱۰، ۲۰، ۲۰، ۲۰، ۲۰ و ۱۰ درصد می‌شود.',
 'قیمت مساوی مرز به ناحیه سمت راست می‌رود؛ انتهای ۱۰۰ نیز شمرده می‌شود. رتبه تاریخی برای تساوی از نیم‌وزن استفاده می‌کند.',
 'ارزان و گران فقط نسبت به کل تاریخچه فایل است، نه ارزش بنیادی یا سیگنال معامله. داده زنده و وضعیت تعدیل تأیید نشده است.',
 'عرض شش بخش برای خوانایی برابر است؛ عقربه بر اساس مرزهای آماری نگاشت می‌شود، نه فاصله خطی قیمت‌ها.']
 for i,s in enumerate(notes):fig.text(.5,.102-i*.019,fa(s),ha='center',fontproperties=f,fontsize=9)
 fig.savefig(image_path,dpi=160);plt.close(fig)
 d.to_csv(target.with_name(target.stem+'_07_Equilibrium_history.csv'),index=False,encoding='utf-8-sig')
 pd.DataFrame({'zone':names,'percentile_from':qs[:-1]*100,'percentile_to':qs[1:]*100,'price_from':bounds[:-1],'price_to':bounds[1:],'records':counts,'historical_percent':shares}).to_csv(target.with_name(target.stem+'_07_Equilibrium_zones.csv'),index=False,encoding='utf-8-sig')
 result={'records':len(d),'start_date':str(w.date.iloc[0].date()),'boundary_mode':'full_history_static_descriptive_not_backtest','price':price,'median':bounds[3],'zone':names[idx],'rank_percent':rank,'boundaries':bounds.tolist(),'shares':shares.tolist(),'date':str(w.date.iloc[-1].date())}

 target.with_name(target.stem+'_07_Equilibrium_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 return image_path
