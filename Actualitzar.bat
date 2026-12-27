@echo off
REM ===========================================================================
REM  Actualitza el programa de musica amb l'ultima versio de GitHub.
REM
REM  - Tanca el programa si esta obert (i espera que es tanqui del tot).
REM  - Baixa l'ultima versio (git). Si algu havia tocat fitxers del programa,
REM    es guarden en un "stash" com a copia de seguretat: no es perd res.
REM  - Torna a instal.lar les llibreries si han canviat.
REM  - Torna a obrir el programa.
REM
REM  La configuracio NO es toca: viu a %LOCALAPPDATA%\Musica, fora d'aqui.
REM  En acabar, aquesta finestra es tanca sola (si hi ha un error, s'espera
REM  que premis una tecla perque el puguis llegir).
REM  ASCII PUR (vegeu Musica.bat).
REM ===========================================================================

REM --- Es copia a %TEMP% i s'executa des d'alla ---
REM  El git reescriu AQUEST mateix fitxer en actualitzar, i el cmd llegeix els
REM  .bat a trossos mentre els executa: si canvia a mig cami, executa linies
REM  barrejades. Des de la copia no passa.
if /i not "%~1"=="/copia" (
  copy /y "%~f0" "%TEMP%\musica_actualitzar.bat" >nul
  "%TEMP%\musica_actualitzar.bat" /copia "%~dp0."
)
setlocal EnableDelayedExpansion
title Actualitzar Musica
set "PROG=%~f2"
cd /d "%PROG%"
set "GIT_ASK_YESNO=false"

where git >nul 2>&1
if errorlevel 1 (
  echo  No trobo el Git. Executa suport\Instalar.bat, que l'instal.la.
  pause
  exit 1
)

REM --- tancar el programa si esta obert ---
REM  Sense /T: si l'actualitzacio l'ha llancat el mateix programa, som fills
REM  seus i amb /T ens matariem a nosaltres mateixos.
set "PIDFILE=%LOCALAPPDATA%\Musica\running.pid"
set "PID="
if exist "%PIDFILE%" set /p PID=<"%PIDFILE%"
REM  El fitxer pot ser d'un dia que es va apagar l'ordinador de cop, i ara aquell
REM  numero ser d'un altre programa: nomes es tanca si es el Python.
if defined PID (
  tasklist /FI "PID eq %PID%" /NH 2>nul | find /i "python" >nul || set "PID="
)
if defined PID (
  echo  Tancant el programa...
  taskkill /PID %PID% /F >nul 2>&1
  for /l %%i in (1,1,20) do (
    tasklist /FI "PID eq %PID%" 2>nul | find "%PID%" >nul || goto TANCAT
    timeout /t 1 /nobreak >nul
  )
)
:TANCAT
if exist "%PIDFILE%" del "%PIDFILE%" >nul 2>&1

echo.
echo  === Versio actual ===
git log -1 --format="   %%h  %%cd  %%s" --date=format:"%%d/%%m/%%Y %%H:%%M"
echo.
echo  Connectant a GitHub...
git fetch --prune origin
if errorlevel 1 (
  echo.
  echo  ERROR: no s'ha pogut connectar a GitHub. Comprova la xarxa.
  pause
  exit 1
)

REM --- la branca principal ara es diu main: les instal.lacions d'abans seguien el nom vell ---
for /f "delims=" %%b in ('git symbolic-ref --short HEAD') do (
  for /f "delims=" %%m in ('git config --get branch.%%b.merge') do (
    if "%%m"=="refs/heads/claude/wonderful-rubin-rrzc53" (
      git rev-parse -q --verify origin/main >nul 2>&1 && git branch -q --set-upstream-to=origin/main && git branch -m main
    )
  )
)

REM --- canvis locals al codi: copia de seguretat ---
set "BRUT="
for /f "delims=" %%f in ('git status --porcelain --untracked-files=no') do set "BRUT=1"
if defined BRUT (
  echo  Hi ha fitxers del programa tocats a ma: els guardo al stash.
  git stash push -m "copia abans d'actualitzar" >nul
)

git merge --ff-only @{u}
if errorlevel 1 (
  echo  La versio local s'havia separat de GitHub. Em quedo amb la de GitHub
  echo  ^(la teva queda a la branca "copia-local"^).
  git branch -f copia-local HEAD >nul 2>&1
  git reset --hard @{u}
)

echo.
echo  === Versio nova ===
git log -1 --format="   %%h  %%cd  %%s" --date=format:"%%d/%%m/%%Y %%H:%%M"
echo.

call "%PROG%\suport\Preparar.bat"
if errorlevel 1 (
  pause
  exit 1
)

REM --- obrir el programa directament (sense passar per Musica.bat, que deixaria
REM     una altra finestra negra oberta) i tancar aquesta finestra ---
echo  Fet. Obro el programa.
start "" "%LOCALAPPDATA%\Musica\entorn\Scripts\pythonw.exe" "%PROG%\app\main.py"
timeout /t 2 /nobreak >nul
exit
