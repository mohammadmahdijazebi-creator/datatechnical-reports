"""One durable, compare-and-swap delivery record per Tehran date."""
import base64,datetime as dt,hashlib,http.client,json,os,sys,time,uuid
from pathlib import Path
from zoneinfo import ZoneInfo
E=os.environ
TZ=ZoneInfo('Asia/Tehran')
BR='charsoo-morning-state-v1'
def now():return dt.datetime.now(TZ)

def github(method,path,body=None,missing=False):
    conn=http.client.HTTPSConnection('api.github.com',timeout=25)
    try:
        conn.request(method,'/repos/'+E['GITHUB_REPOSITORY']+'/'+path,json.dumps(body).encode() if body else None,{'Authorization':'Bearer '+E['GH_TOKEN'],'User-Agent':'CharsooMorning','Content-Type':'application/json','Cache-Control':'no-cache'})
        r=conn.getresponse();data=r.read()
        if r.status==404 and missing:return None
        if r.status not in (200,201):raise RuntimeError(f'GitHub state HTTP {r.status}; stopped')
        return json.loads(data)
    finally:conn.close()

def state(day):
    if not github('GET','git/ref/heads/'+BR,missing=True):
        github('POST','git/refs',dict(ref='refs/heads/'+BR,sha=E['GITHUB_SHA']))
    item=github('GET',f'contents/morning-journal/{day}.json?ref={BR}',missing=True)
    if item is None:return {},None
    record=json.loads(base64.b64decode(item['content']))
    if record.get('date')!=day:raise RuntimeError('Invalid journal')
    return record,item['sha']

def save(day,sha,status,**meta):
    record=dict(date=day,status=status,run=E['GITHUB_RUN_ID'],time=now().isoformat(),**meta)
    body=dict(branch=BR,message=f'Morning {day}: {status}',content=base64.b64encode(json.dumps(record).encode()).decode())
    if sha:body['sha']=sha
    return github('PUT',f'contents/morning-journal/{day}.json',body)['content']['sha']

def ready(day):
    r,sha=state(day)
    if not sha:return True,None
    if r.get('status')=='sent':print('Already sent:',r['message_id']);return False,None
    if r.get('status')=='rejected':return time.time()>=r['retry_after'],sha
    raise RuntimeError('IN FLIGHT / UNKNOWN: check the Telegram channel manually. No retry.')

def bounds(day):
    start=dt.datetime.fromisoformat(day+'T07:00:00').replace(tzinfo=TZ)
    return start,start+dt.timedelta(hours=1)

def gate(test):
    t=now();day=t.date().isoformat();start,end=bounds(day)
    if test:
        record,sha=state('manual-tests')
        if sha and record.get('status') not in ('sent','rejected'):
            raise RuntimeError('Previous TEST uncertain. Inspect Telegram before any more tests.')
        if record.get('run')==E['GITHUB_RUN_ID']:return
        if time.time()<record.get('retry_after',0):raise RuntimeError('Wait for Telegram cooldown')
        base=dt.date(2026,12,16)
        current=(t.date()-base).days
        size=1000 if Path('bank1000.zip').is_file() else 20
        n=record.get('index',current+size//2-1)+1
        while (n-current)%size in (0,1,size-1) or (n-record.get('index',current))%size==0:n+=1
        day=(base+dt.timedelta(days=n)).isoformat()
        Path('manual.json').write_text(json.dumps(dict(index=n,sha=sha,run=E['GITHUB_RUN_ID'])))
    else:
        if not start-dt.timedelta(minutes=10)<=t<end:
            print('DAILY outside Tehran window; no send');return
        if not ready(day)[0]:return
    with open(E['GITHUB_OUTPUT'],'a') as f:print('day='+day,file=f)

def telegram(payload,boundary):
    conn=http.client.HTTPSConnection('api.telegram.org',timeout=100)
    try:
        conn.request('POST','/bot'+E['BOT']+'/sendVideo',payload,{'Content-Type':'multipart/form-data; boundary='+boundary})
        r=conn.getresponse();return r.status,json.loads(r.read())
    finally:conn.close()

def publish(day,test=False):
    start,end=bounds(day)
    if not test and not start-dt.timedelta(minutes=10)<=now()<end:raise RuntimeError('Outside delivery window')
    if not E.get('BOT') or not E.get('CHAT'):raise RuntimeError('Missing REPORT_BOT_TOKEN or REPORT_CHANNEL_ID')
    cfg=json.loads(Path('config.json').read_text());video=Path('morning.mp4').read_bytes()
    if cfg['date']!=day or not 100000<len(video)<49000000:raise RuntimeError('Wrong file or date')
    b=uuid.uuid4().hex
    fields=dict(chat_id=E['CHAT'].strip(),caption=cfg['caption'],parse_mode='HTML',supports_streaming='true')
    head=''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k,v in fields.items())
    body=(head+f'--{b}\r\nContent-Disposition: form-data; name="video"; filename="morning-{day}.mp4"\r\nContent-Type: video/mp4\r\n\r\n').encode()+video+f'\r\n--{b}--\r\n'.encode()
    digest=hashlib.sha256(video).hexdigest()
    key=day;meta={'digest':digest}
    if test:
        plan=json.loads(Path('manual.json').read_text())
        if plan['run']!=E['GITHUB_RUN_ID'] or (dt.date.fromisoformat(day)-dt.date(2026,12,16)).days!=plan['index']:raise RuntimeError('Wrong test plan')
        key='manual-tests';sha=plan['sha'];meta['index']=plan['index']
        r,current=state(key)
        if sha!=current or (current and r.get('status') not in ('sent','rejected')):raise RuntimeError('TEST state changed; stopped')
    else:
        time.sleep(max(0,(start-now()).total_seconds()))
        allowed,sha=ready(day)
        if not allowed:return
        if not start<=now()<end:raise RuntimeError('Outside delivery window')
    lock=save(key,sha,'in_flight',**meta)
    if not test and not start<=now()<end:raise RuntimeError('Window closed before send')
    try:code,r=telegram(body,b)
    except Exception:raise RuntimeError('Telegram response unknown. Check channel; no retry.') from None
    if code==200 and r.get('ok') is True and r.get('result',{}).get('message_id'):
        mid=r['result']['message_id'];print('Telegram confirmed:',mid,flush=True)
        save(key,lock,'sent',message_id=mid,**meta);return
    if code in (400,401,403,404,413,429) and r.get('ok') is False and r.get('error_code')==code:
        delay=max(30,int(r.get('parameters',{}).get('retry_after',30)))
        save(key,lock,'rejected',code=code,retry_after=time.time()+delay,**meta)
        raise RuntimeError(f'Telegram explicitly rejected: {code}')
    raise RuntimeError('Ambiguous send. Check Telegram. No retry.')

if __name__=='__main__':
    event=E.get('GITHUB_EVENT_NAME');mode=E.get('MODE') if event=='workflow_dispatch' else 'DAILY' if event=='schedule' else None
    if mode not in ('TEST','DAILY') or E.get('GITHUB_REF')!='refs/heads/main' or E.get('GITHUB_RUN_ATTEMPT')!='1':raise SystemExit('Invalid trigger')
    if sys.argv[1]=='gate':gate(mode=='TEST')
    elif sys.argv[1]=='send':publish(sys.argv[2],mode=='TEST')
    else:raise SystemExit('Invalid command')
