@echo off
title Onyx License Server (Public)
echo ========================================
echo  Starting License Server + Cloudflare Tunnel
echo ========================================

:: Change to the directory where this batch file is located
cd /d "%~dp0"

echo [1] Starting Flask server...
start "Flask Server" cmd /k "python license_server_cloud.py"

timeout /t 5 /nobreak >nul

echo [2] Starting Cloudflare Tunnel...
:: If cloudflared.exe is in the same folder, use it directly
if exist "cloudflared.exe" (
    cloudflared tunnel --url http://localhost:5000
) else (
    echo cloudflared.exe not found in this folder.
    echo Please download it from: https://github.com/cloudflare/cloudflared/releases
    echo Place cloudflared.exe in this folder.
    pause
    exit /b 1
)

pause