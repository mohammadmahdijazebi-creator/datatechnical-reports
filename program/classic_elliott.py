"""Charsoo Classic V2. Daily log-scale OHLC, conditional projections only."""
from datetime import date
from math import log, exp, isfinite, hypot
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from adaptive_waves import fa, names
from channel_efg import jal

FILE='31_Classic_Elliott.png'
FONT=Path(__file__).with_name('Vazir.ttf')
LABELS={**names,'SHAPNA':'شپنا','SHETAB':'شتاب','VARENA':'ورنا','KHAVAR':'خاور','KHGOSTAR':'خگستر','ZOB':'ذوب','KHODRO':'خودرو','PLSH':'پالایش','PALAYESH':'پالایش','KELID':'کلید','AHRM':'اهرم','FEMELLI':'فملی','FOOLAD':'فولاد'}


def swings(b,n):
    points=[]
    for i in range(n,len(b)-n):
        left=b[i-n:i]; right=b[i+1:i+1+n]
        h,l=b[i][1:3]
        hi=h>=max(x[1] for x in left) and h>max(x[1] for x in right)
        lo=l<=min(x[2] for x in left) and l<min(x[2] for x in right)
        if hi==lo: continue
        s,p=(1,h) if hi else (-1,l)
        if points and points[-1][2]==s:
            if s*(p-points[-1][1])<0: continue
            points.pop()
        points.append((i,p,s))
    return points


def model(b,points,length):
    if len(points)<length:return
    piv=points[-length:]; A,B,C=piv[:3]; u,v,w=piv[-3:]; s=B[2]
    if any(s*(x-y)<=0 for x,y in [(C[1],A[1]),(B[1],C[1]),(w[1],u[1]),(v[1],w[1]),(b[-1][3],v[1])]):return
    if length==5 and s*(v[1]-B[1])<=0:return
    tail=b[w[0]+1:]
    if any(s*(r[2 if s>0 else 1]-w[1])<=0 for r in tail):return
    def fib(k):return C[1]*(B[1]/A[1])**k
    # Prefer the 1.618 major extension when the preceding targets remain open.
    ratios=(1.414,1.618,2,2.618,3.618,4.236)
    for r,q in zip(ratios,ratios[1:]):
        t,z=fib(r),fib(q); m=t*(w[1]/t)**.236
        if any(s*(t-row[1 if s>0 else 2])<=0 for row in tail):continue
        if s*(m-v[1])<=0 or abs(log(t/w[1]))<min(abs(log(v[1]/u[1])),abs(log(z/m))):continue
        return piv,s,fib,q,t,m,z


def envelope(b,start,s):
    # Supporting lines of the log-high hull; mirror for a downtrend.
    highs=[s*log(r[1 if s>0 else 2]) for r in b[start:]]
    lows=[s*log(r[2 if s>0 else 1]) for r in b[start:]]
    hull=[]
    for j,y in enumerate(highs):
        while len(hull)>1:
            a,c=hull[-2:]
            if (highs[c]-highs[a])*(j-c)>(y-highs[c])*(c-a):break
            hull.pop()
        hull.append(j)
    choices=[]
    for a,c in zip(hull,hull[1:]):
        k=(highs[c]-highs[a])/(c-a)
        if k<=0 or c-a<max(3,len(highs)*.15):continue
        top=highs[a]-k*a;bot=min(v-k*i for i,v in enumerate(lows))
        score=(c-a)*c/(top-bot+1e-9)
        choices.append((score,k,top,bot,a,c))
    if not choices:return
    _,k,h,l,a,c=max(choices)
    assert all(l+k*i-1e-9<=low<=high<=h+k*i+1e-9 for i,(low,high) in enumerate(zip(lows,highs)))
    return [(start,exp(s*y),len(b)-1,exp(s*(y+k*(len(highs)-1)))) for y in (h,l)],(start+a,start+c)


def channel(b,piv,s):
    (o,v,_),_,(u,h,_)=piv[-3:]
    k=s*log(h/v)/(u-o)
    if k<=0:return
    high=1 if s>0 else 2
    gap,i=max((s*log(b[j][high]/v)-k*(j-o),j) for j in range(o,len(b)))
    if gap<=0:return
    assert all(s*log(b[j][high]/v)<=k*(j-o)+gap+1e-10 for j in range(o,len(b)))
    return k,gap,i


