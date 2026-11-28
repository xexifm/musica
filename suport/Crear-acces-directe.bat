@echo off
REM ===========================================================================
REM  Crea l'acces directe "Musica" (escriptori i menu Inici) amb la icona del
REM  vinil, per poder-lo ANCORAR A LA BARRA DE TASQUES.
REM  Windows no deixa ancorar un .bat: nomes accessos directes a un programa.
REM  Tambe es pot fer des del programa: Configuracio > Programa.
REM  ASCII PUR.
REM ===========================================================================
setlocal
call "%~dp0Preparar.bat" /silenci || (pause & exit /b 1)
"%LOCALAPPDATA%\Musica\entorn\Scripts\python.exe" "%~dp0..\app\main.py" --crea-acces
echo.
echo  ---------------------------------------------------------------------
echo   Per ANCORAR-LO: clic dret damunt de l'acces directe de l'escriptori
echo   i "Ancora a la barra de tasques" (al Windows 11, primer "Mostra mes
echo   opcions").
echo.
echo   SI JA EL TENIES ANCORAT: treu-lo de la barra i torna'l a ancorar.
echo  ---------------------------------------------------------------------
echo.
pause
