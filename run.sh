#!/bin/bash
# MP4 Video Compressor - Launcher Script (Linux/macOS)
# This script runs the video compressor application

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate

# Check if PyQt5 is installed
python -m pip show PyQt5 > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    python -m pip install PyQt5
fi

# Run the application
echo "Starting MP4 Video Compressor..."
python main.py
