"""Copy an already verified album; never build or retry a Telegram post."""
import base64, hashlib, json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

e=os.environ; tz=ZoneInfo('Asia/Tehran'); now=lambda:datetime.now(tz)
hour={'0 8 * * *':11,'0 19 * * *':22}[e['SLOT']]
start=now().replace(hour=hour,minute=30,second=0,microsecond=0)
end=start+timedelta(minutes=15)
def window(): return start<=now()<end
if not window(): sys.exit('Outside Tehran slot; not sent')
state=json.loads(Path('monthly-markets/channel-state.json').read_text()); quotes=state.get('last'); receipt=state.get('receipt') or {}; ids=receipt.get('message_ids',[])
if state.get('pending') or not quotes or hashlib.sha256(json.dumps(quotes,sort_keys=True).encode()).hexdigest()[:16]!=receipt.get('album'): sys.exit('No matching verified receipt')
if len(ids)!=9 or not all(type(i) is int and i>0 for i in ids) or ids!=sorted(set(ids)):sys.exit('Invalid source IDs')
if not all(0<=now().timestamp()-v[0] for v in quotes.values()) or now().timestamp()-max(v[0] for v in quotes.values())>3600: sys.exit('No recent observation; not sent')
if not e['SOURCE'] or not e['BOT'] or e['SOURCE'].lower()=='@charsooyebazarbourse':sys.exit('Invalid route')
# Resolve both chats without sending; numeric IDs can alias the public username.
def tg(method,body):
 try:
  r=requests.post('https://api.telegram.org/bot'+e['BOT']+'/'+method,json=body,timeout=(10,50),allow_redirects=False); data=r.json(); assert r.ok and data.get('ok');return data['result']
 except Exception:sys.exit('Telegram '+method+' not verified. Do not retry delivery.')
src=tg('getChat',{'chat_id':e['SOURCE']})['id']; dst=tg('getChat',{'chat_id':'@CharsooyeBazarBourse'})['id']; assert src!=dst
# A slot branch is both a one-use reservation and a durable journal, off main.
gh=requests.Session();gh.headers['Authorization']='Bearer '+e['GH_TOKEN'];api=e['GITHUB_API_URL']+'/repos/'+e['GITHUB_REPOSITORY'];branch='charsoo-slots/'+start.strftime('%Y-%m-%d-%H%M');sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
if not window():sys.exit('Slot expired before reservation')
r=gh.post(api+'/git/refs',json={'ref':'refs/heads/'+branch,'sha':sha},timeout=15);r.raise_for_status()
rec=dict(album=receipt['album'],source=src,destination=dst,source_ids=ids,run=e['GITHUB_RUN_ID'],slot=start.isoformat(),status='pending')
def record(prev=None):
 payload=dict(branch=branch,message='Public album '+rec['status']+' [skip ci]',content=base64.b64encode(json.dumps(rec,indent=2).encode()).decode());
 if prev:payload['sha']=prev
 r=gh.put(api+'/contents/sent/charsoo-public-slot.json',json=payload,timeout=20);r.raise_for_status();return r.json()['content']['sha']
prev=record()
if not window():rec['status']='expired_without_send';record(prev);sys.exit('Slot expired')
result=tg('copyMessages',dict(chat_id=dst,from_chat_id=src,message_ids=ids));dest=[m['message_id'] for m in result];assert len(dest)==9 and len(set(dest))==9 and all(type(i) is int and i>0 for i in dest), 'Partial copy: inspect channel; do not retry'
rec.update(status='sent',destination_ids=dest);record(prev)
