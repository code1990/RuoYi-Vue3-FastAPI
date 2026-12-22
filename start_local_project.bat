@echo off
setlocal EnableExtensions

set "ROOT_DIR=%~dp0"
set "FRONTEND_DIR=%ROOT_DIR%ruoyi-fastapi-frontend"
set "BACKEND_DIR=%ROOT_DIR%ruoyi-fastapi-backend"
set "BACKEND_PYTHON=%BACKEND_DIR%\.venv\Scripts\python.exe"
set "MYSQL_HOME=D:\sdk\mysql-8.4.9-winx64"
set "MYSQLD=%MYSQL_HOME%\bin\mysqld.exe"
set "FRONTEND_URL=http://127.0.0.1:5173"

if not exist "%BACKEND_PYTHON%" (
  echo Backend Python not found: "%BACKEND_PYTHON%"
  pause
  exit /b 1
)

if not exist "%FRONTEND_DIR%\package.json" (
  echo Frontend package.json not found: "%FRONTEND_DIR%"
  pause
  exit /b 1
)

rem ---------- MySQL ----------
call :is_listening 3306
if errorlevel 1 (
  echo Starting local MySQL...
  if not exist "%MYSQL_HOME%\tmp" mkdir "%MYSQL_HOME%\tmp"
  if exist "%MYSQLD%" (
    start "RuoYi Local MySQL" /min "%MYSQLD%" --defaults-file="%MYSQL_HOME%\my.ini"
    call :wait_port 3306 30
    if errorlevel 1 (
      echo MySQL did not start on port 3306.
    ) else (
      echo MySQL is ready.
    )
  ) else (
    echo Mysqld not found: "%MYSQLD%"
  )
) else (
  echo MySQL is already running.
)

rem ---------- Backend ----------
call :is_listening 9100
if errorlevel 1 (
  echo Starting backend on http://127.0.0.1:9100 ...
  start "RuoYi Backend" /D "%BACKEND_DIR%" cmd /k ""%BACKEND_PYTHON%" app.py"
  call :wait_port 9100 60
  if errorlevel 1 (
    echo Backend did not start on port 9100. Check the backend window for errors.
  ) else (
    echo Backend is ready.
  )
) else (
  echo Backend is already running on port 9100.
)

rem ---------- Frontend ----------
call :is_listening 5173
if errorlevel 1 (
  echo Starting frontend on %FRONTEND_URL% ...
  start "RuoYi Frontend" /D "%FRONTEND_DIR%" cmd /k "set VITE_DEV_API_PROXY_TARGET=http://127.0.0.1:9100&& npm run dev -- --host 127.0.0.1 --port 5173 --strictPort"
  call :wait_port 5173 60
  if errorlevel 1 (
    echo Frontend did not start on port 5173. Check the frontend window for errors.
    pause
    exit /b 1
  )
  echo Frontend is ready.
) else (
  echo Frontend is already running on port 5173.
)

echo Opening %FRONTEND_URL% ...
start "" "%FRONTEND_URL%"

endlocal
exit /b 0

:is_listening
set "CHECK_PORT=%~1"
netstat -ano | findstr /C:":%CHECK_PORT% " | findstr /C:"LISTENING" >nul
exit /b %errorlevel%

:wait_port
set "WAIT_PORT=%~1"
set "WAIT_MAX=%~2"
set /a WAIT_COUNT=0
:wait_port_loop
call :is_listening %WAIT_PORT%
if not errorlevel 1 exit /b 0
set /a WAIT_COUNT+=1
if %WAIT_COUNT% GEQ %WAIT_MAX% exit /b 1
ping -n 2 127.0.0.1 >nul
goto wait_port_loop
