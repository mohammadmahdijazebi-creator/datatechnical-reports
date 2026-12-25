from pathlib import Path
import pandas as pd,numpy as np,jdatetime
from zipfile import ZipFile
LABELS={5:'۵ دقیقه',15:'۱۵ دقیقه',30:'۳۰ دقیقه',60:'یک ساعت',1440:'روزانه'}
def tag(m):return '1D' if m==1440 else f'{m}m'
def minutes(t):return float(t[:-1])*{'s':1/60,'m':1,'D':1440,'W':10080,'M':43200}[t[-1]]
def jal(x):return jdatetime.date.fromgregorian(date=x.date()).strftime('%Y/%m/%d')
def ready(d,m,now,cap):
    d=d.copy().sort_values('stamp').drop_duplicates(['stamp']+list('OHLC')+(['V'] if 'V' in d else []))
    if d.stamp.duplicated().any():raise ValueError('Conflicting records')
    d['end']=d.stamp+pd.Timedelta(minutes=m)
    if cap and m<=1440:
        close=d.stamp.dt.normalize()+pd.Timedelta(minutes=cap)
        use=(d.stamp<close)&(d.end>close)
        d.loc[use,'end']=close[use]
    d=d[d.end<=now].reset_index(drop=True)
    if len(d)<52:raise ValueError(f'{len(d)} closed bars; need 52')
    x=d[list('OHLC')].astype(float)
    if not np.isfinite(x).all().all() or (x<=0).any().any() or (x.H!=x.max(axis=1)).any() or (x.L!=x.min(axis=1)).any():raise ValueError('Invalid OHLC')
    d[list('OHLC')]=x
    if 'V' in d:
        d['V']=pd.to_numeric(d.V.replace(['NaN','nan','NA',''],np.nan),errors='raise').astype(float)
        if (d.V<0).any() or np.isinf(d.V).any():raise ValueError('Invalid volume')
    return d

def prepare(raw,code='',mandatory=False):
    cap=750 if code.upper().startswith(('IRO1','IRO9','IRO3')) else None
    now=pd.Timestamp.now(tz='Asia/Tehran').tz_localize(None)
    fs={};future={};classic={};cut=None
    for t in sorted((t for t in raw if t!='irregular'),key=minutes):
        m=minutes(t)
        try:
            d=ready(raw[t],m,now,cap)
            if t=='1D':
                # Daily export is dated by trading session, not next midnight.
                d['end']=d.stamp.dt.normalize()
            if t in ('15m','60m') and 'V' in d:classic[int(m)]=numbers(d)
            if t in ('15m','30m','60m') and cut is not None:d=d[d.end<=cut].reset_index(drop=True)
            if len(d)<52:raise ValueError('Insufficient aligned candles')
            if t in ('5m','15m'):cut=d.end.iloc[-1]
            d['K']=(d.H.rolling(26).max()+d.L.rolling(26).min())/2
            d['Q']=d.K.shift(25);d['delta']=d.K-d.Q;d['change']=d.delta.diff()
            future[t]=[(d.H.iloc[h-26:].max()+d.L.iloc[h-26:].min())/2-d.K.iloc[h-26] for h in range(26)]
            fs[t]=d
        except (ValueError,TypeError) as e:
            if mandatory and t!='1D' and 'bars; need 52' not in str(e) and 'Insufficient aligned' not in str(e):raise
            print('SKIP',t,e,flush=True)
    return fs,future,classic

def numbers(d):
    x=d[list('OHLCV')].copy();x.insert(0,'clock',d.stamp.dt.strftime('%H:%M'));x.insert(0,'date',d.stamp.dt.strftime('%Y.%m.%d'));x.columns=range(7);return x

def load(root,code):
    raw={}
    with ZipFile(root/'data.zip') as z:
        for m in LABELS:
            labels={60:('60minute','1hour','60min','1hourly','hourly','1h'),1440:('1day','daily','day','1d','1daily','1440minute')}.get(m,(f'{m}minute',))
            valid={f'{code}/general-platforms/{a}/{code}-{b}.csv'.lower() for a in labels for b in labels}
            matches=[i for i in z.infolist() if i.filename.lower() in valid]
            try:
                if not matches:continue
                if len(matches)!=1 or matches[0].file_size>64*1024**2:raise ValueError('Ambiguous or oversized file')
                with z.open(matches[0]) as f:d=pd.read_csv(f,header=None)
                if m==1440 and d.shape[1]==6:d.insert(1,'clock','00:00')
                d.columns=['date','clock',*'OHLCV'];d['stamp']=pd.to_datetime(d.date+' '+d.clock,format='%Y.%m.%d %H:%M')
                if m==1440:d['stamp']=d.stamp.dt.normalize()
                d[list('OHLCV')]=d[list('OHLCV')].apply(pd.to_numeric,errors='raise')
                if d.isna().any().any():raise ValueError('Incomplete rows')
                raw[tag(m)]=d
            except Exception as exc:
                if m!=1440:raise
                print('DAILY SKIPPED:',type(exc).__name__)
    return prepare(raw,code,True)
