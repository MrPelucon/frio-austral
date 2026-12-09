@echo off
setlocal
cd /d "%~dp0"
set "STEP=Comprobar requisitos"
set "PY=.venv\Scripts\python.exe"
set "PY_CHECK=import sys, platform, sysconfig; sys.exit(0 if sys.implementation.name == 'cpython' and (3,10) <= sys.version_info[:2] <= (3,14) and sysconfig.get_platform() == 'win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED') else 1)"
echo ==== INSTALACION LOCAL FRIO-AUSTRAL TRACK ====
echo Si la base ya contiene datos, realiza un respaldo antes de aplicar migraciones.
echo [1/8] Comprobar Node.js y npm
where node >nul 2>&1
if errorlevel 1 goto node_error
where npm.cmd >nul 2>&1
if errorlevel 1 goto node_error
node --version
if errorlevel 1 goto node_error
node -e "const [a,b]=process.versions.node.split('.').map(Number);process.exit(a>22||(a===22&&b>=12)?0:1)"
if errorlevel 1 goto node_error
call npm.cmd --version
if errorlevel 1 goto node_error
echo [2/8] Comprobar Python y entorno virtual
set "STEP=Python y entorno virtual"
if exist "%PY%" goto validate_venv
if exist ".venv" goto venv_error
where py >nul 2>&1
if errorlevel 1 goto fallback
for %%V in (3.12 3.13 3.11 3.14 3.10) do (
    py -%%V -c "%PY_CHECK%" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -m venv .venv
        if errorlevel 1 goto error
        goto validate_venv
    )
)
:fallback
where python >nul 2>&1
if errorlevel 1 goto python_error
python -c "%PY_CHECK%" >nul 2>&1
if errorlevel 1 goto python_error
python -m venv .venv
if errorlevel 1 goto error
:validate_venv
"%PY%" -c "%PY_CHECK%"
if errorlevel 1 goto venv_error
"%PY%" --version
if errorlevel 1 goto venv_error
echo [3/8] Instalar y verificar dependencias Python
set "STEP=Dependencias Python"
"%PY%" -m pip --version
if errorlevel 1 (
    "%PY%" -m ensurepip --upgrade
    if errorlevel 1 goto error
)
"%PY%" -m pip install --only-binary=mysqlclient -r backend\requirements.txt
if errorlevel 1 goto error
"%PY%" -m pip check
if errorlevel 1 goto error
"%PY%" -c "import django, MySQLdb, rest_framework, dotenv, cryptography, redis, reportlab; print('Django', django.get_version(), '- importaciones correctas')"
if errorlevel 1 goto error
echo [4/8] Configurar y comprobar conexion local MySQL
set "STEP=Configuracion local y conexion MySQL"
"%PY%" -m scripts.local_setup
if errorlevel 1 goto error
echo [5/8] Instalar y compilar frontend
set "STEP=Instalacion npm"
pushd frontend
if errorlevel 1 goto error
if exist package-lock.json (
    call npm.cmd ci --include=dev --include=optional --no-fund
) else (
    call npm.cmd install --include=dev --include=optional --no-fund
)
if errorlevel 1 (popd & goto error)
set "STEP=Compilacion React/Vite"
call npm.cmd run build
if errorlevel 1 (popd & goto error)
popd
echo [6/8] Validar Django y la base de datos
set "STEP=Validacion Django"
"%PY%" manage.py check --database default
if errorlevel 1 goto error
echo [7/8] Aplicar migraciones
set "STEP=Migraciones Django"
"%PY%" manage.py migrate
if errorlevel 1 goto error
"%PY%" manage.py migrate --check
if errorlevel 1 goto error
"%PY%" manage.py makemigrations --check --dry-run
if errorlevel 1 goto error
echo [8/8] Inicializar cuentas y datos demo
set "STEP=Inicializacion de cuentas y datos demo"
"%PY%" manage.py bootstrap_local
if errorlevel 1 goto error
echo.
echo INSTALACION COMPLETA. Ejecuta INICIAR.bat.
echo DIAGNOSTICO.bat verifica la conexion sin modificar datos.
echo VERIFICAR.bat ejecuta las pruebas sobre una base MySQL separada.
pause
exit /b 0
:node_error
echo Instala Node.js 22.12+ o 24 LTS y verifica que node y npm.cmd esten en PATH.
goto error
:python_error
echo Se requiere CPython 3.10 a 3.14 estandar x64. Se recomienda Python 3.12 de 64 bits.
goto error
:venv_error
echo El entorno .venv no existe completo o no es compatible.
echo Cierra los servidores y desactiva el entorno. Renombra .venv a .venv-respaldo y repite SETUP.
echo No se borraran archivos .env ni bases de datos.
goto error
:error
echo.
echo INSTALACION INCOMPLETA. Etapa: %STEP%.
echo Revisa el primer error de esta etapa y vuelve a ejecutar SETUP.bat.
echo No se eliminan bases de datos ni se reemplazan archivos .env.
pause
exit /b 1
