import tempfile
import unittest
from pathlib import Path
import sqlite3
from market_core import stocks, store, history

class Tests(unittest.TestCase):
    def test_scope(self):
        good=dict(insID='IRO100',insCode='123',pdv=110,py=100,ztt=1,lva='نماد',qtc=None)
        rows=stocks([good,good,dict(good,insID='IRO900'),dict(good,insCode='124',py=0)])
        self.assertEqual(len(rows),1)
        self.assertAlmostEqual(rows[0]['change'],10)
        self.assertIsNone(rows[0]['value'])
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.sqlite3'
            for day in (20260101,20260102):
                for _ in range(2): store(path,'overview',dict(marketActivityDEven=day,indexLastValue=100))
            store(path,'watch',[dict(dEven=0)])
            self.assertEqual(len(history(path)),2)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM samples').fetchone()[0],3)
                self.assertIsNone(db.execute("SELECT day FROM samples WHERE kind='watch'").fetchone()[0])

if __name__=='__main__':unittest.main()
