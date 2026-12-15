"""Archive album: previous positions 02, 03, 04, 05, 09, 10 in that order."""
KEEP = ((2,'00_Structure'), (5,'03_Regression_Fibonacci'),
        (6,'26_{s}_Cash_Long_Term'), (7,'27_Log_Waves'),
        (30,'30_Neely_Daily'), (31,'31_Classic_Elliott'))

def names(label):
    return [f'{n:02d}-{stem.format(s=label)}.jpg' for n,stem in KEEP]

def package(source, label, target):
    from channel_run import photo
    target.mkdir(parents=True, exist_ok=False)
    for (_,stem), name in zip(KEEP,names(label)):
        src = source / (stem.format(s=label) + '.png')
        with photo(src) as jpg:
            (target/name).write_bytes(jpg.read())
