@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if not errorlevel 1 goto install
py -3.14 -m venv .venv
if not errorlevel 1 goto install
:fallback
python -m venv .venv
if errorlevel 1 goto fail
:install
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:run
.venv\Scripts\python.exe -c "import customtkinter, xlsxwriter, PIL, arabic_reshaper, bidi, pandas, numpy, matplotlib, scipy, openpyxl, jdatetime, docx, finpy_tse; from packaging.version import Version; assert Version(matplotlib.__version__).release[:2] in ((3,9),(3,10))"
if errorlevel 1 goto install
.venv\Scripts\python.exe app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Installation or launch failed. See README_FA.md.
pause
exit /b 1
