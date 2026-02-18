@echo off
REM Build script for creating the .exe executable
REM Run this script to create a standalone executable

cd /d "%~dp0"

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Install PyInstaller if not already installed
echo Checking PyInstaller...
python -m pip install PyInstaller > nul 2>&1

REM Create the executable
echo Building MP4 Video Compressor executable...
python -m PyInstaller ^
    --name=MP4VideoCompressor ^
    --onefile ^
    --windowed ^
    --icon=NONE ^
    main.py

if errorlevel 1 (
    echo Build failed!
    pause
    exit /b 1
)

echo.
echo Build successful!
echo Executable created: dist\MP4VideoCompressor.exe
echo.
echo To run the application, execute: dist\MP4VideoCompressor.exe
echo.
echo NOTE: FFmpeg must be installed on the system where this
echo application is run. Download from: https://ffmpeg.org/download.html
echo.
pause
