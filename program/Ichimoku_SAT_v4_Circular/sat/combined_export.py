"""Adapter only: retain the original combined/time analysis calculations."""
from pathlib import Path
import re
import datetime as dt
import jdatetime
import numpy as np
import pandas as pd
from multi_analysis import render_multi


def parse_date(value):
    parts=re.findall(r'\d+',str(value))
    if len(parts)==1 and len(parts[0])==8:
        s=parts[0]; parts=[s[:4],s[4:6],s[6:]]
    y,m,d=map(int,parts[:3])
    return jdatetime.date(y,m,d).togregorian() if y<1700 else dt.date(y,m,d)


def export_combined_image(df,ticker,target):
    if len(df)<60:
        raise ValueError('تحلیل ترکیبی به حداقل ۶۰ جلسه داده نیاز دارد؛ سایر خروجی‌ها حفظ شدند.')
    rows=[]
    for date,row in df.iterrows():
        volume=pd.to_numeric(row.get('Volume',np.nan),errors='coerce')
        if not np.isfinite(volume) or volume<0: volume=np.nan
        # Open is unused by the original renderer; never substitute a fabricated price.
        prices=np.array([row.get('Adj Open',np.nan),row['Adj High'],row['Adj Low'],row['Adj Close']],dtype=float)
        rows.append((parse_date(date),prices,str(ticker),volume))
    if any(a[0]>=b[0] for a,b in zip(rows,rows[1:])):
        raise ValueError('تاریخ‌های تحلیل ترکیبی باید یکتا و صعودی باشند.')
    target=Path(target)
    output=target.with_name(target.stem+'_04_Combined_Time.jpg')
    render_multi(rows,output,mode='combined')
