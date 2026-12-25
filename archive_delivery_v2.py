"""Document-level, fail-closed Telegram delivery for main (no network on import)."""
import hashlib, json, os, re, subprocess, time
from pathlib import Path
import requests
from archive_photos import names


def stop(msg):
    raise RuntimeError(msg)


def plan(root):
    result = []
    for folder in sorted((root/'Ready-to-Send').glob('*/*'), key=lambda p: int(p.name.split('-', 1)[0])):
        label = folder.name.split('-', 1)[1]
        docs = sorted(folder.iterdir())
        expected = names(label)
        actual = [p.name for p in docs]
        # Never reinterpret a partially delivered legacy album as a new one.
        if actual != expected or len(actual) != 5:
            stop('Expected four photos and one Excel workbook. Resolve pending legacy delivery first.')
        for i, p in enumerate(docs, 1):
            if not p.is_file() or not 0 < p.stat().st_size <= 9_500_000: stop('Invalid photo')
            data = p.read_bytes()
            if p.suffix=='.xlsx':
                from zipfile import ZipFile
                with ZipFile(p) as book:
                    if 'xl/workbook.xml' not in book.namelist() or book.testzip():stop('Invalid XLSX')
            elif not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'): stop('Invalid JPEG')
            result.append((p, f'{label} · {i}/{len(docs)} · {p.name}', p.relative_to(root).as_posix(), hashlib.sha256(data).hexdigest()))
    if not result: stop('Empty bundle')
    return result


def git(*args): subprocess.run(['git', *args], check=True)


def push_delivery_checkpoint():
    """Retry Git only. Never re-enter the Telegram call or force-push."""
    def rev(ref):
        return subprocess.check_output(['git', 'rev-parse', ref], text=True).strip()

    def ancestor(a, b):
        r = subprocess.run(['git', 'merge-base', '--is-ancestor', a, b])
        if r.returncode not in (0, 1): stop('Cannot verify Git ancestry')
        return r.returncode == 0

    branch = os.environ.get('MAIN', 'main')
    git('check-ref-format', 'refs/heads/' + branch)
    target = 'refs/heads/' + branch
    base = rev('HEAD^')  # parent of the receipt commit just created locally
    aid = os.environ['ARTIFACT_ID']
    protected = ['sent/'+aid+'.txt', 'sent/'+aid+'.v2.json',
                 'archive_delivery_v2.py', 'archive_photos.py', '.github/workflows/archive.yml']
    # Resume steps may lack FILE. Locate the reservation using its artifact ID.
    for state in Path('market-progress').glob('*.json'):
        if str(json.loads(state.read_text()).get('pending_delivery')) == aid:
            protected.append(state.as_posix())
    if not any(p.startswith('market-progress/') for p in protected):
        protected.append('market-progress')
    for delay in (2, 4, 8, 16, 32, 0):
        if subprocess.run(['git', 'push', 'origin', 'HEAD:' + target]).returncode == 0:
            return
        if subprocess.run(['git', 'fetch', '--no-tags', 'origin', target]).returncode == 0:
            remote, head = rev('FETCH_HEAD'), rev('HEAD')
            if remote == head: return  # previous push landed but acknowledgement was lost
            if not ancestor(base, remote): stop('Remote history changed; inspect delivery journal')
            if not ancestor(remote, head):
                shared = subprocess.check_output(['git', 'merge-base', head, remote], text=True).strip()
                # Compare against the common ancestor, not our unpushed receipt.
                # Refuse even clean merges touching this delivery's state or contract.
                changed = subprocess.check_output(['git', 'diff', '--no-renames', '--name-only',
                                                   shared, remote, '--', *protected], text=True).splitlines()
                if changed:
                    stop('Concurrent edit to active delivery; inspect before resuming: '+repr(changed))
                acknowledged = ancestor(head, remote)
                print('Syncing independent Git updates; no Telegram retry', flush=True)
                git('merge', '--no-edit', remote)
                if acknowledged: return
        if delay: time.sleep(delay)
    stop('Checkpoint not verified after bounded Git retries; inspect channel and journal')


class MediaRejected(RuntimeError):
    pass


