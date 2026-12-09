@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Ejecute SETUP.bat primero.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m scripts.local_setup --diagnostico
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
