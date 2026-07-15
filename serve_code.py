#!/usr/bin/env python3
"""
Server for distributing encrypted code
"""

from flask import Flask, request, jsonify
import base64
import zlib
import marshal
import json
import os
import hashlib

app = Flask(__name__)

# Configuration
SECRET_KEY = "your-secret-key-here"
AUTHORIZED_HARDWARE = []  # List of authorized hardware IDs

def load_encrypted_code():
    """Load and encrypt the protected code"""
    try:
        with open('protected/protected_core.py', 'r') as f:
            code = f.read()
        
        # Compress and encode
        code_obj = compile(code, '<string>', 'exec')
        marshalled = marshal.dumps(code_obj)
        compressed = zlib.compress(marshalled, 9)
        encrypted = base64.b64encode(compressed).decode()
        
        return encrypted
    except Exception as e:
        print(f"Error loading code: {e}")
        return None

ENCRYPTED_CODE = load_encrypted_code()

@app.route('/get_code', methods=['POST'])
def get_code():
    """Serve encrypted code to authorized hardware"""
    data = request.json
    hardware_id = data.get('hardware_id')
    
    if not hardware_id:
        return jsonify({'error': 'hardware_id required'}), 400
    
    # Check if hardware is authorized
    if AUTHORIZED_HARDWARE and hardware_id not in AUTHORIZED_HARDWARE:
        return jsonify({
            'authorized': False,
            'message': 'Hardware not authorized'
        }), 401
    
    if not ENCRYPTED_CODE:
        return jsonify({
            'authorized': False,
            'message': 'Code not available'
        }), 500
    
    # Generate a license for this hardware
    license_key = hashlib.sha256(
        (hardware_id + SECRET_KEY).encode()
    ).hexdigest()[:16]
    
    return jsonify({
        'authorized': True,
        'code': ENCRYPTED_CODE,
        'license': license_key,
        'version': '1.0.0'
    })

@app.route('/validate_license', methods=['POST'])
def validate_license():
    """Validate a license token"""
    data = request.json
    token = data.get('token')
    hardware_id = data.get('hardware_id')
    
    # Here you would validate the token with your database
    # This is a simplified example
    
    return jsonify({
        'valid': True,
        'user': 'test_user',
        'features': ['all']
    })

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)