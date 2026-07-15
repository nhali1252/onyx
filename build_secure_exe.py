#!/usr/bin/env python3
"""
Build self-contained EXE with embedded files
Run: python build_secure_exe.py
"""

import os
import sys
import base64
import shutil
import subprocess
import json
from pathlib import Path

def encode_file(filepath):
    """Encode file to base64"""
    try:
        with open(filepath, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    except Exception as e:
        print(f"  ❌ Failed to encode {filepath}: {e}")
        return None

def build_exe():
    """Build the self-contained EXE"""
    print("\n" + "=" * 60)
    print("  BUILDING SELF-CONTAINED EXE")
    print("=" * 60)
    
    # Files to embed
    files_to_embed = [
        'preload.so',
        'su',
        'abl.elf',
        'onyx_gpt_both4.bin',
        'bonito.img',
        'gpt_both4.bin'
    ]
    
    # Check which files exist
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
    
    # Encode files
    print("\n📦 Encoding files...")
    embedded_data = {}
    for f in existing_files:
        print(f"  Encoding: {f}")
        encoded = encode_file(f)
        if encoded:
            embedded_data[f] = encoded
            print(f"  ✅ Encoded: {f} ({len(encoded)} chars)")
    
    # Read the source file
    print("\n📄 Reading source file...")
    with open('adb_commander_secure.py', 'r') as f:
        source = f.read()
    
    # Replace EMBEDDED_FILES with encoded data
    print("🔧 Embedding files into source...")
    embedded_str = json.dumps(embedded_data, indent=4)
    source = source.replace('EMBEDDED_FILES = {}', f'EMBEDDED_FILES = {embedded_str}')
    
    # Write the embedded version
    with open('adb_commander_embedded.py', 'w') as f:
        f.write(source)
    print("✅ Created embedded version: adb_commander_embedded.py")
    
    # Build with PyInstaller
    print("\n🔨 Building EXE with PyInstaller...")
    print("This may take a few minutes...\n")
    
    # Clean previous builds
    for folder in ['build', 'dist', '__pycache__']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
    
    # PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console",
        "--name", "ADB_Commander_Secure",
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
        print("  dist\\ADB_Commander_Secure.exe")
        print("\n📊 File info:")
        print(f"  Embedded files: {len(embedded_data)}")
        print(f"  Total encoded size: {sum(len(v) for v in embedded_data.values()) / 1024:.1f} KB")
        print("\n📋 How to use:")
        print("  1. Copy ADB_Commander_Secure.exe to any location")
        print("  2. Run it (no other files needed)")
        print("  3. License server must be running")
        print("  4. All files auto-extract and auto-delete")
        print("\n" + "=" * 60)
        
    except Exception as e:
        print(f"❌ Build failed: {e}")
        sys.exit(1)
    
    # Cleanup embedded file
    if os.path.exists('adb_commander_embedded.py'):
        os.remove('adb_commander_embedded.py')
        print("🧹 Cleaned up temporary files")

def create_icon():
    """Create a simple icon if none exists"""
    if not os.path.exists('icon.ico'):
        print("\n🎨 Creating default icon...")
        try:
            # Try to use PIL to create icon
            from PIL import Image, ImageDraw
            img = Image.new('RGB', (256, 256), color='#2196F3')
            d = ImageDraw.Draw(img)
            d.text((50, 100), "ADB", fill='white', size=80)
            img.save('icon.ico', format='ICO')
            print("✅ Created icon.ico")
        except:
            print("⚠️  Could not create icon. Place icon.ico in the directory if desired.")

if __name__ == "__main__":
    # Check for required files
    required_files = ['adb_commander_secure.py']
    for f in required_files:
        if not os.path.exists(f):
            print(f"❌ Missing: {f}")
            print("Please ensure adb_commander_secure.py is in the current directory.")
            sys.exit(1)
    
    # Install PyInstaller if needed
    try:
        import PyInstaller
    except ImportError:
        print("📦 Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    build_exe()