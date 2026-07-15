@echo off
title ADB Commander - Online Edition
color 0A

echo ========================================
echo  ADB COMMANDER - Online Edition
echo ========================================
echo.
echo PC Name: %COMPUTERNAME%
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found!
    echo Please install Python 3.6 or higher
    pause
    exit /b 1
)

REM Check if server is running
echo Checking license server...
curl -s -o nul -m 5 http://localhost:5000/health
if errorlevel 1 (
    echo [WARNING] License server not responding.
    echo Please start the server first: python license_server.py
    echo.
    choice /C YN /M "Continue anyway?"
    if errorlevel 2 exit /b
)

echo.
echo Starting ADB Commander...
python adb_commander_online.py

pause