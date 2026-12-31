@echo off
rem Starts Neon Knights: the version named in `current`. A new version that never reaches the menu is given up for `previous`.
rem The same rules as launcher.sh. A running exe or dll cannot be overwritten: an update lies in its own folder and is taken here.
cd /d "%~dp0" || exit /b 1
if exist unproven if exist tried call :back
:loop
for /f "usebackq delims=" %%a in ("current") do set "v=%%a"
if exist unproven type nul > tried
"versions\%v%\neon-knights.exe" --main-pack "versions/%v%/game.pck" %*
set code=%errorlevel%
for /f "usebackq delims=" %%a in ("current") do set "now=%%a"
if not "%now%"=="%v%" goto loop
if not exist unproven exit /b %code%
call :back
if not "%code%"=="0" goto loop
exit /b %code%

:back
copy /y previous current > nul
del unproven tried 2> nul
for /f "usebackq delims=" %%a in ("current") do set "c=%%a"
echo The new version did not start, going back to %c%.
goto :eof
