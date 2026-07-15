#!/usr/bin/env python3
"""
Secure Build - All Files Inside Single Executable (GUI, No Console)
Works on Windows, macOS, and Linux.
"""

import os
import sys
import base64
import shutil
import subprocess
import json

# Platform detection
IS_WINDOWS = (sys.platform == 'win32')
IS_MACOS = (sys.platform == 'darwin')
IS_LINUX = (sys.platform.startswith('linux'))

# List of files to embed (platform-dependent)
WINDOWS_FILES = ['adb.exe', 'fastboot.exe', 'AdbWinApi.dll', 'AdbWinUsbApi.dll']
CORE_FILES = [
    'preload.so', 'abl.elf', 'onyx_gpt_both4.bin', 'bonito.img', 'gpt_both4.bin'
]

FILES_TO_EMBED = CORE_FILES.copy()
if IS_WINDOWS:
    FILES_TO_EMBED.extend(WINDOWS_FILES)

OPTIONAL_FILES = []
if IS_WINDOWS:
    OPTIONAL_FILES = [
        'libusb-1.0.dll', 'SDL2.dll', 'avcodec-61.dll', 'avformat-61.dll',
        'avutil-59.dll', 'swresample-5.dll'
    ]

def encode_file(filepath):
    try:
        with open(filepath, 'rb') as f:
            data = f.read()
        return base64.b64encode(data).decode()
    except Exception as e:
        print(f"  Failed to encode {filepath}: {e}")
        return None

def build_secure_exe():
    print("\n" + "=" * 70)
    print(f"  🔒 SECURE BUILD - All Files Inside Single EXE/APP ({sys.platform})")
    print("=" * 70)

    # 1. Gather files
    files_to_pack = []
    for f in FILES_TO_EMBED:
        if os.path.exists(f):
            files_to_pack.append(f)
            print(f"  Found: {f}")
        else:
            print(f"  Missing: {f}")

    for f in OPTIONAL_FILES:
        if os.path.exists(f):
            files_to_pack.append(f)
            print(f"  Found: {f} (optional)")

    if not files_to_pack:
        print("\nNo files found to embed!")
        sys.exit(1)

    # 2. Encode files to base64
    print("\nEncoding files to base64...")
    encoded_files = {}
    for f in files_to_pack:
        print(f"  Encoding: {f}")
        encoded = encode_file(f)
        if encoded:
            encoded_files[f] = encoded
            print(f"  Encoded: {f} ({len(encoded)} chars)")

    # 3. Read main source
    print("\nReading main source...")
    with open('onyx_unlocker.py', 'r', encoding='utf-8') as f:
        main_code = f.read()

    # 4. Replace EMBEDDED_FILES in main code
    embedded_str = json.dumps(encoded_files, indent=2)
    main_code = main_code.replace('EMBEDDED_FILES = {}', f'EMBEDDED_FILES = {embedded_str}')

    # 5. Encode main code as base64
    main_code_b64 = base64.b64encode(main_code.encode('utf-8')).decode()

    # 6. Create loader
    loader_code = '''#!/usr/bin/env python3
import base64, os, sys, tempfile, shutil, subprocess, platform, time, socket, threading, uuid, json
from pathlib import Path
from datetime import datetime, timedelta

MAIN_CODE_B64 = ""

def run():
    main_code = base64.b64decode(MAIN_CODE_B64).decode('utf-8')
    exec(main_code, globals())
    if 'main' in globals():
        globals()['main']()
    else:
        print("ERROR: main() function not found.")

if __name__ == "__main__":
    run()
'''

    loader_code = loader_code.replace('MAIN_CODE_B64 = ""', f'MAIN_CODE_B64 = "{main_code_b64}"')

    with open('onyx_loader.py', 'w', encoding='utf-8') as f:
        f.write(loader_code)
    print("Created secure loader")

    # 7. Build with PyInstaller
    print("\nBuilding executable with PyInstaller...")
    print("This may take a few minutes...\n")

    # Clean previous builds
    for folder in ['build', 'dist', '__pycache__']:
        if os.path.exists(folder):
            shutil.rmtree(folder)

    # Ensure PyInstaller is installed
    try:
        import PyInstaller
    except ImportError:
        print("📦 Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

    # Platform-specific flags
    if IS_WINDOWS:
        console_flag = '--noconsole'
    elif IS_MACOS:
        console_flag = '--windowed'
    else:
        console_flag = '--noconsole'

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        console_flag,
        "--name", "Onyx_Unlocker",
        "--clean", "--noconfirm",
        "--hidden-import", "platform",
        "--hidden-import", "colorama",
        "--hidden-import", "requests",
        "--hidden-import", "threading",
        "--hidden-import", "socket",
        "--hidden-import", "uuid",
        "--hidden-import", "customtkinter",
        "--hidden-import", "PIL",
        "--hidden-import", "PIL.Image",
        "--hidden-import", "PIL.ImageTk",
        "--hidden-import", "PIL._imaging",          # <-- ADDED
        "--hidden-import", "qrcode",
        "--hidden-import", "tkinter",
        "--hidden-import", "tkinter.ttk",
        "--hidden-import", "tkinter.messagebox",
        "--hidden-import", "tkinter.filedialog",
        "--hidden-import", "tkinter.scrolledtext",
        "--collect-all", "PIL",                     # <-- ADDED (ensures all PIL submodules)
        "onyx_loader.py"
    ]

    try:
        subprocess.check_call(cmd)
        print("\n" + "=" * 70)
        print("  ✅ BUILD COMPLETE!")
        print("=" * 70)
        print(f"\n📁 Executable location:")
        if IS_WINDOWS:
            print("  dist\\Onyx_Unlocker.exe")
        elif IS_MACOS:
            print("  dist/Onyx_Unlocker.app")
        else:
            print("  dist/Onyx_Unlocker")
        print(f"\n📊 {len(files_to_pack)} files embedded inside the binary (base64 encoded)")
        print("  No external files are needed – everything is self-contained.")
        if IS_LINUX:
            print("\n🐧 To run: chmod +x dist/Onyx_Unlocker && ./dist/Onyx_Unlocker")
        print("\n🌐 Admin Panel: http://api.alii.uk:5000/")
        print("=" * 70)
    except Exception as e:
        print(f"Build failed: {e}")
        sys.exit(1)

    if os.path.exists('onyx_loader.py'):
        os.remove('onyx_loader.py')

if __name__ == "__main__":
    if not os.path.exists('onyx_unlocker.py'):
        print("Missing: onyx_unlocker.py")
        sys.exit(1)
    build_secure_exe()