#!/usr/bin/env python3
"""
License Server - Online Authentication
"""

import hashlib
import json
import base64
import secrets
from datetime import datetime, timedelta
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import socket

app = Flask(__name__)
CORS(app)

# Database setup
def init_db():
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS licenses
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  token TEXT UNIQUE,
                  username TEXT,
                  pc_name TEXT,
                  hardware_id TEXT,
                  created TEXT,
                  expiry TEXT,
                  is_active INTEGER DEFAULT 1,
                  used INTEGER DEFAULT 0,
                  session_id TEXT)''')
    conn.commit()
    conn.close()

init_db()

# Secret key for encryption
MASTER_SECRET = "your-very-secret-key-change-this-in-production-12345"

def encrypt_token(token_data):
    """Encrypt token data"""
    json_str = json.dumps(token_data)
    key = MASTER_SECRET.encode()
    encrypted = bytearray()
    for i, byte in enumerate(json_str.encode()):
        encrypted.append(byte ^ key[i % len(key)])
    return base64.b64encode(bytes(encrypted)).decode()

def decrypt_token(token):
    """Decrypt token"""
    try:
        key = MASTER_SECRET.encode()
        encrypted = base64.b64decode(token.encode())
        decrypted = bytearray()
        for i, byte in enumerate(encrypted):
            decrypted.append(byte ^ key[i % len(key)])
        return json.loads(decrypted.decode())
    except:
        return None

@app.route('/')
def index():
    return '''
    <h1>License Server</h1>
    <p>Status: Running</p>
    <p>Server IP: {}</p>
    <p>Endpoints:</p>
    <ul>
        <li>POST /generate - Generate license</li>
        <li>POST /validate - Validate license</li>
        <li>POST /check - Check license</li>
        <li>POST /revoke - Revoke license</li>
        <li>GET /stats - Statistics</li>
    </ul>
    '''.format(socket.gethostbyname(socket.gethostname()))

@app.route('/generate', methods=['POST'])
def generate_license():
    data = request.json
    pc_name = data.get('pc_name', 'Unknown')
    username = data.get('username', 'Unknown')
    hardware_id = data.get('hardware_id')
    hours = data.get('hours', 2)
    
    if not pc_name or not username:
        return jsonify({'error': 'pc_name and username required'}), 400
    
    # Check for existing valid license
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    c.execute('''SELECT token, expiry FROM licenses 
                 WHERE pc_name = ? AND is_active = 1 AND used = 0
                 ORDER BY created DESC LIMIT 1''', (pc_name,))
    existing = c.fetchone()
    
    if existing:
        token = existing[0]
        expiry = existing[1]
        if datetime.fromisoformat(expiry) > datetime.utcnow():
            conn.close()
            return jsonify({
                'status': 'existing',
                'token': token,
                'expiry': expiry,
                'username': username,
                'pc_name': pc_name
            })
    
    # Generate new license
    token_id = secrets.token_hex(16)
    expiry = (datetime.utcnow() + timedelta(hours=hours)).isoformat()
    
    token_data = {
        'token_id': token_id,
        'username': username,
        'pc_name': pc_name,
        'hardware_id': hardware_id,
        'created': datetime.utcnow().isoformat(),
        'expiry': expiry,
        'hours': hours,
        'used': False
    }
    
    token = encrypt_token(token_data)
    
    c.execute('''INSERT INTO licenses 
                 (token, username, pc_name, hardware_id, created, expiry, is_active)
                 VALUES (?, ?, ?, ?, ?, ?, 1)''',
              (token, username, pc_name, hardware_id, token_data['created'], expiry))
    conn.commit()
    conn.close()
    
    return jsonify({
        'status': 'success',
        'token': token,
        'username': username,
        'pc_name': pc_name,
        'expiry': expiry,
        'hours': hours
    })

@app.route('/validate', methods=['POST'])
def validate_license():
    data = request.json
    token = data.get('token')
    pc_name = data.get('pc_name')
    session_id = data.get('session_id')
    
    if not token:
        return jsonify({'error': 'token required'}), 400
    
    token_data = decrypt_token(token)
    if not token_data:
        return jsonify({'error': 'Invalid token'}), 401
    
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    c.execute('''SELECT username, pc_name, hardware_id, created, expiry, is_active, used, session_id
                 FROM licenses WHERE token = ?''', (token,))
    result = c.fetchone()
    
    if not result:
        conn.close()
        return jsonify({'error': 'Token not found'}), 401
    
    username, db_pc_name, db_hardware, created, expiry, is_active, used, db_session_id = result
    
    if not is_active:
        conn.close()
        return jsonify({'error': 'License deactivated'}), 401
    
    expiry_dt = datetime.fromisoformat(expiry)
    if datetime.utcnow() > expiry_dt:
        conn.close()
        return jsonify({'error': 'License expired'}), 401
    
    if used:
        if session_id and db_session_id == session_id:
            conn.close()
            return jsonify({
                'status': 'valid',
                'username': username,
                'pc_name': db_pc_name,
                'expiry': expiry,
                'is_reconnection': True,
                'session_id': db_session_id,
                'remaining_hours': (expiry_dt - datetime.utcnow()).total_seconds() / 3600
            })
        conn.close()
        return jsonify({'error': 'Token already used'}), 401
    
    if db_pc_name != pc_name:
        conn.close()
        return jsonify({'error': f'PC name mismatch'}), 401
    
    # Mark as used
    new_session_id = secrets.token_hex(16)
    c.execute('''UPDATE licenses SET used = 1, session_id = ? WHERE token = ?''',
              (new_session_id, token))
    conn.commit()
    conn.close()
    
    return jsonify({
        'status': 'valid',
        'username': username,
        'pc_name': db_pc_name,
        'expiry': expiry,
        'session_id': new_session_id,
        'hours': token_data.get('hours', 2)
    })

@app.route('/stats', methods=['GET'])
def stats():
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM licenses')
    total = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM licenses WHERE is_active = 1')
    active = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM licenses WHERE used = 1')
    used = c.fetchone()[0]
    
    conn.close()
    
    return jsonify({
        'total_licenses': total,
        'active_licenses': active,
        'used_licenses': used
    })

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  LICENSE SERVER")
    print("=" * 60)
    print(f"  Server IP: {socket.gethostbyname(socket.gethostname())}")
    print(f"  Port: 5000")
    print("=" * 60)
    print("\nEndpoints:")
    print("  POST /generate - Generate license")
    print("  POST /validate - Validate license")
    print("  GET /stats     - Statistics")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=False)