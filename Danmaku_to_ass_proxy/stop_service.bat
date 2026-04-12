@echo off
setlocal

echo ============================================
echo Bilibili Danmaku Proxy - Stop Service
echo ============================================
echo.

set BASE_DIR=%~dp0
set CONFIG_INI=%BASE_DIR%config.ini
set SERVER_PORT=5000

if exist "%CONFIG_INI%" (
    for /f "usebackq tokens=1,2 delims== " %%a in ("%CONFIG_INI%") do (
        if "%%a"=="Port" set "SERVER_PORT=%%b"
    )
)

set PROXY_URL=http://127.0.0.1:%SERVER_PORT%/health

powershell -Command "try { Invoke-WebRequest -Uri '%PROXY_URL%' -TimeoutSec 2 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel% neq 0 (
    echo Service is not running.
    pause
    exit /b 0
)

echo Service is running at http://127.0.0.1:%SERVER_PORT%
echo.
echo Options:
echo   1. Stop service
echo   2. Cancel
echo.
set /p choice="Enter your choice (1 or 2): "

if "%choice%"=="1" (
    echo.
    echo Stopping service...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%SERVER_PORT%" ^| findstr "LISTENING"') do (
        echo Killing PID: %%a
        taskkill /f /pid %%a >nul 2>&1
    )
    echo Waiting for service to stop...
    set count=0
    :check_stop
    timeout /t 1 /nobreak >nul
    powershell -Command "try { Invoke-WebRequest -Uri '%PROXY_URL%' -TimeoutSec 1 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
    if %errorlevel% neq 0 (
        echo Service stopped successfully.
        goto done
    )
    set /a count+=1
    if %count% lss 10 goto check_stop
    echo Failed to stop service automatically.
    echo Please close the Windows Terminal window manually.
) else (
    echo Cancelled.
)

:done
echo.
pause
