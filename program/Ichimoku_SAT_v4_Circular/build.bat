@echo off
setlocal
cd /d "%~dp0"
echo This SAT integration is distributed as Python source, not a verified EXE.
echo The old v2 PyInstaller spec does not support the SAT worker subprocess.
echo Use run.bat, or run_existing.bat for an offline launch.
echo No build was attempted. See README_FA.md.
pause
exit /b 1
