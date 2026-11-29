import pandas as pd
import numpy as np
def to_cash(d):
    """ترتیب درون‌روزی نامعلوم: کلوز>=اوپن => Low سپس High، وگرنه High سپس Low (تقریبی)."""
    rows = []
    for r in d.itertuples():
        if r.high == r.low: pair = [('H', r.high)]
        elif r.close >= r.open: pair = [('L', r.low), ('H', r.high)]
        else: pair = [('H', r.high), ('L', r.low)]
        rows += [(r.date, p, t) for t, p in pair]
    c = pd.DataFrame(rows, columns=['date', 'price', 'type'])
    c = c[c.price.diff().fillna(1) != 0].reset_index(drop=True)
    p = c.price.values
    keep = [0] + [i for i in range(1, len(c) - 1) if (p[i]-p[i-1]) * (p[i+1]-p[i]) < 0] + [len(c) - 1]
    c = c.loc[keep].reset_index(drop=True)
    c.insert(0, 'idx', range(len(c)))
    return c


def zigzag(p, pct):
    piv = [0]; direction = 0; ext = 0
    for i in range(1, len(p)):
        if direction == 0:
            if abs(p[i] / p[0] - 1) * 100 >= pct:
                direction = 1 if p[i] > p[0] else -1; ext = i
        elif direction == 1:
            if p[i] > p[ext]: ext = i
            elif (p[ext] - p[i]) / p[ext] * 100 >= pct: piv.append(ext); direction = -1; ext = i
        else:
            if p[i] < p[ext]: ext = i
            elif (p[i] - p[ext]) / p[ext] * 100 >= pct: piv.append(ext); direction = 1; ext = i
    piv.append(ext)
    return sorted(set(piv))


def find_waves(p, piv):
    v = [p[i] for i in piv]
    for k in range(len(piv) - 4, -1, -1):
        a, b, c_, d_ = v[k:k+4]
        if a < b and a < c_ < b and d_ > b and a < min(v[k+1:]):
            return [piv[k], piv[k+1], piv[k+2], piv[k+3]]
    return None


