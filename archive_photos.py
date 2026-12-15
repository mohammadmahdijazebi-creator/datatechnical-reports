"""Stable archive photo contract. Numbers are the original Telegram file numbers."""
from pathlib import Path

# program/main.py passes these display names to the dashboard and SAT builders.
DISPLAY_NAMES = {'TEPIX': 'شاخص کل', 'FEMELI': 'فملی', 'SHASTA': 'شستا'}

KEEP = ((1,'{s}_Dashboard'),(2,'00_Structure'),(5,'03_Regression_Fibonacci'),
        (6,'26_{s}_Cash_Long_Term'),(7,'27_Log_Waves'),(8,'28_Image_Atlas'),
        (14,'{s}_SAT_06_Cash_Wave_Targets'),(29,'29_Channel_EFG'),
        (30,'30_Neely_Daily'),(31,'31_Classic_Elliott'))

def names(label):
    return [f'{n:02d}-{stem.format(s=label)}.jpg' for n,stem in KEEP]

def package(source, label, target):
    from channel_run import photo
    target.mkdir(parents=True, exist_ok=False)
    for (n,stem), name in zip(KEEP,names(label)):
        prefix = DISPLAY_NAMES.get(label, label) if n in (1, 14) else label
        src = source / (stem.format(s=prefix) + ('.jpg' if n == 14 else '.png'))
        with photo(src) as jpg:
            (target/name).write_bytes(jpg.read())
