import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pandas as pd
from test_cash_targets import CashTests
from cash_targets_export import daily_data
from report_export import export_reports, ORDER

class RegressionTests(unittest.TestCase):
    def test_recovery_preserves_original(self):
        d=CashTests().data()
        expected=daily_data(d)
        for col in ['Open','High','Low','Close']:
            d[col]=d['Adj '+col]*2
        d=d.drop(columns='Adj Open')
        original=d.copy(deep=True)
        pd.testing.assert_frame_equal(daily_data(d),expected)
        pd.testing.assert_frame_equal(d,original)
        d['High']*=1.1
        with self.assertRaises(ValueError): daily_data(d)

    def test_webp_freshness(self):
        with TemporaryDirectory() as tmp:
            target=Path(tmp)/'x.xlsx'
            image=Path(tmp)/'x_06_Cash_Wave_Targets.webp'
            image.write_bytes(b'test')
            index=[x[0] for x in ORDER].index('06_Cash_Wave_Targets')
            with patch('report_export.make_reports') as make, patch('report_export.analysis',return_value=[]):
                export_reports(None,'x',target,{})
                self.assertEqual(make.call_args.args[0][index],image)
                before={str(image):(image.stat().st_mtime_ns,image.stat().st_size)}
                export_reports(None,'x',target,before)
                self.assertIsNone(make.call_args.args[0][index])

if __name__=='__main__': unittest.main()
