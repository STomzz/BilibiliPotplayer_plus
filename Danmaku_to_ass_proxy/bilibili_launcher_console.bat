@echo off
setlocal enabledelayedexpansion

set BASE_DIR=%~dp0
set CONFIG_INI=%BASE_DIR%config.ini
set PYTHON_SCRIPT=%BASE_DIR%Danmaku_to_ass_proxy.py

:: Read config from config.ini
set POTPLAYER_PATH=
set CONDA_ENV=torch
set SERVER_PORT=5000
set TERMINAL_PROFILE=Command Prompt

if exist "%CONFIG_INI%" (
    for /f "usebackq tokens=1,2 delims== " %%a in ("%CONFIG_INI%") do (
        if "%%a"=="Path" set "POTPLAYER_PATH=%%b"
        if "%%a"=="Environment" set "CONDA_ENV=%%b"
        if "%%a"=="Port" set "SERVER_PORT=%%b"
        if "%%a"=="TerminalProfile" set "TERMINAL_PROFILE=%%b"
    )
)

:: Default PotPlayer path if not set
if not defined POTPLAYER_PATH set "POTPLAYER_PATH=D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe"

set PROXY_URL=http://127.0.0.1:%SERVER_PORT%/health

:: Get full URL parameter with special characters preserved
set "VIDEO_URL=%~1"

:: Remove protocol prefix
if defined VIDEO_URL (
    set "VIDEO_URL=!VIDEO_URL:bilibili-player://=!"
)

:: Check if proxy is running
powershell -Command "try { Invoke-WebRequest -Uri '%PROXY_URL%' -TimeoutSec 2 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel%==0 goto launch_potplayer

echo starting server...

start "" wt.exe -p "%TERMINAL_PROFILE%" cmd /k "cd /d %BASE_DIR% && conda activate %CONDA_ENV% && python %PYTHON_SCRIPT%"

set count=0
:wait_proxy
powershell -Command "try { Invoke-WebRequest -Uri '%PROXY_URL%' -TimeoutSec 1 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel%==0 (
    echo server started!
    goto launch_potplayer
)
set /a count+=1
if %count% geq 15 (
    echo server failed!
    pause
    exit /b 1
)
timeout /t 1 /nobreak >nul
goto wait_proxy

:launch_potplayer
if defined VIDEO_URL (
    start "" "%POTPLAYER_PATH%" "!VIDEO_URL!"
) else (
    start "" "%POTPLAYER_PATH%"
)

exit /b 0