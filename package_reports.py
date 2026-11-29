from pathlib import Path
from shutil import copyfile
from channel_run import outputs
from four_images import collect
from daily_books import books

def bundle(source,label,root,date,index):
    target=root/'Ready-to-Send'/date/f'{index:03d}-{label}';target.mkdir(parents=True)
    for n,f in enumerate(outputs(source,label),1):copyfile(f,target/f'{n:02d}-{f.name}')
    flat=root/'Four-Photos'/date;flat.mkdir(exist_ok=True,parents=True);collect(target,label,flat);return label,target

def finish(root,date,rows):
    if rows:books(root/'Four-Photos'/date,rows)
