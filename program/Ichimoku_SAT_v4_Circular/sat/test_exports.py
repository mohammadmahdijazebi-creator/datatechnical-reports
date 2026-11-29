import importlib.util
import tempfile
import unittest
from pathlib import Path
import pandas as pd
import numpy as np
from openpyxl import load_workbook
from PIL import Image
from combined_excel import export_combined
from chart_exports import ichimoku

class ExportTest(unittest.TestCase):
    def test_preserves_original_and_images(self):
        baseline=Path(__file__).parent.parent/'SAT_Market_v02_1_Compact'/'combined_excel.py'
        if not baseline.exists():self.skipTest('Comparison requires frozen sibling version')
        spec=importlib.util.spec_from_file_location('baseline',baseline)
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
        v=1000+np.arange(760)*.3+np.sin(np.arange(760)/15)*80
        df=pd.DataFrame({'Adj High':v+10,'Adj Low':v-10,'Adj Close':v,'Volume':np.arange(760)},index=pd.date_range('2020-01-01',periods=760).strftime('%Y-%m-%d'))
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/'old'/'sample.xlsx';a.parent.mkdir()
            b=Path(folder)/'new'/'sample.xlsx';b.parent.mkdir()
            old.export_combined(df,'آزمایش',a);export_combined(df,'آزمایش',b)
            self.assertFalse(b.with_suffix('.images_warning.txt').exists())
            for cache in (False,True):
                wa=load_workbook(a,data_only=cache);wb=load_workbook(b,data_only=cache)
                self.assertTrue(set(wa.sheetnames).issubset(wb.sheetnames))
                for sa in wa.worksheets:
                    sb=wb[sa.title]
                    for row in sa:
                        for c in row:
                            cc=sb[c.coordinate]
                            self.assertEqual(c.value,cc.value,(sa.title,c.coordinate))
                            self.assertEqual(c.number_format,cc.number_format)
                self.assertEqual(len(wb['Chart - آزمایش']._charts),2)
                wa.close();wb.close()
            for suffix in ['01_Chart','02_Data','03_Tenkan_9_7_3']:
                with Image.open(b.with_name('sample_'+suffix+'.jpg')) as im:
                    self.assertEqual(im.format,'JPEG');self.assertGreater(im.width,1000)
    def test_standard_ichimoku(self):
        rows=[{'high':i+2,'low':i,'close':i+1} for i in range(100)]
        t,k,a,b,ch=ichimoku(rows)
        self.assertEqual(t.iloc[8],5)
        self.assertEqual(k.iloc[25],13.5)
        self.assertEqual(a.iloc[51],(t.iloc[25]+k.iloc[25])/2)
        self.assertEqual(b.iloc[77],26.5)
        self.assertEqual(ch.iloc[0],27)

if __name__=='__main__':unittest.main()
