#!/usr/bin/env python3
"""
ADB Commander - Online Authentication Version
Username = PC Name
"""

import subprocess
import os
import sys
import time
import platform
import hashlib
import json
import base64
import uuid
import threading
import socket
import requests
from datetime import datetime, timedelta

# Configuration
SERVER_URL = "http://localhost:5000"  # Change to your server IP
MASTER_SECRET = "your-very-secret-key-change-this-in-production-12345"
VERSION = "3.0.0"

# Try to import colorama
try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
except ImportError:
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

class OnlineLicenseClient:
    def __init__(self):
        self.server_url = SERVER_URL
        self.pc_name = self._get_pc_name()
        self.username = self.pc_name  # Username = PC Name
        self.hardware_id = self._get_hardware_id()
        self.token_file = '.license_token'
        self.session_file = '.session_data'
        self.cached_token = self._load_token()
        self.session_data = self._load_session()
        self.remaining_time = 0
        self.timer_running = False
        self.license_valid = False
        
    def _get_pc_name(self):
        """Get computer name"""
        try:
            return socket.gethostname()
        except:
            return os.environ.get('COMPUTERNAME', 'UNKNOWN')
    
    def _get_hardware_id(self):
        """Generate unique hardware ID"""
        try:
            identifiers = []
            
            # PC Name
            identifiers.append(self.pc_name)
            
            # MAC address
            try:
                import uuid
                mac = hex(uuid.getnode())
                identifiers.append(mac)
            except:
                pass
            
            # Windows specific
            if platform.system() == 'Windows':
                try:
                    import winreg
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                        r"SOFTWARE\Microsoft\Cryptography")
                    guid = winreg.QueryValueEx(key, "MachineGuid")[0]
                    identifiers.append(guid)
                except:
                    pass
            
            # Linux
            elif platform.system() == 'Linux':
                try:
                    with open('/etc/machine-id', 'r') as f:
                        identifiers.append(f.read().strip())
                except:
                    pass
            
            combined = '|'.join(identifiers)
            return hashlib.sha256(combined.encode()).hexdigest()
            
        except Exception:
            return hashlib.md5(str(uuid.getnode()).encode()).hexdigest()
    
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
        """Remove license files"""
        try:
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
        except:
            pass
    
    def request_license_online(self):
        """Request license from server"""
        print(Fore.YELLOW + "\n" + "=" * 60)
        print(Fore.YELLOW + "  ONLINE LICENSE ACTIVATION")
        print(Fore.YELLOW + "=" * 60)
        print(Fore.WHITE + f"\n  PC Name: {self.pc_name}")
        print(Fore.WHITE + f"  Hardware ID: {self.hardware_id[:16]}...")
        print(Fore.CYAN + "=" * 60)
        
        # Check for existing session first
        if self.session_data:
            session_id = self.session_data.get('session_id')
            token = self.cached_token
            if token and session_id:
                print(Fore.YELLOW + "\n🔄 Checking existing session...")
                try:
                    response = requests.post(
                        f"{self.server_url}/validate",
                        json={
                            'token': token,
                            'pc_name': self.pc_name,
                            'hardware_id': self.hardware_id,
                            'session_id': session_id
                        },
                        timeout=10
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('status') == 'valid':
                            print(Fore.GREEN + "✅ Session valid! Welcome back.")
                            self.session_data = data
                            self._save_session(data)
                            self.license_valid = True
                            self.start_timer(data.get('expiry'))
                            return True, data
                except:
                    pass
                print(Fore.RED + "❌ Session expired or invalid")
                self._cleanup_files()
                self.session_data = {}
        
        # Request new license
        print(Fore.WHITE + "\n📱 Requesting license from server...")
        print(Fore.YELLOW + "This will automatically generate a license for this PC.\n")
        
        try:
            response = requests.post(
                f"{self.server_url}/generate",
                json={
                    'pc_name': self.pc_name,
                    'username': self.username,
                    'hardware_id': self.hardware_id,
                    'hours': 2
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('status') == 'existing':
                    print(Fore.GREEN + f"\n✅ Existing valid license found!")
                    token = data.get('token')
                    print(Fore.WHITE + f"  Expires: {data.get('expiry')}")
                elif data.get('status') == 'success':
                    print(Fore.GREEN + f"\n✅ License generated successfully!")
                    token = data.get('token')
                    print(Fore.WHITE + f"  User: {data.get('username')}")
                    print(Fore.WHITE + f"  PC: {data.get('pc_name')}")
                    print(Fore.WHITE + f"  Valid for: {data.get('hours')} hours")
                    print(Fore.WHITE + f"  Expires: {data.get('expiry')}")
                else:
                    print(Fore.RED + f"\n❌ Server error: {data.get('message', 'Unknown error')}")
                    return False, None
                
                # Now validate the token
                print(Fore.YELLOW + "\n🔐 Validating token...")
                validate_response = requests.post(
                    f"{self.server_url}/validate",
                    json={
                        'token': token,
                        'pc_name': self.pc_name,
                        'hardware_id': self.hardware_id
                    },
                    timeout=10
                )
                
                if validate_response.status_code == 200:
                    validate_data = validate_response.json()
                    if validate_data.get('status') == 'valid':
                        print(Fore.GREEN + "✅ License activated successfully!")
                        
                        # Save token and session
                        self._save_token(token)
                        self.session_data = validate_data
                        self._save_session(validate_data)
                        self.license_valid = True
                        
                        # Start timer
                        self.start_timer(validate_data.get('expiry'))
                        
                        return True, validate_data
                    else:
                        print(Fore.RED + f"❌ Validation failed: {validate_data.get('error')}")
                        return False, None
                else:
                    print(Fore.RED + f"❌ Validation failed: {validate_response.status_code}")
                    return False, None
                    
            else:
                print(Fore.RED + f"❌ Server error: {response.status_code}")
                return False, None
                
        except requests.exceptions.ConnectionError:
            print(Fore.RED + "\n❌ Cannot connect to license server!")
            print(Fore.YELLOW + "Please check:")
            print(f"  1. Server is running at {self.server_url}")
            print("  2. Network connection is available")
            return False, None
        except Exception as e:
            print(Fore.RED + f"\n❌ Error: {str(e)}")
            return False, None
    
    def start_timer(self, expiry_str):
        """Start countdown timer"""
        try:
            expiry = datetime.fromisoformat(expiry_str)
            self.remaining_time = (expiry - datetime.utcnow()).total_seconds()
        except:
            self.remaining_time = 7200
        
        if self.remaining_time <= 0:
            print(Fore.RED + "❌ License already expired!")
            return False
        
        self.timer_running = True
        timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        timer_thread.start()
        return True
    
    def _timer_loop(self):
        """Timer countdown loop"""
        while self.timer_running and self.remaining_time > 0:
            time.sleep(60)
            self.remaining_time -= 60
            
            if self.remaining_time < 600:
                remaining_minutes = int(self.remaining_time / 60)
                print(Fore.YELLOW + f"\n⏰ Warning: {remaining_minutes} minutes remaining!")
            
            if self.session_data:
                self.session_data['remaining'] = self.remaining_time
                self._save_session(self.session_data)
        
        if self.remaining_time <= 0 and self.timer_running:
            print(Fore.RED + "\n⏰ License expired! Exiting...")
            self.timer_running = False
            self.license_valid = False
            self._cleanup_files()
            os._exit(0)
    
    def get_remaining_time(self):
        """Get remaining time in minutes"""
        return int(self.remaining_time / 60) if self.remaining_time > 0 else 0

# ADB Commander Class (same as before)
class ADBCommander:
    def __init__(self, license_data, client):
        self.license_data = license_data
        self.client = client
        
    def show_menu(self):
        """Show main menu"""
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Online Edition")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  PC: {self.license_data.get('pc_name', 'Unknown')}")
        print(Fore.WHITE + f"  User: {self.license_data.get('username', 'Unknown')}")
        
        minutes = self.client.get_remaining_time()
        if minutes > 0:
            hours = minutes // 60
            mins = minutes % 60
            print(Fore.GREEN + f"  Time Remaining: {hours}h {mins}m")
        else:
            print(Fore.RED + "  Time Remaining: EXPIRED")
        
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + "\n  [1]  - Push preload.so")
        print(Fore.WHITE + "  [2]  - Set preload.so permissions")
        print(Fore.WHITE + "  [3]  - LD_PRELOAD escalation")
        print(Fore.WHITE + "  [4]  - Push su binary")
        print(Fore.WHITE + "  [5]  - Set su permissions")
        print(Fore.WHITE + "  [6]  - Test su with id")
        print(Fore.WHITE + "  [7]  - Get SELinux status")
        print(Fore.WHITE + "  [8]  - Push abl.elf")
        print(Fore.WHITE + "  [9]  - Flash abl_a (DANGEROUS!)")
        print(Fore.WHITE + "  [10] - Flash abl_b (DANGEROUS!)")
        print(Fore.WHITE + "  [11] - Reboot to bootloader")
        print(Fore.WHITE + "  [12] - Fastboot devices")
        print(Fore.WHITE + "  [13] - Erase FRP (DANGEROUS!)")
        print(Fore.WHITE + "  [14] - Flash onyx_gpt_both4.bin (DANGEROUS!)")
        print(Fore.WHITE + "  [15] - Boot bonito.img")
        print(Fore.WHITE + "  [16] - Flash gpt_both4.bin (DANGEROUS!)")
        print(Fore.WHITE + "  [17] - Get device info")
        print(Fore.WHITE + "  [D]  - Developer sequence")
        print(Fore.WHITE + "  [U]  - Run ALL user commands")
        print(Fore.WHITE + "  [T]  - Show remaining time")
        print(Fore.WHITE + "  [Q]  - Quit")
        print(Fore.CYAN + "-" * 60)
    
    def run_command(self, cmd_num):
        """Run a specific command"""
        commands = {
            '1': 'adb push preload.so /data/local/tmp/preload.so',
            '2': 'adb shell chmod 755 /data/local/tmp/preload.so',
            '3': 'adb shell "LD_PRELOAD=/data/local/tmp/preload.so \'id\'"',
            '4': 'adb push su /data/local/tmp/su',
            '5': 'adb shell chmod 755 /data/local/tmp/su',
            '6': 'adb shell "/data/local/tmp/su -c \'id\'"',
            '7': 'adb shell "/data/local/tmp/su -c \'getenforce\'"',
            '8': 'adb push abl.elf /data/local/tmp/abl',
            '9': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_a\'"',
            '10': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_b\'"',
            '11': 'adb reboot bootloader',
            '12': 'fastboot devices',
            '13': 'fastboot erase frp',
            '14': 'fastboot flash partition:4 onyx_gpt_both4.bin',
            '15': 'fastboot boot bonito.img',
            '16': 'fastboot flash partition:4 gpt_both4.bin',
            '17': 'fastboot oem device-info'
        }
        
        dev_commands = {
            '3a': 'adb push preload.so /data/local/tmp',
            '3b': 'adb shell "chmod 755 /data/local/tmp/preload.so"',
            '3c': 'adb shell "LD_PRELOAD=./payload.so id"'
        }
        
        if cmd_num in commands:
            cmd = commands[cmd_num]
        elif cmd_num in dev_commands:
            cmd = dev_commands[cmd_num]
        else:
            print(Fore.RED + f"Invalid command: {cmd_num}")
            return
        
        dangerous = ['9', '10', '13', '14', '16']
        if cmd_num in dangerous:
            print(Fore.RED + Style.BRIGHT + "\n⚠️  DANGEROUS OPERATION!")
            confirm = input(Fore.YELLOW + "Type 'YES' to continue: ")
            if confirm.upper() != 'YES':
                print(Fore.RED + "Command cancelled.")
                return
        
        print(Fore.YELLOW + f"\n▶  Executing: {cmd}")
        print(Fore.CYAN + "-" * 60)
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if result.stdout:
                print(Fore.GREEN + f"Output:\n{result.stdout}")
            if result.stderr:
                if "error" in result.stderr.lower():
                    print(Fore.RED + f"Error:\n{result.stderr}")
                else:
                    print(Fore.YELLOW + f"Stderr:\n{result.stderr}")
            
            if result.returncode == 0:
                print(Fore.GREEN + f"✅ Command completed successfully")
            else:
                print(Fore.RED + f"❌ Command failed (Exit code: {result.returncode})")
        except Exception as e:
            print(Fore.RED + f"❌ Error: {str(e)}")
    
    def run_user_sequence(self):
        print(Fore.GREEN + "\n▶ Running User Sequence (1-17)...")
        for i in range(1, 18):
            cmd_num = str(i)
            print(Fore.CYAN + "\n" + "=" * 60)
            print(Fore.WHITE + f"Command [{cmd_num}]")
            self.run_command(cmd_num)
            time.sleep(0.5)
    
    def run_dev_sequence(self):
        print(Fore.GREEN + "\n▶ Running Developer Sequence...")
        for cmd_num in ['3a', '3b', '3c']:
            print(Fore.CYAN + "\n" + "=" * 60)
            print(Fore.WHITE + f"Command [{cmd_num}]")
            self.run_command(cmd_num)
            time.sleep(0.5)
    
    def run(self):
        while True:
            if not self.client.license_valid or self.client.remaining_time <= 0:
                print(Fore.RED + "\n❌ License expired!")
                break
            
            self.show_menu()
            choice = input(Fore.CYAN + "\nEnter choice: ").strip()
            
            if choice.upper() == 'Q':
                print(Fore.YELLOW + "\n⚠️  License will expire on exit.")
                confirm = input(Fore.YELLOW + "Exit anyway? (y/N): ")
                if confirm.lower() == 'y':
                    print(Fore.RED + "License invalidated.")
                    self.client._cleanup_files()
                    break
                continue
            elif choice.upper() == 'T':
                minutes = self.client.get_remaining_time()
                if minutes > 0:
                    hours = minutes // 60
                    mins = minutes % 60
                    print(Fore.GREEN + f"\n⏰ Remaining time: {hours}h {mins}m")
                else:
                    print(Fore.RED + "\n⏰ License expired!")
                input(Fore.YELLOW + "\nPress Enter to continue...")
            elif choice.upper() == 'U':
                self.run_user_sequence()
                input(Fore.YELLOW + "\nPress Enter to continue...")
            elif choice.upper() == 'D':
                self.run_dev_sequence()
                input(Fore.YELLOW + "\nPress Enter to continue...")
            elif choice in [str(i) for i in range(1, 18)] or choice in ['3a', '3b', '3c']:
                self.run_command(choice)
                input(Fore.YELLOW + "\nPress Enter to continue...")
            else:
                print(Fore.RED + f"Invalid choice: {choice}")
                time.sleep(1)

def main():
    print(Fore.CYAN + "=" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Online Edition")
    print(Fore.CYAN + "=" * 60)
    print(Fore.WHITE + f"  Version: {VERSION}")
    print(Fore.WHITE + f"  PC: {socket.gethostname()}")
    print(Fore.CYAN + "=" * 60)
    print()
    
    client = OnlineLicenseClient()
    
    valid, data = client.request_license_online()
    
    if valid and data:
        print(Fore.GREEN + "\n✅ License validated successfully!")
        commander = ADBCommander(data, client)
        commander.run()
    else:
        print(Fore.RED + "\n❌ License validation failed.")
        print(Fore.YELLOW + "\nPlease ensure:")
        print(f"  1. License server is running at {SERVER_URL}")
        print("  2. You have network connectivity")
        print("  3. Your PC is registered")
        sys.exit(1)
    
    client._cleanup_files()
    print(Fore.GREEN + "✅ Done.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user.")
        sys.exit(0)