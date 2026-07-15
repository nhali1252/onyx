#!/usr/bin/env python3
"""
Build standalone EXE with embedded files
Run: python build_exe.py
"""

import os
import sys
import base64
import shutil
import subprocess
import json

def encode_file(filepath):
    try:
        with open(filepath, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    except Exception as e:
        print(f"  ❌ Failed to encode {filepath}: {e}")
        return None

def build_exe():
    print("\n" + "=" * 60)
    print("  🚀 BUILDING STANDALONE EXE")
    print("=" * 60)
    
    files_to_embed = [
        'preload.so',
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
    with open('adb_commander_otp.py', 'rb') as f:
        content = f.read()
        source = content.decode('utf-8', errors='ignore')
    
    print("🔧 Embedding files into source...")
    embedded_str = json.dumps(embedded_data, indent=4)
    source = source.replace('EMBEDDED_FILES = {}', f'EMBEDDED_FILES = {embedded_str}')
    
    with open('adb_commander_embedded.py', 'w', encoding='utf-8') as f:
        f.write(source)
    print("✅ Created embedded version")
    
    print("\n🔨 Building EXE with PyInstaller...")
    print("This may take a few minutes...\n")
    
    for folder in ['build', 'dist', '__pycache__']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
    
    try:
        import PyInstaller
    except ImportError:
        print("📦 Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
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
        print("\n📊 File info:")
        print(f"  Embedded files: {len(embedded_data)}")
        print("\n📋 HOW TO USE:")
        print("  1. Copy ADB_Commander.exe to any computer")
        print("  2. Run it (no other files needed)")
        print("  3. Press [O] to enter OTP")
        print("  4. Admin generates OTP on web panel")
        print("  5. Enter OTP in software")
        print("  6. Admin verifies on web panel")
        print("  7. Software unlocks!")
        print("\n🌐 Admin Panel:")
        print("  http://api.alii.uk:5000/")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Build failed: {e}")
        sys.exit(1)
    
    if os.path.exists('adb_commander_embedded.py'):
        os.remove('adb_commander_embedded.py')
        print("🧹 Cleaned up temporary files")

if __name__ == "__main__":
    if not os.path.exists('adb_commander_otp.py'):
        print("❌ Missing: adb_commander_otp.py")
        sys.exit(1)
    
    build_exe()