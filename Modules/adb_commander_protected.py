#!/usr/bin/env python3
"""
ADB Commander - Protected Version with One-Time 2-Hour License
FIXED: Better input handling for tokens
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
from pathlib import Path
from datetime import datetime, timedelta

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

# Configuration - Must match generate_token.py!
MASTER_SECRET = "your-very-secret-key-change-this-in-production"
VERSION = "2.0.0"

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
        self.license_valid = False
        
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
                
                try:
                    identifiers.append(os.environ.get('COMPUTERNAME', ''))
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
    
    def _decrypt_token(self, token):
        """Decrypt token using XOR with master secret"""
        try:
            key = self.master_secret.encode()
            encrypted = base64.b64decode(token.encode())
            decrypted = bytearray()
            for i, byte in enumerate(encrypted):
                decrypted.append(byte ^ key[i % len(key)])
            return json.loads(decrypted.decode())
        except Exception as e:
            return None
    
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
    
    def validate_token(self, token, session_id=None):
        """
        Validate token
        Returns: (is_valid, data)
        """
        try:
            # Clean the token - remove any whitespace or newlines
            token = token.strip()
            
            # Decrypt using XOR
            license_data = self._decrypt_token(token)
            
            if not license_data:
                return False, None
            
            # Check required fields
            required_fields = ['token_id', 'user_id', 'expiry', 'hours']
            for field in required_fields:
                if field not in license_data:
                    return False, None
            
            # Check expiry
            expiry = datetime.fromisoformat(license_data['expiry'])
            if datetime.utcnow() > expiry:
                return False, None
            
            # Check if already used
            if license_data.get('used', False):
                # Check if reconnection
                if session_id and license_data.get('session_id') == session_id:
                    return True, {
                        'user_id': license_data['user_id'],
                        'features': license_data.get('features', ['all']),
                        'expiry': license_data['expiry'],
                        'session_id': license_data.get('session_id'),
                        'is_reconnection': True,
                        'hours': license_data.get('hours', 2)
                    }
                return False, None
            
            # Token is valid - mark as used
            license_data['used'] = True
            license_data['session_id'] = session_id or str(uuid.uuid4())
            license_data['used_at'] = datetime.utcnow().isoformat()
            
            return True, {
                'user_id': license_data['user_id'],
                'features': license_data.get('features', ['all']),
                'expiry': license_data['expiry'],
                'session_id': license_data['session_id'],
                'hours': license_data.get('hours', 2)
            }
            
        except Exception as e:
            return False, None
    
    def request_license(self):
        """Interactive license activation - FIXED input handling"""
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
                token = self.cached_token
                if token:
                    valid, data = self.validate_token(token, session_id)
                    if valid and data:
                        print(Fore.GREEN + f"✅ Session valid! Welcome back.")
                        print(Fore.WHITE + f"  User: {data.get('user_id', 'Unknown')}")
                        print(Fore.WHITE + f"  Session ID: {data.get('session_id', 'Unknown')[:8]}...")
                        
                        self.session_data.update(data)
                        self._save_session(self.session_data)
                        self.license_valid = True
                        return True, data
                    else:
                        print(Fore.RED + f"❌ Session expired or invalid")
                        self._cleanup_files()
                        self.session_data = {}
        
        # Request new token - using input() instead of getpass for better compatibility
        print(Fore.WHITE + "Please paste your token below:")
        print(Fore.CYAN + "-" * 60)
        
        # Use sys.stdin directly for better handling
        try:
            token = sys.stdin.readline().strip()
        except:
            token = input().strip()
        
        # If that fails, try input()
        if not token:
            token = input("Token: ").strip()
        
        if not token:
            print(Fore.RED + "No token entered.")
            return False, None
        
        print(Fore.CYAN + "-" * 60)
        print(Fore.YELLOW + "\n🔐 Validating token...")
        
        # Validate the token
        valid, data = self.validate_token(token)
        
        if valid and data:
            print(Fore.GREEN + "\n✅ License activated successfully!")
            print(Fore.WHITE + f"  User: {data.get('user_id', 'Unknown')}")
            print(Fore.WHITE + f"  Expires: {data.get('expiry', 'Unknown')}")
            print(Fore.WHITE + f"  Session ID: {data.get('session_id', 'Unknown')[:8]}...")
            
            if data.get('is_reconnection', False):
                print(Fore.YELLOW + "  ⚠️  This is a reconnection (token already used once)")
            else:
                print(Fore.GREEN + "  🔒 Token locked - cannot be used again")
                print(Fore.WHITE + f"  Duration: {data.get('hours', 2)} hours")
            
            # Save token and session
            self._save_token(token)
            self.session_data = data
            self._save_session(data)
            self.license_valid = True
            
            # Start timer
            self.start_timer(data.get('expiry'))
            
            return True, data
        else:
            print(Fore.RED + f"\n❌ License validation failed. Invalid token.")
            return False, None
    
    def start_timer(self, expiry_str):
        """Start countdown timer"""
        try:
            expiry = datetime.fromisoformat(expiry_str)
            self.remaining_time = (expiry - datetime.utcnow()).total_seconds()
        except:
            self.remaining_time = 7200  # Default 2 hours
        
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
            time.sleep(60)
            self.remaining_time -= 60
            
            if self.remaining_time < 600:  # 10 minutes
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

class ADBCommander:
    def __init__(self, license_data, client):
        self.license_data = license_data
        self.client = client
        self.executed_commands = set()
        
    def show_menu(self):
        """Show main menu"""
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Main Menu")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  User: {self.license_data.get('user_id', 'Unknown')}")
        print(Fore.WHITE + f"  Session: {self.license_data.get('session_id', 'Unknown')[:8]}...")
        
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
        print(Fore.WHITE + "  [D]  - Developer sequence (8sgen4)")
        print(Fore.WHITE + "  [U]  - Run ALL user commands")
        print(Fore.WHITE + "  [T]  - Show remaining time")
        print(Fore.WHITE + "  [Q]  - Quit (license will expire)")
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
        """Run all user commands in sequence"""
        print(Fore.GREEN + "\n▶ Running User Sequence (1-17)...")
        for i in range(1, 18):
            cmd_num = str(i)
            print(Fore.CYAN + "\n" + "=" * 60)
            print(Fore.WHITE + f"Command [{cmd_num}]")
            self.run_command(cmd_num)
            time.sleep(0.5)
    
    def run_dev_sequence(self):
        """Run developer sequence"""
        print(Fore.GREEN + "\n▶ Running Developer Sequence (8sgen4)...")
        for cmd_num in ['3a', '3b', '3c']:
            print(Fore.CYAN + "\n" + "=" * 60)
            print(Fore.WHITE + f"Command [{cmd_num}]")
            self.run_command(cmd_num)
            time.sleep(0.5)
    
    def run(self):
        """Main program loop"""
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
                    print(Fore.RED + "License invalidated. New token required next time.")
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
    """Main entry point"""
    print(Fore.CYAN + "=" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Protected Version")
    print(Fore.CYAN + "=" * 60)
    print(Fore.WHITE + f"  Version: {VERSION}")
    print(Fore.WHITE + f"  Platform: {platform.system()}")
    print(Fore.CYAN + "=" * 60)
    print()
    
    client = LicenseClient()
    
    valid, data = client.request_license()
    
    if valid and data:
        print(Fore.GREEN + "\n✅ License validated successfully!")
        print(Fore.WHITE + f"  You have {data.get('hours', 2)} hours to use the software.")
        print(Fore.WHITE + "  Closing the software will invalidate this license.")
        
        commander = ADBCommander(data, client)
        commander.run()
    else:
        print(Fore.RED + "\n❌ License validation failed.")
        print(Fore.YELLOW + "\nTo obtain a license token, contact your administrator.")
        print(Fore.YELLOW + f"  Hardware ID: {client.hardware_id}")
        sys.exit(1)
    
    print(Fore.YELLOW + "\n🧹 Cleaning up...")
    client._cleanup_files()
    print(Fore.GREEN + "✅ Done.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user.")
        sys.exit(0)