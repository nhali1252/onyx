#!/usr/bin/env python3
"""
ADB Commander - Cloud Edition
Uses api.alii.uk for online verification
"""

import subprocess
import os
import sys
import tempfile
import shutil
import platform
import hashlib
import json
import base64
import uuid
import socket
import requests
import time
import threading
from pathlib import Path
from datetime import datetime, timedelta

# Change SERVER_URL to use HTTP with port 5000
SERVER_URL = "http://api.alii.uk:5000"  # Your Cloudflare domain with port

VERSION = "5.0.0"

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

# Embedded files - will be populated by build script
EMBEDDED_FILES = {}

class TempFileManager:
    """Manages temporary files - auto-deletes on exit"""
    
    def __init__(self):
        self.temp_dir = None
        self.files_created = []
        self.original_dir = os.getcwd()
        
    def create_temp_dir(self):
        """Create a temporary directory"""
        self.temp_dir = tempfile.mkdtemp(prefix='adb_commander_')
        print(Fore.GREEN + f"📁 Created temp directory: {self.temp_dir}")
        return self.temp_dir
    
    def extract_files(self, embedded_files):
        """Extract embedded files to temp directory"""
        if not self.temp_dir:
            self.create_temp_dir()
        
        print(Fore.YELLOW + "📦 Extracting files...")
        
        for filename, content in embedded_files.items():
            file_path = os.path.join(self.temp_dir, filename)
            
            try:
                if isinstance(content, str) and len(content) > 100:
                    file_data = base64.b64decode(content)
                else:
                    file_data = content
                
                with open(file_path, 'wb') as f:
                    f.write(file_data)
                
                if platform.system() != 'Windows':
                    os.chmod(file_path, 0o755)
                
                self.files_created.append(file_path)
                print(Fore.GREEN + f"  ✅ Extracted: {filename}")
                
            except Exception as e:
                print(Fore.RED + f"  ❌ Failed to extract {filename}: {e}")
        
        os.chdir(self.temp_dir)
        print(Fore.GREEN + f"📂 Changed to: {self.temp_dir}")
        return self.files_created
    
    def cleanup(self):
        """Delete all temporary files and directory"""
        try:
            os.chdir(self.original_dir)
            
            if self.temp_dir and os.path.exists(self.temp_dir):
                print(Fore.YELLOW + "\n🧹 Cleaning up temporary files...")
                
                for root, dirs, files in os.walk(self.temp_dir, topdown=False):
                    for name in files:
                        try:
                            os.remove(os.path.join(root, name))
                        except:
                            pass
                    for name in dirs:
                        try:
                            os.rmdir(os.path.join(root, name))
                        except:
                            pass
                
                try:
                    os.rmdir(self.temp_dir)
                    print(Fore.GREEN + f"✅ Removed: {self.temp_dir}")
                except:
                    print(Fore.YELLOW + f"⚠️ Could not remove {self.temp_dir}")
                    
        except Exception as e:
            print(Fore.RED + f"❌ Cleanup error: {e}")

