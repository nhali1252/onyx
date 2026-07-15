#!/usr/bin/env python3
"""
ADB/Fastboot Command Runner - Interactive Menu
Combined User and Developer Sequences
"""

import subprocess
import os
import sys
import time
import platform
import hashlib
from pathlib import Path
from colorama import init, Fore, Back, Style

# Initialize colorama for cross-platform colored output
init(autoreset=True)

# Required files with their expected minimum sizes and descriptions
REQUIRED_FILES = {
    'preload.so': {
        'required': True,
        'min_size': 1024,
        'description': 'Preload library file for escalation',
        'commands': ['1', '2', '3', '3a', '3b', '3c']
    },
    'su': {
        'required': True,
        'min_size': 1024,
        'description': 'SU binary for root access',
        'commands': ['4', '5', '6', '7', '8', '9', '10']
    },
    'abl.elf': {
        'required': True,
        'min_size': 1024,
        'description': 'ABL firmware file',
        'commands': ['8', '9', '10']
    },
    'onyx_gpt_both4.bin': {
        'required': True,
        'min_size': 1024,
        'description': 'GPT partition table (Onyx)',
        'commands': ['14']
    },
    'bonito.img': {
        'required': True,
        'min_size': 1024,
        'description': 'Bonito boot image',
        'commands': ['15']
    },
    'gpt_both4.bin': {
        'required': True,
        'min_size': 1024,
        'description': 'GPT partition table',
        'commands': ['16']
    }
}

