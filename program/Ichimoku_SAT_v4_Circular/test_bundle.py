"""Offline full bundle smoke test; synthetic data, no market requests."""
import math
import tempfile
from datetime import date, timedelta
from pathlib import Path
from integration import generate_bundle
from core import NAMES

def main():
    rows=[]
    for n in range(1100):
        p=10000+n*3+500*math.sin(n/17)
        rows.append([str(date(2020,1,1)+timedelta(days=n)), '09:00:00',p,p+100,p-100,p+30,100000+n*100])
    with tempfile.TemporaryDirectory() as tmp:
        previous=None
        for source in ['manual','manual','market']:
            paths,note=generate_bundle({k:rows for k in NAMES},set(NAMES),'اهرم',tmp,source,'آزمایشی' if source=='market' else '')
            files=list(paths[0].parent.iterdir())
            assert len(files)==20,(len(files),note)
            assert all(p.stat().st_size>0 for p in files)
            if previous:
                folder,snapshot=previous
                assert paths[0].parent!=folder
                assert {p.name:p.read_bytes() for p in folder.iterdir()}==snapshot
            previous=(paths[0].parent,{p.name:p.read_bytes() for p in files})
            print('PASS:',source,'20 nonempty outputs; archive preserved',flush=True)

if __name__=='__main__':main()
