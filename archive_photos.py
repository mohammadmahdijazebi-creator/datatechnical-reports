"""Stable archive photo contract. Numbers are the original Telegram file numbers."""
from pathlib import Path

KEEP = ((1,'{s}_Dashboard'),(2,'00_Structure'),(5,'03_Regression_Fibonacci'),
        (6,'26_{s}_Cash_Long_Term'),(7,'27_Log_Waves'),(8,'28_Image_Atlas'),
        (14,'{s}_SAT_06_Cash_Wave_Targets'))

def names(label):
    return [f'{n:02d}-{stem.format(s=label)}.jpg' for n,stem in KEEP]

def package(source, label, target):
    from channel_run import photo
    target.mkdir(parents=True, exist_ok=False)
    for (n,stem), name in zip(KEEP,names(label)):
        src = source / (stem.format(s=label) + ('.jpg' if n in (13,14,17) else '.png'))
        with photo(src) as jpg:
            (target/name).write_bytes(jpg.read())
