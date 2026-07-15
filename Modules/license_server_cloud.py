#!/usr/bin/env python3
"""
MTFLASH PRO Style License Server
Admin generates OTP, Client enters OTP, Admin verifies, Software unlocks
"""

import hashlib
import json
import base64
import secrets
from datetime import datetime, timedelta
import os
import sqlite3
import socket
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import threading
import time

app = Flask(__name__)
CORS(app)

# Database setup
def init_db():
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS otp_codes
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  otp TEXT UNIQUE,
                  pc_name TEXT,
                  hardware_id TEXT,
                  created TEXT,
                  expiry TEXT,
                  is_used INTEGER DEFAULT 0,
                  is_active INTEGER DEFAULT 1,
                  is_verified INTEGER DEFAULT 0,
                  session_id TEXT)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    """Admin Panel - Generate and verify OTPs"""
    conn = sqlite3.connect('licenses.db')
    c = conn.cursor()
    
    # Get all pending OTPs
    c.execute('''SELECT otp, pc_name, created, is_used, is_verified 
                 FROM otp_codes 
                 WHERE is_active = 1 AND is_verified = 0
                 ORDER BY created DESC''')
    pending_otps = c.fetchall()
    
    # Get verified OTPs
    c.execute('''SELECT otp, pc_name, created, is_used 
                 FROM otp_codes 
                 WHERE is_verified = 1
                 ORDER BY created DESC LIMIT 10''')
    verified_otps = c.fetchall()
    
    # Get statistics
    c.execute('SELECT COUNT(*) FROM otp_codes')
    total = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM otp_codes WHERE is_verified = 1')
    verified_count = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM otp_codes WHERE is_verified = 0 AND is_active = 1')
    pending_count = c.fetchone()[0]
    
    conn.close()
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>MTFLASH PRO - Admin Panel</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
                min-height: 100vh;
                padding: 20px;
                display: flex;
                justify-content: center;
                align-items: center;
            }
            .container {
                max-width: 1000px;
                width: 100%;
                background: rgba(255,255,255,0.05);
                backdrop-filter: blur(10px);
                border-radius: 20px;
                padding: 40px;
                border: 1px solid rgba(255,255,255,0.1);
                box-shadow: 0 20px 60px rgba(0,0,0,0.5);
            }
            .header {
                text-align: center;
                margin-bottom: 30px;
            }
            .header h1 {
                font-size: 36px;
                color: #fff;
                font-weight: 700;
                letter-spacing: 2px;
            }
            .header .subtitle {
                color: #8892b0;
                margin-top: 5px;
                font-size: 14px;
            }
            .header .server-info {
                color: #64ffda;
                font-size: 12px;
                margin-top: 5px;
            }
            .card {
                background: rgba(255,255,255,0.05);
                border-radius: 15px;
                padding: 25px;
                margin-bottom: 20px;
                border: 1px solid rgba(255,255,255,0.05);
            }
            .card h3 {
                color: #64ffda;
                font-size: 18px;
                margin-bottom: 15px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .card h3 .badge {
                background: rgba(100, 255, 218, 0.2);
                color: #64ffda;
                padding: 2px 12px;
                border-radius: 20px;
                font-size: 12px;
            }
            .input-group {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }
            .input-group input {
                flex: 1;
                padding: 14px 18px;
                background: rgba(255,255,255,0.05);
                border: 2px solid rgba(255,255,255,0.1);
                border-radius: 10px;
                color: #fff;
                font-size: 16px;
                outline: none;
                transition: border-color 0.3s;
                min-width: 150px;
            }
            .input-group input:focus {
                border-color: #64ffda;
            }
            .input-group input::placeholder {
                color: #8892b0;
            }
            .btn {
                padding: 14px 30px;
                background: linear-gradient(135deg, #64ffda 0%, #00b4d8 100%);
                color: #0f0c29;
                border: none;
                border-radius: 10px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
                white-space: nowrap;
            }
            .btn:hover {
                transform: scale(1.02);
                box-shadow: 0 5px 20px rgba(100, 255, 218, 0.3);
            }
            .btn-danger {
                background: linear-gradient(135deg, #ff6b6b 0%, #c0392b 100%);
                color: #fff;
            }
            .btn-danger:hover {
                box-shadow: 0 5px 20px rgba(255, 107, 107, 0.3);
            }
            .btn-success {
                background: linear-gradient(135deg, #00b894 0%, #00a86b 100%);
                color: #fff;
            }
            .btn-success:hover {
                box-shadow: 0 5px 20px rgba(0, 184, 148, 0.3);
            }
            .btn-sm {
                padding: 6px 15px;
                font-size: 12px;
            }
            .otp-display {
                background: rgba(100, 255, 218, 0.1);
                border: 2px solid #64ffda;
                border-radius: 10px;
                padding: 20px;
                margin-top: 15px;
                text-align: center;
                display: none;
            }
            .otp-display .code {
                font-size: 56px;
                font-family: 'Courier New', monospace;
                color: #64ffda;
                font-weight: bold;
                letter-spacing: 15px;
                text-shadow: 0 0 30px rgba(100, 255, 218, 0.3);
            }
            .otp-display .info {
                color: #8892b0;
                font-size: 12px;
                margin-top: 5px;
            }
            .otp-list {
                margin-top: 10px;
            }
            .otp-item {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 12px 15px;
                background: rgba(255,255,255,0.03);
                border-radius: 8px;
                margin-bottom: 8px;
                border-left: 3px solid #ffd93d;
                flex-wrap: wrap;
                gap: 10px;
            }
            .otp-item.verified {
                border-left-color: #64ffda;
            }
            .otp-item .code {
                font-family: 'Courier New', monospace;
                font-size: 22px;
                font-weight: bold;
                color: #ffd93d;
            }
            .otp-item .code.verified {
                color: #64ffda;
            }
            .otp-item .info {
                color: #8892b0;
                font-size: 12px;
            }
            .otp-item .actions {
                display: flex;
                gap: 5px;
                flex-wrap: wrap;
            }
            .status {
                padding: 3px 12px;
                border-radius: 20px;
                font-size: 11px;
                font-weight: 600;
            }
            .status.pending { 
                background: rgba(255, 217, 61, 0.2); 
                color: #ffd93d; 
            }
            .status.verified { 
                background: rgba(100, 255, 218, 0.2); 
                color: #64ffda; 
            }
            .status.used { 
                background: rgba(255, 107, 107, 0.2); 
                color: #ff6b6b; 
            }
            .stats {
                display: flex;
                gap: 20px;
                flex-wrap: wrap;
                justify-content: center;
            }
            .stat-item {
                text-align: center;
                padding: 10px 25px;
                background: rgba(255,255,255,0.03);
                border-radius: 10px;
                min-width: 80px;
            }
            .stat-item .number {
                font-size: 28px;
                font-weight: bold;
                color: #64ffda;
            }
            .stat-item .label {
                color: #8892b0;
                font-size: 11px;
            }
            .empty {
                color: #8892b0;
                text-align: center;
                padding: 20px;
            }
            .footer {
                text-align: center;
                color: #8892b0;
                font-size: 12px;
                margin-top: 20px;
            }
            .refresh {
                color: #64ffda;
                cursor: pointer;
                text-decoration: underline;
            }
            .timer-text {
                color: #ffd93d;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔐 MTFLASH PRO</h1>
                <div class="subtitle">Admin License Panel</div>
                <div class="server-info">Server: {{ server_name }} | IP: {{ server_ip }}</div>
            </div>

            <div class="card">
                <h3>🔄 Generate OTP</h3>
                <div class="input-group">
                    <input type="text" id="pcName" placeholder="Enter PC / Customer name..." value="Customer">
                    <input type="text" id="hardwareId" placeholder="Hardware ID (optional)" style="flex: 0.5; min-width: 100px;">
                    <button class="btn" onclick="generateOTP()">Generate OTP</button>
                </div>
                <div class="otp-display" id="otpDisplay">
                    <div class="code" id="otpCode">000000</div>
                    <div class="info" id="otpInfo">PC: Customer | Valid for 5 minutes</div>
                    <div style="margin-top: 10px;">
                        <button class="btn btn-success btn-sm" onclick="copyOTP()">📋 Copy OTP</button>
                        <button class="btn btn-sm" onclick="document.getElementById('otpDisplay').style.display='none'" style="background: rgba(255,255,255,0.1); color: #fff;">Close</button>
                    </div>
                </div>
            </div>

            <div class="card">
                <h3>⏳ Pending Verification <span class="badge">{{ pending_count }}</span></h3>
                <div class="otp-list">
                    {% if pending_otps %}
                        {% for otp in pending_otps %}
                        <div class="otp-item">
                            <div>
                                <div class="code">{{ otp[0] }}</div>
                                <div class="info">{{ otp[1] }} | {{ otp[2][:16] }}</div>
                            </div>
                            <div class="actions">
                                <span class="status pending">⏳ Pending</span>
                                <button class="btn btn-success btn-sm" onclick="verifyOTP('{{ otp[0] }}')">✅ Verify</button>
                                <button class="btn btn-danger btn-sm" onclick="deleteOTP('{{ otp[0] }}')">🗑️</button>
                            </div>
                        </div>
                        {% endfor %}
                    {% else %}
                        <div class="empty">No pending OTPs</div>
                    {% endif %}
                </div>
            </div>

            <div class="card">
                <h3>✅ Verified OTPs <span class="badge">{{ verified_count }}</span></h3>
                <div class="otp-list">
                    {% if verified_otps %}
                        {% for otp in verified_otps %}
                        <div class="otp-item verified">
                            <div>
                                <div class="code verified">{{ otp[0] }}</div>
                                <div class="info">{{ otp[1] }} | {{ otp[2][:16] }}</div>
                            </div>
                            <div>
                                <span class="status verified">✅ Verified</span>
                            </div>
                        </div>
                        {% endfor %}
                    {% else %}
                        <div class="empty">No verified OTPs</div>
                    {% endif %}
                </div>
            </div>

            <div class="card">
                <h3>📊 Statistics</h3>
                <div class="stats">
                    <div class="stat-item">
                        <div class="number">{{ total }}</div>
                        <div class="label">Total</div>
                    </div>
                    <div class="stat-item">
                        <div class="number">{{ pending_count }}</div>
                        <div class="label">Pending</div>
                    </div>
                    <div class="stat-item">
                        <div class="number">{{ verified_count }}</div>
                        <div class="label">Verified</div>
                    </div>
                </div>
                <div style="text-align: center; margin-top: 15px;">
                    <button class="btn btn-danger btn-sm" onclick="clearAll()">🗑️ Clear All</button>
                    <span class="refresh" onclick="location.reload()" style="margin-left: 15px;">🔄 Refresh</span>
                </div>
            </div>

            <div class="footer">
                <span id="timerDisplay">⏰ Auto-refresh in 30s</span>
            </div>
        </div>

        <script>
            let timer = 30;
            let intervalId = null;

            function updateTimer() {
                if (timer <= 0) {
                    location.reload();
                    return;
                }
                document.getElementById('timerDisplay').innerHTML = `⏰ Auto-refresh in ${timer}s`;
                timer--;
            }

            function startTimer() {
                if (intervalId) clearInterval(intervalId);
                timer = 30;
                intervalId = setInterval(updateTimer, 1000);
            }

            function generateOTP() {
                const name = document.getElementById('pcName').value || 'Customer';
                const hardware = document.getElementById('hardwareId').value || '';
                document.getElementById('otpDisplay').style.display = 'none';
                
                fetch('/generate_otp', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({pc_name: name, hardware_id: hardware})
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        document.getElementById('otpCode').textContent = data.otp;
                        document.getElementById('otpInfo').textContent = `PC: ${data.pc_name} | Valid for 5 minutes`;
                        document.getElementById('otpDisplay').style.display = 'block';
                        setTimeout(() => location.reload(), 2000);
                    } else {
                        alert('❌ Error: ' + data.error);
                    }
                })
                .catch(() => alert('❌ Connection error!'));
            }

            function verifyOTP(otp) {
                if (confirm('Verify OTP: ' + otp + '?')) {
                    fetch('/verify_otp', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({otp: otp})
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.status === 'success') {
                            alert('✅ OTP verified! Client will unlock.');
                            location.reload();
                        } else {
                            alert('❌ ' + data.error);
                        }
                    });
                }
            }

            function deleteOTP(otp) {
                if (confirm('Delete OTP: ' + otp + '?')) {
                    fetch('/delete_otp', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({otp: otp})
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.status === 'success') {
                            alert('✅ OTP deleted!');
                            location.reload();
                        }
                    });
                }
            }

            function copyOTP() {
                const code = document.getElementById('otpCode').textContent;
                if (navigator.clipboard) {
                    navigator.clipboard.writeText(code);
                    alert('📋 OTP copied: ' + code);
                } else {
                    alert('📋 OTP: ' + code);
                }
            }

            function clearAll() {
                if (confirm('Delete ALL OTPs?')) {
                    if (confirm('⚠️ ARE YOU SURE?')) {
                        fetch('/clear_all', {method: 'POST'})
                        .then(response => response.json())
                        .then(data => {
                            if (data.status === 'success') {
                                alert('✅ All OTPs cleared!');
                                location.reload();
                            }
                        });
                    }
                }
            }

            // Enter key support
            document.getElementById('pcName').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    generateOTP();
                }
            });

            startTimer();
        </script>
    </body>
    </html>
    ''', 
    server_name=socket.gethostname(),
    server_ip=socket.gethostbyname(socket.gethostname()),
    pending_otps=pending_otps,
    verified_otps=verified_otps,
    total=total,
    pending_count=pending_count,
    verified_count=verified_count)

@app.route('/generate_otp', methods=['POST'])
def generate_otp():
    try:
        data = request.json or {}
        pc_name = data.get('pc_name', 'Customer')
        hardware_id = data.get('hardware_id', '')
        
        # Generate 6-digit OTP
        otp = ''.join(secrets.choice('0123456789') for _ in range(6))
        
        conn = sqlite3.connect('licenses.db')
        c = conn.cursor()
        
        # Delete old inactive OTPs
        c.execute('DELETE FROM otp_codes WHERE is_active = 0')
        
        c.execute('''INSERT INTO otp_codes 
                     (otp, pc_name, hardware_id, created, expiry)
                     VALUES (?, ?, ?, ?, ?)''',
                  (otp, pc_name, hardware_id, datetime.utcnow().isoformat(), 
                   (datetime.utcnow() + timedelta(minutes=5)).isoformat()))
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'success',
            'otp': otp,
            'pc_name': pc_name,
            'message': 'OTP generated!'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    """Admin verifies OTP - unlocks client"""
    try:
        data = request.json
        otp = data.get('otp', '').strip()
        
        conn = sqlite3.connect('licenses.db')
        c = conn.cursor()
        c.execute('''SELECT otp, is_used, is_verified, is_active
                     FROM otp_codes WHERE otp = ?''', (otp,))
        result = c.fetchone()
        
        if not result:
            conn.close()
            return jsonify({'error': 'OTP not found!'}), 401
        
        otp_db, is_used, is_verified, is_active = result
        
        if not is_active:
            conn.close()
            return jsonify({'error': 'OTP is inactive!'}), 401
        
        if is_used:
            conn.close()
            return jsonify({'error': 'OTP already used!'}), 401
        
        if is_verified:
            conn.close()
            return jsonify({'error': 'OTP already verified!'}), 401
        
        # Mark as verified
        c.execute('''UPDATE otp_codes 
                     SET is_verified = 1, is_active = 1 
                     WHERE otp = ?''', (otp,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'success',
            'message': 'OTP verified! Client can now unlock.'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/check_otp', methods=['POST'])
def check_otp():
    """Client checks if OTP is verified by admin"""
    try:
        data = request.json
        otp = data.get('otp', '').strip()
        
        conn = sqlite3.connect('licenses.db')
        c = conn.cursor()
        c.execute('''SELECT otp, is_verified, is_used, expiry, is_active
                     FROM otp_codes WHERE otp = ?''', (otp,))
        result = c.fetchone()
        
        if not result:
            conn.close()
            return jsonify({'error': 'Invalid OTP!'}), 401
        
        otp_db, is_verified, is_used, expiry, is_active = result
        
        if not is_active:
            conn.close()
            return jsonify({'error': 'OTP is inactive!'}), 401
        
        if is_used:
            conn.close()
            return jsonify({'error': 'OTP already used!'}), 401
        
        # Check expiry
        expiry_dt = datetime.fromisoformat(expiry)
        if datetime.utcnow() > expiry_dt:
            c.execute('UPDATE otp_codes SET is_active = 0 WHERE otp = ?', (otp,))
            conn.commit()
            conn.close()
            return jsonify({'error': 'OTP expired!'}), 401
        
        conn.close()
        
        if is_verified:
            return jsonify({
                'status': 'verified',
                'message': '✅ OTP verified! Access granted.'
            })
        else:
            return jsonify({
                'status': 'pending',
                'message': '⏳ Waiting for admin verification...'
            })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/delete_otp', methods=['POST'])
def delete_otp():
    try:
        data = request.json
        otp = data.get('otp', '').strip()
        
        conn = sqlite3.connect('licenses.db')
        c = conn.cursor()
        c.execute('DELETE FROM otp_codes WHERE otp = ?', (otp,))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'success'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clear_all', methods=['POST'])
def clear_all():
    try:
        conn = sqlite3.connect('licenses.db')
        c = conn.cursor()
        c.execute('DELETE FROM otp_codes')
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    except:
        return jsonify({'status': 'error'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'server': socket.gethostname()
    })

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("  🔐 MTFLASH PRO - License Server")
    print("=" * 70)
    print(f"  Admin Panel: http://api.alii.uk:5000/")
    print(f"  Local IP: {socket.gethostbyname(socket.gethostname())}")
    print(f"  Port: 5000")
    print("=" * 70)
    print("\n📋 HOW IT WORKS:")
    print("  1. Admin generates OTP on web panel")
    print("  2. Admin gives OTP to customer")
    print("  3. Customer enters OTP in software")
    print("  4. Software displays 'Waiting for admin...'")
    print("  5. Admin clicks 'Verify' on web panel")
    print("  6. Software unlocks automatically!")
    print("=" * 70)
    
    app.run(host='0.0.0.0', port=5000, debug=False)