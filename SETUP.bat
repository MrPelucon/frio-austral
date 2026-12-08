@echo off
setlocal
cd /d "%~dp0"
echo ==== INSTALACION LOCAL FRIO-AUSTRAL TRACK ====
echo Si la base ya contiene datos, realiza un respaldo antes de aplicar migraciones.
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if errorlevel 1 goto error
goto dependencies
:fallback
where python >nul 2>&1
if errorlevel 1 goto requirements
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto requirements
python -m venv .venv
if errorlevel 1 goto error
:dependencies
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto requirements
where node >nul 2>&1
if errorlevel 1 goto requirements
where npm.cmd >nul 2>&1
if errorlevel 1 goto requirements
node -e "const [a,b]=process.versions.node.split('.').map(Number);process.exit(a>22||(a===22&&b>=12)?0:1)"
if errorlevel 1 goto requirements
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m scripts.local_setup
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py check --database default
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py bootstrap_local
if errorlevel 1 goto error
pushd frontend
if errorlevel 1 goto error
if exist package-lock.json (
    call npm.cmd ci --no-fund
) else (
    call npm.cmd install --no-fund
)
if errorlevel 1 (popd & goto error)
call npm.cmd run build
if errorlevel 1 (popd & goto error)
popd
echo.
echo INSTALACION COMPLETA. Ejecuta INICIAR.bat.
pause
exit /b 0
:requirements
echo Requisitos: Python 3.12 recomendado, Node 22.12+ y npm en PATH.
:error
echo INSTALACION INCOMPLETA. Revisa el mensaje anterior y vuelve a ejecutar SETUP.bat.
pause
exit /b 1
