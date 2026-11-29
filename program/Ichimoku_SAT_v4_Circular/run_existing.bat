@echo off
setlocal
cd /d "%~dp0"
set "CHECK=import tkinter, customtkinter, xlsxwriter, PIL, arabic_reshaper, bidi, pandas, numpy, matplotlib, scipy, openpyxl, jdatetime, docx, finpy_tse"
if exist ".venv\Scripts\python.exe" (
 .venv\Scripts\python.exe -c "%CHECK%" >nul 2>nul
 if not errorlevel 1 (
  .venv\Scripts\python.exe app.py
  goto finished
 )
)
py -3.12 -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
 py -3.12 app.py
 goto finished
)
python -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
 python app.py
 goto finished
)
echo Required Python packages are missing. No installation was attempted.
echo Run run.bat once with Internet access. Python 3.12 is recommended.
echo PDF reports also require LibreOffice or desktop Microsoft Word.
:finished
pause
