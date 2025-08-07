import socket
import threading
import paramiko
import sys
import os
import logging
import time
from datetime import datetime
import signal

import requests

# --- CONFIGURATION ---
HOST = '0.0.0.0'
PORT = 2222
LOGFILE = 'honeypot.log'
HOST_KEY_FILE = 'server_rsa.key'

# --- VALID USERS (SUPPORT MULTIPLE USERS NOW!) ---
VALID_USERS = {
    'admin': '123456',     # Add more users here if needed
    'root': 'toor'
}
def get_geolocation(ip):
    try:
        response = requests.get(f"http://ipinfo.io/{ip}/json", timeout=5)
        if response.status_code == 200:
            data = response.json()
            country = data.get("country", "Unknown")
            region = data.get("region", "Unknown")
            city = data.get("city", "Unknown")
            isp = data.get("org", "Unknown")
            location_info = f"{city}, {region}, {country} | ISP: {isp}"

            # Log the geolocation info
            log_message = f"[GEOLOCATION] {ip} - {location_info}"
            logging.info(log_message)
            print(log_message)

            return location_info
    except Exception as e:
        error_message = f"[ERROR] Geolocation lookup failed for {ip}: {str(e)}"
        logging.error(error_message)
        print(error_message)

    return "Geolocation unavailable"
# --- SETUP LOGGING ---
logging.basicConfig(
    filename=LOGFILE,
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)

# --- GENERATE OR LOAD HOST KEY ---
if not os.path.exists(HOST_KEY_FILE):
    print(f"[+] Generating new host key: {HOST_KEY_FILE}")
    host_key = paramiko.RSAKey.generate(2048)
    host_key.write_private_key_file(HOST_KEY_FILE)
else:
    print(f"[+] Loading host key from: {HOST_KEY_FILE}")
    host_key = paramiko.RSAKey(filename=HOST_KEY_FILE)

# --- CUSTOM SSH SERVER CLASS ---
import threading

class SSHServer(paramiko.ServerInterface):
    def __init__(self):
        self.event = threading.Event()
        self.username = None
        self.client_ip = None  # Optional: for logging or IP-specific actions

        # 👇 Define valid users and passwords
        self.valid_users = {
            "admin": "admin123",
            "user1": "password1",
            "test": "testpass"
        }

    def check_auth_password(self, username, password):
        self.username = username
        print(f"[AUTH] Login attempt with username: {username} and password: {password}")
        logging.info(f"Login attempt with username: {username} and password: {password}")

        # 👇 Check if username and password match
        if username in self.valid_users and self.valid_users[username] == password:
            return paramiko.AUTH_SUCCESSFUL
        else:
            return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        print(f"[PTY] PTY request: term={term}, size={width}x{height}")
        return True  # Approves the PTY request

    def check_channel_shell_request(self, channel):
        print("[SHELL] Shell request granted.")
        self.event.set()  # Notify that the shell was requested
        return True  # Approves the shell request

