#!/usr/bin/env python3
"""
Quick setup script for one-time 2-hour license system
"""

import os
import sys
import subprocess
import json
import secrets
from datetime import datetime

def setup():
    """Setup the one-time license system"""
    print("=" * 60)
    print("  ONE-TIME 2-HOUR LICENSE SYSTEM SETUP")
    print("=" * 60)
    
    # Generate secure keys
    secret_key = secrets.token_hex(32)
    api_key = secrets.token_hex(16)
    
    # Create config file
    config = {
        'secret_key': secret_key,
        'api_key': api_key,
        'server_url': 'http://localhost:5000',
        'license_duration_hours': 2,
        'max_devices': 1,
        'one_time_use': True
    }
    
    with open('license_config.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    print("\n✅ Configuration created: license_config.json")
    print(f"  Secret Key: {secret_key[:16]}...")
    print(f"  API Key: {api_key}")
    
    # Generate test token
    print("\n🔑 Generating test license token...")
    try:
        # Import and run license server in standalone mode
        sys.path.insert(0, os.getcwd())
        from license_server import OneTimeLicenseServer
        
        server = OneTimeLicenseServer(secret_key)
        token = server.generate_token("test_user", hours=2)
        
        print(f"\n  Token: {token}")
        print("\n  This token is valid for 2 hours, one-time use.")
        print("  Save this token to share with users.")
        
        # Save token to file
        with open('test_token.txt', 'w') as f:
            f.write(f"Token: {token}\n")
            f.write(f"User: test_user\n")
            f.write(f"Valid: 2 hours\n")
            f.write(f"Type: One-time use\n")
            f.write(f"Generated: {datetime.utcnow().isoformat()}\n")
        
        print(f"\n  Token saved to: test_token.txt")
        
    except Exception as e:
        print(f"  ❌ Error generating test token: {e}")
        print("  Please run the license server to generate tokens.")
    
    print("\n" + "=" * 60)
    print("  SETUP COMPLETE")
    print("=" * 60)
    print("\n📁 Files created:")
    print("  license_config.json     - Server configuration")
    print("  test_token.txt          - Test license token")
    print("\n🚀 Next steps:")
    print("  1. Start the license server:")
    print("     python license_server.py")
    print("  2. Test with the generated token")
    print("  3. Distribute the client software")
    print("  4. Generate tokens for users")
    print("\n🔧 To generate a token for a user:")
    print("  curl -X POST http://localhost:5000/generate \\")
    print("    -H 'Content-Type: application/json' \\")
    print("    -d '{\"user_id\":\"user123\", \"hours\":2}'")

if __name__ == "__main__":
    # Check for required packages
    try:
        import flask
        import cryptography
        import requests
        print("✅ Required packages found")
    except ImportError:
        print("📦 Installing required packages...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "flask", "flask-cors", "cryptography", "requests", "colorama"
        ])
        print("✅ Packages installed")
    
    setup()