"""
Build script to create a standalone .exe using PyInstaller
Run this script to create the executable
"""

import subprocess
import sys
import os

def build_exe():
    """Build the executable using PyInstaller"""
    print("Building MP4 Video Compressor executable...")
    print("=" * 60)
    
    # Install PyInstaller if not already installed
    print("Checking PyInstaller...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pyinstaller"])
    
    # Create the executable
    cmd = [
        sys.executable,
        "-m", "pyinstaller",
        "--name=MP4VideoCompressor",
        "--onefile",
        "--windowed",
        "--icon=NONE",
        "--add-data=.;.",
        "main.py"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    print("=" * 60)
    
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        print("=" * 60)
        print("✓ Build successful!")
        print("✓ Executable created: dist/MP4VideoCompressor.exe")
        print("\nNOTE: FFmpeg must be installed on the system where this")
        print("application is run. Download from: https://ffmpeg.org/download.html")
    else:
        print("✗ Build failed")
        sys.exit(1)

if __name__ == "__main__":
    build_exe()
