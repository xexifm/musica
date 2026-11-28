@echo off
REM ===========================================================================
REM  INSTAL.LADOR del programa de musica, per a un ordinador nou.
REM
REM    1. Instal.la el Git si no hi es (winget).
REM    2. Baixa el programa de GitHub (o, si ja el tens, l'actualitza).
REM    3. Prepara el Python i les llibreries.
REM    4. Crea l'acces directe a l'escriptori i al menu Inici.
REM    5. L'obre.
REM
REM  Funciona si l'executes des de dins del programa (suport\Instalar.bat) o
REM  si algu t'ha passat NOMES aquest fitxer (llavors baixa el programa a una
REM  carpeta "musica" al costat d'aquest .bat).
REM  ASCII PUR.
REM ===========================================================================
setlocal EnableDelayedExpansion
title Instal.lar Musica
set "REPO=https://github.com/xexifm/musica"

where git >nul 2>&1
if errorlevel 1 (
  echo  Instal.lant el Git...
  winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements
  set "PATH=%PATH%;%ProgramFiles%\Git\cmd"
  where git >nul 2>&1
  if errorlevel 1 (
    echo  No he pogut instal.lar el Git. Baixa'l de https://git-scm.com i torna-hi.
    pause
    exit /b 1
  )
)

REM --- on es el programa? ---
set "PROG="
if exist "%~dp0..\app\main.py" (
  pushd "%~dp0.."
  set "PROG=!CD!"
  popd
) else (
  set "PROG=%~dp0musica"
  if not exist "!PROG!\app\main.py" (
    echo  Baixant el programa a !PROG! ...
    git clone "%REPO%" "!PROG!"
    if errorlevel 1 (
      echo  ERROR baixant el programa de GitHub.
      pause
      exit /b 1
    )
  )
)
cd /d "%PROG%"

if not exist ".git" (
  echo  Aquesta carpeta no es un clone de git: la connecto a GitHub perque
  echo  "Actualitzar" funcioni.
  git init -q
  git remote add origin "%REPO%"
  git fetch -q origin
  for /f "tokens=*" %%b in ('git remote show origin ^| findstr /c:"HEAD branch"') do set "LINIA=%%b"
  set "BRANCA=!LINIA:HEAD branch: =!"
  git reset -q "origin/!BRANCA!"
  git checkout -q -B "!BRANCA!" --track "origin/!BRANCA!"
)

call "%PROG%\suport\Preparar.bat"
if errorlevel 1 (
  pause
  exit /b 1
)

echo  Creant l'acces directe...
"%LOCALAPPDATA%\Musica\entorn\Scripts\python.exe" "%PROG%\app\main.py" --crea-acces

echo.
echo  --------------------------------------------------------------------
echo   Fet! Tens el programa a:  %PROG%
echo   Hi ha un acces directe "Musica" a l'escriptori i al menu Inici.
echo.
echo   Per tenir-lo a la BARRA DE TASQUES: clic dret damunt de l'acces
echo   directe de l'escriptori i "Ancora a la barra de tasques" (al
echo   Windows 11, primer "Mostra mes opcions").
echo  --------------------------------------------------------------------
echo.
start "" "%PROG%\Musica.bat"
pause
