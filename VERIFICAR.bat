@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (set "PY=.venv\Scripts\python.exe") else (set "PY=python")
echo ==== VERIFICACION DE CODIGO Y MIGRACIONES ====
"%PY%" manage.py check
if errorlevel 1 goto error
"%PY%" manage.py makemigrations --check --dry-run
if errorlevel 1 goto error
"%PY%" manage.py test tracker
if errorlevel 1 goto error
"%PY%" -m pytest -q tests
if errorlevel 1 goto error
where node >nul 2>&1
if errorlevel 1 goto finish
node --check static\js\dashboard.js
if errorlevel 1 goto error
node --check static\js\driver.js
if errorlevel 1 goto error
:finish
echo.
echo PRUEBAS FINALIZADAS SIN FALLOS.
pause
exit /b 0
:error
echo.
echo FALLO DE VERIFICACION. Guarda la salida para revisarla.
pause
exit /b 1
