#!/usr/bin/env python3
"""
Test if server is running
"""

import socket
import sys

def test_port(port=5000):
    """Test if port is open"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    
    if result == 0:
        print(f"✅ Port {port} is OPEN - Server is running!")
        return True
    else:
        print(f"❌ Port {port} is CLOSED - Server is NOT running!")
        return False

def test_http():
    """Test HTTP endpoint"""
    try:
        import urllib.request
        import json
        
        response = urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=5)
        data = json.loads(response.read().decode())
        print(f"✅ Server responding: {data.get('status', 'unknown')}")
        print(f"   Domain: {data.get('domain', 'unknown')}")
        return True
    except Exception as e:
        print(f"❌ HTTP test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("  TESTING LICENSE SERVER")
    print("=" * 60)
    
    if test_port(5000):
        test_http()
    else:
        print("\nPlease start the server first:")
        print("  python license_server_cloud.py")
    
    print("=" * 60)