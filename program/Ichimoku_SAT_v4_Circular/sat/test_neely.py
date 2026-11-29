import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
from neely_export import prepare,aggregate,candidates
from combined_excel import export_combined
from manual_import import convert_manual

class NeelyTest(unittest.TestCase):
    def test_order_ambiguity(self):
        df=pd.DataFrame({'Adj High':[12,11],'Adj Low':[8,9],'Adj Close':[10,10]},index=['2024-01-01','2024-01-02'])
        self.assertEqual(aggregate(prepare(df),'week')[0]['order'],'?')
        df.loc['2024-01-02','Adj Low']=7
        self.assertEqual(aggregate(prepare(df),'week')[0]['order'],'HL')
    def test_invalid(self):
        with self.assertRaises(ValueError):prepare(pd.DataFrame({'Adj High':[2],'Adj Low':[0],'Adj Close':[1]},index=['2024-01-01']))
    def test_normal_and_failure_isolation(self):
        v=100+np.arange(70)
        df=pd.DataFrame({'Adj High':v+2,'Adj Low':v-2,'Adj Close':v},index=pd.date_range('2024-01-01',periods=70).strftime('%Y-%m-%d'))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'normal.xlsx'
            export_combined(df,'نمونه',p)
            self.assertTrue(p.with_name('normal_05_Neely_Channel.jpg').exists())
            with patch('neely_export.export_neely_image',side_effect=RuntimeError('test')):
                export_combined(df,'نمونه',p)
            self.assertTrue(p.exists());self.assertTrue(p.with_suffix('.neely_warning.txt').exists())
            for s in ['01_Chart','02_Data','03_Tenkan_9_7_3','04_Combined_Time']:
                self.assertTrue(p.with_name('normal_'+s+'.jpg').exists())
    def test_manual(self):
        source=Path(__file__).parent.parent/'ZOB_Share_D.txt'
        if not source.exists():self.skipTest('local fixture')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'manual.xlsx';convert_manual(source,p)
            self.assertTrue(p.exists())
            self.assertTrue(p.with_name('manual_05_Neely_Channel.jpg').exists())
            self.assertFalse(p.with_suffix('.neely_warning.txt').exists())

if __name__=='__main__':unittest.main()