def compatible(p):
    from io import BytesIO
    try:
        from PIL import Image, ImageOps
    except ImportError:
        # Pending deliveries can run before the workflow installs Python packages.
        import shutil
        exe = shutil.which('magick') or shutil.which('convert')
        if not exe: stop('Install Pillow before pending delivery')
        data = subprocess.check_output([exe, 'jpeg:-', '-auto-orient', '-strip', '-colorspace', 'sRGB', '-resize', '3200x3200>', '-interlace', 'none', '-quality', '90', 'jpeg:-'], input=p.read_bytes(), timeout=60)
        out = BytesIO(data)
    else:
        out = BytesIO()
        with Image.open(p) as src:
            im = ImageOps.exif_transpose(src).convert('RGB')
            im.thumbnail((3200, 3200), Image.Resampling.LANCZOS)
            w,h = im.size
            if max(w,h) > 19*min(w,h):
                side = (max(w,h)+18)//19
                im = ImageOps.pad(im,(max(w,side),max(h,side)),color='white')
            im.save(out,'JPEG',quality=90,subsampling=0)
    if not 0 < out.getbuffer().nbytes <= 9_500_000: stop('Converted JPEG size invalid')
    out.seek(0)
    return out


def report(aid, caption, last, error):
    repo = os.getenv('GITHUB_REPOSITORY','mohammadmahdijazebi-creator/datatechnical-reports')
    url = f'https://github.com/{repo}/blob/main/sent/{aid}.v2.json'
    text = f'{caption} | last confirmed in local journal: {last} | {error}'
    text = ' '.join(text.replace(os.environ['REPORT_BOT_TOKEN'],'[redacted]').split())[:700]
    print('::error::'+(text+' | '+url).replace('%','%25'),flush=True)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as s:
            s.write(f'\n### Telegram delivery stopped\n\n    {text}\n\n[Open journal {aid}]({url}) — verify channel before resuming.\n')


def api(session, token, method, fields, files=None):
    for attempt in range(4):
        try:
            r = session.post('https://api.telegram.org/bot'+token+'/'+method, data=fields, files=files, timeout=(20,240), allow_redirects=False)
        except requests.RequestException as exc:
            raise RuntimeError(f'{method}: {type(exc).__name__}; outcome unknown, no retry') from None
        status = r.status_code
        try:
            j = r.json()
        except ValueError:
            raise RuntimeError(f'{method}: HTTP {status}, invalid JSON; no retry') from None
        if not isinstance(j, dict): stop(f'{method}: HTTP {status}, unexpected body; no retry')
        if status == 200 and j.get('ok') is True and isinstance(j.get('result'), dict):
            return j['result']
        code = j.get('error_code')
        params = j.get('parameters')
        delay = params.get('retry_after') if isinstance(params, dict) else None
        if (status == 429 and j.get('ok') is False and code == 429 and 'result' not in j
                and type(delay) is int and 1 <= delay <= 120 and attempt < 3):
            print(f'{method}: Telegram rejected request (429); waiting {delay+1}s', flush=True)
            time.sleep(delay+1)
            for item in (files or {}).values(): item[1].seek(0)
            if method in ('sendPhoto','sendDocument'):
                from market_cutover import check_current
                check_current()
            continue
        desc = j.get('description')
        desc = desc if isinstance(desc,str) else 'no description'
        reason = f'{method}: HTTP {status}, Telegram code {code if type(code) is int else "unknown"}; {desc.replace(token,"[redacted]")[:240]!r}'
        if (method == 'sendPhoto' and status == 400 and j.get('ok') is False
                and type(code) is int and code == 400 and 'result' not in j
                and desc.lower() in {'bad request: photo_invalid_dimensions','bad request: image_process_failed',
                    'bad request: photo_invalid','bad request: file is too big','bad request: photo_save_file_invalid'}):
            raise MediaRejected(reason)
        stop(reason+'; stopped, inspect journal')


def main():
    aid = os.environ['ARTIFACT_ID']; root = Path(os.getenv('PAYLOAD','payload'))
    if not re.fullmatch('[0-9]+',aid): stop('Bad artifact ID')
    context = ['Preparing delivery', 'unknown']
    try:
        deliver(aid,root,context)
    except Exception as exc:
        report(aid,*context,exc)
        raise


