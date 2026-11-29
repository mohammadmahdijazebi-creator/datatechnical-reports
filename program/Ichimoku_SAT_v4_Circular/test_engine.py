"""Run: python -m pip install openpyxl && python test_engine.py"""
import tempfile
from pathlib import Path
import openpyxl
from core import generate, parse_data, NAMES

def main():
    rows=[[f'2025-{1+i//28:02d}-{1+i%28:02d}','09:00:00',100+i,110+i,90+i,105+i,1000] for i in range(80)]
    with tempfile.TemporaryDirectory() as tmp:
        for selected in ({'1day'},set(NAMES)):
            x,p=generate({'1day':rows},selected,'Test',tmp)
            assert p.stat().st_size>1000
            wb=openpyxl.load_workbook(x,data_only=True,read_only=True)
            sh=wb['روزانه']
            assert sh['H53'].value==(161+90)/2
            assert sh['I27'].value==(135+90)/2
            assert sh['H132'].value==(189+169)/2
            for row,total in ((10,52),(14,26)):
                vals=[c.value for c in next(wb['Summary'].iter_rows(min_row=row+24,max_row=row+24,max_col=52))]
                assert sum(int(v) for v in vals if v not in ('',None))==total
            assert sh['O10'].value==(118+90)/2
            assert sh['O89'].value==179
            assert set(wb.sheetnames)=={'Summary','جزئیات','روزانه'}
            wb.close()
        try:parse_data(b'bad,input')
        except ValueError:pass
        else:raise AssertionError('Invalid data was accepted')
    print('PASS: rolling windows, extension, 52/26 counts, daily-only and missing cards')

if __name__=='__main__':main()
