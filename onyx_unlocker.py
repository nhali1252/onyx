#!/usr/bin/env python3
"""
Onyx All Version Unlocker - QR Login + ADB Commands
Auto‑generates OTP, displays QR, waits for admin approval.
Includes "Try Again" button on expiry and on persistent errors.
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
import tkinter as tk
from tkinter import messagebox
import qrcode
from PIL import Image, ImageTk

try:
    import customtkinter as ctk
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "customtkinter"])
    import customtkinter as ctk

# ============================================================
# 🔥 UPDATE THIS URL WITH YOUR SERVER ADDRESS
# ============================================================
SERVER_URL = "https://anthropology-producer-madonna-none.trycloudflare.com"
# ============================================================

VERSION = "7.0.0"
EMBEDDED_FILES = {}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ------------------------------------------------------------
# TempFileManager (unchanged)
class TempFileManager:
    def __init__(self):
        self.temp_dir = None
        self.files_created = []
        self.original_dir = os.getcwd()
    def create_temp_dir(self):
        self.temp_dir = tempfile.mkdtemp(prefix='onyx_')
        return self.temp_dir
    def extract_files(self, embedded_files):
        if not self.temp_dir:
            self.create_temp_dir()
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
            except Exception as e:
                print(f"Failed to extract {filename}: {e}")
        os.environ['PATH'] = self.temp_dir + os.pathsep + os.environ.get('PATH', '')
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

# ------------------------------------------------------------
# OTPClient
class OTPClient:
    def __init__(self, temp_manager):
        self.server_url = SERVER_URL
        self.pc_name = self._get_pc_name()
        self.hardware_id = self._get_hardware_id()
        self.temp_manager = temp_manager
        self.verified = False
        self.waiting = False
        self.otp = None
        self.remaining_time = 0
        self.timer_running = False
        self.server_online = False
        self.duration = 0
        self.status_callback = None
        self.failed_attempts = 0  # <-- new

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
            response = requests.get(f"{self.server_url}/health", timeout=3)
            self.server_online = response.status_code == 200
            return self.server_online
        except:
            self.server_online = False
            return False

    def request_new_code(self):
        """Ask server to generate a new OTP for this client."""
        try:
            response = requests.post(
                f"{self.server_url}/generate_otp",
                json={'pc_name': self.pc_name, 'duration': 2},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    self.otp = data['otp']
                    self.duration = data.get('duration', 2)
                    self.waiting = True
                    self.verified = False
                    self.failed_attempts = 0
                    return True
            return False
        except Exception as e:
            print(f"Request error: {e}")
            return False

    def check_status(self):
        if not self.otp:
            return False, "No OTP"
        try:
            response = requests.post(
                f"{self.server_url}/check_otp",
                json={'otp': self.otp},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'verified':
                    self.verified = True
                    self.waiting = False
                    self.duration = data.get('duration', 2)
                    self.failed_attempts = 0
                    return True, data.get('message', 'Verified!')
                elif data.get('status') == 'pending':
                    self.waiting = True
                    self.duration = data.get('duration', 2)
                    self.failed_attempts = 0
                    return False, data.get('message', 'Waiting for admin...')
            return False, response.json().get('error', 'Invalid OTP')
        except requests.exceptions.Timeout:
            self.failed_attempts += 1
            return False, "Connection timeout – server not responding"
        except requests.exceptions.ConnectionError:
            self.failed_attempts += 1
            return False, "Cannot reach server – check your network"
        except Exception as e:
            self.failed_attempts += 1
            return False, f"Error: {str(e)}"

    def start_timer(self):
        self.remaining_time = self.duration * 60
        self.timer_running = True
        timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        timer_thread.start()

    def _timer_loop(self):
        while self.timer_running and self.remaining_time > 0:
            time.sleep(1)
            self.remaining_time -= 1
            if self.remaining_time <= 0:
                self.timer_running = False
                self.verified = False
                if self.status_callback:
                    self.status_callback("expired")
                break

    def get_remaining(self):
        return self.remaining_time

    def reset(self):
        self.verified = False
        self.waiting = False
        self.otp = None
        self.remaining_time = 0
        self.timer_running = False
        self.failed_attempts = 0

# ------------------------------------------------------------
# Main GUI
class OnyxApp(ctk.CTk):
    def __init__(self, temp_manager):
        super().__init__()
        self.temp_manager = temp_manager
        self.client = OTPClient(temp_manager)
        self.client.status_callback = self.on_status_update

        self.geometry("420x650")
        self.title("Onyx Unlocker")
        self.resizable(False, False)

        self.main_frame = ctk.CTkFrame(self, corner_radius=18, fg_color="#07131c",
                                       border_width=1, border_color="#0f3b4d")
        self.main_frame.pack(fill="both", expand=True, padx=14, pady=14)

        self.close_btn = ctk.CTkButton(
            self.main_frame, text="×", width=28, height=28,
            fg_color="#24313b", hover_color="#3a4a55",
            text_color="white", command=self.close_app
        )
        self.close_btn.place(x=360, y=10)

        # Two frames: QR login and command menu
        self.qr_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.menu_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")

        self.build_qr_frame()
        self.build_menu_frame()

        self.qr_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.menu_frame.pack_forget()

        self.after(500, self.request_and_show_code)
        self.protocol("WM_DELETE_WINDOW", self.close_app)

    # ---------- QR Frame ----------
    def build_qr_frame(self):
        container = ctk.CTkFrame(self.qr_frame, fg_color="transparent")
        container.pack(expand=True, fill="both")

        logo_frame = ctk.CTkFrame(container, width=70, height=70, corner_radius=35, fg_color="#0e1f2b")
        logo_frame.pack(pady=(20, 10))

        title = ctk.CTkLabel(
            container, text="ONYX UNLOCKER", font=("Arial", 26, "bold"),
            text_color="white"
        )
        title.pack(pady=(0, 5))

        subtitle = ctk.CTkLabel(
            container,
            text="Scan QR code or show the code to admin for approval.",
            font=("Arial", 13),
            text_color="#b7c7d6",
            justify="center"
        )
        subtitle.pack(pady=(0, 10))

        self.qr_label = ctk.CTkLabel(container, text="")
        self.qr_label.pack(pady=5)

        self.code_label = ctk.CTkLabel(
            container, text="------", font=("Courier", 28, "bold"),
            text_color="#64ffda"
        )
        self.code_label.pack(pady=5)

        self.timer_label = ctk.CTkLabel(
            container, text="", font=("Arial", 14),
            text_color="#f0b24d"
        )
        self.timer_label.pack(pady=5)

        self.status_label = ctk.CTkLabel(
            container, text="Requesting code...", font=("Arial", 12),
            text_color="#b7c7d6"
        )
        self.status_label.pack(pady=10)

        # Try Again button (hidden initially)
        self.try_again_btn = ctk.CTkButton(
            container, text="🔄 Try Again",
            command=self.request_and_show_code,
            width=120, height=35,
            fg_color="#1f3a4b", hover_color="#2a4a5a"
        )
        self.try_again_btn.pack(pady=5)
        self.try_again_btn.pack_forget()

        footer = ctk.CTkLabel(
            container,
            text="Contact: @nisa_jan  |  Credit: littlenine ennae",
            font=("Arial", 10),
            text_color="#4a6a7a"
        )
        footer.pack(pady=(10, 5))

        ctk.CTkFrame(container, fg_color="transparent").pack(expand=True)

    def request_and_show_code(self):
        self.try_again_btn.pack_forget()
        if not self.client.check_server():
            self.status_label.configure(text="❌ Server offline. Retrying...", text_color="#ff6b6b")
            self.after(3000, self.request_and_show_code)
            return

        self.status_label.configure(text="Generating code...", text_color="#f0b24d")
        if self.client.request_new_code():
            self.code_label.configure(text=self.client.otp)
            self.client.start_timer()
            self.update_timer()
            qr_img = self.generate_qr(self.client.otp)
            self.qr_label.configure(image=qr_img, text="")
            self.qr_label.image = qr_img
            self.status_label.configure(text="⏳ Waiting for admin approval...", text_color="#f0b24d")
            self.client.failed_attempts = 0
            self.poll_status()
        else:
            self.status_label.configure(text="❌ Failed to get code. Retrying...", text_color="#ff6b6b")
            self.after(5000, self.request_and_show_code)

    def generate_qr(self, data):
        qr = qrcode.QRCode(version=1, box_size=6, border=2)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img = img.resize((160, 160), Image.Resampling.LANCZOS)
        return ctk.CTkImage(light_image=img, dark_image=img, size=(160, 160))

    def update_timer(self):
        if not self.client.timer_running:
            return
        remaining = self.client.get_remaining()
        if remaining <= 0:
            self.timer_label.configure(text="⏰ Expired", text_color="#ff6b6b")
            self.status_label.configure(text="Code expired. Click 'Try Again' for a new code.", text_color="#ff6b6b")
            self.try_again_btn.pack(pady=5)
            return
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        self.timer_label.configure(text=f"⏱️ {mins:02d}:{secs:02d}", text_color="#f0b24d")
        self.after(1000, self.update_timer)

    def poll_status(self):
        if self.client.verified:
            self.switch_to_menu()
            return

        # If the timer expired, stop polling (the timer will show the button)
        if not self.client.timer_running or self.client.get_remaining() <= 0:
            return

        success, msg = self.client.check_status()
        if success:
            self.status_label.configure(text="✅ Verified! Access granted.", text_color="#64ffda")
            self.client.start_timer()
            self.switch_to_menu()
        elif self.client.waiting:
            self.status_label.configure(text="⏳ Waiting for admin...", text_color="#f0b24d")
            self.client.failed_attempts = 0  # reset on successful pending response
            self.after(2000, self.poll_status)
        else:
            # Error or timeout
            if "already used" in msg.lower() or "invalid" in msg.lower():
                self.status_label.configure(text=f"❌ {msg}", text_color="#ff6b6b")
                self.try_again_btn.pack(pady=5)
            elif self.client.failed_attempts >= 3:
                self.status_label.configure(text="❌ Too many errors. Click 'Try Again'.", text_color="#ff6b6b")
                self.try_again_btn.pack(pady=5)
            else:
                self.status_label.configure(text=f"❌ {msg} (retry {self.client.failed_attempts}/3)", text_color="#ff6b6b")
                self.after(3000, self.poll_status)  # longer delay on errors

    def switch_to_menu(self):
        self.qr_frame.pack_forget()
        self.menu_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.menu_status_label.configure(text="Status: ✅ Verified", text_color="#64ffda")

    # ---------- Main Menu (unchanged) ----------
    def build_menu_frame(self):
        title = ctk.CTkLabel(
            self.menu_frame, text="ONYX UNLOCKER", font=("Arial", 26, "bold"),
            text_color="white"
        )
        title.pack(pady=(20, 5))

        pc_label = ctk.CTkLabel(
            self.menu_frame, text=f"PC: {self.client.pc_name}",
            font=("Arial", 12), text_color="#b7c7d6"
        )
        pc_label.pack(pady=(0, 5))

        self.menu_status_label = ctk.CTkLabel(
            self.menu_frame, text="Status: ✅ Verified",
            font=("Arial", 12), text_color="#64ffda"
        )
        self.menu_status_label.pack(pady=(0, 10))

        buttons_frame = ctk.CTkScrollableFrame(self.menu_frame, fg_color="transparent")
        buttons_frame.pack(fill="both", expand=True, padx=10, pady=5)

        commands = [
            ("1", "Push preload.so"),
            ("2", "Set preload.so permissions"),
            ("3", "LD_PRELOAD escalation"),
            ("4", "Push abl.elf"),
            ("5", "Flash abl_a (DANGEROUS!)", "red"),
            ("6", "Flash abl_b (DANGEROUS!)", "red"),
            ("7", "Reboot to bootloader"),
            ("8", "Fastboot devices"),
            ("9", "Erase FRP (DANGEROUS!)", "red"),
            ("10", "Flash onyx_gpt_both4.bin (DANGEROUS!)", "red"),
            ("11", "Boot bonito.img"),
            ("12", "Flash gpt_both4.bin (DANGEROUS!)", "red"),
            ("13", "Get device info"),
            ("14", "List ADB devices"),
        ]

        for idx, (cmd_num, desc, *color_info) in enumerate(commands):
            fg_color = "#1f3a4b"
            hover_color = "#2a4a5a"
            if color_info and color_info[0] == "red":
                fg_color = "#5c2a2a"
                hover_color = "#7a3a3a"
            btn = ctk.CTkButton(
                buttons_frame, text=f"{cmd_num} - {desc}",
                fg_color=fg_color, hover_color=hover_color,
                text_color="white", anchor="w", height=32,
                command=lambda n=cmd_num: self.run_command(n)
            )
            btn.grid(row=idx, column=0, sticky="ew", pady=2, padx=5)
        buttons_frame.grid_columnconfigure(0, weight=1)

        extra_frame = ctk.CTkFrame(self.menu_frame, fg_color="transparent")
        extra_frame.pack(pady=10)

        btn_quit = ctk.CTkButton(extra_frame, text="Quit", width=80,
                                 fg_color="#4a2a2a", hover_color="#6a3a3a",
                                 command=self.close_app)
        btn_quit.pack(side="left", padx=5)

        footer = ctk.CTkLabel(
            self.menu_frame,
            text="Contact: @nisa_jan  |  Credit: littlenine ennae",
            font=("Arial", 10),
            text_color="#4a6a7a"
        )
        footer.pack(pady=(5, 10))

    # ---------- Command execution ----------
    def run_command(self, cmd_num):
        commands = {
            '1': f'adb push preload.so /data/local/tmp/preload.so',
            '2': 'adb shell chmod 755 /data/local/tmp/preload.so',
            '3': 'adb shell "LD_PRELOAD=/data/local/tmp/preload.so \'id\'"',
            '4': f'adb push abl.elf /data/local/tmp/abl',
            '5': 'adb shell "su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_a\'"',
            '6': 'adb shell "su -c \'dd if=/data/local/tmp/abl of=/dev/block/by-name/abl_b\'"',
            '7': 'adb reboot bootloader',
            '8': 'fastboot devices',
            '9': 'fastboot erase frp',
            '10': f'fastboot flash partition:4 onyx_gpt_both4.bin',
            '11': f'fastboot boot bonito.img',
            '12': f'fastboot flash partition:4 gpt_both4.bin',
            '13': 'fastboot oem device-info',
            '14': 'adb devices',
        }
        if cmd_num not in commands:
            messagebox.showerror("Error", "Invalid command.")
            return
        cmd = commands[cmd_num]
        dangerous = ['5','6','9','10','12']
        if cmd_num in dangerous:
            if not messagebox.askyesno("Dangerous Operation", f"Command {cmd_num} is DANGEROUS. Continue?"):
                return

        output_window = ctk.CTkToplevel(self)
        output_window.title("Command Output")
        output_window.geometry("600x400")
        output_window.resizable(True, True)
        output_window.transient(self)
        output_window.grab_set()

        text_area = ctk.CTkTextbox(output_window, wrap="word", fg_color="#1a1a2e", text_color="white")
        text_area.pack(fill="both", expand=True, padx=10, pady=10)

        text_area.insert("0.0", f"Executing: {cmd}\n\n")
        text_area.see("end")

        close_btn = ctk.CTkButton(output_window, text="Close", command=output_window.destroy)
        close_btn.pack(pady=10)

        def run():
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                                        cwd=self.temp_manager.temp_dir)
                output = result.stdout + result.stderr
                text_area.insert("end", output)
                text_area.see("end")
                if result.returncode == 0:
                    text_area.insert("end", f"\n\n✅ Command completed successfully (exit code: {result.returncode})")
                else:
                    text_area.insert("end", f"\n\n❌ Command failed (exit code: {result.returncode})")
            except Exception as e:
                text_area.insert("end", f"\n\n❌ Error: {str(e)}")
            text_area.see("end")

        threading.Thread(target=run, daemon=True).start()

    def on_status_update(self, status):
        if status == "expired":
            messagebox.showwarning("Session Expired", "Your session has expired.\nClick 'Try Again' for a new code.")

    def close_app(self):
        self.temp_manager.cleanup()
        self.destroy()

# ------------------------------------------------------------
# Main entry point
def main():
    temp_manager = TempFileManager()
    temp_manager.create_temp_dir()

    if EMBEDDED_FILES:
        temp_manager.extract_files(EMBEDDED_FILES)
    else:
        print("No embedded files found! This EXE was not built correctly.")
        input("Press Enter to exit...")
        return

    app = OnyxApp(temp_manager)
    app.mainloop()

if __name__ == "__main__":
    main()