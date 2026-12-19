@echo off
rem devilmc-nx: makes devilmc-nx.nro from your own copy of the game (drop the .iso on this file, or see tools\make_nro.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\make_nro.ps1" %*
set "CODE=%ERRORLEVEL%"
echo %CMDCMDLINE% | find /i "/c" >nul && pause
exit /b %CODE%
