"""Ordered delivery; one active job and one build at a time."""
from pathlib import Path
import io, json, math, os, sys, tempfile, time
import requests
from PIL import Image
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE/'program'))


def outputs(folder, symbol):
    names=[s.replace('{symbol}',symbol) for s in json.loads((BASE/'manifest.json').read_text('utf8'))]
    if any(not (folder/n).is_file() or not (folder/n).stat().st_size for n in names):
        raise ValueError('مجموعهٔ فایل‌ها ناقص است')
    paths=[folder/n for n in names if not n.startswith('Audit/')]
    assert len(paths)==27
    def priority(p):
        if p.name.endswith('_Dashboard.png'): return 0
        return {'.png':1,'.jpg':1,'.pdf':2,'.docx':3,'.xlsx':4}.get(p.suffix,5)
    return sorted(paths,key=priority)


def photo(path):
    # Telegram photo limits: aspect ratio <=20 and width + height <=10000.
    with Image.open(path) as img:
        img.thumbnail((4600,4600),Image.Resampling.LANCZOS)
        img=img.convert('RGB');w,h=img.size
        if max(w,h)>19*min(w,h):
            canvas=Image.new('RGB',(max(w,math.ceil(h/19)),max(h,math.ceil(w/19))),'white');canvas.paste(img,((canvas.width-w)//2,(canvas.height-h)//2));img=canvas
        buf=io.BytesIO();img.save(buf,'JPEG',quality=92,optimize=True)
        while buf.tell()>9_500_000:
            img=img.resize((max(1,img.width*3//4),max(1,img.height*3//4)),Image.Resampling.LANCZOS)
            buf=io.BytesIO();img.save(buf,'JPEG',quality=90)
        buf.seek(0);return buf


class Telegram:
    def __init__(self,token,chat):
        self.url='https://api.telegram.org/bot'+token+'/'; self.chat=chat; self.http=requests.Session()
        self.proxies={'https':os.environ['REPORT_TELEGRAM_PROXY']} if os.environ.get('REPORT_TELEGRAM_PROXY') else None
    def call(self,method,params,stream=None,field=None,name=None):
        for i in range(6):
            if stream:stream.seek(0)
            try:
                r=self.http.post(self.url+method,data={'chat_id':self.chat,**params},files={field:(name,stream)} if stream else None,timeout=(15,25) if method=='getChat' else (20,240),proxies=self.proxies)
                j=r.json()
                if not isinstance(j,dict) or 'ok' not in j: raise ValueError()
            except (requests.RequestException,ValueError) as exc:
                if method=='getChat':
                    if isinstance(exc,ValueError) and 'r' in locals():
                        detail=f'not a Telegram API reply (HTTP {r.status_code})'
                    else: detail=type(exc).__name__
                    raise RuntimeError('Telegram getChat: '+detail+'; no report sent.') from None
                raise RuntimeError('Telegram delivery unknown; stopped to avoid an automatic duplicate.') from None
            if j.get('ok'):return
            if r.status_code==429 and i<5:time.sleep(int(j.get('parameters',{}).get('retry_after',30))+1);continue
            raise RuntimeError('Telegram: '+str(j.get('description',r.status_code)))
    def send(self,path,caption):
        if path.suffix.lower() in ('.png','.jpg','.jpeg'):
            with photo(path) as f:self.call('sendPhoto',{'caption':caption},f,'photo',path.stem+'.jpg')
        else:
            if path.stat().st_size>=50_000_000:raise ValueError('فایل از حد ارسال تلگرام بزرگ‌تر است: '+path.name)
            with path.open('rb') as f:self.call('sendDocument',{'caption':caption},f,'document',path.name)
        time.sleep(1.15)


def slice_rows(rows,job):
    width=max(1,math.ceil(len(rows)/30));lo=(job-1)*width;hi=min(job*width,len(rows));return range(lo,hi),hi<len(rows)


def main():
    from studio_service import process
    rows=[s.strip() for s in Path('symbols.txt').read_text('utf-8-sig').splitlines() if s.strip()]
    if not rows:raise ValueError('symbols.txt خالی است')
    if os.environ['MODE']=='test':rows=rows[:1]
    token=os.environ.pop('REPORT_BOT_TOKEN','').strip();chat=os.environ.pop('REPORT_CHANNEL_ID','').strip()
    if not token or not chat:raise RuntimeError('Set REPORT_BOT_TOKEN and REPORT_CHANNEL_ID in Actions secrets.')
    tg=Telegram(token,chat);tg.call('getChat',{})
    indices,more=slice_rows(rows,int(os.environ['BATCH'])); failures=[]
    for idx in indices:
        symbol=rows[idx]; print(f'[{idx+1}/{len(rows)}] {symbol}',flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            try:
                image,_=process('market',None,symbol,root=Path(tmp));folder=Path(image).parent;paths=outputs(folder,symbol)
            except Exception as e:
                print('BUILD FAILED:',symbol,str(e)[-1500:],flush=True);failures.append(f'{idx+1}: {symbol}');continue
            for n,p in enumerate(paths,1):
                print(f'Sending {idx+1}: {n}/27 {p.name}',flush=True)
                tg.send(p,f'{idx+1}/{len(rows)} · {symbol} · {folder.name.rsplit("_",1)[-1]}\n{n}/27 · {p.name}')
    summary='نمادهای ناموفق در تولید: '+('، '.join(failures) if failures else 'هیچ‌کدام')
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as f:print(summary,file=f)
    if failures and os.environ['MODE']=='test':raise RuntimeError(summary)
    if failures:print('::warning::'+summary,flush=True)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('more='+str(more).lower(),file=f)

if __name__=='__main__':main()
