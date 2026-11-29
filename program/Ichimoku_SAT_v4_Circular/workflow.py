"""Persistent per-symbol data, deterministic merge and backed-up exports."""
import json, re, hashlib, os, shutil
from pathlib import Path
from datetime import datetime
from core import generate, NAMES, parse_data

STORE=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'Ichimoku_Ali_Jazebi'/'profiles_sat_v4'

def symbol_key(symbol):
    return symbol.strip().replace('ي','ی').replace('ك','ک').replace('\u200c','').replace(' ','')

def profile_path(symbol):
    return STORE/(hashlib.sha256(symbol_key(symbol).encode()).hexdigest()+'.json')

def load_profile(symbol):
    path=profile_path(symbol)
    if not path.exists():
        legacy=path.parent.parent/'profiles_sat_v3'/path.name
        if not legacy.exists():legacy=path.parent.parent/'profiles_v2'/path.name
        if legacy.exists():path=legacy
        else:return {'symbol':symbol,'data':{},'selected':list(NAMES),'folder':''}
    try:
        p=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(p['data'],dict) or not isinstance(p['folder'],str):raise ValueError()
        return p
    except (ValueError,KeyError,TypeError) as e:
        raise ValueError('فایل سابقهٔ نماد خراب است؛ برای جلوگیری از حذف اطلاعات، عملیات متوقف شد: '+str(path)) from e

def save_profile(symbol,data,selected,folder,source=None,sector=None,daily_source=None):
    path=profile_path(symbol);path.parent.mkdir(parents=True,exist_ok=True)
    previous=load_profile(symbol)
    if previous.get('data'):
        backup=STORE/'backups'/path.stem/datetime.now().strftime('%Y%m%d_%H%M%S_%f.json')
        backup.parent.mkdir(parents=True,exist_ok=True)
        backup.write_text(json.dumps(previous,ensure_ascii=False),encoding='utf-8')
    content=json.dumps(dict(daily_source=daily_source if daily_source is not None else previous.get('daily_source',previous.get('source','manual')),symbol=symbol,data=data,selected=list(selected),folder=str(folder),source=source if source is not None else previous.get('source','manual'),sector=sector if sector is not None else previous.get('sector','')),ensure_ascii=False)
    temp=path.with_suffix('.tmp');temp.write_text(content,encoding='utf-8')
    if path.exists():shutil.copy2(path,path.with_suffix('.bak'))
    os.replace(temp,path)

def candle_key(row):
    def digits(s):return str(s).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789'))
    date=digits(row[0]);time=digits(row[1])
    parts=re.split(r'[./-]',date)
    if len(parts)!=3 or not all(p.isdigit() for p in parts):
        raise ValueError('برای ادغام، تاریخ باید به صورت سال/ماه/روز باشد: '+date)
    y,m,d=map(int,parts)
    if not (1000<=y<=2500 and 1<=m<=12 and 1<=d<=31):raise ValueError('تاریخ نامعتبر: '+date)
    t=time.split(':')
    if len(t) not in (2,3) or not all(p.isdigit() for p in t):raise ValueError('ساعت نامعتبر: '+time)
    h,mi=map(int,t[:2]);sec=int(t[2]) if len(t)==3 else 0
    if not (0<=h<24 and 0<=mi<60 and 0<=sec<60):raise ValueError('ساعت نامعتبر: '+time)
    return y,m,d,h,mi,sec

def merge_data(old,new):
    result={k:[list(r) for r in v] for k,v in old.items()}
    added=updated=0
    for key,rows in new.items():
        combined={}
        for row in old.get(key,[]):combined[candle_key(row)]=list(row)
        old_eras={k[0]>=1700 for k in combined}
        new_eras={candle_key(r)[0]>=1700 for r in rows}
        if len(old_eras|new_eras)>1:
            raise ValueError('تقویم تاریخ‌های قبلی و جدید متفاوت است؛ ادغام شمسی و میلادی مجاز نیست')
        for row in rows:
            stamp=candle_key(row)
            if stamp not in combined:added+=1
            elif combined[stamp][2:]!=row[2:]:updated+=1
            combined[stamp]=list(row)
        result[key]=[combined[k] for k in sorted(combined)]
    return result,added,updated

def read_folder(path):
    data={}
    for file in sorted(Path(path).rglob('*')):
        if not file.is_file() or file.suffix.lower() not in ('.csv','.txt'):continue
        key=next((k for k in NAMES if re.search(r'(?:^|[-_ /])'+k+r'(?:[._ /-]|$)',file.name.lower())),None)
        if key:
            if key in data:raise ValueError('چند فایل برای تایم‌فریم '+NAMES[key]+' وجود دارد؛ فقط پوشهٔ دادهٔ جدید را انتخاب کنید')
            data[key]=parse_data(file.read_bytes(),min_rows=1)
    if not data:raise ValueError('فایل تایم‌فریم با نام استاندارد در پوشه پیدا نشد')
    return data

def safe_generate(data,selected,symbol,folder,daily=False):
    for key in selected:
        if key in data and len(data[key])<52:raise ValueError('برای محاسبهٔ '+NAMES[key]+' مجموعاً حداقل ۵۲ کندل لازم است؛ داده ذخیره شده است')
    folder=Path(folder)
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',symbol).strip(' .') or 'Symbol'
    targets=[folder/(name+'_Dashboard_Final.xlsx'),folder/(name+'_Dashboard.png')]
    existing=[p for p in targets if p.exists()]
    if existing:
        backup=folder/'backups'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        backup.mkdir(parents=True,exist_ok=True)
        for p in existing:shutil.copy2(p,backup/p.name)
    return generate(data,selected,symbol,folder,daily=daily)
