@echo off
setlocal EnableExtensions

set "MYSQL_HOME=D:\sdk\mysql-8.4.9-winx64"
set "SERVICE_NAME=MySQL84Local"

net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click this file and choose "Run as administrator".
  pause
  exit /b 1
)

if not exist "%MYSQL_HOME%\tmp" mkdir "%MYSQL_HOME%\tmp"

sc.exe config "%SERVICE_NAME%" start= auto >nul
sc.exe failure "%SERVICE_NAME%" reset= 86400 actions= restart/5000/restart/10000/restart/30000 >nul

sc.exe query "%SERVICE_NAME%" | findstr /I "RUNNING" >nul
if errorlevel 1 (
  echo Stopping manually started mysqld processes if any...
  taskkill /IM mysqld.exe /F >nul 2>&1
  echo Starting %SERVICE_NAME% ...
  sc.exe start "%SERVICE_NAME%"
) else (
  echo %SERVICE_NAME% is already running.
)

echo.
sc.exe qc "%SERVICE_NAME%"
echo.
sc.exe query "%SERVICE_NAME%"
pause
endlocal
