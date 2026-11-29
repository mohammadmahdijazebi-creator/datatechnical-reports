"""Additive integration, isolated report process and dated export runs."""
import json, subprocess, sys, tempfile, re
from pathlib import Path
from datetime import datetime
from workflow import safe_generate
ROOT=Path(__file__).resolve().parent
SUFFIXES=['.csv','.xlsx','_01_Chart.jpg','_02_Data.jpg','_03_Tenkan_9_7_3.jpg','_04_Combined_Time.jpg','_04_Combined_Time.txt','_05_Neely_Channel.jpg','_06_CashData.csv','_06_Cash_Wave_Targets.jpg','_07_Equilibrium.png','_07_Equilibrium_history.csv','_07_Equilibrium_summary.json','_07_Equilibrium_zones.csv','_09_Ichimoku_Regression.jpg','_10_Divergence_Heatmap.jpg']

def safe_part(text):
    text=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',str(text)).strip(' .')[:90] or 'symbol'
    if text.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}:text='_'+text
    return text

def call_worker(job,timeout=900):
    with tempfile.TemporaryDirectory(prefix='ichimoku_sat_') as tmp:
        request=Path(tmp)/'request.json';result=Path(tmp)/'result.json'
        job=dict(job,result=str(result));request.write_text(json.dumps(job,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        flags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0
        try:
            proc=subprocess.run([sys.executable,str(ROOT/'sat_worker.py'),str(request)],capture_output=True,encoding='utf-8',errors='replace',timeout=timeout,creationflags=flags,env={**__import__('os').environ,'PYTHONIOENCODING':'utf-8'})
        except subprocess.TimeoutExpired as exc:
            log=exc.stderr or b''
            if isinstance(log,bytes):log=log.decode('utf8','replace')
            stages=[s.strip() for s in log.splitlines() if s.startswith('market step:')]
            raise RuntimeError(f'Timeout ({timeout}s): '+(stages[-1] if stages else str(job['kind']))) from exc
        if proc.returncode:raise RuntimeError(proc.stderr[-5000:] or 'فرایند SAT ناموفق بود')
        return json.loads(result.read_text(encoding='utf-8')) if result.exists() else None

def download_market(symbol):return call_worker(dict(kind='market',symbol=symbol),600)

def generate_bundle(data,selected,symbol,root,source='manual',sector='',daily_source=None):
    if source=='market' and not sector:raise ValueError('صنعت معتبر برای خروجی بورسی لازم است')
    branch=safe_part(sector) if source=='market' else 'manual'
    folder=Path(root)/branch/safe_part(symbol)/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    if source=='market':selected={'1day'}
    paths=safe_generate(data,selected,symbol,folder,daily=source=='market' or selected=={'1day'})
    daily=data.get('1day',[])
    if not daily:return paths,'فقط دو خروجی اصلی ساخته شد؛ دادهٔ روزانه برای SAT موجود نیست.'
    if len(daily)<78:return paths,'دو خروجی اصلی ساخته شد؛ مجموعهٔ کامل SAT حداقل ۷۸ کندل روزانه لازم دارد.'
    target=folder/(safe_part(symbol)+'_SAT.xlsx')
    try:
        call_worker(dict(kind='export',rows=daily,symbol=symbol,target=str(target),source=daily_source or source))
        missing=[suffix for suffix in SUFFIXES if not target.with_name(target.stem+suffix).is_file()]
        warnings=list(folder.glob('*warning.txt'))
        if missing or warnings:raise RuntimeError('خروجی SAT ناقص است: '+', '.join(missing+[p.name for p in warnings]))
        return paths,'مجموعهٔ کامل ۱۸ فایل ساخته شد.'
    except Exception as exc:
        (folder/'INCOMPLETE.txt').write_text(str(exc),encoding='utf-8')
        return paths,'دو خروجی اصلی حفظ شد، اما SAT کامل نشد؛ جزئیات در INCOMPLETE.txt: '+str(exc)[-600:]
