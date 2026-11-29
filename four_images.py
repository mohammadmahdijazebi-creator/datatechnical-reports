from pathlib import Path
from shutil import copyfile


def collect(target, symbol, dest):
    names=('00_Structure.png', f'26_{symbol}_Cash_Long_Term.png', '27_Log_Waves.png', '28_Image_Atlas.png')
    labels=('Structure','Cash_Long_Term','Log_Waves','Image_Atlas')
    source={}
    for path in target.iterdir():
        prefix,sep,rest=path.name.partition('-')
        if sep and prefix.isdecimal() and rest in names and path.is_file() and path.stat().st_size:
            if rest in source: raise ValueError('Duplicate image: '+rest)
            source[rest]=path
    missing=[n for n in names if n not in source]
    if missing: raise ValueError('Missing image: '+', '.join(missing))
    created=[]
    try:
        for j,(n,label) in enumerate(zip(names,labels),1):
            path=dest/f'{target.name}-{j:02d}-{label}.png';created.append(path); copyfile(source[n],path)
    except Exception:
        for path in created: path.unlink(missing_ok=True)
        raise
