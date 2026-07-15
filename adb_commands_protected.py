#!/usr/bin/env python3
"""
ADB Commander - Protected Version with One-Time 2-Hour License
Requires valid one-time token to run
"""

import subprocess
import os
import sys
import time
import platform
import hashlib
import json
import base64
import requests
import getpass
import uuid
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Configuration - Change these!
SERVER_URL = "http://your-server.com:5000"  # Your server URL
MASTER_SECRET = "your-master-secret-change-this"  # Same as server
VERSION = "2.0.0"

# Try to import colorama
try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
except ImportError:
    # Fallback if colorama not installed
    class Fore:
        RED = '\033[91m'
        GREEN = '\033[92m'
        YELLOW = '\033[93m'
        BLUE = '\033[94m'
        MAGENTA = '\033[95m'
        CYAN = '\033[96m'
        WHITE = '\033[97m'
        RESET = '\033[0m'
    class Style:
        BRIGHT = '\033[1m'
    def init(*args, **kwargs): pass

class LicenseClient:
    def __init__(self):
        self.master_secret = MASTER_SECRET
        self.hardware_id = self._get_hardware_id()
        self.token_file = '.one_time_license'
        self.session_file = '.session_data'
        self.cached_token = self._load_token()
        self.session_data = self._load_session()
        self.remaining_time = 0
        self.timer_running = False
        
    def _get_hardware_id(self):
        """Generate a unique hardware ID"""
        try:
            identifiers = []
            
            # MAC address
            try:
                import uuid
                mac = hex(uuid.getnode())
                identifiers.append(mac)
            except:
                pass
            
            # CPU info (Linux)
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    cpu = f.read().split('processor')[-1].split('model name')[-1].strip()
                    identifiers.append(cpu)
            except:
                pass
            
            # Windows specific
            if platform.system() == 'Windows':
                try:
                    import wmi
                    c = wmi.WMI()
                    for item in c.Win32_ComputerSystemProduct():
                        identifiers.append(item.UUID)
                except:
                    pass
            
            # Linux specific
            elif platform.system() == 'Linux':
                try:
                    with open('/etc/machine-id', 'r') as f:
                        identifiers.append(f.read().strip())
                except:
                    pass
            
            # macOS specific
            elif platform.system() == 'Darwin':
                try:
                    for serial in os.popen('system_profiler SPHardwareDataType | grep Serial'):
                        identifiers.append(serial.split(':')[-1].strip())
                except:
                    pass
            
            if not identifiers:
                identifiers.append(str(uuid.getnode()))
            
            combined = '|'.join(identifiers)
            return hashlib.sha256(combined.encode()).hexdigest()
            
        except Exception:
            return hashlib.md5(str(uuid.getnode()).encode()).hexdigest()
    
    def _get_derived_key(self):
        """Derive encryption key from master secret"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'one_time_license_salt_change_this',
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_secret.encode()))
        return key
    
    def _load_token(self):
        """Load cached token"""
        try:
            if os.path.exists(self.token_file):
                with open(self.token_file, 'r') as f:
                    return f.read().strip()
        except:
            pass
        return None
    
    def _save_token(self, token):
        """Save token locally"""
        try:
            with open(self.token_file, 'w') as f:
                f.write(token)
            if platform.system() != 'Windows':
                os.chmod(self.token_file, 0o600)
        except:
            pass
    
    def _load_session(self):
        """Load session data"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    return json.load(f)
        except:
            pass
        return {}
    
    def _save_session(self, session_data):
        """Save session data"""
        try:
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f)
            if platform.system() != 'Windows':
                os.chmod(self.session_file, 0o600)
        except:
            pass
    
    def _cleanup_files(self):
        """Remove license files on exit"""
        try:
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
        except:
            pass
    
    def validate_token_online(self, token, session_id=None):
        """Validate token with server"""
        try:
            payload = {
                'token': token,
                'hardware_id': self.hardware_id
            }
            if session_id:
                payload['session_id'] = session_id
            
            response = requests.post(
                f"{SERVER_URL}/validate",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'valid':
                    return True, data.get('data', {})
                else:
                    return False, data.get('error', 'Invalid token')
            else:
                error_data = response.json()
                return False, error_data.get('error', f'Server error: {response.status_code}')
                
        except requests.exceptions.ConnectionError:
            return self._validate_offline(token)
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def _validate_offline(self, token):
        """Validate token offline (limited functionality)"""
        try:
            if not token:
                return False, "No token provided"
            
            # Basic format check
            if len(token) < 20:
                return False, "Invalid token format"
            
            # Check if token was cached
            if token != self.cached_token:
                return False, "Token not found offline"
            
            # Check session expiry
            if self.session_data:
                expiry = datetime.fromisoformat(self.session_data.get('expiry', '2000-01-01'))
                if datetime.utcnow() > expiry:
                    return False, "Session expired"
                
                return True, {
                    'offline': True,
                    'user_id': self.session_data.get('user_id'),
                    'features': self.session_data.get('features', ['all']),
                    'expiry': expiry.isoformat(),
                    'session_id': self.session_data.get('session_id')
                }
            
            return False, "No valid session found"
            
        except Exception:
            return False, "Offline validation failed"
    
    def check_session(self, session_id):
        """Check if session is still valid"""
        try:
            response = requests.post(
                f"{SERVER_URL}/check_session",
                json={
                    'session_id': session_id,
                    'hardware_id': self.hardware_id
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'valid':
                    return True, data.get('data', {})
                else:
                    return False, data.get('error', 'Invalid session')
            else:
                error_data = response.json()
                return False, error_data.get('error', f'Server error: {response.status_code}')
                
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def request_license(self):
        """Interactive license activation with GUI"""
        print(Fore.YELLOW + "\n" + "=" * 60)
        print(Fore.YELLOW + "  ONE-TIME LICENSE ACTIVATION")
        print(Fore.YELLOW + "=" * 60)
        print(Fore.WHITE + "\nThis software requires a one-time use license token.")
        print(Fore.WHITE + "Token is valid for 2 hours and can only be used once.")
        print(Fore.WHITE + "If you close the software, you'll need a new token.\n")
        
        # Check for existing session
        if self.session_data:
            session_id = self.session_data.get('session_id')
            if session_id:
                print(Fore.YELLOW + "🔄 Checking existing session...")
                valid, data = self.check_session(session_id)
                if valid:
                    print(Fore.GREEN + f"✅ Session valid! Welcome back.")
                    print(Fore.WHITE + f"  User: {data.get('user_id', 'Unknown')}")
                    print(Fore.WHITE + f"  Remaining: {data.get('remaining_hours', 0):.1f} hours")
                    
                    # Update session data
                    self.session_data.update(data)
                    self._save_session(self.session_data)
                    return True, data
                else:
                    print(Fore.RED + f"❌ Session expired or invalid: {data}")
                    self._cleanup_files()
        
        # Request new token
        token = getpass.getpass("\nEnter your one-time license token: ").strip()
        
        if not token:
            return False, None
        
        # Show token info first
        print(Fore.YELLOW + "\n🔍 Checking token information...")
        try:
            info_response = requests.post(
                f"{SERVER_URL}/info",
                json={'token': token},
                timeout=5
            )
            if info_response.status_code == 200:
                info = info_response.json()
                if info.get('status') == 'success':
                    data = info['data']
                    print(Fore.WHITE + f"  User: {data.get('user_id', 'Unknown')}")
                    print(Fore.WHITE + f"  Valid until: {data.get('expiry', 'Unknown')}")
                    print(Fore.WHITE + f"  Used: {'Yes' if data.get('used', False) else 'No'}")
                    
                    if data.get('used', False):
                        print(Fore.RED + "\n⚠️  This token has already been used!")
                        confirm = input(Fore.YELLOW + "Continue anyway? (y/N): ")
                        if confirm.lower() != 'y':
                            return False, None
        except:
            pass
        
        # Validate the token
        print(Fore.YELLOW + "\n🔐 Validating token...")
        valid, data = self.validate_token_online(token)
        
        if valid:
            print(Fore.GREEN + "\n✅ License activated successfully!")
            print(Fore.WHITE + f"  User: {data.get('user_id', 'Unknown')}")
            print(Fore.WHITE + f"  Expires: {data.get('expiry', 'Unknown')}")
            print(Fore.WHITE + f"  Session ID: {data.get('session_id', 'Unknown')}")
            
            if data.get('is_reconnection', False):
                print(Fore.YELLOW + "  ⚠️  This is a reconnection (token already used once)")
            else:
                print(Fore.GREEN + "  🔒 Token locked - cannot be used again")
                print(Fore.WHITE + f"  Duration: {data.get('hours', 2)} hours")
            
            # Save token and session
            self._save_token(token)
            self.session_data = data
            self._save_session(data)
            
            # Start timer
            self.start_timer(data.get('expiry'))
            
            return True, data
        else:
            print(Fore.RED + f"\n❌ License validation failed: {data}")
            return False, None
    
    def start_timer(self, expiry_str):
        """Start countdown timer"""
        expiry = datetime.fromisoformat(expiry_str)
        self.remaining_time = (expiry - datetime.utcnow()).total_seconds()
        
        if self.remaining_time <= 0:
            print(Fore.RED + "❌ License already expired!")
            return False
        
        # Start timer thread
        self.timer_running = True
        timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        timer_thread.start()
        
        return True
    
    def _timer_loop(self):
        """Timer countdown loop"""
        while self.timer_running and self.remaining_time > 0:
            time.sleep(60)  # Update every minute
            self.remaining_time -= 60
            
            # Show warning when time is low
            if self.remaining_time < 600:  # 10 minutes
                remaining_minutes = int(self.remaining_time / 60)
                print(Fore.YELLOW + f"\n⏰ Warning: {remaining_minutes} minutes remaining!")
            
            # Save remaining time
            if self.session_data:
                self.session_data['remaining'] = self.remaining_time
                self._save_session(self.session_data)
        
        if self.remaining_time <= 0 and self.timer_running:
            print(Fore.RED + "\n⏰ License expired! Exiting...")
            self.timer_running = False
            self._cleanup_files()
            # Force exit
            os._exit(0)
    
    def get_remaining_time(self):
        """Get remaining time in minutes"""
        return int(self.remaining_time / 60) if self.remaining_time > 0 else 0
    
    def activate_and_run(self):
        """Activate license and run the main program"""
        # Check for existing session
        if self.session_data:
            session_id = self.session_data.get('session_id')
            if session_id:
                print(Fore.YELLOW + "🔄 Checking existing session...")
                valid, data = self.check_session(session_id)
                if valid:
                    print(Fore.GREEN + f"✅ Session valid! Welcome back.")
                    print(Fore.WHITE + f"  Remaining: {data.get('remaining_hours', 0):.1f} hours")
                    
                    # Update session data
                    self.session_data.update(data)
                    self._save_session(self.session_data)
                    
                    # Start timer
                    self.start_timer(data.get('expiry'))
                    return True
                else:
                    print(Fore.RED + f"❌ Session expired or invalid")
                    self._cleanup_files()
        
        # Check for cached token
        if self.cached_token:
            print(Fore.YELLOW + "🔍 Checking cached token...")
            valid, data = self.validate_token_online(self.cached_token, 
                                                     self.session_data.get('session_id'))
            if valid:
                print(Fore.GREEN + "✅ Cached token valid!")
                self.session_data = data
                self._save_session(data)
                self.start_timer(data.get('expiry'))
                return True
            else:
                print(Fore.RED + "❌ Cached token invalid or expired")
                self._cleanup_files()
        
        # Request new license
        valid, data = self.request_license()
        if valid:
            return True
        
        print(Fore.RED + "\n❌ License activation failed.")
        print(Fore.YELLOW + "\nTo obtain a license, contact your administrator.")
        print(Fore.YELLOW + f"  Hardware ID: {self.hardware_id}")
        return False

# GUI License Activation Dialog
class LicenseActivationDialog:
    def __init__(self, client):
        self.client = client
        self.validated = False
        self.data = None
        
    def show_gui(self):
        """Show GUI for license activation"""
        root = tk.Tk()
        root.title("License Activation")
        root.geometry("500x400")
        root.resizable(False, False)
        
        # Center the window
        root.update_idletasks()
        width = root.winfo_width()
        height = root.winfo_height()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')
        
        # Main frame
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="ADB Commander License Activation", 
                               font=('Arial', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Info text
        info_text = """This software requires a one-time use license token.

Token Features:
• Valid for 2 hours
• One-time use only
• Hardware-locked
• Automatic expiry

If you close the application, you will need a new token."""
        
        info_label = ttk.Label(main_frame, text=info_text, justify=tk.LEFT, wraplength=450)
        info_label.pack(pady=(0, 20))
        
        # Token input
        token_frame = ttk.Frame(main_frame)
        token_frame.pack(fill=tk.X, pady=(0, 10))
        
        token_label = ttk.Label(token_frame, text="License Token:", font=('Arial', 10))
        token_label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.token_entry = ttk.Entry(token_frame, width=30, show="•")
        self.token_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Show token checkbox
        show_var = tk.BooleanVar()
        show_check = ttk.Checkbutton(main_frame, text="Show token", 
                                    variable=show_var,
                                    command=lambda: self.toggle_token_visibility())
        show_check.pack(pady=(0, 10))
        
        # Hardware ID
        hw_frame = ttk.Frame(main_frame)
        hw_frame.pack(fill=tk.X, pady=(0, 10))
        
        hw_label = ttk.Label(hw_frame, text="Hardware ID:", font=('Arial', 8))
        hw_label.pack(side=tk.LEFT)
        
        hw_value = ttk.Label(hw_frame, text=self.client.hardware_id[:20] + "...", 
                            font=('Arial', 8), foreground='gray')
        hw_value.pack(side=tk.LEFT, padx=(5, 0))
        
        # Status
        self.status_label = ttk.Label(main_frame, text="", foreground='blue')
        self.status_label.pack(pady=(0, 10))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        activate_btn = ttk.Button(button_frame, text="Activate License", 
                                 command=lambda: self.activate_token(root))
        activate_btn.pack(side=tk.RIGHT, padx=(0, 5))
        
        exit_btn = ttk.Button(button_frame, text="Exit", 
                             command=root.destroy)
        exit_btn.pack(side=tk.RIGHT)
        
        # Bind Enter key
        root.bind('<Return>', lambda e: self.activate_token(root))
        
        # Focus on token entry
        self.token_entry.focus()
        
        root.mainloop()
        
        return self.validated, self.data
    
    def toggle_token_visibility(self):
        """Toggle token visibility"""
        if self.token_entry.cget('show') == '•':
            self.token_entry.config(show='')
        else:
            self.token_entry.config(show='•')
    
    def activate_token(self, root):
        """Activate license from GUI"""
        token = self.token_entry.get().strip()
        
        if not token:
            self.status_label.config(text="Please enter a license token", foreground='red')
            return
        
        self.status_label.config(text="Validating token...", foreground='blue')
        root.update()
        
        # Validate token
        valid, data = self.client.validate_token_online(token)
        
        if valid:
            self.status_label.config(text="✅ License activated successfully!", foreground='green')
            self.client._save_token(token)
            self.client.session_data = data
            self.client._save_session(data)
            
            # Start timer
            self.client.start_timer(data.get('expiry'))
            
            self.validated = True
            self.data = data
            
            # Close after delay
            root.after(1000, root.destroy)
        else:
            self.status_label.config(text=f"❌ {data}", foreground='red')
            self.token_entry.delete(0, tk.END)
            self.token_entry.focus()

# Main ADB Commander Class (simplified for this example)
class ADBCommander:
    def __init__(self, license_data):
        self.license_data = license_data
        self.executed_commands = set()
        self.remaining_time = 0
        self.timer_running = False
        
    def show_timer(self):
        """Show remaining time in header"""
        if self.remaining_time > 0:
            hours = int(self.remaining_time / 3600)
            minutes = int((self.remaining_time % 3600) / 60)
            return f"{hours}h {minutes}m remaining"
        return "Expired"
    
    def run(self):
        """Main program loop"""
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - One-Time License Edition")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  Version: {VERSION}")
        print(Fore.WHITE + f"  User: {self.license_data.get('user_id', 'Unknown')}")
        print(Fore.WHITE + f"  Session: {self.license_data.get('session_id', 'Unknown')[:8]}...")
        print(Fore.GREEN + f"  Status: {self.show_timer()}")
        print(Fore.CYAN + "=" * 60)
        
        # Keep timer running
        while True:
            # Check if license expired
            if not hasattr(self, 'license_client') or not self.license_client.timer_running:
                print(Fore.RED + "\n❌ License expired!")
                break
            
            print(Fore.WHITE + "\n  [U] - Run User sequence")
            print(Fore.WHITE + "  [D] - Run Developer sequence")
            print(Fore.WHITE + "  [T] - Show remaining time")
            print(Fore.WHITE + "  [Q] - Quit")
            
            choice = input(Fore.CYAN + "\nEnter choice: ").strip().upper()
            
            if choice == 'Q':
                print(Fore.YELLOW + "\n⚠️  License will expire on exit.")
                confirm = input(Fore.YELLOW + "Exit anyway? (y/N): ")
                if confirm.lower() == 'y':
                    print(Fore.RED + "License invalidated. New token required next time.")
                    break
                continue
            elif choice == 'T':
                minutes = self.license_client.get_remaining_time()
                print(Fore.GREEN + f"\n⏰ Remaining time: {minutes} minutes")
            elif choice == 'U':
                print(Fore.GREEN + "\nRunning User sequence...")
                # Simulate running commands
                for i in range(1, 18):
                    print(Fore.WHITE + f"  [{i}] Running step {i}...")
                    time.sleep(0.5)
                    # Check if still valid
                    if not self.license_client.timer_running:
                        print(Fore.RED + "\n❌ License expired during execution!")
                        return
                print(Fore.GREEN + "✅ User sequence complete!")
            elif choice == 'D':
                print(Fore.YELLOW + "\nRunning Developer sequence...")
                for key in ['3a', '3b', '3c']:
                    print(Fore.WHITE + f"  [{key}] Running...")
                    time.sleep(0.5)
                    if not self.license_client.timer_running:
                        print(Fore.RED + "\n❌ License expired during execution!")
                        return
                print(Fore.GREEN + "✅ Developer sequence complete!")
            else:
                print(Fore.RED + "Invalid choice")

def main():
    """Main entry point with license check"""
    print(Fore.CYAN + "=" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Protected Version")
    print(Fore.CYAN + "=" * 60)
    print(Fore.WHITE + f"  Version: {VERSION}")
    print(Fore.WHITE + f"  Platform: {platform.system()}")
    print(Fore.CYAN + "=" * 60)
    print()
    
    # Initialize license client
    client = LicenseClient()
    
    # Check for GUI mode
    use_gui = True
    try:
        import tkinter
        use_gui = True
    except ImportError:
        use_gui = False
    
    # Activate license
    if use_gui:
        print(Fore.YELLOW + "📱 Launching activation dialog...")
        dialog = LicenseActivationDialog(client)
        validated, data = dialog.show_gui()
        
        if validated and data:
            print(Fore.GREEN + "\n✅ License validated successfully!")
            # Store reference for timer
            client.session_data = data
            
            # Start commander
            commander = ADBCommander(data)
            commander.license_client = client  # For timer access
            commander.run()
        else:
            print(Fore.RED + "\n❌ License validation failed.")
            sys.exit(1)
    else:
        # Console mode
        if client.activate_and_run():
            # Get session data
            data = client.session_data
            
            # Start commander
            commander = ADBCommander(data)
            commander.license_client = client  # For timer access
            commander.run()
        else:
            print(Fore.RED + "\n❌ License validation failed.")
            sys.exit(1)
    
    # Cleanup on exit
    print(Fore.YELLOW + "\n🧹 Cleaning up license files...")
    client._cleanup_files()
    print(Fore.GREEN + "✅ Done.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user.")
        sys.exit(0)