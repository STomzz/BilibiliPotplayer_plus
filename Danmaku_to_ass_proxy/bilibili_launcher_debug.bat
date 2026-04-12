@echo off
setlocal enabledelayedexpansion

echo ============================================
echo Bilibili Launcher Debug
echo ============================================
echo.

set BASE_DIR=%~dp0
set CONFIG_INI=%BASE_DIR%config.ini
set PYTHON_SCRIPT=%BASE_DIR%Danmaku_to_ass_proxy.py

echo BASE_DIR: %BASE_DIR%
echo.

:: Read config from config.ini
set POTPLAYER_PATH=
set CONDA_ENV=torch
set SERVER_PORT=5000
set TERMINAL_PROFILE=Command Prompt

if exist "%CONFIG_INI%" (
    echo Reading config.ini...
    for /f "usebackq tokens=1,2 delims== " %%a in ("%CONFIG_INI%") do (
        if "%%a"=="Path" set "POTPLAYER_PATH=%%b"
        if "%%a"=="Environment" set "CONDA_ENV=%%b"
        if "%%a"=="Port" set "SERVER_PORT=%%b"
        if "%%a"=="TerminalProfile" set "TERMINAL_PROFILE=%%b"
    )
)

if not defined POTPLAYER_PATH set "POTPLAYER_PATH=D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe"

echo POTPLAYER_PATH: %POTPLAYER_PATH%
echo CONDA_ENV: %CONDA_ENV%
echo SERVER_PORT: %SERVER_PORT%
echo TERMINAL_PROFILE: %TERMINAL_PROFILE%
echo.

set PROXY_URL=http://127.0.0.1:%SERVER_PORT%/health

set "VIDEO_URL=%~1"
if defined VIDEO_URL (
    set "VIDEO_URL=!VIDEO_URL:bilibili-player://=!"
    echo VIDEO_URL: %VIDEO_URL%
)
echo.

echo Checking if wt.exe exists...
where wt.exe
if %errorlevel% neq 0 (
    echo [ERROR] wt.exe not found!
    pause
    exit /b 1
)
echo [OK] wt.exe found
echo.

echo Starting danmaku proxy with Windows Terminal...
echo.

start "" wt.exe -p "%TERMINAL_PROFILE%" cmd /k "cd /d %BASE_DIR% && conda activate %CONDA_ENV% && python %PYTHON_SCRIPT%"

echo Waiting for proxy to start...
set count=0
:wait_proxy
powershell -Command "try { Invoke-WebRequest -Uri '%PROXY_URL%' -TimeoutSec 1 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel%==0 (
    echo [OK] Proxy started!
    goto launch_potplayer
)
set /a count+=1
echo Waiting... %count%/15
if %count% geq 15 goto launch_potplayer
timeout /t 1 /nobreak >nul
goto wait_proxy

:launch_potplayer
echo.
echo Launching PotPlayer...
if defined VIDEO_URL (
    start "" "%POTPLAYER_PATH%" "!VIDEO_URL!"
) else (
    start "" "%POTPLAYER_PATH%"
)

echo.
echo Done!
pause