# Command definitions - EXACT matches to your sequences
COMMANDS = {
    # YOUR SEQUENCE (Steps 1-17)
    '1': {
        'name': 'Push preload.so',
        'cmd': 'adb push preload.so /data/local/tmp/preload.so',
        'description': 'Push preload.so to device',
        'files': ['preload.so'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '2': {
        'name': 'Set preload.so permissions',
        'cmd': 'adb shell chmod 755 /data/local/tmp/preload.so',
        'description': 'Set executable permissions on preload.so',
        'files': ['preload.so'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '3': {
        'name': 'LD_PRELOAD with id',
        'cmd': 'adb shell "LD_PRELOAD=/data/local/tmp/preload.so \'id\'"',
        'description': 'Execute id with LD_PRELOAD for escalation',
        'files': ['preload.so'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '4': {
        'name': 'Push su binary',
        'cmd': 'adb push su /data/local/tmp/su',
        'description': 'Push su binary to device',
        'files': ['su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '5': {
        'name': 'Set su permissions',
        'cmd': 'adb shell chmod 755 /data/local/tmp/su',
        'description': 'Set executable permissions on su',
        'files': ['su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '6': {
        'name': 'Test su with id',
        'cmd': 'adb shell "/data/local/tmp/su -c \'id\'"',
        'description': 'Test su by running id command',
        'files': ['su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '7': {
        'name': 'Get SELinux status',
        'cmd': 'adb shell "/data/local/tmp/su -c \'getenforce\'"',
        'description': 'Check SELinux status with root',
        'files': ['su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '8': {
        'name': 'Push abl.elf',
        'cmd': 'adb push abl.elf /data/local/tmp/abl',
        'description': 'Push abl.elf to device',
        'files': ['abl.elf'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '9': {
        'name': 'Flash abl_a partition',
        'cmd': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_a\'"',
        'description': 'Flash abl to abl_a partition (DANGEROUS!)',
        'files': ['abl.elf', 'su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '10': {
        'name': 'Flash abl_b partition',
        'cmd': 'adb shell "/data/local/tmp/su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_b\'"',
        'description': 'Flash abl to abl_b partition (DANGEROUS!)',
        'files': ['abl.elf', 'su'],
        'mode': 'adb',
        'sequence': 'user'
    },
    '11': {
        'name': 'Reboot to bootloader',
        'cmd': 'adb reboot bootloader',
        'description': 'Reboot device into bootloader mode',
        'files': [],
        'mode': 'adb',
        'sequence': 'user'
    },
    '12': {
        'name': 'Check fastboot devices',
        'cmd': 'fastboot devices',
        'description': 'List connected fastboot devices',
        'files': [],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    '13': {
        'name': 'Erase FRP',
        'cmd': 'fastboot erase frp',
        'description': 'Erase FRP partition (DANGEROUS!)',
        'files': [],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    '14': {
        'name': 'Flash onyx_gpt_both4.bin',
        'cmd': 'fastboot flash partition:4 onyx_gpt_both4.bin',
        'description': 'Flash GPT partition table (Onyx) (DANGEROUS!)',
        'files': ['onyx_gpt_both4.bin'],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    '15': {
        'name': 'Boot bonito.img',
        'cmd': 'fastboot boot bonito.img',
        'description': 'Boot bonito.img temporarily',
        'files': ['bonito.img'],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    '16': {
        'name': 'Flash gpt_both4.bin',
        'cmd': 'fastboot flash partition:4 gpt_both4.bin',
        'description': 'Flash GPT partition table (DANGEROUS!)',
        'files': ['gpt_both4.bin'],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    '17': {
        'name': 'Get device info',
        'cmd': 'fastboot oem device-info',
        'description': 'Display device information',
        'files': [],
        'mode': 'fastboot',
        'sequence': 'user'
    },
    
    # DEVELOPER SEQUENCE (8sgen4 Escalation)
    '3a': {
        'name': '[DEV] Push preload.so to tmp',
        'cmd': 'adb push preload.so /data/local/tmp',
        'description': 'Developer: Push preload.so to /data/local/tmp',
        'files': ['preload.so'],
        'mode': 'adb',
        'sequence': 'dev'
    },
    '3b': {
        'name': '[DEV] Set preload.so permissions',
        'cmd': 'adb shell "chmod 755 /data/local/tmp/preload.so"',
        'description': 'Developer: Set permissions on preload.so',
        'files': ['preload.so'],
        'mode': 'adb',
        'sequence': 'dev'
    },
    '3c': {
        'name': '[DEV] LD_PRELOAD with payload.so',
        'cmd': 'adb shell "LD_PRELOAD=./payload.so id"',
        'description': 'Developer: Execute id with LD_PRELOAD using payload.so',
        'files': ['payload.so'] if os.path.exists('payload.so') else [],
        'mode': 'adb',
        'sequence': 'dev'
    }
}

# Danger level mapping
DANGER_LEVELS = {
    '1': '🟢 LOW',
    '2': '🟢 LOW',
    '3': '🟡 MEDIUM',
    '3a': '🟢 LOW',
    '3b': '🟢 LOW',
    '3c': '🟡 MEDIUM',
    '4': '🟢 LOW',
    '5': '🟢 LOW',
    '6': '🟢 LOW',
    '7': '🟢 LOW',
    '8': '🟢 LOW',
    '9': '🔴 HIGH',
    '10': '🔴 HIGH',
    '11': '🟡 MEDIUM',
    '12': '🟢 LOW',
    '13': '🔴 HIGH',
    '14': '🔴 HIGH',
    '15': '🟡 MEDIUM',
    '16': '🔴 HIGH',
    '17': '🟢 LOW'
}

# Track executed commands and file status
executed_commands = set()
file_status_cache = {}

# User sequence order
USER_SEQUENCE = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', '15', '16', '17']
DEV_SEQUENCE = ['3a', '3b', '3c']

def clear_screen():
    """Clear terminal screen"""
    os.system('cls' if platform.system() == 'Windows' else 'clear')

def get_file_hash(filepath):
    """Calculate SHA256 hash of a file"""
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception:
        return None

def check_file(file_path):
    """Comprehensive file check with details"""
    file_path = Path(file_path)
    
    if not file_path.exists():
        return {
            'exists': False,
            'size': 0,
            'hash': None,
            'error': 'File not found'
        }
    
    size = file_path.stat().st_size
    file_hash = get_file_hash(file_path)
    
    return {
        'exists': True,
        'size': size,
        'hash': file_hash,
        'error': None
    }

def check_all_files():
    """Check all required files and return status"""
    print(Fore.CYAN + "\n" + "=" * 80)
    print(Fore.WHITE + Style.BRIGHT + "  FILE CHECK STATUS")
    print(Fore.CYAN + "=" * 80)
    
    all_ok = True
    missing_files = []
    
    file_status_cache.clear()
    
    for filename, info in REQUIRED_FILES.items():
        file_path = Path(filename)
        status = check_file(filename)
        file_status_cache[filename] = status
        
        if status['exists']:
            if status['size'] < info['min_size']:
                print(Fore.RED + f"  ❌ {filename:<20} - File too small ({status['size']} bytes)")
                all_ok = False
                missing_files.append(filename)
            else:
                size_kb = status['size'] / 1024
                if size_kb > 1024:
                    size_str = f"{size_kb/1024:.2f} MB"
                else:
                    size_str = f"{size_kb:.2f} KB"
                print(Fore.GREEN + f"  ✅ {filename:<20} - OK ({size_str})")
        else:
            print(Fore.RED + f"  ❌ {filename:<20} - {status['error']}")
            all_ok = False
            missing_files.append(filename)
    
    print(Fore.CYAN + "=" * 80)
    
    if not all_ok:
        print(Fore.RED + Style.BRIGHT + f"\n⚠️  Missing or invalid files: {len(missing_files)}")
        for f in missing_files:
            print(Fore.YELLOW + f"    - {f}")
        print(Fore.YELLOW + "\nPlease ensure all required files are in the current directory:")
        print(Fore.YELLOW + f"  {os.getcwd()}")
    else:
        print(Fore.GREEN + Style.BRIGHT + "\n✅ All required files are present and valid!")
    
    return all_ok

def check_file_dependencies(command_key):
    """Check if all files needed for a command are available"""
    if command_key not in COMMANDS:
        return False, []
    
    cmd_info = COMMANDS[command_key]
    required_files = cmd_info.get('files', [])
    missing_files = []
    
    # Special case for developer command 3c - payload.so is optional
    if command_key == '3c':
        # payload.so is optional for dev
        return True, []
    
    for filename in required_files:
        if filename in file_status_cache:
            status = file_status_cache[filename]
            if not status['exists']:
                missing_files.append(filename)
        else:
            file_path = Path(filename)
            if not file_path.exists():
                missing_files.append(filename)
                file_status_cache[filename] = {'exists': False, 'size': 0, 'hash': None, 'error': 'File not found'}
    
    return len(missing_files) == 0, missing_files

def print_header():
    """Print application header"""
    print(Fore.CYAN + "=" * 80)
    print(Fore.CYAN + Style.BRIGHT + "  ADB/FASTBOOT COMMAND RUNNER")
    print(Fore.CYAN + "=" * 80)
    print(Fore.YELLOW + f"  System: {platform.system()}")
    print(Fore.YELLOW + f"  Working Directory: {os.getcwd()}")
    print(Fore.CYAN + "=" * 80)
    print()

def print_legend():
    """Print color legend"""
    print(Fore.WHITE + "Legend:")
    print(Fore.GREEN + "  🟢 Low Risk - Safe to run")
    print(Fore.YELLOW + "  🟡 Medium Risk - Caution advised")
    print(Fore.RED + "  🔴 High Risk - Can brick device!")
    print(Fore.CYAN + "  [DEV] - Developer commands for 8sgen4 escalation")
    print(Fore.CYAN + "-" * 80)

def print_command_list():
    """Print all available commands with status"""
    print(Fore.WHITE + Style.BRIGHT + "\nAvailable Commands:")
    print(Fore.CYAN + "-" * 80)
    
    # Print User Sequence (Steps 1-17)
    print(Fore.MAGENTA + Style.BRIGHT + "\n[User Sequence - Steps 1-17]")
    for key in USER_SEQUENCE:
        if key in COMMANDS:
            status = "✅" if key in executed_commands else "⬜"
            danger = DANGER_LEVELS.get(key, "🟢")
            cmd_info = COMMANDS[key]
            
            files_ok, missing = check_file_dependencies(key)
            if cmd_info.get('files') and not files_ok:
                file_status = Fore.RED + "⚠️  Missing files!"
            else:
                file_status = Fore.GREEN + "✅ Files OK"
            
            print(f"  {Fore.WHITE}{status} {Fore.CYAN}[{key}]{Fore.WHITE} {cmd_info['name']:<40} {danger} {file_status}")
    
    # Print Developer Sequence (8sgen4)
    print(Fore.MAGENTA + Style.BRIGHT + "\n[Developer Sequence - 8sgen4 Escalation]")
    for key in DEV_SEQUENCE:
        if key in COMMANDS:
            status = "✅" if key in executed_commands else "⬜"
            danger = DANGER_LEVELS.get(key, "🟢")
            cmd_info = COMMANDS[key]
            
            files_ok, missing = check_file_dependencies(key)
            if cmd_info.get('files') and not files_ok:
                file_status = Fore.RED + "⚠️  Missing files!"
            else:
                file_status = Fore.GREEN + "✅ Files OK"
            
            print(f"  {Fore.WHITE}{status} {Fore.CYAN}[{key}]{Fore.WHITE} {cmd_info['name']:<40} {danger} {file_status}")
    
    print(Fore.CYAN + "-" * 80)
    print(Fore.WHITE + "\n  [U] - Run User sequence (1 → 17)")
    print(Fore.WHITE + "  [D] - Run Developer sequence (3a → 3c)")
    print(Fore.WHITE + "  [A] - Run ALL sequences (User + Developer)")
    print(Fore.WHITE + "  [C] - Check all files again")
    print(Fore.WHITE + "  [S] - Show command details")
    print(Fore.WHITE + "  [Q] - Quit")
    print(Fore.CYAN + "-" * 80)

def show_command_details(key):
    """Show detailed information about a command"""
    if key in COMMANDS:
        cmd = COMMANDS[key]
        print(Fore.CYAN + "\n" + "=" * 60)
        print(Fore.WHITE + Style.BRIGHT + f"Command [{key}]: {cmd['name']}")
        print(Fore.WHITE + f"Description: {cmd['description']}")
        print(Fore.WHITE + f"Command: {cmd['cmd']}")
        print(Fore.WHITE + f"Mode: {cmd['mode'].upper()}")
        print(Fore.WHITE + f"Sequence: {cmd['sequence'].upper()}")
        print(Fore.WHITE + f"Danger Level: {DANGER_LEVELS.get(key, 'Unknown')}")
        
        if cmd.get('files'):
            print(Fore.WHITE + f"\nRequired Files:")
            for filename in cmd['files']:
                status = file_status_cache.get(filename, {})
                if status.get('exists', False):
                    size_kb = status['size'] / 1024
                    if size_kb > 1024:
                        size_str = f"{size_kb/1024:.2f} MB"
                    else:
                        size_str = f"{size_kb:.2f} KB"
                    print(Fore.GREEN + f"  ✅ {filename} ({size_str})")
                else:
                    print(Fore.RED + f"  ❌ {filename} - MISSING!")
        else:
            print(Fore.WHITE + "\nNo file dependencies")
        
        if key in ['9', '10', '13', '14', '16']:
            print(Fore.RED + Style.BRIGHT + "\n⚠️  WARNING: This command can permanently damage your device!")
        
        print(Fore.CYAN + "=" * 60)

def run_command(key):
    """Execute a single command with comprehensive checks"""
    if key not in COMMANDS:
        print(Fore.RED + f"Invalid command: {key}")
        return False
    
    cmd_info = COMMANDS[key]
    danger = DANGER_LEVELS.get(key, "🟢")
    
    # Check file dependencies
    files_ok, missing_files = check_file_dependencies(key)
    if not files_ok and cmd_info.get('files'):
        print(Fore.RED + f"\n❌ Cannot execute command [{key}]: Missing required files:")
        for f in missing_files:
            print(Fore.RED + f"    - {f}")
        print(Fore.YELLOW + f"\nPlease place the missing files in: {os.getcwd()}")
        return False
    
    # Special handling for developer commands
    if key in ['3a', '3b', '3c']:
        print(Fore.YELLOW + Style.BRIGHT + "\n🔧 Developer Escalation Command (8sgen4)")
        if key == '3c':
            print(Fore.YELLOW + "⚠️  Note: Using payload.so for escalation")
    
    # Confirmation for high risk commands
    if danger == "🔴 HIGH":
        print(Fore.RED + Style.BRIGHT + "\n⚠️  DANGEROUS OPERATION!")
        print(Fore.RED + f"This command: {cmd_info['name']}")
        print(Fore.RED + "Can permanently damage your device if used incorrectly!")
        
        if cmd_info.get('files'):
            print(Fore.WHITE + "\nFiles that will be used:")
            for filename in cmd_info['files']:
                status = file_status_cache.get(filename, {})
                if status.get('exists', False):
                    print(Fore.GREEN + f"  ✅ {filename}")
                else:
                    print(Fore.RED + f"  ❌ {filename} - MISSING!")
        
        confirm = input(Fore.YELLOW + "\nType 'YES' to continue or any other key to cancel: ")
        if confirm.upper() != "YES":
            print(Fore.RED + "Command cancelled.")
            return False
    
    # Confirmation for medium risk commands
    elif danger == "🟡 MEDIUM":
        print(Fore.YELLOW + f"\n⚠️  {cmd_info['name']} - Medium risk operation")
        confirm = input(Fore.YELLOW + "Continue? (y/N): ")
        if confirm.lower() != 'y':
            print(Fore.RED + "Command cancelled.")
            return False
    
    # Execute the command
    print(Fore.YELLOW + f"\n▶  Executing: {cmd_info['cmd']}")
    print(Fore.CYAN + "-" * 60)
    
    try:
        if platform.system() == 'Windows':
            result = subprocess.run(cmd_info['cmd'], shell=True, capture_output=True, text=True)
        else:
            # Handle special cases with complex quoting
            if key == '3':
                result = subprocess.run(
                    ['adb', 'shell', 'LD_PRELOAD=/data/local/tmp/preload.so \'id\''],
                    capture_output=True, text=True
                )
            elif key == '3c':
                result = subprocess.run(
                    ['adb', 'shell', 'LD_PRELOAD=./payload.so id'],
                    capture_output=True, text=True
                )
            elif key in ['6', '7', '9', '10']:
                result = subprocess.run(cmd_info['cmd'], shell=True, capture_output=True, text=True)
            else:
                cmd_parts = cmd_info['cmd'].split()
                result = subprocess.run(cmd_parts, capture_output=True, text=True)
        
        # Display output
        if result.stdout:
            print(Fore.GREEN + f"Output:\n{result.stdout}")
        if result.stderr:
            if "error" in result.stderr.lower() or "failed" in result.stderr.lower():
                print(Fore.RED + f"Error output:\n{result.stderr}")
            else:
                print(Fore.YELLOW + f"Stderr:\n{result.stderr}")
        
        if result.returncode == 0:
            print(Fore.GREEN + f"✅ Command completed successfully (Exit code: {result.returncode})")
            executed_commands.add(key)
            return True
        else:
            print(Fore.RED + f"❌ Command failed (Exit code: {result.returncode})")
            return False
            
    except FileNotFoundError:
        print(Fore.RED + f"❌ Command not found. Please ensure ADB/Fastboot is installed and in PATH.")
        return False
    except Exception as e:
        print(Fore.RED + f"❌ Error executing command: {str(e)}")
        return False

def run_sequence(seq_name, command_keys):
    """Run a specific sequence of commands"""
    print(Fore.YELLOW + Style.BRIGHT + f"\n⚠️  Running {seq_name} sequence!")
    
    # Check files first
    all_files_ok = check_all_files()
    if not all_files_ok:
        print(Fore.RED + "\n❌ Cannot proceed: Required files are missing or invalid.")
        print(Fore.YELLOW + "Please fix the issues above and try again.")
        return
    
    print(Fore.GREEN + f"\nRunning {seq_name} commands...\n")
    success_count = 0
    fail_count = 0
    skipped_count = 0
    
    for key in command_keys:
        if key not in COMMANDS:
            continue
            
        print(Fore.CYAN + "=" * 60)
        print(Fore.WHITE + f"Running command [{key}]...")
        
        files_ok, missing = check_file_dependencies(key)
        if not files_ok and COMMANDS[key].get('files'):
            print(Fore.RED + f"❌ Skipping [{key}] - Missing files: {', '.join(missing)}")
            skipped_count += 1
            continue
        
        if run_command(key):
            success_count += 1
        else:
            fail_count += 1
        time.sleep(1)
    
    print(Fore.CYAN + "=" * 60)
    print(Fore.GREEN + f"✅ Completed: {success_count} successful")
    print(Fore.RED + f"❌ Failed: {fail_count} failed")
    print(Fore.YELLOW + f"⏭️  Skipped: {skipped_count} skipped (missing files)")

def run_all_sequences():
    """Run all sequences (User + Developer)"""
    print(Fore.YELLOW + Style.BRIGHT + "\n⚠️  Running ALL sequences!")
    print(Fore.RED + "This includes HIGH RISK operations that can brick your device!")
    
    confirm = input(Fore.RED + "\nType 'YES I UNDERSTAND THE RISK' to continue: ")
    if confirm != "YES I UNDERSTAND THE RISK":
        print(Fore.RED + "Operation cancelled.")
        return
    
    # Run User sequence
    run_sequence("User (Steps 1-17)", USER_SEQUENCE)
    
    # Ask if they want to run Developer sequence
    print(Fore.YELLOW + "\nDeveloper sequence (8sgen4 escalation) is optional.")
    dev_choice = input(Fore.YELLOW + "Run Developer sequence? (y/N): ")
    if dev_choice.lower() == 'y':
        input(Fore.YELLOW + "\nPress Enter to continue to Developer sequence...")
        run_sequence("Developer (8sgen4)", DEV_SEQUENCE)

def main():
    """Main program loop"""
    clear_screen()
    
    # Check for required tools
    print(Fore.YELLOW + "Checking prerequisites...")
    
    try:
        subprocess.run(['adb', 'version'], capture_output=True, check=True)
        print(Fore.GREEN + "✅ ADB found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(Fore.RED + "❌ ADB not found in PATH. Please install Android SDK Platform Tools.")
        sys.exit(1)
    
    try:
        subprocess.run(['fastboot', '--version'], capture_output=True, check=True)
        print(Fore.GREEN + "✅ Fastboot found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(Fore.RED + "❌ Fastboot not found in PATH. Please install Android SDK Platform Tools.")
        sys.exit(1)
    
    print(Fore.GREEN + "✅ All prerequisites satisfied\n")
    time.sleep(1)
    
    # Initial file check
    print(Fore.YELLOW + "\nPerforming initial file check...")
    check_all_files()
    time.sleep(2)
    
    while True:
        clear_screen()
        print_header()
        print_legend()
        print_command_list()
        
        # Show executed commands count
        if executed_commands:
            print(Fore.GREEN + f"\n✅ Commands executed: {len(executed_commands)}")
            
            # Check if user sequence is complete
            user_done = all(k in executed_commands for k in USER_SEQUENCE)
            dev_done = all(k in executed_commands for k in DEV_SEQUENCE)
            
            if user_done:
                print(Fore.GREEN + "  ✅ User sequence complete")
            if dev_done:
                print(Fore.GREEN + "  ✅ Developer sequence complete")
        else:
            print(Fore.WHITE + "\nNo commands executed yet.")
        
        # Show file status summary
        total_files = len(REQUIRED_FILES)
        existing_files = sum(1 for f in REQUIRED_FILES if file_status_cache.get(f, {}).get('exists', False))
        if existing_files == total_files:
            print(Fore.GREEN + f"📁 All {total_files} required files present")
        else:
            print(Fore.RED + f"📁 Files: {existing_files}/{total_files} present - Run [C] to check")
        
        # Get user input
        choice = input(Fore.CYAN + "\nEnter command number or option: ").strip()
        
        if choice.upper() == 'Q':
            print(Fore.GREEN + "Exiting...")
            break
        elif choice.upper() == 'U':
            run_sequence("User (Steps 1-17)", USER_SEQUENCE)
            input(Fore.YELLOW + "\nPress Enter to continue...")
        elif choice.upper() == 'D':
            run_sequence("Developer (8sgen4)", DEV_SEQUENCE)
            input(Fore.YELLOW + "\nPress Enter to continue...")
        elif choice.upper() == 'A':
            run_all_sequences()
            input(Fore.YELLOW + "\nPress Enter to continue...")
        elif choice.upper() == 'C':
            check_all_files()
            input(Fore.YELLOW + "\nPress Enter to continue...")
        elif choice.upper() == 'S':
            key = input(Fore.YELLOW + "Enter command number to show details: ").strip()
            show_command_details(key)
            input(Fore.YELLOW + "\nPress Enter to continue...")
        elif choice in COMMANDS:
            run_command(choice)
            input(Fore.YELLOW + "\nPress Enter to continue...")
        else:
            print(Fore.RED + f"Invalid choice: {choice}")
            time.sleep(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\nInterrupted by user. Exiting...")
        sys.exit(0)