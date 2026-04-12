@echo off
setlocal enabledelayedexpansion

echo ============================================
echo BilibiliPotPlayer - Setup
echo ============================================
echo.

set "BASE_DIR=%~dp0"
set "CONFIG_INI=%BASE_DIR%Danmaku_to_ass_proxy\config.ini"

:: Check config.ini exists
if not exist "%CONFIG_INI%" (
    echo [ERROR] config.ini not found!
    echo Please create config.ini in Danmaku_to_ass_proxy folder.
    pause
    exit /b 1
)

echo [1/5] Reading configuration from config.ini...
echo.

:: Read config values
set "POTPLAYER_PATH="
set "COOKIE="
set "CONDA_ENV=torch"
set "SERVER_PORT=5000"

for /f "usebackq tokens=1,2 delims== " %%a in ("%CONFIG_INI%") do (
    if "%%a"=="Path" set "POTPLAYER_PATH=%%b"
    if "%%a"=="Cookie" set "COOKIE=%%b"
    if "%%a"=="Environment" set "CONDA_ENV=%%b"
    if "%%a"=="Port" set "SERVER_PORT=%%b"
)

echo   PotPlayer Path: %POTPLAYER_PATH%
echo   Conda Environment: %CONDA_ENV%
echo   Server Port: %SERVER_PORT%
echo.

:: Check PotPlayer path
echo [2/5] Checking PotPlayer installation...
if not exist "%POTPLAYER_PATH%" (
    echo [WARNING] PotPlayer not found at: %POTPLAYER_PATH%
    echo Please update Path in config.ini
    pause
    exit /b 1
)
echo   [OK] PotPlayer found
echo.

:: Get PotPlayer directory
for %%a in ("%POTPLAYER_PATH%") do set "POTPLAYER_DIR=%%~dpa"
set "EXTENSION_DIR=%POTPLAYER_DIR%Extension"

echo [3/5] Copying plugin files to PotPlayer Extension folder...
echo   Target: %EXTENSION_DIR%
echo.

:: Create Extension directory if not exists
if not exist "%EXTENSION_DIR%" mkdir "%EXTENSION_DIR%"

:: Copy MediaPlayParse
if not exist "%EXTENSION_DIR%\MediaPlayParse" mkdir "%EXTENSION_DIR%\MediaPlayParse"
copy /y "%BASE_DIR%Media\PlayParse\MediaPlayParse - Bilibili.as" "%EXTENSION_DIR%\MediaPlayParse\" >nul
echo   [OK] MediaPlayParse - Bilibili.as

:: Copy Bilibili_Config.json for MediaPlayParse
copy /y "%BASE_DIR%Media\PlayParse\Bilibili_Config.json" "%EXTENSION_DIR%\MediaPlayParse\" >nul
echo   [OK] Bilibili_Config.json

:: Copy MediaUrlList
if not exist "%EXTENSION_DIR%\MediaUrlList" mkdir "%EXTENSION_DIR%\MediaUrlList"
copy /y "%BASE_DIR%Media\UrlList\MediaUrlList - Bilibili.as" "%EXTENSION_DIR%\MediaUrlList\" >nul
echo   [OK] MediaUrlList - Bilibili.as

echo.

:: Update Bilibili_Config.json with cookie
echo [4/5] Configuring Bilibili cookie...
set "CONFIG_JSON=%EXTENSION_DIR%\MediaPlayParse\Bilibili_Config.json"

if defined COOKIE (
    if not "%COOKIE%"=="" (
        :: Use PowerShell to update JSON
        powershell -Command "$c = Get-Content '%CONFIG_JSON%' | ConvertFrom-Json; $c.cookie = '%COOKIE%'; $c | ConvertTo-Json -Depth 10 | Set-Content '%CONFIG_JSON%' -Encoding UTF8"
        echo   [OK] Cookie configured
    ) else (
        echo   [SKIP] Cookie is empty, please configure manually
    )
) else (
    echo   [SKIP] Cookie not set in config.ini
)
echo.

:: Register protocol
echo [5/5] Registering bilibili-player:// protocol...

:: Get launcher path
set "LAUNCHER_PATH=%BASE_DIR%Danmaku_to_ass_proxy\bilibili_launcher.bat"

:: Create temp reg file
set "TEMP_REG=%TEMP%\bilibili_protocol.reg"
echo Windows Registry Editor Version 5.00 > "%TEMP_REG%"
echo. >> "%TEMP_REG%"
echo [HKEY_CLASSES_ROOT\bilibili-player] >> "%TEMP_REG%"
echo @="URL:Bilibili PotPlayer Protocol" >> "%TEMP_REG%"
echo "URL Protocol"="" >> "%TEMP_REG%"
echo. >> "%TEMP_REG%"
echo [HKEY_CLASSES_ROOT\bilibili-player\shell] >> "%TEMP_REG%"
echo. >> "%TEMP_REG%"
echo [HKEY_CLASSES_ROOT\bilibili-player\shell\open] >> "%TEMP_REG%"
echo. >> "%TEMP_REG%"
echo [HKEY_CLASSES_ROOT\bilibili-player\shell\open\command] >> "%TEMP_REG%"

:: Convert path to double backslash format
set "LAUNCHER_PATH_ESC=%LAUNCHER_PATH:\=\\%"
echo @="\"%LAUNCHER_PATH_ESC%\" \"%%1\"" >> "%TEMP_REG%"

:: Import reg file
reg import "%TEMP_REG%" >nul 2>&1
del "%TEMP_REG%"

echo   [OK] Protocol registered
echo.

echo ============================================
echo Setup completed successfully!
echo ============================================
echo.
echo Next steps:
echo   1. Install Tampermonkey extension in your browser
echo   2. Add the userscript from tampermonkey folder
echo   3. Open any Bilibili video page and click the PotPlayer button
echo.
pause
