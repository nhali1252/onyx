@echo off
title License Server
color 0A

echo ========================================
echo  STARTING LICENSE SERVER
echo ========================================
echo.

cd /d D:\Desktop\romfa\8sG4\T4PUBL

echo Starting Flask server on port 5000...
echo.
python license_server_cloud.py

pause