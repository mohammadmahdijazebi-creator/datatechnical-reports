import numpy as np
from matplotlib.text import Annotation
from matplotlib.ticker import FixedLocator

def expand(fig,u,v,text,r,m,dates,l,h,c,fmt,note,label,latin):
    # Add physical page height below the existing upper chart (no rescaling of it).
    fig.set_size_inches(17,24); u.set_position([.07,(11+13*.555)/24,.69,13*.29/24]);v.set_position([.083,.085,.876,.55]);
    for t in list(fig.texts):
        x,y=t.get_position()
        if y>=.499:t.set_position((x,(11+13*y)/24))
        else:t.remove()
    text(.95,.692,label+' | موج‌های اصلی و مسیر مشروط قیمت - علی جاذبی',25);fig.text(.07,.692,latin+'  /  D1',fontsize=18,color='#007d73',weight='bold');text(.96,.664,'محور قیمت لگاریتمی است. برچسب هر نقطه: شمارهٔ موج، قیمت پایان موج و درصد تغییر از ابتدای همان موج.',13)
    text(.96,.050,'خط پیوسته: حرکت ثبت‌شده   |   خط‌چین سبز و علامت سؤال: موج احتمالی   |   ناحیهٔ سبز: تطابق فیبوناچی   |   خط قهوه‌ای: کانال',12)
    text(.96,.029,'خط قرمز: ابطال مسیر در '+fmt(r['invalidation'])+'   |   فاصلهٔ افقی هدف‌ها زمان‌بندی نیست.',12)
    if note:text(.96,.009,note,10,'#b65554')
    anns=[t for t in list(v.texts) if isinstance(t,Annotation)];left,right=v.get_xlim();start=max(0,int(left));targets=[t['target'] for t in r['targets']];lo=np.log(min([min(l[start:]),r['invalidation'],*targets]));hi=np.log(max([max(h[start:]),r['invalidation'],*targets]));pad=.095*(hi-lo);v.set_ylim(np.exp(lo-pad),np.exp(hi+pad));v.yaxis.set_major_locator(FixedLocator(np.exp(np.linspace(lo,hi,8))));v.tick_params(labelsize=11);v.grid(axis='x',alpha=.07); prev=None; labels=[]; occupied=[]; fig.canvas.draw(); renderer=fig.canvas.get_renderer();axbox=v.get_window_extent(renderer)
    for a in anns:
        tag=a.get_text();x,y=a.xy;above=a.get_position()[1]>0;a.remove(); val=None if prev is None else 100*(y/prev-1);prev=y;future='?' in tag;ink='#006b61' if future else '#1c3d59'; face='#ebf9f5' if future else '#ffffff';label=tag+'  |  '+fmt(y)+'\n'+('BASE' if val is None else f'{val:+.1f}%');v.plot(x,y,'o',color=ink,ms=4,zorder=7);an=v.annotate(label,(x,y),xytext=(0,0),textcoords='offset points',ha='center',fontsize=11.5,weight='bold',color=ink,zorder=9,bbox=dict(boxstyle='round,pad=.27',fc=face,ec=ink,lw=.65),arrowprops=dict(arrowstyle='-',color=ink,lw=.85,shrinkA=2,shrinkB=2));sg=1 if above else -1
        for direction in (sg,-sg):
            ok=False
            for lift in (13,42,74):
                for dx in (0,35,-35,65,-65):
                    an.set_va('bottom' if direction>0 else 'top');an.set_position((dx,direction*lift));an.update_positions(renderer);an.update_bbox_position_size(renderer);bb=an.get_bbox_patch().get_window_extent(renderer).expanded(1.04,1.12)
                    if axbox.contains(*bb.min) and axbox.contains(*bb.max) and not any(bb.overlaps(b) for b in occupied):ok=True;break
                if ok:break
            if ok:break
        occupied.append(bb);labels.append(dict(tag=tag,price=y,wave_change_pct=val,conditional=future))
    r['point_labels']=labels
