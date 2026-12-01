"""Persist an intent on the default branch BEFORE a single Telegram request."""
import json, os, subprocess, sys, hashlib
from pathlib import Path
from contextlib import ExitStack
import requests
root=Path(__file__).resolve().parent
statefile=root/'channel-state.json';out=root/'output';env=os.environ

def persist(state):
    statefile.write_text(json.dumps(state,indent=2)+'\n');subprocess.run(['git','add','--',str(statefile)],check=True);subprocess.run(['git','commit','-m','Record market album delivery state [skip ci]'],check=True);subprocess.run(['git','push','origin',f'HEAD:refs/heads/{env["BRANCH"]}'],check=True)

def main():
    state=json.loads(statefile.read_text()) if statefile.exists() else {};pending=state.get('pending');action=env.get('RESOLVE','') or 'normal'
    if pending:
        if action=='normal' or env.get('VERIFY_ID')!=pending['id']:sys.exit('Delivery uncertain. Verify the channel album: '+pending['id'])
        if action=='confirmed_received':state['last']=pending['quotes']
        elif action!='confirmed_absent':sys.exit('Invalid resolution')
        del state['pending'];persist(state);return
    if action!='normal':sys.exit('Nothing pending')
    market=json.loads((out/'snapshot.json').read_text())['markets'];quotes={n:r['points'][-1] for n,r in market.items()};last=state.get('last',{})
    if quotes==last:print('No new observations; no post.');return
    if any(quotes[k][0]<v[0] for k,v in last.items() if k in quotes):sys.exit('Feed timestamp regressed: skipping album')
    token=env['TELEGRAM_BOT_TOKEN'];chat=env['TELEGRAM_CHAT_ID'];assert token and chat
    names=['Gold','Silver','Copper','Zinc','Lead','Aluminum','WTI Crude','Daily','Weekly'];bid=hashlib.sha256(json.dumps(quotes,sort_keys=True).encode()).hexdigest()[:16]
    with ExitStack() as stack:
        files={f'p{i}':(n+'.png',stack.enter_context((out/(n+'.png')).open('rb')),'image/png') for i,n in enumerate(names)};media=[{'type':'photo','media':'attach://'+k} for k in files];media[0]['caption']='Market update | '+bid;state['pending']={'id':bid,'quotes':quotes};persist(state)
        try:
            reply=requests.post('https://api.telegram.org/bot'+token+'/sendMediaGroup',data={'chat_id':chat,'media':json.dumps(media)},files=files,timeout=(10,90),allow_redirects=False).json();msgs=reply.get('result');assert reply.get('ok') and isinstance(msgs,list) and len(msgs)==9;ids=[m['message_id'] for m in msgs];assert len(set(ids))==9
        except Exception:sys.exit('No verified Telegram receipt. Check channel for album '+bid+' before resolving.')
    state.update(last=quotes,receipt={'album':bid,'message_ids':ids});del state['pending'];persist(state)
if __name__=='__main__':main()
