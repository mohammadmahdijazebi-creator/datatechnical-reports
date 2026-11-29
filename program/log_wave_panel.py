import numpy as np
from matplotlib.ticker import FuncFormatter,NullFormatter,FixedLocator

def draw(v,fig,text,dates,o,h,l,c,m,z,fmt,note):
    # All internal prices are natural logs; convert only for rendering and export.
    e=len(c)-1; Y=np.log(c); H=np.log(h); L=np.log(l); px=np.exp
    p=[(i,float(np.log(a)),s) for i,a,s in m]; count=0
    for n in (5,4,3):
        if len(p)<=n:continue
        q=p[-n-1:]; d=q[1][2]; a=np.array([k[1]*d for k in q]); tail=np.r_[H[q[-1][0]+1:],L[q[-1][0]+1:]]*d
        if not a[0]<a[2]<a[1]<a[3]:continue
        if n>=4 and not a[1]<a[4]<a[3]:continue
        if n==5 and not (a[5]>a[3] and a[3]-a[2]>=min(a[1]-a[0],a[5]-a[4])):continue
        if n==4 and min(tail)<=a[4]:continue
        if n==3 and (min(tail)<=a[1] or max(tail)>a[3]):continue
        count=n;break
    if not count:q=p[-3:];d=-q[-1][2]
    tags=list(map(str,range(count+1))) if count else ['P','Q','0']; ii=q[-1][0]; live=-q[-1][2]; j=ii+1+int(np.argmax(H[ii+1:]) if live>0 else np.argmin(L[ii+1:])); extreme=(H if live>0 else L)[j]; y=q[-1][1]; now=Y[-1]; dur=max(10,int(np.median(np.diff([a[0] for a in q])))); start=max(0,min(q[0][0],p[-min(len(p),7)][0])-dur//4); fut=max(dur,int((e-start)*.38)); end=e+fut
    minor=[(i,a,s) for i,a,s in z if i>=start]; major=[k for k in p if k[0]>=start]; v.set_yscale('log');v.vlines(range(start,e+1),l[start:],h[start:],color='#37495a',lw=.65);v.vlines(range(start,e+1),o[start:],c[start:],color='#273b4b',lw=1.4);v.plot([i for i,a,s in minor],[a for i,a,s in minor],color='#9ba7b0',lw=.7);v.plot([i for i,a,s in major],[px(a) for i,a,s in major],color='#334b62',lw=1);v.plot([ii,j],[px(y),px(extreme)],':',color='#465566');v.axvspan(e,end,color='#f6f8fa');v.axvline(e,color='#9caab2',lw=.7)
    for tag,(i,a,s) in zip(tags,q):v.annotate(tag,(i,px(a)),xytext=(0,6 if s>0 else -11),textcoords='offset points',ha='center',weight='bold',color='#223b50')
    # Parallel through the intervening opposite pivot. Limit extrapolation to one leg.
    A,B,C=major[-3:]; slope=(C[1]-A[1])/(C[0]-A[0]); xx=np.array([A[0],min(end,max(e,C[0]+dur))]);
    for k in (A,B):v.plot(xx,px(k[1]+slope*(xx-k[0])),ls='--',color='#aa8253',lw=.9)
    levels=[]
    def add(f,r,vv,anchors):levels.append(dict(family=f,ratio=r,log=float(vv),anchors=anchors))
    for a,b in zip(major[-5:-1],major[-4:]) if len(major)>=5 else zip(major,major[1:]):
        for r in (.236,.382,.5,.618,.786):add('RET',r,b[1]-r*(b[1]-a[1]),[a[0],b[0]])
        for r in (1.272,1.618,2,2.618):add('EXT',r,a[1]+r*(b[1]-a[1]),[a[0],b[0]])
    for a,b,k in zip(major[-5:],major[-5:][1:],major[-5:][2:]):
        for r in (.618,1,1.272,1.618):add('APP',r,k[1]+r*(b[1]-a[1]),[a[0],b[0],k[0]])
    direction=live; prev=abs(q[-2][1]-y); dist=abs(extreme-y); tol=float(np.clip(np.median(H[-120:]-L[-120:])*.55,.006,.025)); invalid=q[1][1] if count==3 else y
    if count==3: seed=y+live*.5*prev;labels=['4?','5?'];bound=q[1][1]
    elif count==4:seed=y+live*abs(q[1][1]-q[0][1]);labels=['5?','A?'];bound=None
    elif count==5:seed=y+live*.382*abs(y-q[0][1]);labels=['A?','B?'];bound=None
    else:seed=y+live*max(dist,prev);labels=['1/A?','2/B?','3/C?'];bound=None
    # A developing wave may have already achieved its nominal target.
    floor=max(live*extreme,live*now,live*y)+.3*tol; ceiling=np.inf
    if count==3:ceiling=live*bound-.2*tol
    if count==4:
        floor=max(floor,live*q[3][1]+tol); w1=abs(q[1][1]-q[0][1]);w3=abs(q[3][1]-q[2][1]);
        if w3<w1:ceiling=live*y+w3
    zones=[]
    def choose(seed,sg,lo,hi):
        if lo>=hi:return None
        seed=sg*np.clip(sg*seed,lo,hi); pool=[x for x in levels if lo<=sg*x['log']<=hi and abs(x['log']-seed)<max(.06,.35*prev)]; opts=[]
        for v0 in pool:
            g=[x for x in pool if abs(x['log']-v0['log'])<=tol/2]; fam=set(x['family'] for x in g);anchors=set(tuple(x['anchors']) for x in g)
            if len(fam)>=2 and len(anchors)>=2:opts.append((abs(np.mean([x['log'] for x in g])-seed),g))
        g=min(opts,key=lambda x:x[0])[1] if opts else []; val=np.median([x['log'] for x in g]) if g else seed; zones.append(dict(target=float(px(val)),members=g));return val
    t=choose(seed,live,floor,ceiling); path=[]
    if t is not None:
        path=[t]; sg=-live
        if count==3:
            w1=abs(q[1][1]-q[0][1]);w3=abs(q[3][1]-q[2][1]); n=choose(t+sg*w1,sg,sg*q[3][1]+tol,sg*t+w3 if w3<w1 else np.inf)
        else:n=choose(t+sg*.5*abs(t-y),sg,sg*t+tol,sg*y-tol)
        if n is not None:
            path.append(n)
            if not count:path.append(choose(n+live*1.618*abs(t-y),live,live*t+tol,np.inf))
    xs=np.linspace(e,end-.1*fut,len(path)+1);v.plot(xs,px([now]+path),'--',color='#00786d',lw=1.6)
    for k,(x,a,Z) in enumerate(zip(xs[1:],path,zones)):
        g=Z['members']; vals=[v0['log'] for v0 in g];v.plot(x,px(a),'o',ms=3,color='#00786d');v.annotate(labels[k],(x,px(a)),xytext=(0,6 if live*(-1)**k>0 else -13),textcoords='offset points',ha='center',color='#00786d',weight='bold');
        if g:v.fill_between([x-fut*.10,x+fut*.09],px(min(vals)-.001),px(max(vals)+.001),color='#4ba895',alpha=.24)
    v.hlines(px(invalid),e,end,color='#b65554',ls=':',lw=1.2);v.set_xlim(start,end);ticks=np.linspace(start,e,5,dtype=int);v.set_xticks(ticks,[dates[i].strftime('%Y-%m') for i in ticks]);low,high=v.get_ylim();v.yaxis.set_major_locator(FixedLocator(np.geomspace(low,high,6)[1:-1]));v.yaxis.set_major_formatter(FuncFormatter(lambda x,_:fmt(x)));v.yaxis.set_minor_formatter(NullFormatter());text(.95,.46,'۲  |  ساختار فعال در مقیاس لگاریتمی',16);text(.96,.393,'ایمپالس محتمل' if count else 'موج آغازین یا اصلاحی؟',15);text(.96,.356,'پایان‌های مشروط موج',12)
    for k,Z in enumerate(zones):
        fig.text(.785,.319-.044*k,labels[k]+'   '+fmt(Z['target']),fontsize=11,weight='bold',color='#00786d');fig.text(.785,.301-.044*k,' + '.join(sorted(set(a['family'] for a in Z['members']))) or 'ratio only',fontsize=8,color='#52636e')
    text(.96,.158,'ابطال مسیر فعلی: '+fmt(px(invalid)),11,'#b65554');text(.96,.073,'خط باریک: ریزموج‌ها | خط تیرهٔ پیوسته: موج‌های اصلی | کانال موازی: سه پیوت اخیر | خط‌چین سبز: مسیر مشروط، نه زمان‌بندی',11);text(.96,.041,'ناحیهٔ سبز: تطابق دست‌کم دو روش و دو مجموعه لنگر؛ هدف بدون ناحیه فقط برآورد نسبتی است.',11)
    if note:text(.96,.012,note,10,'#b65554')
    return dict(count=count,labels=tags,confirmed=[(str(dates[i]),float(px(a))) for i,a,s in q],minor_pivots=minor,channel_indices=[A[0],B[0],C[0]],invalidation=float(px(invalid)),log_tolerance=tol,forecast_labels=labels[:len(path)],targets=zones,levels=levels)