def support_offset(b,piv,s):
    # Translate only the support rail outward to the extreme wick in the active leg.
    # Signed log prices mirror this operation for a descending channel.
    o,v,_=piv[-3]; u,h,_=piv[-1]
    slope=s*log(h/v)/(u-o)
    side=2 if s>0 else 1
    return max(0.0,max(slope*(j-o)-s*log(b[j][side]/v) for j in range(o,len(b))))


def projection(b,M,start):
    P,s,_,_,t,m,z=M
    rails=channel(b,P,s)
    if not rails:return
    k,gap,contact=rails
    a,v,_=P[-3]; count=len(b)-1-start
    def distance(p):return (s*log(p/v)-gap)/k+a-len(b)+1
    step=min(1052/count,1178/(count+max(0,distance(z)+.28*gap/k)))
    last=3+step*count;span=step*gap/k
    def edge(p):return last+step*distance(p)
    x5=min(1185,max(last+72,edge(z)+.28*span,edge(m)+span+23))
    for margin in (41,32,26):
        x4=min(x5-27,max(last+margin,edge(m)+span-5))
        x3=min(x4-13,max(last+13,edge(t)+12))
        if last<x3<x4<x5 and all(edge(p)<=x<=edge(p)+span for x,p in [(x3,t),(x4,m),(x5,z)]):
            return last,contact,x3,x4,x5


def partial(b,points):
    if len(points)<5:return
    a,p,r,t,u=points[-5:]
    if a[2]!=-1 or not a[1]<r[1]<p[1]<u[1]<b[-1][3]<=t[1]:return
    if max(row[1] for row in b[u[0]+1:])>t[1] or min(row[2] for row in b[u[0]+1:])<=u[1]:return
    return [a,p,r,t,u]


