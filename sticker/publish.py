"""Reserve on GitHub before sending. Never retry an ambiguous Telegram POST."""
import os, sys, requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

def now(): return datetime.now(ZoneInfo('Asia/Tehran'))
def eligible(day):
 n=now(); return n.date().isoformat()==day and (n.hour==0 or (n.hour==1 and n.minute<30))
if sys.argv[1]=='day':
 print(now().date().isoformat()); sys.exit()
day=sys.argv[2]
if not eligible(day): sys.exit('Outside Tehran 00:00–01:29; nothing sent.')
e=os.environ; token=e['BOT']; channel=e['REPORT_CHANNEL_ID'].strip()
if not token or not (channel.startswith('-100') and channel[1:].isascii() and channel[1:].isdigit()): sys.exit('Missing bot or invalid numeric main channel ID; nothing sent.')
def api(method,data,files=None):
 try:
  r=requests.post('https://api.telegram.org/bot'+token+'/'+method,data=data,files=files,timeout=(10,60),allow_redirects=False); j=r.json()
 except Exception: sys.exit('Unverified Telegram response; no retry.')
 if r.status_code!=200 or j.get('ok')!=True: sys.exit('Telegram did not confirm '+method+'; no retry.')
 return j['result']
c=api('getChat',{'chat_id':channel})
if c.get('type')!='channel' or c.get('id')!=int(channel): sys.exit('Main channel verification failed; nothing sent.')
url='https://api.github.com/repos/'+e['GITHUB_REPOSITORY']+'/git'; hdr={'Authorization':'Bearer '+e['GH_TOKEN'],'Accept':'application/vnd.github+json'}
tag='tags/charsoo-calendar/'+day
# Creating (not updating) a unique ref is atomic across duplicate triggers.
r=requests.post(url+'/refs',headers=hdr,json={'ref':'refs/'+tag,'sha':e['GITHUB_SHA']},timeout=20)
if r.status_code==422 and requests.get(url+'/ref/'+tag,headers=hdr,timeout=20).status_code==200: sys.exit('Already reserved. Check channel and previous run; nothing resent.')
if r.status_code!=201: sys.exit('Reservation not confirmed. Nothing sent.')
if not eligible(day): sys.exit('Window closed after reservation. Nothing sent.')
with Path('calendar.webm').open('rb') as f: msg=api('sendSticker',{'chat_id':c['id']},{'sticker':('calendar.webm',f,'video/webm')})
assert msg['chat']['id']==c['id'] and msg['sticker']['is_video'] and msg['message_id']>0
print('Confirmed message',msg['message_id'],'for',day)
