#!/usr/bin/env python3
"""
ADB Commander - Admin Verified Edition
Self-contained Windows software with embedded files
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

# Configuration
SERVER_URL = "http://api.alii.uk:5000"
VERSION = "3.0.0"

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

# Embedded files - populated by build script
EMBEDDED_FILES = {}

class TempFileManager:
    def __init__(self):
        self.temp_dir = None
        self.files_created = []
        self.original_dir = os.getcwd()
        
    def create_temp_dir(self):
        self.temp_dir = tempfile.mkdtemp(prefix='adb_commander_')
        print(Fore.GREEN + f"📁 Created temp directory: {self.temp_dir}")
        return self.temp_dir
    
    def extract_files(self, embedded_files):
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
        return self.files_created
    
    def cleanup(self):
        try:
            os.chdir(self.original_dir)
            if self.temp_dir and os.path.exists(self.temp_dir):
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
                except:
                    pass
        except:
            pass

class VerificationClient:
    def __init__(self, temp_manager):
        self.server_url = SERVER_URL
        self.pc_name = self._get_pc_name()
        self.hardware_id = self._get_hardware_id()
        self.temp_manager = temp_manager
        self.verified = False
        self.token = None
        self.remaining_time = 0
        self.timer_running = False
        self.waiting_for_admin = False
        
    def _get_pc_name(self):
        try:
            return socket.gethostname()
        except:
            return os.environ.get('COMPUTERNAME', 'UNKNOWN')
    
    def _get_hardware_id(self):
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
            combined = '|'.join(identifiers)
            return hashlib.sha256(combined.encode()).hexdigest()
        except:
            return hashlib.md5(str(uuid.getnode()).encode()).hexdigest()
    
    def check_server(self):
        try:
            response = requests.get(f"{self.server_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def verify_code(self, token):
        try:
            response = requests.post(
                f"{self.server_url}/verify_token",
                json={'token': token, 'pc_name': self.pc_name},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    self.verified = True
                    self.token = token
                    return True, data.get('message', 'Verified!')
                else:
                    # Check if waiting for admin
                    if 'waiting for admin' in data.get('error', '').lower():
                        self.waiting_for_admin = True
                        return False, '⏳ Waiting for admin verification...'
                    return False, data.get('error', 'Invalid code')
            return False, f"Server error: {response.status_code}"
        except Exception as e:
            return False, f"Connection error: {str(e)}"
    
    def start_timer(self, minutes=2):
        self.remaining_time = minutes * 60
        self.timer_running = True
        timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        timer_thread.start()
    
    def _timer_loop(self):
        while self.timer_running and self.remaining_time > 0:
            time.sleep(1)
            self.remaining_time -= 1
            if self.remaining_time < 60 and self.remaining_time % 10 == 0:
                print(Fore.YELLOW + f"\n⏰ {self.remaining_time} seconds remaining!")
        
        if self.remaining_time <= 0 and self.timer_running:
            print(Fore.RED + "\n⏰ Session expired! Please verify again.")
            self.timer_running = False
            self.verified = False
            os._exit(0)
    
    def get_remaining(self):
        return self.remaining_time

class ADBCommander:
    def __init__(self):
        self.temp_manager = None
        self.client = None
        
    def show_menu(self):
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Admin Verified Edition")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  PC: {socket.gethostname()}")
        
        if self.client and self.client.verified:
            remaining = self.client.get_remaining()
            if remaining > 0:
                mins = remaining // 60
                secs = remaining % 60
                print(Fore.GREEN + f"  Status: ✅ Verified ({mins}m {secs}s remaining)")
            else:
                print(Fore.RED + "  Status: ⏰ Session expired!")
        elif self.client and self.client.waiting_for_admin:
            print(Fore.YELLOW + "  Status: ⏳ Waiting for admin verification...")
        else:
            print(Fore.RED + "  Status: ❌ Not verified")
        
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
        print(Fore.WHITE + "  [V]  - Enter verification code")
        print(Fore.WHITE + "  [S]  - Check verification status")
        print(Fore.WHITE + "  [Q]  - Quit")
        print(Fore.CYAN + "-" * 60)
    
    def run_command(self, cmd_num):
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
        
        if cmd_num in commands:
            cmd = commands[cmd_num]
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
        else:
            print(Fore.RED + f"Invalid command: {cmd_num}")
    
    def verify_mode(self, client):
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  🔐 ADMIN VERIFICATION")
        print(Fore.CYAN + "=" * 60)
        
        print(Fore.YELLOW + "\n📋 INSTRUCTIONS:")
        print(Fore.WHITE + "  1. Contact admin to get a verification code")
        print(Fore.WHITE + "  2. Admin will generate code on their panel")
        print(Fore.WHITE + "  3. Admin will verify the code on their panel")
        print(Fore.WHITE + "  4. Enter the code below to unlock")
        print(Fore.CYAN + "=" * 60)
        
        print(Fore.YELLOW + "\n🔍 Checking server...")
        if client.check_server():
            print(Fore.GREEN + "✅ Server online")
        else:
            print(Fore.RED + "❌ Server offline!")
            print(Fore.YELLOW + f"   Server: {client.server_url}")
            return False
        
        print(Fore.CYAN + "-" * 60)
        print(Fore.YELLOW + "\n📝 Enter verification code from admin:")
        code = input(Fore.CYAN + "Code: ").strip().upper()
        
        if not code:
            print(Fore.RED + "\n❌ No code entered!")
            return False
        
        print(Fore.YELLOW + "\n🔐 Verifying with server...")
        success, message = client.verify_code(code)
        
        if success:
            print(Fore.GREEN + f"\n✅ {message}")
            client.start_timer(2)
            return True
        else:
            if 'waiting' in message.lower():
                print(Fore.YELLOW + f"\n⏳ {message}")
                print(Fore.WHITE + "   Admin needs to verify the code on their panel")
                client.waiting_for_admin = True
                return True  # Return True but mark as waiting
            else:
                print(Fore.RED + f"\n❌ {message}")
                return False
    
    def check_status(self, client):
        """Check if admin has verified the code"""
        if not client.token:
            print(Fore.RED + "\n❌ No code entered yet. Press [V] to enter code.")
            return
        
        print(Fore.YELLOW + "\n🔄 Checking verification status...")
        success, message = client.verify_code(client.token)
        
        if success:
            print(Fore.GREEN + f"\n✅ {message}")
            client.start_timer(2)
        elif client.waiting_for_admin:
            print(Fore.YELLOW + f"\n⏳ {message}")
            print(Fore.WHITE + "   Waiting for admin to verify...")
        else:
            print(Fore.RED + f"\n❌ {message}")
    
    def run(self):
        print(Fore.CYAN + "=" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  ADB COMMANDER - Admin Verified Edition")
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"  Version: {VERSION}")
        print(Fore.WHITE + f"  PC: {socket.gethostname()}")
        print(Fore.CYAN + "=" * 60)
        
        # Initialize temp manager
        self.temp_manager = TempFileManager()
        self.temp_manager.create_temp_dir()
        
        # Extract embedded files
        if EMBEDDED_FILES:
            self.temp_manager.extract_files(EMBEDDED_FILES)
        else:
            print(Fore.RED + "❌ No embedded files found!")
            print(Fore.YELLOW + "This EXE was not built correctly.")
            input("Press Enter to exit...")
            return
        
        self.client = VerificationClient(self.temp_manager)
        
        print(Fore.YELLOW + "\n🔐 Verification required to use the software")
        print(Fore.WHITE + "   You need a code from the admin\n")
        
        while True:
            if self.client.verified:
                break
            
            self.show_menu()
            choice = input(Fore.CYAN + "\nEnter choice: ").strip().upper()
            
            if choice == 'Q':
                print(Fore.GREEN + "Exiting...")
                self.cleanup_and_exit()
                return
            elif choice == 'V':
                self.verify_mode(self.client)
            elif choice == 'S':
                self.check_status(self.client)
            else:
                print(Fore.RED + "❌ Please verify first! Press [V] to enter code.")
        
        # Main command loop
        while True:
            if not self.client.verified:
                print(Fore.RED + "\n❌ Session expired!")
                print(Fore.YELLOW + "Press [V] to verify again")
                choice = input(Fore.CYAN + "\nEnter choice: ").strip().upper()
                if choice == 'V':
                    self.verify_mode(self.client)
                    continue
                elif choice == 'Q':
                    break
                continue
            
            self.show_menu()
            choice = input(Fore.CYAN + "\nEnter choice: ").strip()
            
            if choice.upper() == 'Q':
                print(Fore.GREEN + "Exiting...")
                break
            elif choice.upper() == 'V':
                self.verify_mode(self.client)
            elif choice.upper() == 'S':
                self.check_status(self.client)
            elif choice in [str(i) for i in range(1, 18)]:
                self.run_command(choice)
            else:
                print(Fore.RED + f"Invalid choice: {choice}")
        
        self.cleanup_and_exit()
    
    def cleanup_and_exit(self):
        if self.temp_manager:
            self.temp_manager.cleanup()
        print(Fore.GREEN + "\n✅ All files deleted. Goodbye!")
        time.sleep(2)

def main():
    try:
        commander = ADBCommander()
        commander.run()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()