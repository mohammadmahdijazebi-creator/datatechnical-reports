from market_data import prepare
from market_view import draw
from market_book import standalone
import pandas as pd
import numpy as np


def normalize(frame):
    d=frame.copy()
    cols=list('OHLC')
    prices=d[cols].astype(float)
    if not np.isfinite(prices).all().all() or (prices<=0).any().any():
        raise ValueError('Invalid daily prices')
    d[cols]=prices
    # Same daily OHLC envelope as qlm4/reports.py. Never fill missing bars.
    hi,lo=prices.max(axis=1),prices.min(axis=1)
    changed=int(((hi!=d.H)|(lo!=d.L)).sum())
    if changed:print('Daily OHLC envelope adjusted:',changed,flush=True)
    d.H=hi;d.L=lo
    return d


def daily(root,symbol,d):
    fs,proj,_=prepare({'1D':normalize(d)},symbol)
    if not fs:raise ValueError('No eligible daily series')
    frame=fs['1D']
    events=draw(root/'market.png',symbol,fs,proj)
    frame.attrs['market_cross']=(events,proj if len(frame)>=90 else {})
    standalone(root,fs,symbol)
    return [[t.date().isoformat(),'00:00:00',*values] for t,*values in frame[['stamp',*'OHLCV']].itertuples(index=False,name=None)]
