"""Persist an intent on the default branch BEFORE a single Telegram request."""
import json, os, subprocess, sys, hashlib, time
from pathlib import Path
from contextlib import ExitStack
import requests
root=Path(__file__).resolve().parent
statefile=root/'channel-state.json';out=root/'output';env=os.environ

def git(*args, check=True, capture=False):
    return subprocess.run(['git', *args], check=check, stdout=subprocess.PIPE if capture else None)


def rev(ref):
    return git('rev-parse', ref, capture=True).stdout.decode().strip()


def ancestor(a, b):
    code = git('merge-base', '--is-ancestor', a, b, check=False).returncode
    if code not in (0, 1): raise RuntimeError('Cannot verify branch history')
    return code == 0


def persist(state):
    # No Telegram operation in this function. Retry only this Git checkpoint.
    target = 'refs/heads/' + env['BRANCH']
    git('check-ref-format', target)
    base = rev('HEAD')
    statefile.write_text(json.dumps(state, indent=2) + '\n')
    git('add', '--', str(statefile))
    git('commit', '--only', '-m', 'Record market album delivery state [skip ci]', '--', str(statefile))
    for delay in (1, 2, 4, 8, 16, 0):
        if git('push', 'origin', 'HEAD:' + target, check=False).returncode == 0: return
        if git('fetch', '--no-tags', 'origin', target, check=False).returncode == 0:
            remote, local = rev('FETCH_HEAD'), rev('HEAD')
            if remote == local: return  # lost push response, commit reached main
            if not ancestor(base, remote): raise RuntimeError('Branch history diverged; stopping safely')
            if not ancestor(remote, local):
                common = rev(git('merge-base', local, remote, capture=True).stdout.decode().strip())
                paths = git('diff', '--name-only', '--no-renames', '-z', common, remote, capture=True).stdout.split(b'\0')
                if any(p and not p.startswith((b'sent/', b'market-progress/')) for p in paths):
                    raise RuntimeError('Concurrent non-archive change; refusing to overwrite album state')
                acknowledged = ancestor(local, remote)
                git('merge', '--no-edit', remote)
                if acknowledged: return
        if delay: time.sleep(delay)
    raise RuntimeError('Could not verify Git checkpoint; no Telegram retry')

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
