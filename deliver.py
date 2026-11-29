import os,json,time,subprocess
from pathlib import Path
from channel_run import Telegram

def main():
    folders=sorted((Path(os.getenv('PAYLOAD','payload'))/'Ready-to-Send').glob('*/*'),key=lambda p:int(p.name.partition('-')[0])); sets=[]
    for p in folders:
        label=p.name.partition('-')[2];paths=sorted(p.iterdir()); manifest=[x.replace('{symbol}',label) for x in json.loads(Path('manifest.json').read_text()) if not x.startswith('Audit/')]
        if len(paths)!=27 or {x.name[3:] for x in paths}!=set(manifest) or any(not x.is_file() or not 0<x.stat().st_size<50_000_000 for x in paths):raise ValueError('Incomplete or oversized: '+p.name)
        sets.append((label,paths))
    if not sets:raise ValueError('No 27-file bundles in artifact')
    ledger=Path('sent')/(os.environ['ARTIFACT_ID']+'.txt');ledger.parent.mkdir(exist_ok=True)
    tg=Telegram(os.environ['REPORT_BOT_TOKEN'],os.environ['REPORT_CHANNEL_ID']);tg.call('getChat',{})
    def checkpoint():
        for cmd in (['git','add',str(ledger)],['git','commit','-m','Checkpoint explicit channel delivery'],['git','push']):subprocess.run(cmd,check=True)
    with ledger.open('x') as f:f.write('started; do not retry automatically\n')
    checkpoint()
    for label,paths in sets:
        tg.call('sendMessage',{'text':f'{label} | {paths[0].parent.parent.name}'});time.sleep(1.2)
        for n,p in enumerate(paths,1):
            with p.open('rb') as stream:tg.call('sendDocument',{'caption':f'{label} · {n}/27 · {p.name}'},stream,'document',p.name)
            print('Delivered:',p.name,flush=True);time.sleep(1.2)
    ledger.write_text('complete\n');checkpoint()
if __name__=='__main__':main()
