@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Ejecuta primero setup_demo.bat.
 pause
 exit /b 1
)
echo Iniciando Django en http://127.0.0.1:8000/
".venv\Scripts\python.exe" manage.py runserver
pause