class CloudLicenseClient:
    """Cloud-based license authentication"""
    
    def __init__(self, temp_manager):
        self.server_url = SERVER_URL
        self.pc_name = self._get_pc_name()
        self.username = self.pc_name
        self.hardware_id = self._get_hardware_id()
        self.temp_manager = temp_manager
        self.license_valid = False
        self.remaining_time = 0
        self.timer_running = False
        self.session_data = {}
        
    def _get_pc_name(self):
        """Get computer name"""
        try:
            return socket.gethostname()
        except:
            return os.environ.get('COMPUTERNAME', 'UNKNOWN')
    
    def _get_hardware_id(self):
        """Generate unique hardware ID"""
        try:
            identifiers = [self.pc_name]
            
            try:
                import uuid
                mac = hex(uuid.getnode())
                identifiers.append(mac)
            except:
                pass
            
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
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                        r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
                    product_id = winreg.QueryValueEx(key, "ProductId")[0]
                    identifiers.append(product_id)
                except:
                    pass
            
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
    
    def request_license(self):
        """Request license from cloud server"""
        print(Fore.YELLOW + "\n" + "=" * 60)
        print(Fore.YELLOW + "  CLOUD LICENSE ACTIVATION")
        print(Fore.YELLOW + "=" * 60)
        print(Fore.WHITE + f"\n  PC Name: {self.pc_name}")
        print(Fore.WHITE + f"  Hardware ID: {self.hardware_id[:16]}...")
        print(Fore.WHITE + f"  Server: {self.server_url}")
        print(Fore.CYAN + "=" * 60)
        
        print(Fore.WHITE + "\n📱 Connecting to license server...")
        
        try:
            # First, check if server is reachable
            try:
                health_response = requests.get(f"{self.server_url}/health", timeout=5)
                if health_response.status_code == 200:
                    print(Fore.GREEN + "✅ Server is reachable")
                else:
                    print(Fore.RED + "⚠️  Server health check failed")
            except:
                print(Fore.RED + "⚠️  Cannot reach server, retrying...")
            
            # Generate license
            response = requests.post(
                f"{self.server_url}/generate",
                json={
                    'pc_name': self.pc_name,
                    'username': self.username,
                    'hardware_id': self.hardware_id,
                    'hours': 2
                },
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('status') in ['success', 'existing']:
                    token = data.get('token')
                    print(Fore.GREEN + f"\n✅ License obtained successfully!")
                    print(Fore.WHITE + f"  User: {data.get('username')}")
                    print(Fore.WHITE + f"  PC: {data.get('pc_name')}")
                    print(Fore.WHITE + f"  Expires: {data.get('expiry')}")
                    
                    print(Fore.YELLOW + "\n🔐 Validating license...")
                    validate_response = requests.post(
                        f"{self.server_url}/validate",
                        json={
                            'token': token,
                            'pc_name': self.pc_name,
                            'hardware_id': self.hardware_id
                        },
                        timeout=15
                    )
                    
                    if validate_response.status_code == 200:
                        validate_data = validate_response.json()
                        if validate_data.get('status') == 'valid':
                            print(Fore.GREEN + "✅ License activated successfully!")
                            self.session_data = validate_data
                            self.license_valid = True
                            self.start_timer(validate_data.get('expiry'))
                            return True, validate_data
                        else:
                            print(Fore.RED + f"❌ Validation failed: {validate_data.get('error')}")
                    else:
                        print(Fore.RED + f"❌ Validation failed: {validate_response.status_code}")
                else:
                    print(Fore.RED + f"❌ Server error: {data.get('error')}")
            else:
                print(Fore.RED + f"❌ Server error: {response.status_code}")
                try:
                    error_data = response.json()
                    print(Fore.RED + f"  Message: {error_data.get('error', 'Unknown error')}")
                except:
                    pass
                
        except requests.exceptions.ConnectionError:
            print(Fore.RED + "\n❌ Cannot connect to license server!")
            print(Fore.YELLOW + f"\nPlease check:")
            print(f"  1. Server is running at: {self.server_url}")
            print(f"  2. Your internet connection is active")
            print(f"  3. The domain is correct: api.alii.uk")
            print(f"  4. Firewall is not blocking the connection")
            
            # Try with HTTP if HTTPS fails
            if self.server_url.startswith('https://'):
                alt_url = self.server_url.replace('https://', 'http://')
                print(Fore.YELLOW + f"\n🔄 Trying HTTP: {alt_url}")
                try:
                    response = requests.post(
                        f"{alt_url}/generate",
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
                        if data.get('status') in ['success', 'existing']:
                            print(Fore.GREEN + "✅ Connected via HTTP!")
                            token = data.get('token')
                            return True, data
                except:
                    pass
            
            return False, None
            
        except Exception as e:
            print(Fore.RED + f"\n❌ Error: {str(e)}")
            return False, None
        
        return False, None
    
    def start_timer(self, expiry_str):
        """Start countdown timer"""
        try:
            expiry = datetime.fromisoformat(expiry_str)
            self.remaining_time = (expiry - datetime.utcnow()).total_seconds()
        except:
            self.remaining_time = 7200
        
        if self.remaining_time <= 0:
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
                minutes = int(self.remaining_time / 60)
                print(Fore.YELLOW + f"\n⏰ Warning: {minutes} minutes remaining!")
        
        if self.remaining_time <= 0 and self.timer_running:
            print(Fore.RED + "\n⏰ License expired! Exiting...")
            self.timer_running = False
            self.license_valid = False
            os._exit(0)
    
    def get_remaining_time(self):
        """Get remaining time in minutes"""
        return int(self.remaining_time / 60) if self.remaining_time > 0 else 0

class ADBCommander:
    """Main ADB Commander with temp file management"""
    
    def __init__(self, license_data, temp_manager):
        self.license_data = license_data
        self.temp_manager = temp_manager
        self.client = None
        
    def set_client(self, client):
        self.client = client
    
    def show_menu(self):
        """Show main menu"""
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Cloud Edition")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  PC: {self.license_data.get('pc_name', 'Unknown')}")
        print(Fore.WHITE + f"  User: {self.license_data.get('username', 'Unknown')}")
        
        if self.client:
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
        print(Fore.WHITE + "  [Q]  - Quit (all files deleted)")
        print(Fore.CYAN + "-" * 60)
    
    def run_command(self, cmd_num):
        """Run a specific command using temp directory"""
        commands = {
            '1': f'adb push {self.temp_manager.temp_dir}/preload.so /data/local/tmp/preload.so',
            '2': 'adb shell chmod 755 /data/local/tmp/preload.so',
            '3': 'adb shell "LD_PRELOAD=/data/local/tmp/preload.so \'id\'"',
            '4': f'adb push {self.temp_manager.temp_dir}/su /data/local/tmp/su',
            '5': 'adb shell chmod 755 /data/local/tmp/su',
            '6': 'adb shell "/data/local/tmp/su -c \'id\'"',
            '7': 'adb shell "/data/local/tmp/su -c \'getenforce\'"',
            '8': f'adb push {self.temp_manager.temp_dir}/abl.elf /data/local/tmp/abl',
            '9': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_a\'"',
            '10': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_b\'"',
            '11': 'adb reboot bootloader',
            '12': 'fastboot devices',
            '13': 'fastboot erase frp',
            '14': f'fastboot flash partition:4 {self.temp_manager.temp_dir}/onyx_gpt_both4.bin',
            '15': f'fastboot boot {self.temp_manager.temp_dir}/bonito.img',
            '16': f'fastboot flash partition:4 {self.temp_manager.temp_dir}/gpt_both4.bin',
            '17': 'fastboot oem device-info'
        }
        
        dev_commands = {
            '3a': f'adb push {self.temp_manager.temp_dir}/preload.so /data/local/tmp',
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
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=self.temp_manager.temp_dir)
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
            if not self.client.license_valid:
                print(Fore.RED + "\n❌ License expired!")
                break
            
            self.show_menu()
            choice = input(Fore.CYAN + "\nEnter choice: ").strip()
            
            if choice.upper() == 'Q':
                print(Fore.YELLOW + "\n⚠️  All files will be deleted on exit.")
                confirm = input(Fore.YELLOW + "Exit? (y/N): ")
                if confirm.lower() == 'y':
                    print(Fore.RED + "License invalidated. Deleting files...")
                    break
                continue
            elif choice.upper() == 'T':
                if self.client:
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
    print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Cloud Edition")
    print(Fore.CYAN + "=" * 60)
    print(Fore.WHITE + f"  Version: {VERSION}")
    print(Fore.WHITE + f"  PC: {socket.gethostname()}")
    print(Fore.WHITE + f"  Server: {SERVER_URL}")
    print(Fore.CYAN + "=" * 60)
    print()
    
    temp_manager = TempFileManager()
    
    try:
        temp_manager.create_temp_dir()
        
        if EMBEDDED_FILES:
            temp_manager.extract_files(EMBEDDED_FILES)
        else:
            print(Fore.RED + "❌ No embedded files found!")
            print(Fore.YELLOW + "This EXE was not built correctly.")
            input("Press Enter to exit...")
            return
        
        client = CloudLicenseClient(temp_manager)
        valid, data = client.request_license()
        
        if valid and data:
            print(Fore.GREEN + "\n✅ License validated successfully!")
            print(Fore.WHITE + "  You have 2 hours to use the software.")
            print(Fore.WHITE + "  All files will be deleted on exit.\n")
            
            commander = ADBCommander(data, temp_manager)
            commander.set_client(client)
            commander.run()
        else:
            print(Fore.RED + "\n❌ License validation failed.")
            print(Fore.YELLOW + "\nPlease ensure the license server is running.")
            print(Fore.YELLOW + f"Server URL: {SERVER_URL}")
            input("Press Enter to exit...")
            
    except Exception as e:
        print(Fore.RED + f"\n❌ Error: {str(e)}")
    
    finally:
        temp_manager.cleanup()
        print(Fore.GREEN + "\n✅ All files deleted. Goodbye!")
        time.sleep(2)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user. Cleaning up...")
        try:
            temp_manager = TempFileManager()
            temp_manager.cleanup()
        except:
            pass
        sys.exit(0)