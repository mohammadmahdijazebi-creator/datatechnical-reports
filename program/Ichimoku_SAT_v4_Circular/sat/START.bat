@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto run
py -3.11 -m venv .venv
if errorlevel 1 python -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:run
.venv\Scripts\python.exe -c "import customtkinter, finpy_tse"
if errorlevel 1 goto install
goto launch
:install
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:launch
.venv\Scripts\python.exe app.py
if errorlevel 1 goto fail
exit /b
:fail
echo Please install Python 3.11 with Add Python to PATH enabled. Check internet connection.
pause
