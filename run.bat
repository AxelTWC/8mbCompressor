@echo off
REM MP4 Video Compressor - Launcher Script
REM This script runs the video compressor application

cd /d "%~dp0"

REM Check if .venv exists
if not exist ".venv\" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Check if PyQt5 is installed
python -m pip show PyQt5 > nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    python -m pip install PyQt5
)

REM Run the application
echo Starting MP4 Video Compressor...
python main.py

pause
