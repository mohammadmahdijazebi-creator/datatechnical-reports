"""Bourse archive: four charts followed by the editable daily workbook."""
from pathlib import Path


def names(label):
    return ['07-Classic_Elliott.jpg','08-Trend.jpg','09-MultiDegree.jpg','10-Daily.jpg',f'11-{label}-Daily.xlsx']


def package(path,label,target):
    import sys, csv, shutil
    from PIL import Image
    import pandas as pd
    sys.path.insert(0,str(Path(__file__).resolve().parent/'daily16'))
    try:
        from daily16 import daily
        from classic_elliott import render
        import history21, multidegree
    finally:
        sys.path.pop(0)
    raw=path.read_bytes()
    try:text=raw.decode('utf-8-sig')
    except UnicodeDecodeError:text=raw.decode('cp1256')
    lines=csv.reader(text.splitlines())
    header=[x.strip(' <>').lower() for x in next(lines)]
    ix=[header.index(k) for k in ('ticker','per','dtyyyymmdd','open','high','low','close','vol')]
    values=[[r[i].strip() for i in ix] for r in lines if r]
    if len({r[0] for r in values})!=1 or any(r[1].lower() not in ('d','daily','1day') for r in values):
        raise ValueError('Expected one daily symbol')
    d=pd.DataFrame([r[2:] for r in values],columns=['stamp',*'OHLCV'])
    d.stamp=pd.to_datetime(d.stamp,format='%Y%m%d')
    if d.stamp.duplicated().any():raise ValueError('Duplicate trading date')
    if len(d)<52:return False
    root=target.parents[2]/'render'
    root.mkdir(parents=True)
    rows=daily(root,label,d)
    classic=root/'classic.png'
    render(rows,label,classic)
    target.mkdir(parents=True,exist_ok=False)
    a,b,c,e,f=[target/n for n in names(label)]
    def save(im,out):
        im.thumbnail((4600,4600),Image.Resampling.LANCZOS)
        im.convert('RGB').save(out,'JPEG',quality=94,optimize=True)
    with Image.open(classic) as im:save(im,a)
    save(history21.draw(history21.snapshot(rows,label,classic)),b)
    save(multidegree.draw(rows,label),c)
    with Image.open(root/'market.png') as im:save(im,e)
    shutil.copyfile(root/'report.xlsx',f)
    return True
