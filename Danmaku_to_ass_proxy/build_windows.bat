@echo off
setlocal

cd /d "%~dp0"

python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --clean --noconfirm danmaku_to_ass_proxy.spec

echo.
echo Build complete. Output:
echo %cd%\dist\danmaku_to_ass_proxy.exe

endlocal
