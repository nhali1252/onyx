#!/usr/bin/env python3
"""
Obfuscation tool to protect your script
Run this to generate a protected version
"""

import os
import sys
import base64
import zlib
import random
import string
import subprocess
from pathlib import Path

class ScriptObfuscator:
    def __init__(self):
        self.output_dir = "protected"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_obfuscation_key(self):
        """Generate random obfuscation key"""
        return ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    
    def obfuscate_code(self, source_code):
        """Basic code obfuscation"""
        # Remove comments
        import re
        source_code = re.sub(r'#.*$', '', source_code, flags=re.MULTILINE)
        
        # Remove docstrings (simplified)
        source_code = re.sub(r'""".*?"""', '', source_code, flags=re.DOTALL)
        source_code = re.sub(r"'''.*?'''", '', source_code, flags=re.DOTALL)
        
        # Encode in base64
        encoded = base64.b64encode(source_code.encode()).decode()
        
        # Create wrapper that decodes and executes
        wrapper = f'''
import base64, zlib, marshal, types
exec(marshal.loads(zlib.decompress(base64.b64decode('''{self._compress_code(source_code)}'''))))
'''
        return wrapper
    
    def _compress_code(self, source_code):
        """Compress and encode code"""
        import marshal
        code_obj = compile(source_code, '<string>', 'exec')
        marshalled = marshal.dumps(code_obj)
        compressed = zlib.compress(marshalled, 9)
        return base64.b64encode(compressed).decode()
    
    def create_bootstrapper(self, license_server_script):
        """Create a bootstrapper that downloads encrypted code"""
        bootstrap = f'''
#!/usr/bin/env python3
import sys, os, base64, zlib, marshal, urllib.request, hashlib, json, subprocess, platform

# Configuration
SERVER_URL = "{license_server_script}"
VERSION_CHECK = True

def get_hardware_id():
    """Get hardware ID for licensing"""
    try:
        import uuid
        import hashlib
        # Combine various identifiers
        identifiers = []
        
        # MAC address
        try:
            mac = hex(uuid.getnode())
            identifiers.append(mac)
        except: pass
        
        # Platform specific
        if platform.system() == 'Linux':
            try:
                with open('/etc/machine-id', 'r') as f:
                    identifiers.append(f.read().strip())
            except: pass
        elif platform.system() == 'Windows':
            try:
                import wmi
                c = wmi.WMI()
                for item in c.Win32_ComputerSystemProduct():
                    identifiers.append(item.UUID)
            except: pass
        
        if not identifiers:
            identifiers.append(str(uuid.getnode()))
        
        combined = '|'.join(identifiers)
        return hashlib.sha256(combined.encode()).hexdigest()
    except:
        return hashlib.md5(str(uuid.getnode()).encode()).hexdigest()

def download_and_execute():
    """Download encrypted code from server"""
    try:
        import urllib.request
        import json
        
        hardware_id = get_hardware_id()
        
        # Request the encrypted code
        req = urllib.request.Request(
            f"{SERVER_URL}/get_code",
            json.dumps({{"hardware_id": hardware_id}}).encode(),
            headers={{'Content-Type': 'application/json'}}
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            
            if not data.get('authorized', False):
                print("❌ Not authorized to run this software")
                print(f"  Hardware ID: {{hardware_id}}")
                return False
            
            # Decrypt and execute
            encrypted_code = data.get('code', '')
            if encrypted_code:
                # Decrypt (simplified - use proper crypto in production)
                import base64, zlib, marshal
                code = zlib.decompress(base64.b64decode(encrypted_code))
                exec(marshal.loads(code))
                return True
            else:
                print("❌ No code received")
                return False
                
    except Exception as e:
        print(f"❌ Error: {{e}}")
        # Try offline mode
        return run_offline()

def run_offline():
    """Run offline version if available"""
    try:
        import hashlib, json, os
        
        offline_file = os.path.join(os.path.dirname(__file__), '.offline_code')
        if os.path.exists(offline_file):
            with open(offline_file, 'r') as f:
                data = json.load(f)
            
            # Verify signature (simplified)
            if data.get('version') == '1.0.0':
                import base64, zlib, marshal
                code = zlib.decompress(base64.b64decode(data['code']))
                exec(marshal.loads(code))
                return True
    except:
        pass
    
    print("❌ No valid offline code found")
    return False

if __name__ == "__main__":
    if not download_and_execute():
        sys.exit(1)
'''
        return bootstrap
    
    def create_protected_version(self, source_file, server_url):
        """Create protected version of the script"""
        with open(source_file, 'r') as f:
            source_code = f.read()
        
        # Obfuscate the code
        obfuscated = self.obfuscate_code(source_code)
        
        # Save the obfuscated version
        output_file = os.path.join(self.output_dir, 'protected_core.py')
        with open(output_file, 'w') as f:
            f.write(obfuscated)
        
        # Create bootstrapper
        bootstrapper = self.create_bootstrapper(server_url)
        bootstrap_file = os.path.join(self.output_dir, 'adb_commander.py')
        with open(bootstrap_file, 'w') as f:
            f.write(bootstrapper)
        
        # Make executable
        if platform.system() != 'Windows':
            os.chmod(bootstrap_file, 0o755)
        
        print(f"✅ Protected version created in {self.output_dir}/")
        print(f"   - {output_file} (obfuscated core)")
        print(f"   - {bootstrap_file} (bootstrapper)")
        return bootstrap_file

if __name__ == "__main__":
    obfuscator = ScriptObfuscator()
    
    # Get the source file
    source = "adb_commands_protected.py"
    server = "http://your-server.com:5000"
    
    if len(sys.argv) > 1:
        source = sys.argv[1]
    if len(sys.argv) > 2:
        server = sys.argv[2]
    
    if not os.path.exists(source):
        print(f"❌ Source file not found: {source}")
        sys.exit(1)
    
    print(f"🔒 Obfuscating: {source}")
    print(f"🔗 Server URL: {server}")
    
    obfuscator.create_protected_version(source, server)
    
    print("\n📁 File structure:")
    print("  adb_commander.py    - Main executable (bootstrapper)")
    print("  protected_core.py   - Obfuscated core (encrypted)")
    print("  .