# --- HANDLE A SINGLE CONNECTION ---
def handle_connection(client, addr):
    import sys
    import logging
    import paramiko
    import traceback

    chan = None
    transport = None
    server = None
    client_ip = addr[0]
    
    current_directory = "/home"

    try:
        print(f"[+] Connection from {client_ip}:{addr[1]}")
        logging.info(f"Connection from {client_ip}:{addr[1]}")
        
        geo_info = get_geolocation(client_ip)
        print(f"[!] Attacker Info: {geo_info}")
        logging.info(f"Attacker Geolocation: {geo_info}")


        transport = paramiko.Transport(client)
        transport.add_server_key(host_key)

        server = SSHServer()
        server.client_ip = client_ip

        try:
            
            transport.start_server(server=server)
        except paramiko.SSHException:
            print("[ERROR] SSH negotiation failed.")
            logging.error("SSH negotiation failed.")
            return

        chan = transport.accept(20)
        if chan is None:
            print("[ERROR] No channel opened.")
            logging.error("No channel opened.")
            return

        server.event.wait(10)
        if not server.event.is_set():
            print("[ERROR] No shell request made by the client.")
            logging.error("No shell request made by the client.")
            return

        username = server.username or "unknown"
        prompt = f"{username}@honeypot:{current_directory}$ "
        chan.send(f"Welcome to the honeypot!\r\n")
        chan.send(prompt)

        directories = {
            '/home': ['Documents', 'Downloads', 'Music', 'Pictures', 'Videos', 'Projects', 'Work'],
            '/home/Documents': ['notes'],
            '/home/Documents/notes': [],
            '/home/Downloads': [],
            '/home/Music': ['Rock', 'Jazz', 'Pop'],
            '/home/Music/Rock': [],
            '/home/Music/Jazz': [],
            '/home/Music/Pop': [],
            '/home/Pictures': ['Vacation', 'Wallpapers'],
            '/home/Pictures/Vacation': [],
            '/home/Pictures/Wallpapers': [],
            '/home/Videos': [],
            '/home/Projects': ['PythonApp', 'WebApp'],
            '/home/Projects/PythonApp': [],
            '/home/Projects/WebApp': [],
            '/home/Work': []
        }

        files = {
            '/home': [],
            '/home/Documents': ['mail.txt', 'college.pdf', 'resume.docx', 'budget.xlsx'],
            '/home/Documents/notes': ['todo.txt', 'ideas.md'],
            '/home/Downloads': ['setup.exe', 'sample.zip', 'ebook.pdf'],
            '/home/Music': [],
            '/home/Music/Rock': ['song1.mp3', 'song2.mp3'],
            '/home/Music/Jazz': ['smooth.mp3'],
            '/home/Music/Pop': ['pop_hit.mp3'],
            '/home/Pictures': [],
            '/home/Pictures/Vacation': ['beach.png', 'mountains.jpg'],
            '/home/Pictures/Wallpapers': ['abstract.png', 'cityscape.jpg'],
            '/home/Videos': ['movie.mp4', 'tutorial.avi'],
            '/home/Projects': [],
            '/home/Projects/PythonApp': ['main.py', 'requirements.txt'],
            '/home/Projects/WebApp': ['index.html', 'style.css', 'app.js'],
            '/home/Work': ['meeting_notes.docx', 'presentation.pptx']
        }

        command_history = []

        while True:
            command_buffer = []
            cursor_pos = 0
            chan.send("")  # Wake up the client

            while True:
                data = chan.recv(3)
                if not data:
                    raise Exception("Client disconnected")

                try:
                    char = data.decode('utf-8')
                except UnicodeDecodeError:
                    continue

                if char.startswith('\x1b'):
                    if char == '\x1b[D':  # Left Arrow
                        if cursor_pos > 0:
                            cursor_pos -= 1
                            chan.send('\x1b[D')
                    elif char == '\x1b[C':  # Right Arrow
                        if cursor_pos < len(command_buffer):
                            cursor_pos += 1
                            chan.send('\x1b[C')
                    continue

                if char in ['\r', '\n']:
                    chan.send('\r\n')
                    break

                elif char in ['\x7f', '\b']:  # Backspace
                    if cursor_pos > 0:
                        cursor_pos -= 1
                        command_buffer.pop(cursor_pos)
                        chan.send(f"\r{prompt}{''.join(command_buffer)} ")
                        chan.send('\x1b[{}D'.format(len(command_buffer) - cursor_pos))
                    continue

                if char.isprintable():
                    command_buffer.insert(cursor_pos, char)
                    cursor_pos += 1

                    # Send updated line
                    chan.send(f"\r{prompt}{''.join(command_buffer)}")

                    # Only move the cursor back if we are not at the end of the buffer
                    if cursor_pos < len(command_buffer):
                        chan.send('\x1b[{}D'.format(len(command_buffer) - cursor_pos))

            command = ''.join(command_buffer).strip()
            if not command:
                chan.send(prompt)
                continue

            log_msg = f"[COMMAND] {client_ip} ran: {command}"
            print(log_msg)
            logging.info(log_msg)

            if not command_history or (command != command_history[-1]):
                command_history.append(command)

            response = ""

            # --- Commands Implementation ---
            if command in ('exit', 'logout'):
                chan.send("logout\r\n")
                logging.info(f"{client_ip} disconnected (logout).")
                break

            elif command == 'ls':
                files_list = directories.get(current_directory, []) + files.get(current_directory, [])
                response = "  ".join(files_list)

            elif command == 'pwd':
                response = current_directory

            elif command == 'whoami':
                response = username

            elif command == 'uname -a':
                response = "Linux honeypot 5.15.0-1051-azure #1 SMP Fri Jan 13 x86_64 GNU/Linux"

            elif command == 'uptime':
                response = "15:22:46 up 5 days,  4:32,  1 user,  load average: 0.00, 0.01, 0.05"

            elif command == 'help':
                response = "Available commands: ls, pwd, whoami, uname -a, uptime, cd, mkdir, rm, rmdir, logout, exit"

            elif command.startswith('cd '):
                target_dir = command.split(' ', 1)[1].strip()

                if target_dir == '..':
                    if current_directory != '/home':
                        current_directory = '/'.join(current_directory.rstrip('/').split('/')[:-1]) or '/home'
                elif target_dir.startswith('/'):
                    potential_path = target_dir
                    if potential_path in directories:
                        current_directory = potential_path
                    else:
                        response = f"bash: cd: {target_dir}: No such file or directory"
                else:
                    potential_path = f"{current_directory}/{target_dir}"
                    if potential_path in directories:
                        current_directory = potential_path
                    else:
                        response = f"bash: cd: {target_dir}: No such file or directory"

                prompt = f"{username}@honeypot:{current_directory}$ "

            elif command.startswith('mkdir '):
                new_dir = command.split(' ', 1)[1].strip()
                if new_dir:
                    new_path = f"{current_directory}/{new_dir}"
                    if new_path not in directories:
                        directories[new_path] = []
                        files[new_path] = []
                        directories[current_directory].append(new_dir)
                    else:
                        response = f"mkdir: cannot create directory ‘{new_dir}’: File exists"
                else:
                    response = "mkdir: missing operand"

            elif command.startswith('rmdir '):
                target_dir = command.split(' ', 1)[1].strip()
                full_path = f"{current_directory}/{target_dir}"

                if full_path in directories and not directories[full_path] and not files[full_path]:
                    directories.pop(full_path)
                    files.pop(full_path)
                    directories[current_directory].remove(target_dir)
                else:
                    response = f"rmdir: failed to remove '{target_dir}': Directory not empty or does not exist"

            elif command.startswith('rm '):
                target_file = command.split(' ', 1)[1].strip()
                if target_file in files.get(current_directory, []):
                    files[current_directory].remove(target_file)
                else:
                    response = f"rm: cannot remove '{target_file}': No such file"

            else:
                response = f"bash: {command}: command not found"

            chan.send(response + "\r\n")
            chan.send(prompt)

    except Exception as e:
        logging.error(f"Exception in handle_connection: {e}")
        traceback.print_exc()
    finally:
        if chan:
            chan.close()
        if transport:
            transport.close()
        print(f"[-] Connection from {client_ip}:{addr[1]} closed.")
        logging.info(f"Connection from {client_ip}:{addr[1]} closed.")