def render(rows,symbol,out):
    raw=[tuple(map(float,r[2:6])) for r in rows[-1500:]]
    # Never substitute a previous close as the current quote. Keep only the intact suffix.
    cut=max((i+1 for i,row in enumerate(raw) if not all(isfinite(x) and x>0 for x in row)),default=0)
    b=[(o,max(h,o,c),min(l,o,c),c) for o,h,l,c in raw[cut:]]
    dt=date.fromisoformat(str(rows[-1][0])[:10].replace('.','-').replace('/','-'))
    label=LABELS.get(symbol,LABELS.get(symbol.upper(),symbol))
    im=Image.new('RGB',(3200,1568),'white'); d=ImageDraw.Draw(im);fonts={}
    def line(ps,width=1):d.line([(round(x*2),round(y*2)) for x,y in ps],fill='black',width=round(width*2))
    def dash(a,b):
        x,y=a; dx=b[0]-x;dy=b[1]-y;dist=max(1,hypot(dx,dy))
        for j in range(0,int(dist),10):line([(x+dx*f/dist,y+dy*f/dist) for f in (j,min(j+6,dist))],1.5)
    def text(x,y,string,size=18,bold=False,anchor='mm',limit=390,white=False,mask=False):
        string=fa(str(string)) if any('\u0600'<=a<='\u06ff' for a in str(string)) else str(string)
        while True:
            if size not in fonts:fonts[size]=ImageFont.truetype(str(FONT),size*2,layout_engine=ImageFont.Layout.BASIC)
            font=fonts[size]; pos=(round(x*2),round(y*2)); box=d.textbbox(pos,string,font=font,anchor=anchor)
            if size<=8 or box[2]-box[0]<=limit*2:break
            size-=1
        if mask:d.rectangle((box[0]-5,box[1]-3,box[2]+5,box[3]+3),fill='white')
        d.text(pos,string,font=font,anchor=anchor,fill='white' if white else 'black',stroke_width=int(bold))
    n=len(b); windows=[swings(b,k) for k in (25,16,10,5,40)]
    M=layout=None
    if n>=60:
        for length in (5,3):
            for a in windows:
                candidate=model(b,a,length)
                if not candidate:continue
                fit=projection(b,candidate,max(0,min(n-590,candidate[0][0][0]-40)))
                if fit:
                    M,layout=candidate,fit
                    break
            if M:break
    piv=M[0] if M else next((p for a in windows if (p:=partial(b,a))),[]) if n>=60 else []
    start=max(0,min(n-590,piv[0][0]-40 if piv else n))
    view=b[start:]; current=raw[-1][-1]
    def fmt(p):
        if not isfinite(p) or p<=0:return 'N/A'
        return f'{p:,.8f}'.rstrip('0').rstrip('.')
    def target(p):return fmt(round(p,0 if p>=1000 else 4) or p)
    if view:
        ext=[M[-1]] if M else []
        lo=log(min([r[2] for r in view]+ext));hi=log(max([r[1] for r in view]+ext))
        if hi==lo:hi+=.05;lo-=.05
        last=1055
        if layout:last,contact,x3,x4,x5=layout
        X=lambda i:3+(last-3)*(i-start)/max(1,len(view)-1)
        top=107 if max(r[1] for r in view[:int(len(view)*.37)+1])<exp(hi-.15*(hi-lo)) else 198
        bottom=680 if M and M[1]<0 else 758
        Y=lambda p:bottom-(bottom-top)*(log(p)-lo)/(hi-lo)
        pt=lambda a:(X(a[0]),Y(a[1]))
        line([(1532,0),(1532,783)]);line([(0,782),(1600,782)])
        for y in range(6,758,43):
            if abs(y-Y(current))>22:
                price=exp(lo+(bottom-y)*(hi-lo)/(bottom-top))
                text(1566,y+1,fmt(float(f'{price:.4g}')),13,limit=63)
        y=Y(current);d.rectangle((3064,2*y-22,3200,2*y+22),fill='black');text(1566,y,fmt(current),14,True,white=True,limit=63)
        text(1577,766,'LOG',13,True)
        # Paired local support/resistance lines over earlier swings only.
        history=[a for a in windows[0] if start<=a[0]<(piv[0][0] if piv else n)]
        for side in (-1,1):
            seq=[pt(a) for a in history if a[2]==side][-4:]
            while len(seq)>=2:
                (x,y),(u,v)=seq[-2:];seq=seq[:-2]
                if u-x>50:line([(x,y),(u,v)])
        if piv and not M:
            ch=envelope(b,piv[1][0],1)
            if ch:
                for a,h,c,l in ch[0]:
                    x,y=X(a),Y(h);v,w=X(c),Y(l)
                    if y!=w:
                        k=(w-y)/(v-x);left,right=sorted((x+(10-y)/k,x+(775-y)/k))
                        if max(left,x)<min(right,v):line([(u,y+k*(u-x)) for u in (max(left,x),min(right,v))],1.2)
                    else:line([(x,y),(v,w)],1.2)
                print(symbol,'contacts',[(str(rows[i-n][0]),b[i][1]) for i in ch[1]])
        if piv and not M:
            for j,p in enumerate(piv):
                x,y=pt(p);text(x,min(762,y-p[2]*25),str(j),22,True,mask=True)
            text(1090,Y(current)+22,'5?',23,True)
            dash((pt(piv[-2])[0],Y(piv[-2][1])),(1200,Y(piv[-2][1])))
            text(1210,Y(piv[-2][1]),fmt(piv[-2][1]),22,True,'lm')
            text(1270,46,'شمارش احتمالی؛ موج پنجم تأیید نشده',20,True,limit=490)
        tick=min(3,1050/len(view))
        for i,(o,h,l,c) in enumerate(view,start):
            x=X(i);line([(x-tick,Y(o)),(x,Y(o)),(x,Y(h)),(x,Y(l)),(x,Y(c)),(x+tick,Y(c))],1.05)
        if M:
            P,s,F,q,t,m,z=M;tags=[]
            origin,one,two=map(pt,P[-3:]); ox,oy=origin;ax,ay=one;bx,by=two
            # Keep the projection and pivot path intact; fit the parallel rail after selection.
            base_y=oy+s*support_offset(b,P,s)*(bottom-top)/(hi-lo)
            k=(by-oy)/(bx-ox)
            upper=k
            cap=Y(b[contact][1 if s>0 else 2]);end=X(contact)
            def ceiling(y):return end+(y-cap)/upper
            third,fourth,fifth=(x3,Y(t)),(x4,Y(m)),(x5,Y(z))
            for base,slope,left,right in [(base_y,k,ox-5,x5+22),(cap+k*(ox-end),upper,ox-34,max(ceiling(Y(z))+19,last+8))]:
                aa,bb=sorted(ox+(y-base)/slope for y in (63,766))
                left=max(left,aa);right=min(right,bb,1200)
                if right>left:line([(u,base+slope*(u-ox)) for u in (left,right)],1.2)
            line([origin,one,two,third,fourth,fifth],1.2)
            for ratio in (.5,.618,.786,q):
                price=F(ratio);y=Y(price)
                if 8<y<775:
                    line([(max(365,min(ox-50,X(P[1][0])-10)),y),(1218,y)],2.1)
                    tags.append((y,f'{ratio} ({target(price)})',False))
            for i,(x,y),val in ((3,third,t),(4,fourth,m)):
                dash((x,y),(1218,y));tags.append((y,f'{i}   ≈   {target(val)}',True))
            tags.sort();positions=[]
            for y,_,_ in tags:positions.append(max(y,positions[-1]+31 if positions else 20))
            for j in reversed(range(len(tags))):
                y,string,bold=tags[j];edge=positions[j]=min(positions[j],positions[j+1]-31 if j+1<len(tags) else 762)
                if abs(y-edge)>1:line([(1218,y),(1227,edge)])
                text(1231,edge,string,24,bold,'lm',291)
            if len(P)==5:
                for i,tag in [(1,'(1) OR (A)'),(2,'(2) OR (B)')]:
                    x,y=pt(P[i]);x+=(-48 if i==1 else 7);y-=P[i][2]*35
                    if i==1:
                        while any(abs(y-h)<16 for h,_,_ in tags):y-=s*18
                    text(max(64,x),max(17,min(763,y)),tag,22,True,mask=True)
                text(1150,Y(z)-s*74,'(3) OR (C)',22,True,mask=True)
            placed=[]
            for j,(x,y) in enumerate((one,two,third,fourth,fifth),1):
                sign=s if j%2 else -s
                y-=sign*25
                if j<=2 and any(abs(y-h)<13 for h,_,_ in tags):
                    y=min((y+delta for delta in range(-32,33)),key=lambda v:abs(v-y)+100*sum(abs(v-h)<12 for h,_,_ in tags)+100*(sign*((ay if j==1 else by)-v)<16))
                if j>=3 and any(abs(x-u)<20 and abs(y-v)<23 for u,v in placed):y-=sign*17
                if j in (1,3) and abs(cap+upper*(x-end)-y)<19:x=ceiling(y)-17
                if j==5 and abs(cap+upper*(x-end)-y)<18:x+=17
                if j==2 and any(abs(y-h)<13 for h,_,_ in tags):x+=17;y+=8*s
                y=max(16,min(765,y));placed.append((x,y));text(x,y,j,22,mask=True)
            x,y=pt(P[0]);y=min(y,741) if s>0 else max(y,42)
            d.polygon([(2*(x+a),2*(y+s*(10+b))) for a,b in [(0,0),(13,14),(6,14),(6,27),(-6,27),(-6,14),(-13,14)]],fill='black')
    if not piv:text(1175,62,'شمارش فعال تأیید نشد' if n>=60 else 'داده کافی برای شمارش نیست',22,True)
    text(30,34,label,44,True,'lm',350)
    d.ellipse((60,169,120,229),fill='black');d.polygon([(90+2*x,199+2*y) for x,y in [(-10,0),(9,-7),(6,8),(0,4),(-3,7),(-3,2),(5,-4),(-5,1)]],fill='white')
    text(70,99,'@CharsooyeBazarBourse',23,True,'lm')
    text(30,136,jal(dt).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789')),23,True,'lm')
    text(30,174,'آخرین کندل',22,True,'lm',124)
    text(174,174,fmt(current),26,True,'lm',195)
    info=PngImagePlugin.PngInfo()
    for key,value in [('Layout','classic-v2'),('Symbol',symbol),('AsOf',dt.isoformat()),('Close',fmt(current)),('Targets',','.join(str(round(p,6)) for p in M[-3:]) if M else '')]:info.add_text(key,value)
    im.save(out,pnginfo=info)
