#!/usr/bin/env python3
"""
Simple token generator - use this to create tokens
"""

import sys
import json
from datetime import datetime, timedelta
import base64
import secrets

# Try to import cryptography
try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False

# Same secret key as in the license server
MASTER_SECRET = "your-very-secret-key-change-this-in-production"

def generate_token(user_id, hours=2):
    """Generate a simple token"""
    token_data = {
        'token_id': secrets.token_hex(16),
        'user_id': user_id,
        'created': datetime.utcnow().isoformat(),
        'expiry': (datetime.utcnow() + timedelta(hours=hours)).isoformat(),
        'max_devices': 1,
        'features': ['all'],
        'devices': [],
        'is_active': True,
        'is_one_time': True,
        'used': False,
        'session_id': None,
        'hours': hours
    }
    
    # Encrypt the data
    if CRYPTO_AVAILABLE:
        try:
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b'one_time_license_salt_change_this',
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(MASTER_SECRET.encode()))
            cipher = Fernet(key)
            encrypted = cipher.encrypt(json.dumps(token_data).encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except:
            return simple_encrypt(token_data)
    else:
        return simple_encrypt(token_data)

def simple_encrypt(data):
    """Simple encryption fallback"""
    json_str = json.dumps(data)
    key = MASTER_SECRET.encode()
    encrypted = bytearray()
    for i, byte in enumerate(json_str.encode()):
        encrypted.append(byte ^ key[i % len(key)])
    return base64.b64encode(bytes(encrypted)).decode()

if __name__ == "__main__":
    user_id = "user123"
    hours = 2
    
    if len(sys.argv) > 1:
        user_id = sys.argv[1]
    if len(sys.argv) > 2:
        try:
            hours = int(sys.argv[2])
        except:
            pass
    
    token = generate_token(user_id, hours)
    
    print("\n" + "=" * 60)
    print("  LICENSE TOKEN GENERATED")
    print("=" * 60)
    print(f"\n🔑 Token: {token}")
    print(f"👤 User: {user_id}")
    print(f"⏰ Valid: {hours} hours")
    print(f"📅 Generated: {datetime.utcnow().isoformat()}")
    print(f"📅 Expires: {(datetime.utcnow() + timedelta(hours=hours)).isoformat()}")
    print("\n" + "=" * 60)
    print("\n📋 Instructions:")
    print("  1. Copy the token above")
    print("  2. Send it to the user")
    print("  3. User enters it when running the software")
    print("  4. Token is valid for one-time use only")
    print("\n" + "=" * 60)