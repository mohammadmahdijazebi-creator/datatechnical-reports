"""Run: python test_integration.py [daily_sample.csv]
The optional CSV is real sample data, never installed as application data.
"""
import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import integration as i
import workflow as w

class IntegrationTests(unittest.TestCase):
    def test_safe_paths(self):
        self.assertEqual(i.safe_part('CON'),'_CON')
        self.assertNotIn('/',i.safe_part('../test'))
        with self.assertRaises(ValueError):i.generate_bundle({},set(),'x','unused','market','')

    def test_partial_failure_preserves_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            def base(data,selected,symbol,folder,daily=False):
                folder.mkdir(parents=True)
                paths=(folder/'dashboard.xlsx',folder/'dashboard.png')
                for p in paths:p.write_bytes(b'original dashboard')
                return paths
            with patch.object(i,'safe_generate',side_effect=base),patch.object(i,'call_worker',side_effect=RuntimeError('test failure')):
                paths,note=i.generate_bundle({'1day':[[]]*78},{'1day'},'اهرم',tmp)
            self.assertTrue(all(p.read_bytes()==b'original dashboard' for p in paths))
            self.assertTrue((paths[0].parent/'INCOMPLETE.txt').is_file())
            self.assertEqual(paths[0].parent.parent.parent.name,'manual')

    def test_basis_and_backups(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(w,'STORE',Path(tmp)/'profiles'):
            data={'1day':[['2025-01-01','00:00',1,3,1,2,10]]}
            w.save_profile('اهرم',data,{'1day'},tmp,'market','verified','market')
            w.save_profile('اهرم',data,{'1day'},tmp,'manual','','market')
            self.assertEqual(w.load_profile('اهرم')['daily_source'],'market')
            self.assertTrue(list((w.STORE/'backups').rglob('*.json')))

    def test_approved_rendering_unchanged(self):
        baseline=Path(__file__).parent.parent/'Ichimoku_Ali_Jazebi_v2_compact'
        if not baseline.exists():self.skipTest('Original baseline not included in distribution')
        root=Path(__file__).parent
        self.assertEqual((root/'assets/Vazir.ttf').read_bytes(),(baseline/'assets/Vazir.ttf').read_bytes())
        def function(path, name):
            tree=ast.parse(path.read_text(encoding='utf-8'))
            return ast.dump(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name))
        self.assertEqual(function(root/'core.py','render_png'),function(baseline/'core.py','render_png'))
        def methods(path):
            tree=ast.parse(path.read_text(encoding='utf-8'))
            cls=next(n for n in tree.body if isinstance(n,ast.ClassDef))
            return {n.name:ast.dump(n) for n in cls.body if isinstance(n,ast.FunctionDef)}
        old,new=methods(baseline/'app.py'),methods(root/'app.py')
        # Layout and crop positions intentionally change for the new circular panel.
        # The unchanged card rasterizer above, font and button styling remain guarded.
        for name in ['button']:
            self.assertEqual(old[name],new[name],name)

if __name__=='__main__':
    import sys
    sample=Path(sys.argv.pop(1)) if len(sys.argv)>1 else None
    result=unittest.main(exit=False)
    if not result.result.wasSuccessful():raise SystemExit(1)
    if sample:
        import pandas as pd
        df=pd.read_csv(sample,index_col=0)
        rows=[[str(d),'00:00',*[float(r[c]) for c in ['Adj Open','Adj High','Adj Low','Adj Close','Volume']]] for d,r in df.iterrows()]
        with tempfile.TemporaryDirectory() as tmp:
            paths,note=i.generate_bundle({'1day':rows},{'1day'},'اهرم',tmp)
            files=list(paths[0].parent.iterdir())
            assert len(files)==20,(len(files),note)
            assert all(f.stat().st_size>0 for f in files)
            print('PASS: real sample, manual bundle, exactly 20 nonempty outputs')
