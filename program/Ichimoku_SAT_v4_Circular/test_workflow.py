import tempfile
from pathlib import Path
import workflow as w
from core import NAMES, parse_data

def main():
    with tempfile.TemporaryDirectory() as temp:
        w.STORE=Path(temp)/'profiles'
        old={'1day':[['2025.01.01','00:00',1,3,1,2,10],['2025.01.02','00:00',2,4,2,3,11]]}
        new={'1day':[['2025/01/02','00:00:00',2,5,2,4,12],['2025.01.03','00:00',3,5,3,4,13]]}
        merged,a,u=w.merge_data(old,new)
        assert (len(merged['1day']),a,u)==(3,1,1)
        same,a,u=w.merge_data(merged,new)
        assert same==merged and (a,u)==(0,0)
        assert old['1day'][1][3]==4
        w.save_profile('خودرو',merged,set(NAMES),temp)
        assert w.load_profile('خودرو')['data']==merged
        assert w.load_profile('فولاد')['data']=={}
        assert w.load_profile('خودرو')['folder']==temp
        w.save_profile('خودرو',same,{'1day'},temp)
        assert w.profile_path('خودرو').with_suffix('.bak').exists()
        try:w.merge_data(merged,{'1day':[['1404/01/01','00:00',1,3,1,2,10]]})
        except ValueError:pass
        else:raise AssertionError('Mixed calendars accepted')
        rows=parse_data(b'2025.01.04,00:00,1,3,1,2,10',min_rows=1)
        assert len(rows)==1
        retained,_,_=w.merge_data({'5minute':old['1day']},new)
        assert retained['5minute']==old['1day']
    print('PASS: append, corrections, deduplication, date normalization, profiles, backups, symbol isolation, missing timeframes, incremental files')

if __name__=='__main__':main()
