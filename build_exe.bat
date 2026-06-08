@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_CMD="

python --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=python"

if not defined PYTHON_CMD (
    py -3.11 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3.11"
)

if not defined PYTHON_CMD (
    py --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py"
)

if not defined PYTHON_CMD (
    echo Python was not found.
    echo Install Python 3.11+ or run this from an activated virtual environment.
    exit /b 1
)

%PYTHON_CMD% -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller is not installed. Installing it into the active Python environment...
    %PYTHON_CMD% -m pip install pyinstaller
    if errorlevel 1 exit /b 1
)

echo Building NEXUS as a windowed onedir executable...
%PYTHON_CMD% -m PyInstaller ^
    --name NEXUS ^
    --onedir ^
    --windowed ^
    --noconfirm ^
    --clean ^
    --add-data "config.example.json;." ^
    --add-data ".env.example;." ^
    --hidden-import edge_tts ^
    --hidden-import pyttsx3 ^
    --hidden-import pyautogui ^
    --hidden-import pyperclip ^
    --hidden-import keyboard ^
    --hidden-import mss ^
    main.py

if errorlevel 1 (
    echo Build failed.
    exit /b 1
)

echo.
echo Build complete: dist\NEXUS\NEXUS.exe
echo The executable is built with --windowed, so launching it will not open a console window.
