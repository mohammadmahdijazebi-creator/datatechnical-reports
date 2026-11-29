"""Offline import; original file and downloaded outputs are never modified."""
import csv, io, re, math
from pathlib import Path
import pandas as pd
from combined_excel import export_combined


def load_manual(path):
    path=Path(path)
    if path.suffix.lower() not in ('.txt','.csv'):
        raise ValueError('فقط فایل TXT یا CSV انتخاب کنید.')
    raw=path.read_bytes()
    for encoding in ('utf-8-sig','utf-16','cp1256'):
        try:
            text=raw.decode(encoding)
            if '\x00' not in text:break
        except UnicodeError:continue
    else:raise ValueError('کدگذاری فایل قابل خواندن نیست.')
    try:dialect=csv.Sniffer().sniff('\n'.join(text.splitlines()[:20]),delimiters=',;\t|')
    except csv.Error:
        try:dialect=csv.Sniffer().sniff(text.splitlines()[0],delimiters=',;\t|')
        except csv.Error:raise ValueError('جداکنندهٔ ستون‌ها باید ویرگول، نقطه‌ویرگول، تب یا | باشد.')
    records=list(csv.reader(io.StringIO(text),dialect))
    records=[r for r in records if any(v.strip() for v in r)]
    if len(records)<2:raise ValueError('فایل باید عنوان ستون‌ها و حداقل یک ردیف داده داشته باشد.')
    headers=[v.strip().strip('<>').strip() for v in records[0]]
    width=max(map(len,records))
    headers+=['Extra_'+str(i) for i in range(len(headers),width)]
    if len(set(headers))!=len(headers):raise ValueError('نام ستون تکراری است.')
    df=pd.DataFrame([r+['']*(width-len(r)) for r in records[1:]],columns=headers)
    aliases={'dtYYYYmmdd'.lower():'Date','date':'Date','j-date':'J-Date','تاریخ':'Date',
             'high':'High','low':'Low','close':'Close','open':'Open','vol':'Volume','volume':'Volume',
             'ticker':'Ticker','symbol':'Ticker','نماد':'Ticker','name':'Name',
             'adj high':'Adj High','adj low':'Adj Low','adj close':'Adj Close','adj open':'Adj Open'}
    df=df.rename(columns={c:aliases.get(c.lower(),c) for c in df.columns})
    if df.columns.duplicated().any():raise ValueError('ستون‌های معادل تکراری هستند.')
    datecol='J-Date' if 'J-Date' in df else 'Date' if 'Date' in df else None
    if datecol is None:raise ValueError('ستون تاریخ لازم است: Date، J-Date، DTYYYYMMDD یا تاریخ.')
    digits=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')
    def datekey(v):
        v=str(v).strip().translate(digits)
        match=re.fullmatch(r'(\d{4})[-/]?(\d{2})[-/]?(\d{2})(?:[ T]00:00:00)?',v)
        if not match:raise ValueError('تاریخ نامعتبر: '+v+'؛ قالب سال چهاررقمی، ماه و روز دورقمی لازم است.')
        y,m,d=map(int,match.groups())
        if not (1<=m<=12 and 1<=d<=31):raise ValueError('تاریخ نامعتبر: '+v)
        return f'{y:04d}-{m:02d}-{d:02d}'
    df[datecol]=df[datecol].map(datekey)
    if df[datecol].duplicated().any():raise ValueError('تاریخ تکراری وجود دارد؛ فایل باید روزانه و تک‌نماد باشد.')
    if 'Ticker' in df and df['Ticker'].str.strip().nunique()>1:raise ValueError('هر فایل باید فقط شامل یک نماد باشد.')
    ticker=df['Ticker'].iloc[0].strip() if 'Ticker' in df else path.stem
    adjusted=all(c in df for c in ('Adj High','Adj Low','Adj Close'))
    required=['Adj High','Adj Low','Adj Close'] if adjusted else ['High','Low','Close']
    if not set(required).issubset(df):raise ValueError('ستون‌های High، Low، Close یا معادل تعدیل‌شدهٔ آن‌ها لازم است.')
    for c in set(required+['Volume','Open','High','Low','Close','Adj Open']) & set(df.columns):
        try:df[c]=pd.to_numeric(df[c].str.translate(digits).str.replace(',','',regex=False),errors='raise')
        except Exception:raise ValueError('عدد نامعتبر در ستون '+c)
        if not all(math.isfinite(float(v)) for v in df[c]):raise ValueError('مقدار خالی یا نامتناهی در ستون '+c)
    h,l,c=(df[k] for k in required)
    if ((h<l)|(c>h)|(c<l)|(l<=0)).any():raise ValueError('قیمت نامعتبر: Low باید مثبت و Close بین Low و High باشد.')
    if not adjusted:
        for name in ('High','Low','Close'):df['Adj '+name]=df[name]
    df=df.set_index(datecol).sort_index()
    return df,ticker,adjusted


def convert_manual(source,target):
    df,ticker,adjusted=load_manual(source)
    # Reuse the frozen exporter without modifying any calculation or chart.
    # When input has no adjusted prices, explicitly label the workbook accordingly.
    if adjusted:
        export_combined(df,ticker,target)
    else:
        import zipfile
        import tempfile
        export_combined(df,ticker,target)
        target=Path(target)
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            patched=Path(temp)/'labeled.xlsx'
            with zipfile.ZipFile(target) as src,zipfile.ZipFile(patched,'w',zipfile.ZIP_DEFLATED) as dst:
                for item in src.infolist():
                    data=src.read(item.filename)
                    if item.filename.endswith('.xml'):
                        data=data.decode('utf-8').replace('تعدیل‌شده','ورودی فایل (تعدیل تأیید نشده)').encode('utf-8')
                    dst.writestr(item,data)
            patched.replace(target)
    return ticker,len(df),adjusted