# --- MAIN SERVER LOOP ---
def start_server():
    global server_socket
    try:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen(100)

        print(f"[+] SSH Honeypot listening on {HOST}:{PORT}")
        logging.info(f"SSH Honeypot started on {HOST}:{PORT}")

        # Handle Ctrl+C gracefully
        def signal_handler(sig, frame):
            print("\n[!] Shutting down honeypot...")
            logging.info("Honeypot shutdown initiated.")
            server_socket.close()
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)

        while True:
            try:
                client, addr = server_socket.accept()
                threading.Thread(target=handle_connection, args=(client, addr)).start()
            except Exception as e:
                print(f"[ERROR] Exception in main loop: {e}")
                logging.error(f"Exception in main loop: {e}")

    except Exception as e:
        print(f"[FATAL] Could not start server: {e}")
        logging.error(f"Could not start server: {e}")
    finally:
        if server_socket:
            server_socket.close()

# --- CLEANUP FUNCTION ---
def cleanup():
    print("[INFO] Cleaning up server resources...")
    try:
        if server_socket:
            server_socket.close()
            print("[INFO] Server socket closed.")
    except Exception as e:
        print(f"[ERROR] Error closing server socket: {str(e)}")

    logging.info("Server shutdown complete.")
    print("[+] Server shutdown complete.")

# --- SIGNAL HANDLER FOR CTRL+C ---
def signal_handler(sig, frame):
    print("\n[INFO] Ctrl+C detected! Shutting down server...")
    cleanup()
    sys.exit(0)

# --- ENTRY POINT ---
if __name__ == '__main__':
    signal.signal(signal.SIGINT, signal_handler)
    start_server()
