"""Process one bounded batch. Commit progress only AFTER artifact upload."""
from pathlib import Path
import hashlib,json,os,tempfile
from channel_run import outputs
from inventory import inventory
from studio_service import single
from full26 import build

def run():
    archive=Path('input.rar'); statefile=Path('progress.json')
    state=json.loads(statefile.read_text()) if statefile.exists() else {}; mid=int(Path('message.id').read_text()); digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    limit=int(os.getenv('BATCH_SIZE') or '3'); assert 1<=limit<=50
    with tempfile.TemporaryDirectory() as tmp:
        date,rows,skip=inventory(archive,Path(tmp)); active=state.get('active'); start=0
        if active:
            if (mid,digest)!=(active['id'],active['sha']):raise ValueError('Active source changed; review progress.json')
            start=active['next']
        elif digest==state.get('sha') or date<state.get('date',''):
            state['seen']=mid; statefile.write_text(json.dumps(state));return
        # Never advance past an unexpected build error.
        from package_reports import bundle,finish
        out=Path(tmp)/'build'; deliveries=[];iso=f'{date[:4]}-{date[4:6]}-{date[6:]}';count=0
        last=state.setdefault('last_bar',{}); i=start
        while i<len(rows) and count<limit:
            label,name,path=rows[i];data,_=single(path); bars=data['1day'];i+=1
            if len(bars)<52:skip.append((name,'<52 daily bars'));continue
            if bars[-1][0]<=last.get(name,''):continue
            (_,image),_=build(data,label,out,print); deliveries.append(bundle(image.parent,label,Path('.'),iso,i)); last[name]=bars[-1][0];count+=1
        finish(Path('.'),iso,deliveries)
        state.update(active={'id':mid,'sha':digest,'next':i})
        if i==len(rows):state.update(active=None,seen=mid,date=date,sha=digest)
        Path('batch-info.json').write_text(json.dumps(dict(date=date,start=start,next=i,total=len(rows),built=count,skipped=skip),ensure_ascii=False,indent=2));statefile.write_text(json.dumps(state,ensure_ascii=False,indent=2));print(f'{count} bundles; cursor {i}/{len(rows)}')
if __name__=='__main__':run()
