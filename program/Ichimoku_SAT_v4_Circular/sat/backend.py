"""Isolated finpy calls: timeouts and cancellation also cover library retry loops."""
import multiprocessing as mp
import time, json, re, hashlib, html
from pathlib import Path


def safe_name(text):
    clean=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(text)).strip(' .')[:90]
    return (clean or 'symbol')+'_'+hashlib.sha1(str(text).encode()).hexdigest()[:8]


def symbol_folder(text):
    """Readable Windows-safe directory; retain a hash only for unsafe names."""
    raw=str(text)
    clean=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', raw).strip(' .')[:90]
    reserved={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
    if not clean or clean!=raw or clean.split('.')[0].upper() in reserved:
        return safe_name(raw)
    return clean


def readable_error(exc):
    text=str(exc)
    if '<html' in text.lower() or '</table>' in text.lower() or '<!doctype' in text.lower():
        return 'منبع بازار به‌جای داده، صفحهٔ HTML برگرداند؛ احتمال اختلال سرویس یا محدودیت اتصال وجود دارد.'
    return html.unescape(re.sub('<[^>]+>', ' ', text))[:450]


def worker(kind, argument, target, pipe):
    try:
        if kind=='manual':
            from manual_import import convert_manual
            convert_manual(argument,target)
            pipe.send((True,str(target)))
            return
        import finpy_tse as tse
        if kind in ('catalog', 'watch'):
            if kind=='watch':
                result=tse.Get_MarketWatch(save_excel=False)
                df=result[0] if isinstance(result,tuple) else result
            else:
                df=tse.Build_Market_StockList(bourse=True,farabourse=True,payeh=True,
                    detailed_list=True,show_progress=False,save_excel=False,save_csv=False)
            if df is None or df.empty or 'Sector' not in df: raise ValueError('فهرست معتبر دریافت نشد')
            records=[]
            for ticker,r in df.iterrows():
                sector=r['Sector']
                if not isinstance(sector,str) or not sector.strip(): sector='بدون طبقه‌بندی'
                records.append({'ticker':str(ticker),'sector':sector,'name':str(r.get('Name',''))})
            Path(target).write_text(json.dumps(records,ensure_ascii=False),encoding='utf-8')
        else:
            df=tse.Get_Price_History(stock=argument,ignore_date=True,adjust_price=True,double_date=True)
            if df is None or df.empty: raise ValueError('سابقه‌ای دریافت نشد')
            if not {'High','Low','Close','Final'}.issubset(df.columns): raise ValueError('ستون‌های قیمت ناقص است')
            df=df.sort_index();df=df[~df.index.duplicated(keep='last')]
            p=Path(target);p.parent.mkdir(parents=True,exist_ok=True)
            temp=p.with_suffix('.tmp.csv');df.to_csv(temp,encoding='utf-8-sig');temp.replace(p)
            try:
                from combined_excel import export_combined
                export_combined(df,argument,p.with_suffix('.xlsx'))
            except Exception as exc:
                raise RuntimeError('CSV ذخیره شد، اما ساخت اکسل ناموفق بود: '+str(exc)) from exc
        pipe.send((True,str(target)))
    except Exception as exc:
        pipe.send((False,readable_error(exc)))
    finally: pipe.close()


def call(kind,argument,target,cancel,timeout=240):
    ctx=mp.get_context('spawn');rx,tx=ctx.Pipe(duplex=False)
    proc=ctx.Process(target=worker,args=(kind,argument,str(target),tx));proc.start();tx.close()
    started=time.monotonic()
    try:
        while True:
            if cancel.is_set(): raise RuntimeError('عملیات متوقف شد')
            if rx.poll(.15):
                ok,result=rx.recv()
                if not ok: raise RuntimeError(result)
                return result
            if not proc.is_alive(): raise RuntimeError('فرایند دریافت داده بسته شد')
            if time.monotonic()-started>timeout: raise TimeoutError('مهلت اتصال تمام شد؛ دوباره تلاش کنید')
    finally:
        if proc.is_alive(): proc.terminate()
        proc.join();rx.close()
