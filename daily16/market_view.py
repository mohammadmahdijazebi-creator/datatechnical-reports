from PIL import Image,ImageDraw,ImageFont
import numpy as np,pandas as pd,arabic_reshaper,re
from bidi.algorithm import get_display
from matplotlib import get_data_path
from matplotlib.ticker import MaxNLocator
from functools import lru_cache
from market_data import LABELS,minutes,jal,Path
ROOT=Path(__file__).parent
NAVY='#152f46'; INK='#34526b';GRID='#dee8f1';LIGHT='#eff6fc';GREEN='#009975';RED='#ef3156';WHITE='#ffffff'
COL={'60m':'#144c91','30m':'#00868a','15m':'#8946bb','5m':'#f88008','1D':'#a12047'}
def fmt(n):return f'{n:,.4f}'.rstrip('0').rstrip('.')
@lru_cache(None)
def font(size,fa):
    file=ROOT/'Vazir.ttf' if fa else Path(get_data_path())/'fonts/ttf/DejaVuSans-Bold.ttf'
    return ImageFont.truetype(str(file),size,layout_engine=ImageFont.Layout.BASIC)
def draw(path,symbol,fs,proj):
    im=Image.new('RGB',(4530,2340),'#e7eff6');g=ImageDraw.Draw(im)
    symbol={'AHROM':'اهرم','IRT1AHRM0001':'اهرم','KELID':'کلید','KALA':'کالا','TEPIX':'شاخص کل','SHASTA':'شستا','FEMELI':'فملی','FEOLAD':'فولاد'}.get(symbol.upper(),symbol)
    def text(x,y,s,col=INK,size=31,width=600,anchor='mm'):
        s=str(s);fa=bool(re.search('[\u0600-\u06ff]',s));s=get_display(arabic_reshaper.reshape(s)) if fa else s
        f=font(size,fa);w=f.getlength(s)
        if w>width:f=font(max(12,int(size*width/w)),fa)
        g.text((x,y),s,col,font=f,anchor=anchor)
    def dot(x,y,c,r=8):g.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=WHITE,width=2)
    fs={t:d.copy() for t,d in fs.items() if len(d)>=52}
    first=next(iter(fs));price=fs[first];end=price.end.iloc[-1];recent=end-pd.Timedelta(hours=48)
    if '1D' in fs and minutes(first)<1440:
        daily=fs['1D'];daily['end']=daily.stamp.dt.normalize().map(price.groupby(price.stamp.dt.normalize()).end.max()).fillna(daily.end)
    keys=[t for t in fs if len(fs[t])>=90];n=max(1,len(keys));proj={t:proj[t] for t in keys}
    left=4530-180-min(1640,300*n+80);right=left-40;X=right-60;A=205;ext=X-int((X-A)*.31);tw=(4330-left)/n
    colors={t:COL.get(t,['#25699d','#009972','#a354ae','#ca7234','#d7446c'][i%5]) for i,t in enumerate(fs)}
    g.rounded_rectangle((left,30,4500,2310),26,WHITE);g.rounded_rectangle((left,30,4500,176),26,NAVY);g.rectangle((left,120,4500,176),NAVY)
    text(4415,102,'خانه',WHITE,46)
    for j,t in enumerate(keys):
        x=left+(j+.5)*tw;text(x,102,LABELS.get(minutes(t),t),WHITE,46,tw-17)
        g.line((left+(j+1)*tw,55,left+(j+1)*tw,150),'#66839c',2)
    prev={t:fs[t].change.replace(0,np.nan).ffill().iloc[-1] for t in keys}
    from itertools import combinations
    def crosses(paths):
        for a,b in combinations(keys,2):
            x,u=paths[a];y,v=paths[b]
            if not len(x) or not len(y):continue
            z=np.union1d(x,y);z=z[(z>=max(x[0],y[0]))&(z<=min(x[-1],y[-1]))]
            w=np.interp(z,x,u);diff=w-np.interp(z,y,v);idx=np.flatnonzero(abs(diff)>1e-8)
            for i,j in zip(idx,idx[1:]):
                if diff[i]*diff[j]<0:
                    pos=z[i+1] if j>i+1 else z[i]+(z[j]-z[i])*diff[i]/(diff[i]-diff[j]);yield a,b,pos,np.interp(pos,z,w)
    future=list(crosses({t:(np.arange(26),proj[t]) for t in keys}));events=[]
    hits={(int(np.ceil(pos-1e-9)),t) for a,b,pos,_ in future for t in (a,b)}
    for h in range(26):
        y=176+82*h;g.rectangle((left,y,4500,y+82), '#dcecf7' if h==0 else LIGHT if h%2==0 else WHITE);text(4415,y+41,h,INK,36)
        for j,t in enumerate(keys):
            x=left+j*tw;v=proj[t][h];diff=v-proj[t][h-1] if h else fs[t].change.iloc[-1]
            if (h,t) in hits:g.rounded_rectangle((x+4,y+4,x+tw-4,y+78),12,'#fff09a','#eda600',3)
            if diff:prev[t]=diff
            c=GREEN if prev[t]>0 else RED if prev[t]<0 else '#8396a7'
            text(x+tw*.43,y+41,('+' if v>0 else '')+fmt(v),c,46,tw*.74);dot(x+tw*.86,y+41,c,min(16,tw*.065))
    pcol='#f27600';title='قیمت بسته‌شدن '+LABELS.get(minutes(first),first)
    def panel(y,b,short):
        extend=short; limit=ext if extend else X
        start=recent if short else end-pd.Timedelta(days=60)
        visible=keys if short else [t for t,d in fs.items() if d.end.between(start,end).any()]
        n=max(1,len(visible))
        g.rounded_rectangle((30,y,right,b),32,WHITE);g.rounded_rectangle((30,y,right,y+100),32,NAVY);g.rectangle((30,y+55,right,y+100),NAVY)
        step=min(232,1250/n)
        for j,t in enumerate(reversed(visible)):
            x=90+j*step;c={'60m':'#85bffe','30m':'#52e7e3','15m':'#efafff','5m':'#ffc04d','1D':'#ffa4b5'}.get(t,WHITE)
            g.line((x,y+50,x+step*.29,y+50),c,6);dot(x+step*.145,y+50,c);text(x+step*.55,y+50,t,WHITE,36,step*.46)
        span=max(1,(end-start).total_seconds());p=price[price.end.between(start,end)]
        heading=('۴۸ ساعت اخیر  |  '+jal(end)) if short else 'دو ماه اخیر  |  '+jal(start)+' تا '+jal(end)
        text(right-55,y+50,heading,WHITE,39,925,'rm');mid=(90+n*step+right-980)/2
        text(mid,y+50,'····  ۲۵ خانهٔ فرضی' if extend else title+'   |   '+fmt(price.C.iloc[-1]),WHITE,35,right-n*step-1150)
        if not short:
            # Fit only the signature in unused space; keep both original anchors.
            date_width=min(925,font(39,True).getlength(get_display(arabic_reshaper.reshape(heading))))
            x=right-55-date_width-55
            gap=x-mid-min(300,(right-n*step-1150)/2)-36
            if gap>155:
                text(x,y+50,symbol+' - علی جاذبی',WHITE,39,gap,'rm')
            else:
                text(right-55,y+114,symbol+' - علی جاذبی',NAVY,24,650,'rm')
        timeline=sorted(set(a for t in visible for a in fs[t].end if start<=a<=end)|set(p.end));indices={a:i for i,a in enumerate(timeline)}
        def xx(tm):return A+((tm-start).total_seconds()/span if short else indices[tm]/max(1,len(timeline)-1))*(limit-A)
        def axis(top,bot,series,forecast=False):
            vals=[v for _,_,vs in series for v in vs if np.isfinite(v)]
            if forecast:vals.extend(v for vs in proj.values() for v in vs)
            if not vals:return
            lo=min(vals);hi=max(vals);pad=(hi-lo)*(.035 if not short and bot-top>400 else .08) or max(.1,abs(hi)*.02);lo-=pad;hi+=pad
            def yy(v):return bot-(v-lo)*(bot-top)/(hi-lo)
            r=X if forecast else limit
            if forecast:g.rectangle((limit,top,X,bot),LIGHT);g.line((limit,top,limit,bot),'#8aaccb',3)
            for v in MaxNLocator(8 if bot-top>400 else 4).tick_values(lo,hi):
                if lo<=v<=hi:
                    z=yy(v);g.line((A,z,r,z),GRID if abs(v)>1e-9 else '#abc2dc',3);text(A-23,z,fmt(v),INK,29,145,'rm')
            for i in range(8 if extend else 10):
                frac=i/(7 if extend else 9);tm=start+(end-start)*frac if short else timeline[round(frac*(len(timeline)-1))];text(A+(limit-A)*frac,bot+39,(jal(tm)[5:]+' '+tm.strftime('%H:%M')) if short else jal(tm)[2:],INK,24 if short else 28,173)
            for t,times,vs in series:
                c=colors[t] if t else pcol;pts=[(xx(a),yy(v)) for a,v in zip(times,vs) if np.isfinite(v)]
                if len(pts)>1:g.line(pts,c,5 if t=='1D' else 6 if t=='60m' else 4,joint='curve')
                if short and len(pts)<110:
                    for x,z in pts:dot(x,z,c,10)
                if pts:dot(*pts[-1],c,12)
                if forecast:
                    last=pts[-1] if pts else (limit,yy(proj[t][0]))
                    for h,v in enumerate(proj[t]):
                        x=limit+(X-limit)*h/25;z=yy(v);dx=x-last[0];dy=z-last[1];k=max(1,int(np.hypot(dx,dy)/12))
                        for j in range(k):
                            u=j/k;g.ellipse((last[0]+dx*u-4,last[1]+dy*u-4,last[0]+dx*u+4,last[1]+dy*u+4),c)
                        dot(x,z,c,7);last=x,z
            if forecast:
                paths={t:([(a-start).total_seconds() for a in times],vs.to_numpy()) for t,times,vs in series}
                for t,(xs,vs) in paths.items():
                    if len(xs) and xs[-1]<span:xs.append(span);paths[t]=(xs,np.append(vs,proj[t][0]))
                def mark(x,z):
                    g.ellipse((x-11,z-11,x+11,z+11),'#ffdb21',NAVY,3);g.ellipse((x-3,z-3,x+3,z+3),NAVY)
                for a,b,pos,v in crosses(paths):
                    tm=start+pd.Timedelta(seconds=pos);events.append(('ثبت‌شده',jal(tm)+' '+tm.strftime('%H:%M:%S'),a,b,v,''));mark(A+pos/span*(limit-A),yy(v))
                for a,b,pos,v in future:
                    events.append(('فرضی',pos,a,b,v,int(np.ceil(pos-1e-9))));mark(limit+(X-limit)*pos/25,yy(v))
                for h in (5,10,15,20,25):text(limit+(X-limit)*h/25,bot+39,h)
        split=y+int((b-y)*(.62 if short else .69));series=[]
        for t in reversed(visible):
            d=fs[t].iloc[89 if short else 51:];d=d[d.end.between(start,end)];series.append((t,d.end,d.delta))
        axis(y+144,split,series,extend);axis(split+113,b-89,[(None,p.end,p.C)])
        if extend and len(p):
            g.rounded_rectangle((limit+91,split+98,X,b-45),22,LIGHT);text((limit+66+X)/2,split+150,title,NAVY,42,X-limit-90)
            for j,(lab,v) in enumerate([('کمترین',p.C.min()),('بیشترین',p.C.max()),('آخرین',p.C.iloc[-1])]):
                x=limit+66+(X-limit-66)*(j+.5)/3;text(x,split+227,lab,INK,34);text(x,split+306,fmt(v),pcol if j==2 else NAVY,48,(X-limit-80)/3)
    panel(30,1154,False)
    if keys:panel(1184,2310,True)
    else:text(right/2,1680,'برای بخش پایین و جدول، حداقل ۹۰ کندل لازم است.',NAVY,46,1500)
    if not keys:g.rounded_rectangle((left,30,4500,2310),26,'#e7eff6')
    im.save(path)
    return events
