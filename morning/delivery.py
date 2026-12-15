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

def gate(preview):
    t=now();day=t.date().isoformat();start,end=bounds(day)
    if not preview:
        if not start-dt.timedelta(minutes=10)<=t<end:return
        if not ready(day)[0]:return
    with open(E['GITHUB_OUTPUT'],'a') as f:print('day='+day,file=f)

def telegram(payload,boundary):
    conn=http.client.HTTPSConnection('api.telegram.org',timeout=100)
    try:
        conn.request('POST','/bot'+E['BOT']+'/sendVideo',payload,{'Content-Type':'multipart/form-data; boundary='+boundary})
        r=conn.getresponse();return r.status,json.loads(r.read())
    finally:conn.close()

def publish(day):
    start,end=bounds(day)
    if not start-dt.timedelta(minutes=10)<=now()<end:raise RuntimeError('Outside delivery window')
    if not E.get('BOT') or not E.get('CHAT'):raise RuntimeError('Missing REPORT_BOT_TOKEN or REPORT_CHANNEL_ID')
    cfg=json.loads(Path('config.json').read_text());video=Path('morning.mp4').read_bytes()
    if cfg['date']!=day or not 100000<len(video)<49000000:raise RuntimeError('Wrong file or date')
    b=uuid.uuid4().hex
    fields=dict(chat_id=E['CHAT'].strip(),caption=cfg['caption'],parse_mode='HTML',supports_streaming='true')
    head=''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k,v in fields.items())
    body=(head+f'--{b}\r\nContent-Disposition: form-data; name="video"; filename="morning-{day}.mp4"\r\nContent-Type: video/mp4\r\n\r\n').encode()+video+f'\r\n--{b}--\r\n'.encode()
    time.sleep(max(0,(start-now()).total_seconds()))
    allowed,sha=ready(day)
    if not allowed:return
    if not start<=now()<end:raise RuntimeError('Outside delivery window')
    digest=hashlib.sha256(video).hexdigest()
    lock=save(day,sha,'in_flight',digest=digest)
    if not start<=now()<end:raise RuntimeError('Window closed before send')
    try:code,r=telegram(body,b)
    except Exception:raise RuntimeError('Telegram response unknown. Check channel; no retry.') from None
    if code==200 and r.get('ok') is True and r.get('result',{}).get('message_id'):
        mid=r['result']['message_id'];print('Telegram confirmed:',mid,flush=True)
        save(day,lock,'sent',message_id=mid,digest=digest);return
    if code in (400,401,403,404,413,429) and r.get('ok') is False and r.get('error_code')==code:
        delay=max(30,int(r.get('parameters',{}).get('retry_after',30)))
        save(day,lock,'rejected',code=code,retry_after=time.time()+delay)
        raise RuntimeError(f'Telegram explicitly rejected: {code}')
    raise RuntimeError('Ambiguous send. Check Telegram. No retry.')

if __name__=='__main__':
    if sys.argv[1]=='gate':gate(E.get('GITHUB_EVENT_NAME')=='workflow_dispatch')
    elif sys.argv[1]=='send' and E.get('GITHUB_EVENT_NAME')=='schedule' and E.get('GITHUB_REF')=='refs/heads/main' and E.get('GITHUB_RUN_ATTEMPT')=='1':publish(sys.argv[2])
    else:raise SystemExit('Sending is restricted to the daily schedule')
