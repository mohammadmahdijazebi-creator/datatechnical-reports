@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo First run run.bat and close the application.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements-finpy.txt
if errorlevel 1 (
 echo Installation failed. Python 3.12 is recommended for finpy_tse.
 pause
 exit /b 1
)
echo finpy_tse installed successfully.
pause
