@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Ejecuta primero SETUP.bat.
    pause
    exit /b 1
)
echo ==== SIMULADOR DE FLOTA FICTICIA ====
".venv\Scripts\python.exe" -u manage.py simulate_live --demo --interval 15 --move %*
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