def deliver(aid,root,context):
    receipt = Path('sent')/(aid+'.txt'); receipt.parent.mkdir(exist_ok=True)
    if (receipt.parent/'history'/aid[-2:]/receipt.name).exists(): stop('Archived delivery; do not resend')
    journal = receipt.with_suffix('.v2.json'); started = b'started; do not retry automatically\n'
    if receipt.exists() and receipt.read_bytes() == b'complete\n': return
    if receipt.exists() != journal.exists() or (receipt.exists() and receipt.read_bytes() != started): stop('Legacy or inconsistent receipt; inspect manually')
    docs = plan(root); fp = hashlib.sha256(json.dumps([(k,h) for _,_,k,h in docs], ensure_ascii=False).encode()).hexdigest()
    session = requests.Session(); token = os.environ['REPORT_BOT_TOKEN']; chat = os.environ['REPORT_CHANNEL_ID']
    cid = api(session,token,'getChat',{'chat_id':chat})['id']
    fresh = not journal.exists()
    j = {'artifact':aid,'fingerprint':fp,'chat':cid,'confirmed':[],'in_flight':None} if fresh else json.loads(journal.read_text())
    if j['artifact'] != aid or j['fingerprint'] != fp or j['chat'] != cid: stop('Artifact or destination changed')
    if j['in_flight'] is not None: stop('Uncertain document: '+str(j['in_flight'])+'; inspect channel before reconciliation')
    done = j['confirmed']
    if not isinstance(done,list) or len(done)>len(docs) or any(x['file'] != docs[i][2] or type(x['message_id']) is not int or x['message_id']<=0 for i,x in enumerate(done)): stop('Invalid confirmation prefix')
    def checkpoint():
        journal.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n'); git('add','--',str(journal),str(receipt)); git('commit','-qm','Checkpoint archive delivery '+aid); push_delivery_checkpoint()
    if fresh: receipt.write_bytes(started); checkpoint()
    from market_cutover import check_current
    previous = None
    context[1] = done[-1]['message_id'] if done else 'none'
    for p, caption, key, digest in docs[len(done):]:
        context[0] = caption
        if hashlib.sha256(p.read_bytes()).hexdigest() != digest: stop('Photo changed')
        repaired = j.get('normalize_once') == key
        if j.get('normalize_once') and not repaired: stop('Wrong recovery target')
        workbook = p.suffix=='.xlsx'
        if workbook and repaired:stop('Cannot convert a workbook to JPEG')
        stream = compatible(p) if repaired else p.open('rb')
        if previous != p.parent:
            check_current()
            previous = p.parent
        j['in_flight']=key; checkpoint()  # must reach main before making any sending request
        print('Sending:',aid,caption,'journal: sent/'+aid+'.v2.json',flush=True)
        def send(f):
            with f:
                if workbook:
                    return api(session,token,'sendDocument',{'chat_id':cid,'caption':caption},{'document':(p.name,f,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')})
                return api(session,token,'sendPhoto',{'chat_id':cid,'caption':caption},{'photo':(p.name,f,'image/jpeg')})
        try:
            msg = send(stream)
        except MediaRejected as exc:
            if repaired: raise
            print('Explicit rejection:',exc,'Trying compatible JPEG once',flush=True)
            check_current()
            msg = send(compatible(p))
        if msg['chat']['id'] != cid or not msg.get('document' if workbook else 'photo') or msg.get('caption') != caption or type(msg['message_id']) is not int or msg['message_id']<=0: stop('Unverified delivery reply')
        print('Telegram accepted; pending Git confirmation:',aid,caption,'message_id:',msg['message_id'],flush=True)
        j.pop('normalize_once',None)
        context[1] = msg['message_id']
        done.append({'file':key,'message_id':msg['message_id']}); j['in_flight']=None; checkpoint(); print('Confirmed:',caption,flush=True); time.sleep(1.5)
    receipt.write_bytes(b'complete\n'); checkpoint()

if __name__=='__main__': main()
