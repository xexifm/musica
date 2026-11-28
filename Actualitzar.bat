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
REM  ASCII PUR (vegeu Musica.bat).
REM ===========================================================================
setlocal EnableDelayedExpansion
title Actualitzar Musica
cd /d "%~dp0"
set "GIT_ASK_YESNO=false"

where git >nul 2>&1
if errorlevel 1 (
  echo  No trobo el Git. Executa suport\Instalar.bat, que l'instal.la.
  pause
  exit /b 1
)

REM --- tancar el programa si esta obert ---
REM  Sense /T: si l'actualitzacio l'ha llancat el mateix programa, som fills
REM  seus i amb /T ens matariem a nosaltres mateixos.
set "PIDFILE=%LOCALAPPDATA%\Musica\running.pid"
set "PID="
if exist "%PIDFILE%" set /p PID=<"%PIDFILE%"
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
  exit /b 1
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

call "%~dp0suport\Preparar.bat"
if errorlevel 1 (
  pause
  exit /b 1
)

echo  Fet. Obro el programa.
start "" "%~dp0Musica.bat"
timeout /t 2 /nobreak >nul
exit /b 0
