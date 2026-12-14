@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 exit /b 1
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
where py >nul 2>&1
if errorlevel 1 goto python
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 goto anypy
py -3.12 -u -m scripts.arranque_windows %*
goto result
:anypy
py -3 -u -m scripts.arranque_windows %*
goto result
:python
for %%V in (312 313 314 311 310) do if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" -u -m scripts.arranque_windows %*
    goto result
)
where python >nul 2>&1
if errorlevel 1 goto missing
python -u -m scripts.arranque_windows %*
:result
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" exit /b 0
goto error
:missing
set "RESULT=1"
echo Instale Python 3.12 con el lanzador py o habilite Python en PATH.
:error
echo.
echo Revise el mensaje anterior. Puede ejecutar INICIAR.bat --diagnosticar demo o existente.
pause
exit /b %RESULT%
