from pathlib import Path
from datetime import datetime
import csv, io
from full26 import build
from core import parse_data, read_zip
from integration import download_market, safe_part
ROOT=Path(__file__).resolve().parents[1]/'Output'

def iso(s):
    s=str(s).strip().replace('.','-').replace('/','-')
    if '-' not in s:s=s[:4]+'-'+s[4:6]+'-'+s[6:] if len(s)==8 else s
    if int(s.split('-')[0])<1700:
        from jdatetime import date
        return date(*map(int,s.split('-'))).togregorian().isoformat()
    return datetime.strptime(s,'%Y-%m-%d').date().isoformat()

def daily_rows(rows):
    """Normalize metadata only; never resample or fill daily bars here."""
    result=[];seen=set()
    for day,_,*ohlcv in rows:
        day=iso(day)
        if day in seen:raise ValueError('کندل روزانهٔ تکراری: '+day)
        seen.add(day);result.append([day,'00:00:00',*ohlcv])
    return sorted(result)

def single(path,symbol=''):
    path=Path(path);raw=path.read_bytes()
    for enc in ('utf-8-sig','utf-16','cp1256'):
        try:text=raw.decode(enc);break
        except UnicodeError:pass
    else:raise ValueError('رمزگذاری فایل نامعتبر است')
    first=next(iter(text.splitlines()),'')
    if not first.strip():raise ValueError('فایل خالی است')
    sep=max(',;\t',key=first.count);r=csv.reader(io.StringIO(text),delimiter=sep);h=[x.strip(' <>').lower() for x in next(r)]
    if 'ticker' in h:
        ix=[h.index(k) for k in ('ticker','per','dtyyyymmdd','time','open','high','low','close','vol')];rows=[];symbols=set()
        for row in r:
            if not row:continue
            ticker,per,d,t,*v=[row[i].strip() for i in ix];symbols.add(ticker)
            if per.lower() not in ('d','daily','1day'):raise ValueError('موتور نهایی ۲۶ گزارش فقط کندل روزانه می‌پذیرد')
            rows.append([d,t,*v])
        if len(symbols)!=1:raise ValueError('فایل باید شامل یک نماد باشد')
        symbol=symbols.pop().split('_')[0]
    else:
        rows=parse_data(raw);symbol=symbol or path.stem.split('_')[0]
    return {'1day':daily_rows(rows)},symbol

def zip_frames(source):
    """Use the same daily date/order contract as single(), before any renderer runs."""
    data,label=read_zip(source)
    for key,rows in data.items():
        if key=='1day':
            data[key]=daily_rows(rows)
            continue
        seen=set(); ordered=[]
        for day,clock,*ohlcv in rows:
            day=iso(day)
            stamp=(day,datetime.fromisoformat(day+'T'+clock).time().isoformat())
            if stamp in seen:raise ValueError('کندل تکراری: '+key+' '+ ' '.join(stamp))
            seen.add(stamp);ordered.append([*stamp,*ohlcv])
        data[key]=sorted(ordered)
    return data,label

def process(kind,source,symbol='',notify=lambda s:None,root=ROOT):
    branch='Manual';notify('خواندن و بررسی داده‌ها')
    if kind=='zip':
        data,label=zip_frames(source);symbol=label or symbol
        if not symbol:raise ValueError('نام نماد در ZIP یافت نشد؛ نام نماد را وارد کنید')
    elif kind=='single':data,symbol=single(source,symbol)
    else:
        notify('دریافت تاریخچه و صنعت از بورس');result=download_market(symbol);branch=safe_part(result['sector'])
        data={'1day':daily_rows(result['rows'])}
    paths,_=build(data,symbol,Path(root)/branch,notify,zip_mode=kind=='zip');return paths[1],symbol
