#!/usr/bin/env python3
"""
License Token Generator - Compatible with adb_commander_protected.py
"""

import sys
import json
import base64
import secrets
from datetime import datetime, timedelta

# IMPORTANT: Must match the key in adb_commander_protected.py
MASTER_SECRET = "your-very-secret-key-change-this-in-production"

def generate_token(user_id, hours=2):
    """Generate a token that works with the client"""
    
    # Create token data in the exact format expected by the client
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
    
    # Use the SAME encryption as the client (XOR with master secret)
    try:
        json_str = json.dumps(token_data)
        key = MASTER_SECRET.encode()
        encrypted = bytearray()
        for i, byte in enumerate(json_str.encode()):
            encrypted.append(byte ^ key[i % len(key)])
        token = base64.b64encode(bytes(encrypted)).decode()
        return token
    except Exception as e:
        print(f"Error generating token: {e}")
        return None

def main():
    print("\n" + "=" * 70)
    print("  🔑 LICENSE TOKEN GENERATOR (Compatible Version)")
    print("=" * 70)
    
    # Get user input
    user_id = input("\nEnter user ID (default: testuser): ").strip()
    if not user_id:
        user_id = "testuser"
    
    hours_input = input("Enter hours (default: 2): ").strip()
    hours = int(hours_input) if hours_input else 2
    
    # Generate token
    token = generate_token(user_id, hours)
    
    if token:
        print("\n" + "=" * 70)
        print("  ✅ TOKEN GENERATED SUCCESSFULLY")
        print("=" * 70)
        
        # Show the token prominently
        print("\n📋 COPY THIS TOKEN:")
        print("-" * 70)
        print(f"\n{token}\n")
        print("-" * 70)
        
        # Show token info
        print(f"\n📊 Token Information:")
        print(f"  👤 User: {user_id}")
        print(f"  ⏰ Valid for: {hours} hour(s)")
        print(f"  📅 Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        print(f"  📅 Expires: {(datetime.utcnow() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S')} UTC")
        print(f"  🔒 Type: One-time use only")
        print(f"  💻 Hardware ID: Will be locked on first use")
        
        print("\n" + "=" * 70)
        print("📋 INSTRUCTIONS:")
        print("  1. Copy the token above (the long string)")
        print("  2. Run: python adb_commander_protected.py")
        print("  3. Paste the token when prompted")
        print("  4. The token will work for 1-2 hours (one-time use)")
        print("=" * 70)
        
        # Save token to file for easy access
        try:
            with open('last_token.txt', 'w') as f:
                f.write(f"Token: {token}\n")
                f.write(f"User: {user_id}\n")
                f.write(f"Expires: {(datetime.utcnow() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
            print("\n💾 Token also saved to: last_token.txt")
        except:
            pass
    else:
        print("\n❌ Failed to generate token")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled.")
        sys.exit(0)