@echo off
echo ========================================
echo  BUILDING ONYX UNLOCKER
echo ========================================

echo Installing dependencies...
pip install pyinstaller

echo.
echo Building EXE...
pyinstaller --onefile --console --name Onyx_Unlocker --hidden-import platform --hidden-import colorama --hidden-import requests --hidden-import threading --hidden-import socket --hidden-import uuid onyx_unlocker.py

echo.
echo ========================================
echo  BUILD COMPLETE!
echo ========================================
echo EXE: dist\Onyx_Unlocker.exe
pause