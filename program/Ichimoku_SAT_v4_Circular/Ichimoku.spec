from PyInstaller.utils.hooks import collect_all
from importlib.util import find_spec

datas = [('assets', 'assets')]
binaries = []
hiddenimports = []
for package in ['customtkinter', 'arabic_reshaper', 'bidi', 'finpy_tse']:
    if find_spec(package) is not None:
        d, b, h = collect_all(package)
        datas += d
        binaries += b
        hiddenimports += h

a = Analysis(['app.py'], pathex=[], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, hookspath=[], runtime_hooks=[], excludes=[])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True,
          name='Ichimoku_Ali_Jazebi', console=False, debug=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name='Ichimoku_Ali_Jazebi', upx=False)
