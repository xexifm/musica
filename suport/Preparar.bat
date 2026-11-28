@echo off
REM ===========================================================================
REM  Prepara l'entorn de Python del programa (el criden Musica.bat,
REM  Actualitzar.bat i Instalar.bat; no cal obrir-lo a ma).
REM
REM  - Busca un Python 3 (prefereix 3.12 o 3.13: les llibreries de la finestra
REM    hi estan provades). Si no n'hi ha, l'instal.la amb winget.
REM  - Crea l'entorn a %LOCALAPPDATA%\Musica\entorn (fora del programa).
REM  - Instal.la les llibreries de suport\requirements.txt, nomes si han
REM    canviat des de l'ultima vegada.
REM
REM  /silenci : no diu res si tot ja esta a punt.
REM  ASCII PUR.
REM ===========================================================================
setlocal EnableDelayedExpansion
set "ARREL=%~dp0.."
set "DADES=%LOCALAPPDATA%\Musica"
set "ENTORN=%DADES%\entorn"
set "REQ=%~dp0requirements.txt"
set "MARCA=%ENTORN%\requirements.sha"
if not exist "%DADES%" mkdir "%DADES%"

REM --- empremta del requirements.txt (per saber si cal reinstal.lar) ---
set "HASH="
for /f "skip=1 delims=" %%h in ('certutil -hashfile "%REQ%" SHA256 2^>nul') do if not defined HASH set "HASH=%%h"
set "HASH=%HASH: =%"
set "VELL="
if exist "%MARCA%" set /p VELL=<"%MARCA%"

if exist "%ENTORN%\Scripts\pythonw.exe" if "%VELL%"=="%HASH%" exit /b 0

echo.
echo  ==============================================================
echo    Preparant el programa de musica (nomes el primer cop o
echo    despres d'una actualitzacio). Pot trigar un parell de minuts.
echo  ==============================================================
echo.

if exist "%ENTORN%\Scripts\python.exe" goto INSTALLA

REM --- buscar Python ---
set "PY="
for %%C in ("py -3.12" "py -3.13" "py -3.11" "py -3" "python" "python3") do (
  if not defined PY (
    %%~C -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=%%~C"
  )
)
if not defined PY (
  echo  No trobo el Python. L'instal.lo ara amb winget ^(Python 3.12^)...
  where winget >nul 2>&1
  if errorlevel 1 goto SENSEPY
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  for %%C in ("py -3.12" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe") do (
    if not defined PY ( %%~C -c "import sys" >nul 2>&1 && set "PY=%%~C" )
  )
)
if not defined PY goto SENSEPY

echo  Creant l'entorn amb: %PY%
%PY% -m venv "%ENTORN%"
if errorlevel 1 (
  echo  ERROR creant l'entorn de Python.
  exit /b 1
)

:INSTALLA
echo  Instal.lant les llibreries...
"%ENTORN%\Scripts\python.exe" -m pip install --quiet --upgrade pip >nul 2>&1
"%ENTORN%\Scripts\python.exe" -m pip install --quiet --upgrade -r "%REQ%"
if errorlevel 1 (
  echo.
  echo  ERROR instal.lant les llibreries. Comprova la connexio a Internet.
  echo  Si el teu Python es molt nou ^(3.14 o mes^), instal.la el 3.12:
  echo      winget install -e --id Python.Python.3.12
  echo  esborra la carpeta "%ENTORN%" i torna a obrir Musica.bat.
  exit /b 1
)
>"%MARCA%" echo %HASH%
echo  Fet.
echo.
exit /b 0

:SENSEPY
echo.
echo  FALTA EL PYTHON. Instal.la'l des de https://www.python.org/downloads/
echo  ^(versio 3.12, marcant "Add python.exe to PATH"^) i torna a obrir Musica.bat.
start "" "https://www.python.org/downloads/"
exit /b 1
