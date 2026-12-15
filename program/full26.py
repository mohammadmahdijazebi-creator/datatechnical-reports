"""Build the shared daily reports, with optional multi-timeframe ZIP outputs."""
from pathlib import Path
from datetime import datetime
import csv, os, shutil, subprocess, sys, tempfile
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'Ichimoku_SAT_v4_Circular'))
from core import generate
from integration import safe_part

def build(data,symbol,folder,notify=lambda message:None,zip_mode=False,*,include_atlas=True):
    if '1day' not in data:raise ValueError('موتور ۲۶ تحلیل به کندل روزانه نیاز دارد؛ تایم روزانه در ورودی نیست')
    if any(len(rows)<52 for rows in data.values()):raise ValueError('برای هر تایم‌فریم حداقل ۵۲ کندل لازم است')
    if safe_part(symbol)!=symbol or not symbol or '_' in symbol:raise ValueError('نام نماد نامعتبر است')
    folder=BASE.parent/'Output' if folder is None else Path(folder).resolve();folder.mkdir(exist_ok=True,parents=True)
    tag=symbol+'_'+datetime.fromisoformat(data['1day'][-1][0].replace('.','-').replace('/','-')).strftime('%Y%m%d')
    target=folder/tag
    if target.exists():raise FileExistsError('پوشهٔ این نماد و تاریخ موجود است؛ برای اجرای مجدد ابتدا آن را جابه‌جا کنید: '+str(target))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage=Path(tmp);prog=stage/'program';shutil.copytree(BASE,prog,ignore=shutil.ignore_patterns('__pycache__','output','.venv','venv','profiles'))
        inputs=stage/'inputs';inputs.mkdir()
        with (inputs/'daily.txt').open('w',newline='',encoding='utf8') as f:
            wr=csv.writer(f);wr.writerow('<Ticker>,<Per>,<DTYYYYMMDD>,<TIME>,<Open>,<High>,<Low>,<Close>,<Vol>,<Openint>'.split(','))
            for date,tm,*v in data['1day']:
                dt=datetime.fromisoformat(date.replace('.','-').replace('/','-'));wr.writerow([symbol,'D',dt.strftime('%Y%m%d'),0,*v,0])
        env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', MPLBACKEND='Agg')
        notify('ساخت ۲۶ تحلیل و گزارش روزانه')
        proc=subprocess.run([sys.executable,str(prog/'main.py'),'--full'],cwd=prog,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
        if proc.returncode:
            log=folder/(tag+'_error_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.log');log.write_text(proc.stdout,encoding='utf-8-sig')
            raise RuntimeError('ساخت گزارش متوقف شد. گزارش کامل: '+str(log)+'\n'+proc.stdout.strip()[-700:])
        out,=(stage/'Outputs').iterdir()
        image=next(out.glob('*_Dashboard.png')).name
        target_image=None
        if zip_mode:
            from zip29 import export,PNG
            analysis=export(data,symbol,stage);target_image=stage/PNG
        if len(data)>1:
            notify('رسم داشبورد چندتایم‌فریمی');_,multi=generate(data,set(data),symbol,stage/'multi',target_image=target_image);image='26_Multi_Timeframe.png';shutil.copy2(multi,out/image)
        if len(list(out.iterdir()))!=26+int(len(data)>1):raise RuntimeError('تعداد خروجی نامعتبر است')
        if zip_mode:
            from zip29 import XLS
            from zip_pages import prepend
            shutil.copy2(target_image,out/target_image.name);shutil.copy2(stage/XLS,out/XLS)
            prepend(out,symbol,analysis,out/image if len(data)>1 else None,data)
        audit=out/'Audit';audit.mkdir();job,=(stage/'work').glob('*/repair.csv');shutil.copy2(job,audit);shutil.copy2(job.with_name('volume_audit.csv'),audit)
        for filename in ('metrics.json','pivots.csv'):
            shutil.copy2(job.parent/'fib'/filename,audit)
        out=out.rename(target)
        if not include_atlas:
            return (next(out.glob('*_Dashboard_Final.xlsx')),out/image), 'ساخت گزارش پایان یافت'
        notify('ساخت تصویر اطلس از نمودارهای همین اجرا')
        atlas=out/'28_Image_Atlas.png'
        tmp_png=stage/atlas.name
        p=subprocess.run([sys.executable,str(BASE/'image_atlas.py'),str(out),'--symbol',symbol,'--out',str(tmp_png)],env=env,capture_output=True,encoding='utf-8',errors='replace')
        if p.returncode:raise RuntimeError('گزارش‌های اصلی ذخیره شدند: '+str(out)+'\nاطلس ساخته نشد: '+p.stderr.strip()[-700:])
        with tmp_png.open('rb') as src, atlas.open('xb') as dst:shutil.copyfileobj(src,dst)
        return (next(out.glob('*_Dashboard_Final.xlsx')),out/image), 'ساخت گزارش پایان یافت'

if __name__=='__main__':
    from studio_service import zip_frames
    data,symbol=zip_frames(sys.argv[1]);print(build(data,symbol,sys.argv[2],zip_mode=True))
