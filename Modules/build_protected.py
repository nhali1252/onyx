#!/usr/bin/env python3
"""
Complete build script for creating protected version
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def install_dependencies():
    """Install required packages"""
    print("📦 Installing dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def create_certificate():
    """Create self-signed certificate for HTTPS (optional)"""
    print("🔐 Creating self-signed certificate...")
    try:
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:4096",
            "-keyout", "server.key", "-out", "server.crt",
            "-days", "365", "-nodes",
            "-subj", "/CN=localhost"
        ], check=True)
    except:
        print("⚠️  OpenSSL not found. Skipping certificate generation.")

def build_protected():
    """Build the protected version"""
    print("\n🔒 Building Protected Version")
    print("=" * 60)
    
    # Step 1: Install dependencies
    install_dependencies()
    
    # Step 2: Create directory structure
    os.makedirs("protected", exist_ok=True)
    os.makedirs("server_files", exist_ok=True)
    
    # Step 3: Copy files
    print("📁 Copying files...")
    shutil.copy("adb_commands_protected.py", "protected/")
    shutil.copy("license_server.py", "server_files/")
    shutil.copy("serve_code.py", "server_files/")
    shutil.copy("obfuscate.py", "protected/")
    
    # Step 4: Run obfuscation
    print("🔀 Obfuscating code...")
    subprocess.check_call([
        sys.executable, "obfuscate.py",
        "adb_commands_protected.py",
        "http://your-server.com:5000"
    ])
    
    # Step 5: Create server certificate
    create_certificate()
    
    # Step 6: Create deployment package
    print("📦 Creating deployment package...")
    with open("deploy_instructions.txt", "w") as f:
        f.write("""
DEPLOYMENT INSTRUCTIONS
=======================

1. Server Setup:
   ------------
   - Copy server_files/ to your server
   - Install Python 3.8+ and dependencies
   - Run: python license_server.py
   - OR run: python serve_code.py
   - Configure firewall to allow port 5000
   - Use HTTPS in production

2. Client Setup:
   ------------
   - Copy protected/ directory to client
   - Run: python adb_commander.py
   - Enter your license token when prompted

3. Security Notes:
   --------------
   - Change all SECRET_KEY values
   - Use a real database for licenses
   - Use HTTPS in production
   - Revoke licenses when needed
   - Monitor license usage

4. Testing:
   --------
   - Test with local server first
   - Test token generation and validation
   - Test hardware fingerprinting
   - Test offline mode
""")
    
    print("\n✅ Build complete!")
    print("\n📁 Generated files:")
    print("   protected/          - Client files (distribute this)")
    print("   server_files/       - Server files")
    print("   deploy_instructions.txt - Deployment guide")
    print("   server.key          - SSL key")
    print("   server.crt          - SSL certificate")

if __name__ == "__main__":
    if not os.path.exists("adb_commands_protected.py"):
        print("❌ Source file not found: adb_commands_protected.py")
        sys.exit(1)
    
    build_protected()