#!/usr/bin/env python3
"""
Build EXE with api.alii.uk domain
"""

import os
import sys
import base64
import shutil
import subprocess
import json

def encode_file(filepath):
    """Encode file to base64"""
    try:
        with open(filepath, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    except Exception as e:
        print(f"  ❌ Failed to encode {filepath}: {e}")
        return None

def build_exe():
    print("\n" + "=" * 60)
    print("  BUILDING EXE - api.alii.uk")
    print("=" * 60)
    
    files_to_embed = [
        'preload.so',
        'su',
        'abl.elf',
        'onyx_gpt_both4.bin',
        'bonito.img',
        'gpt_both4.bin'
    ]
    
    existing_files = []
    for f in files_to_embed:
        if os.path.exists(f):
            existing_files.append(f)
            print(f"✅ Found: {f}")
        else:
            print(f"⚠️  Missing: {f}")
    
    if not existing_files:
        print("\n❌ No files found to embed!")
        print("Please place the required files in this directory.")
        sys.exit(1)
    
    print("\n📦 Encoding files...")
    embedded_data = {}
    for f in existing_files:
        print(f"  Encoding: {f}")
        encoded = encode_file(f)
        if encoded:
            embedded_data[f] = encoded
            print(f"  ✅ Encoded: {f}")
    
    print("\n📄 Reading source file...")
    with open('adb_commander_cloud.py', 'r') as f:
        source = f.read()
    
    # Change this line
source = source.replace('SERVER_URL = "https://api.alii.uk"', 'SERVER_URL = "http://api.alii.uk:5000"')
    
    print("🔧 Embedding files...")
    embedded_str = json.dumps(embedded_data, indent=4)
    source = source.replace('EMBEDDED_FILES = {}', f'EMBEDDED_FILES = {embedded_str}')
    
    with open('adb_commander_embedded.py', 'w') as f:
        f.write(source)
    print("✅ Created embedded version")
    
    print("\n🔨 Building EXE...")
    
    for folder in ['build', 'dist', '__pycache__']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console",
        "--name", "ADB_Commander",
        "--clean",
        "--noconfirm",
        "adb_commander_embedded.py"
    ]
    
    try:
        subprocess.check_call(cmd)
        
        print("\n" + "=" * 60)
        print("  ✅ BUILD COMPLETE!")
        print("=" * 60)
        print("\n📁 EXE location:")
        print("  dist\\ADB_Commander.exe")
        print("\n🌐 Server URL:")
        print("  https://api.alii.uk")
        print("\n📋 Instructions:")
        print("  1. Copy ADB_Commander.exe to any computer")
        print("  2. Run it (no other files needed)")
        print("  3. It will auto-connect to api.alii.uk")
        print("  4. License is auto-generated based on PC name")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Build failed: {e}")
        sys.exit(1)
    
    if os.path.exists('adb_commander_embedded.py'):
        os.remove('adb_commander_embedded.py')

if __name__ == "__main__":
    if not os.path.exists('adb_commander_cloud.py'):
        print("❌ Missing: adb_commander_cloud.py")
        sys.exit(1)
    
    try:
        import PyInstaller
    except ImportError:
        print("📦 Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    build_exe()