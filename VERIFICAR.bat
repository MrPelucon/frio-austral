@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Ejecute SETUP.bat primero. & goto error)
echo ==== VERIFICACION DE CODIGO Y MIGRACIONES ====
"%PY%" -m scripts.local_setup --verificar-pruebas
if errorlevel 1 goto error
"%PY%" manage.py check --database default
if errorlevel 1 goto error
"%PY%" manage.py makemigrations --check --dry-run
if errorlevel 1 goto error
"%PY%" manage.py test tracker api monitoring incidents accounts
if errorlevel 1 goto error
"%PY%" -m pytest -q tests
if errorlevel 1 goto error
where node >nul 2>&1
if errorlevel 1 goto error
node --check backend\static\js\dashboard.js
if errorlevel 1 goto error
node --check backend\static\js\driver.js
if errorlevel 1 goto error
call npm.cmd --version
if errorlevel 1 goto error
pushd frontend
call npm.cmd test
if errorlevel 1 (popd & goto error)
call npm.cmd run build
if errorlevel 1 (popd & goto error)
popd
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
