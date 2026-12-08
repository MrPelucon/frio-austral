@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "frontend\node_modules\.bin\vite.cmd" goto setup
".venv\Scripts\python.exe" -m scripts.local_start %*
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
:setup
echo Ejecuta primero SETUP.bat.
pause
exit /b 1
