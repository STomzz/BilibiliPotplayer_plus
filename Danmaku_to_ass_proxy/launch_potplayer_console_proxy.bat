@echo off
setlocal

cd /d "%~dp0"

if exist "%USERPROFILE%\miniconda3\condabin\conda.bat" (
    call "%USERPROFILE%\miniconda3\condabin\conda.bat" activate torch
) else if exist "%ProgramData%\miniconda3\condabin\conda.bat" (
    call "%ProgramData%\miniconda3\condabin\conda.bat" activate torch
)

python potplayer_launcher.py --proxy-mode console %*

endlocal
