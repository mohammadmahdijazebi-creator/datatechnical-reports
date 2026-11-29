"""Read each regular TXT without using archive member names as local paths."""
import csv, hashlib, re
from pathlib import Path
from datetime import datetime
import libarchive

def inventory(archive,folder):
    folder.mkdir(exist_ok=True,parents=True); allrows=[];total=0;latest='';seen=set();skip=[]
    with libarchive.file_reader(str(archive)) as entries:
        for x in entries:
            name=Path(x.pathname.replace('\\','/')).name
            if not x.isfile or not name.lower().endswith('.txt'):continue
            if x.size>32_000_000 or (total:=total+x.size)>2_000_000_000:raise ValueError('Archive too large')
            raw=b''.join(x.get_blocks()); lines=raw.splitlines();
            if len(lines)<2:skip.append((name,'empty'));continue
            text=raw.decode('utf-8-sig') if raw.isascii() or raw.startswith(b'\xef\xbb\xbf') else raw.decode('cp1256');r=csv.reader(text.splitlines());h=[s.strip(' <>').lower() for s in next(r)];ti=h.index('ticker');di=h.index('dtyyyymmdd');bars=[row for row in r if row];
            if not bars:skip.append((name,'empty'));continue
            ticker=bars[0][ti].strip();key=re.sub(r'_share$','',ticker,flags=re.I).casefold();date=max(row[di] for row in bars);datetime.strptime(date,'%Y%m%d');latest=max(date,latest)
            if key.isdecimal() or key in seen:skip.append((name,'numeric or duplicate ticker'));continue
            seen.add(key);path=folder/f'{len(allrows):05}.txt';path.write_bytes(raw);allrows.append((key,ticker,name,path))
    rows=[]
    for key,ticker,name,path in allrows:
        # Only discard a numbered member when its unnumbered parent actually exists.
        m=re.match(r'^(.+?)[ _(-]*\d',key)
        if m and m[1].rstrip('_(- ') in seen:skip.append((name,'numbered variant'));continue
        label=re.sub(r'_share$','',ticker,flags=re.I).replace('_','-');rows.append(('اهرم' if key=='ahrom' else label,name,path))
    return latest,rows,skip
