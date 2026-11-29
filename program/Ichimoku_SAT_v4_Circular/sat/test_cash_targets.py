import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import numpy as np
from cash_targets_export import export_cash_targets
from combined_excel import export_combined
from manual_import import convert_manual

class CashTests(unittest.TestCase):
    def data(self):
        v=np.interp(np.arange(100),[0,25,50,99],[100,200,130,350])
        return pd.DataFrame({'Adj Open':v,'Adj High':v+3,'Adj Low':v-3,'Adj Close':v+1},index=pd.date_range('2020-01-01',periods=100).strftime('%Y-%m-%d'))
    def test_normal_manual_and_failure(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);d=self.data();normal=td/'normal.xlsx'
            export_combined(d,'نمونه',normal)
            self.assertFalse(normal.with_suffix('.cash_targets_warning.txt').exists())
            before={p.name:p.read_bytes() for p in td.glob('normal_*.jpg')}
            with patch('cash_targets_export.export_cash_targets',side_effect=RuntimeError('injected')):
                export_combined(d,'نمونه',normal)
            self.assertTrue(normal.exists());self.assertTrue(normal.with_suffix('.cash_targets_warning.txt').exists())
            for name,blob in before.items():self.assertEqual((td/name).read_bytes(),blob)
            source=td/'input.csv';d.rename_axis('Date').to_csv(source)
            convert_manual(source,td/'manual.xlsx')
            pd.testing.assert_frame_equal(pd.read_csv(td/'normal_06_CashData.csv'),pd.read_csv(td/'manual_06_CashData.csv'))
            self.assertTrue((td/'manual_06_Cash_Wave_Targets.jpg').exists())
    def test_missing_open_not_fabricated(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):export_cash_targets(self.data().drop(columns='Adj Open'),'test',Path(td)/'x.xlsx')
    def test_reference(self):
        path=Path(__file__).parent.parent/'VAMAADEN_Share_D.txt'
        if not path.exists():self.skipTest('reference not bundled')
        import sys
        sys.path.insert(0,str(path.parent));import cashdata
        d=cashdata.load(path).set_index('date').rename(columns={k:'Adj '+k.title() for k in ['open','high','low','close']})
        with tempfile.TemporaryDirectory() as td:
            csv,image=export_cash_targets(d,'ومعادن',Path(td)/'VAMAADEN.xlsx')
            pd.testing.assert_frame_equal(pd.read_csv(csv),pd.read_csv(path.parent/'VAMAADEN_Share_D_cashdata.csv'))

if __name__=='__main__':unittest.main()
