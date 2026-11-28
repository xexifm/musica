@echo off
REM ===========================================================================
REM  MUSICA - doble clic per obrir el programa.
REM
REM  El primer cop prepara l'entorn de Python (a %LOCALAPPDATA%\Musica\entorn,
REM  fora d'aquesta carpeta) i instal.la les llibreries. Despres, nomes obre la
REM  finestra (sense consola). Si ja esta oberta, la porta al davant.
REM
REM  ASCII PUR: els .bat amb accents es trenquen segons la pagina de codis.
REM ===========================================================================
setlocal
cd /d "%~dp0"
set "ENTORN=%LOCALAPPDATA%\Musica\entorn"

call "%~dp0suport\Preparar.bat" /silenci
if errorlevel 1 (
  echo.
  echo  No s'ha pogut preparar el programa. Mira els missatges de sobre.
  pause
  exit /b 1
)

start "" "%ENTORN%\Scripts\pythonw.exe" "%~dp0app\main.py" %*
exit /b 0
