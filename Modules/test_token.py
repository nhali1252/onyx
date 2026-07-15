#!/usr/bin/env python3
"""
Quick token test
"""
import sys
import json
import base64
from datetime import datetime

MASTER_SECRET = "your-very-secret-key-change-this-in-production"

def decrypt_token(token):
    try:
        key = MASTER_SECRET.encode()
        encrypted = base64.b64decode(token.encode())
        decrypted = bytearray()
        for i, byte in enumerate(encrypted):
            decrypted.append(byte ^ key[i % len(key)])
        return json.loads(decrypted.decode())
    except Exception as e:
        print(f"Decrypt error: {e}")
        return None

def test_token():
    token = input("\nPaste token to test: ").strip()
    
    if not token:
        print("No token provided")
        return
    
    data = decrypt_token(token)
    
    if data:
        print("\n✅ Token decrypted successfully!")
        print(f"  User: {data.get('user_id')}")
        print(f"  Created: {data.get('created')}")
        print(f"  Expires: {data.get('expiry')}")
        print(f"  Used: {data.get('used', False)}")
        print(f"  Hours: {data.get('hours')}")
        
        # Check expiry
        expiry = datetime.fromisoformat(data['expiry'])
        now = datetime.utcnow()
        if now > expiry:
            print(f"  ⚠️  EXPIRED! ({(now - expiry).total_seconds() / 3600:.1f} hours ago)")
        else:
            remaining = (expiry - now).total_seconds() / 3600
            print(f"  ✅ Valid for: {remaining:.1f} more hours")
    else:
        print("❌ Failed to decrypt token")

if __name__ == "__main__":
    test_token()