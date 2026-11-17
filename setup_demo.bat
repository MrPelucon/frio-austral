@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Frio-Austral Track - Instalacion e inicio

echo ====================================================
echo  FRIO-AUSTRAL TRACK - INSTALACION LOCAL DE DEMOSTRACION
echo ====================================================
if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual de Python...
    py -3 -m venv .venv 2>nul
    if errorlevel 1 python -m venv .venv
    if errorlevel 1 goto error
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto error
"%PY%" manage.py migrate
if errorlevel 1 goto error
"%PY%" manage.py seed_demo --password "ClaveDemo2026!"
if errorlevel 1 goto error
"%PY%" manage.py check
if errorlevel 1 goto error

echo.
echo LISTO. Abre http://127.0.0.1:8000/
echo Usuarios: gerencia / hernan
 echo Contrasena (solo demo): ClaveDemo2026!
echo Deten el servidor con Ctrl+C.
"%PY%" manage.py runserver
exit /b %errorlevel%
:error
echo.
echo ERROR: revisa el mensaje anterior. NO borres db.sqlite3.
pause
exit /b 1
