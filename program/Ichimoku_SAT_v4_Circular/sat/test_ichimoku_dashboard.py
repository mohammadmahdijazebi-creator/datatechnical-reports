import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from ichimoku_dashboard import calculate, export_dashboards

class DashboardTests(unittest.TestCase):
    def data(self,n=180):
        c=100+np.arange(n)*.4+np.sin(np.arange(n)/5)
        return pd.DataFrame({'Adj Close':c,'Adj High':c+2,'Adj Low':c-2,'Adj Open':c-.5})
    def test_alignment_and_no_lookahead(self):
        df=self.data();d=calculate(df)
        for j in range(1,27):
            self.assertAlmostEqual(d['future'][j-1],100*(df['Adj Close'].iloc[-1]/d['b'].iloc[len(df)-1+j-26]-1))
        np.testing.assert_allclose(d['heat'][:,:100],calculate(df.iloc[:100])['heat'],equal_nan=True)
    def test_short(self):
        with self.assertRaises(ValueError):calculate(self.data(50))
    def test_images_and_preservation(self):
        df=self.data();old=df.copy(deep=True)
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'TEST.xlsx'
            target.write_bytes(b'preserved')
            texts=export_dashboards(df,'TEST - SYNTHETIC',target)
            self.assertEqual(len(list(Path(td).glob('*.jpg'))),2)
            self.assertEqual(len(texts),2)
            self.assertEqual(target.read_bytes(),b'preserved')
        pd.testing.assert_frame_equal(df,old)

if __name__=='__main__':unittest.main()
