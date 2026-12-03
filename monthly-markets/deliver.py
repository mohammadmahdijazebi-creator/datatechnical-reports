"""Persist an intent on the default branch BEFORE a single Telegram request."""
import json, os, subprocess, sys, hashlib, tempfile, time, uuid
from pathlib import Path
from contextlib import ExitStack
import requests
root=Path(__file__).resolve().parent
statefile=root/'channel-state.json';out=root/'output';env=os.environ

def git(*args, data=None, index=None):
    opts = dict(os.environ)
    if index is not None:
        opts['GIT_INDEX_FILE'] = str(index)
    return subprocess.run(['git', *args], cwd=root, input=data, stdout=subprocess.PIPE,
                          env=opts, check=True).stdout.strip().decode()


def persist(state):
    # Compare the journal itself, not the checkout's (possibly stale) branch tip.
    path = git('rev-parse', '--show-prefix') + statefile.name
    ref = 'refs/heads/' + env['BRANCH']
    old = git('hash-object', str(statefile)) if statefile.exists() else None
    raw = (json.dumps(state, indent=2) + '\n').encode()
    new = git('hash-object', '-w', '--stdin', data=raw)
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / 'index'
        for attempt in range(8):
            try:
                git('fetch', '--no-tags', '--depth=1', 'origin', ref)
                tip = git('rev-parse', 'FETCH_HEAD')
                entry = git('ls-tree', tip, '--', statefile.name)
                current = entry.split()[2] if entry else None
                if current == new:  # A push succeeded but its acknowledgement was lost.
                    statefile.write_bytes(raw)
                    return
                if current != old:
                    sys.exit('Journal changed concurrently; no overwrite or Telegram retry.')
                git('read-tree', tip, index=index)
                git('update-index', '--add', '--cacheinfo', '100644', new, path, index=index)
                tree = git('write-tree', index=index)
                commit = git('commit-tree', tree, '-p', tip, '-m',
                             'Record market album delivery state [skip ci]')
                git('push', 'origin', commit + ':' + ref)  # No force: retry if tip moved.
                statefile.write_bytes(raw)
                return
            except subprocess.CalledProcessError:
                if attempt == 7:
                    raise
                time.sleep(min(2 ** attempt, 8))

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
    older = [k for k,v in last.items() if k in quotes and quotes[k][0] < v[0]]
    if older:
        for k in older:
            print(f'Stale feed for {k}: got {quotes[k][0]}, last delivered {last[k][0]}')
        print('Album skipped; journal unchanged. The next scheduled run will check again.')
        return
    token=env['TELEGRAM_BOT_TOKEN'];chat=env['TELEGRAM_CHAT_ID'];assert token and chat
    names=['Gold','Silver','Copper','Zinc','Lead','Aluminum','WTI Crude','Daily','Weekly'];bid=hashlib.sha256(json.dumps(quotes,sort_keys=True).encode()).hexdigest()[:16]
    with ExitStack() as stack:
        files={f'p{i}':(n+'.png',stack.enter_context((out/(n+'.png')).open('rb')),'image/png') for i,n in enumerate(names)};media=[{'type':'photo','media':'attach://'+k} for k in files];media[0]['caption']='Market update | '+bid;state['pending']={'id':bid,'quotes':quotes,'reservation':uuid.uuid4().hex};persist(state)
        try:
            reply=requests.post('https://api.telegram.org/bot'+token+'/sendMediaGroup',data={'chat_id':chat,'media':json.dumps(media)},files=files,timeout=(10,90),allow_redirects=False).json();msgs=reply.get('result');assert reply.get('ok') and isinstance(msgs,list) and len(msgs)==9;ids=[m['message_id'] for m in msgs];assert len(set(ids))==9
        except Exception:sys.exit('No verified Telegram receipt. Check channel for album '+bid+' before resolving.')
    state.update(last=quotes,receipt={'album':bid,'message_ids':ids});del state['pending'];persist(state)
if __name__=='__main__':main()
