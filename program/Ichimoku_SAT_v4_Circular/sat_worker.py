"""Isolated SAT process: original SAT modules are not modified."""
import json, sys, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'sat'))
os.environ.setdefault('MPLBACKEND','Agg')

def main(request):
    import pandas as pd
    job=json.loads(Path(request).read_text(encoding='utf-8'))
    if job['kind']=='market':
        import finpy_tse as tse
        from workflow import symbol_key
        def sectors(catalog):
            return [str(r['Sector']).strip() for ticker,r in catalog.iterrows() if symbol_key(str(ticker))==symbol_key(job['symbol']) and isinstance(r.get('Sector'),str) and r['Sector'].strip()]
        print('market step: adjusted history', file=sys.stderr, flush=True)
        df=tse.Get_Price_History(stock=job['symbol'],ignore_date=True,adjust_price=True,show_weekday=False,double_date=False)
        print('market step: sector from market watch', file=sys.stderr, flush=True)
        # Market watch also includes funds; never infer a sector from the symbol.
        try:
            watch,_=tse.Get_MarketWatch(save_excel=False)
            matches=sectors(watch)
        except Exception:
            matches=[]
        if not matches:
            print('market step: fallback sector catalog', file=sys.stderr, flush=True)
            catalog=tse.Build_Market_StockList(bourse=True,farabourse=True,payeh=True,detailed_list=True,show_progress=False,save_excel=False,save_csv=False)
            matches=sectors(catalog)
        if len(set(matches))!=1:raise ValueError('صنعت نماد از فهرست رسمی قابل تشخیص نیست؛ دریافت متوقف شد.')
        cols=['Adj Open','Adj High','Adj Low','Adj Close','Volume']
        if df is None or df.empty or not set(cols).issubset(df.columns):raise ValueError('سابقهٔ تعدیل‌شدهٔ معتبر دریافت نشد')
        df=df.sort_index();df=df[~df.index.duplicated(keep='last')]
        rows=[[str(d),'00:00:00',*[float(r[c]) for c in cols]] for d,r in df.iterrows()]
        from core import parse_data
        import csv,io
        buf=io.StringIO();csv.writer(buf).writerows(rows);parse_data(buf.getvalue().encode())
        result={'rows':rows,'sector':matches[0]}
        Path(job['result']).write_text(json.dumps(result,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    else:
        from combined_excel import export_combined
        rows=job['rows']
        df=pd.DataFrame([r[2:] for r in rows],columns=['Adj Open','Adj High','Adj Low','Adj Close','Volume'],index=[r[0] for r in rows])
        df.index.name='Date'
        # These are the canonical merged prices, not a fabricated raw-market feed.
        df['PriceBasis']='adjusted market' if job['source']=='market' else 'manual input; adjustment unverified'
        target=Path(job['target'])
        df.to_csv(target.with_suffix('.csv'),encoding='utf-8-sig')
        title=job['symbol'] if job['source']=='market' else job['symbol']+' — ورودی دستی؛ تعدیل تأیید نشده'
        export_combined(df,title,target)
        if job['source']!='market':
            import zipfile
            patched=target.with_suffix('.labeled.xlsx')
            with zipfile.ZipFile(target) as src,zipfile.ZipFile(patched,'w',zipfile.ZIP_DEFLATED) as dst:
                for item in src.infolist():
                    data=src.read(item.filename)
                    if item.filename.endswith('.xml'):data=data.decode('utf-8').replace('تعدیل‌شده','ورودی فایل؛ تعدیل تأیید نشده').encode('utf-8')
                    dst.writestr(item,data)
            patched.replace(target)

if __name__=='__main__':main(sys.argv[1])
