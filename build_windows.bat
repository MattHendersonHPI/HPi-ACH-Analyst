@echo off
setlocal
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --windowed --onefile --name HPiACHAnalyst --add-data "Logo\HPi_Logo_300.png;Logo" main.py
if errorlevel 1 exit /b 1
echo Built dist\HPiACHAnalyst.exe
