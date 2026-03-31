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

# --- LOAD ENVIRONMENT VARIABLES ---
from pathlib import Path

def load_env():
    """Load environment variables from .env file"""
    env_path = Path('.env')
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

# Load environment variables
load_env()

# --- CONFIGURATION ---
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', '2222'))
LOGFILE = os.getenv('LOGFILE', 'honeypot.log')
HOST_KEY_FILE = os.getenv('HOST_KEY_FILE', 'server_rsa.key')

# VirusTotal API Configuration
# Get your free API key from: https://www.virustotal.com/gui/join-us
VIRUSTOTAL_API_KEY = os.getenv('VIRUSTOTAL_API_KEY', 'YOUR_VT_API_KEY_HERE')
VIRUSTOTAL_ENABLED = os.getenv('VIRUSTOTAL_ENABLED', 'True').lower() in ('true', '1', 'yes')

# --- VALID USERS (SUPPORT MULTIPLE USERS NOW!) ---

def get_virustotal_info(ip):
    """Check IP reputation against VirusTotal database"""
    if not VIRUSTOTAL_ENABLED or VIRUSTOTAL_API_KEY == "YOUR_VT_API_KEY_HERE":
        return "VirusTotal lookup disabled (no API key)"
    
    try:
        headers = {
            "x-apikey": VIRUSTOTAL_API_KEY
        }
        
        # VirusTotal IP lookup endpoint
        url = f"https://www.virustotal.com/api/v3/ip_addresses/{ip}"
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            attributes = data.get("data", {}).get("attributes", {})
            
            # Extract key information
            country = attributes.get("country", "Unknown")
            asn = attributes.get("asn", "Unknown")
            as_owner = attributes.get("as_owner", "Unknown")
            
            # Get malicious/suspicious stats
            stats = attributes.get("last_analysis_stats", {})
            malicious = stats.get("malicious", 0)
            suspicious = stats.get("suspicious", 0)
            harmless = stats.get("harmless", 0)
            undetected = stats.get("undetected", 0)
            
            # Determine threat level
            total_detections = malicious + suspicious
            if malicious > 0:
                threat_level = "[HIGH THREAT]"
            elif suspicious > 0:
                threat_level = "[SUSPICIOUS]"
            elif harmless > 0:
                threat_level = "[CLEAN]"
            else:
                threat_level = "[UNKNOWN]"
            
            vt_info = f"{threat_level} | Malicious: {malicious}, Suspicious: {suspicious} | ASN: {asn} ({as_owner}) | Country: {country}"
            
            # Log VirusTotal results
            log_message = f"[VIRUSTOTAL] {ip} - {vt_info}"
            logging.info(log_message)
            print(log_message)
            
            # Log detailed stats if it's a threat
            if total_detections > 0:
                threat_msg = f"[THREAT_DETECTED] {ip} flagged by {total_detections} security vendors on VirusTotal"
                logging.warning(threat_msg)
                print(f"\033[91m{threat_msg}\033[0m")  # Red text for threats
            
            return vt_info
            
        elif response.status_code == 404:
            return "IP not found in VirusTotal database"
        elif response.status_code == 429:
            return "VirusTotal rate limit exceeded"
        else:
            return f"VirusTotal API error: {response.status_code}"
            
    except Exception as e:
        error_message = f"[ERROR] VirusTotal lookup failed for {ip}: {str(e)}"
        logging.error(error_message)
        print(error_message)
        return "VirusTotal lookup failed"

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

def sanitize_unicode(text):
    """Remove or replace Unicode characters that cause encoding issues"""
    if text is None:
        return "None"
    # Replace common Unicode characters with ASCII equivalents
    replacements = {
        '🔴': '[HIGH]',
        '🟡': '[MEDIUM]', 
        '🟢': '[LOW]',
        '⚪': '[UNKNOWN]',
        '🎯': '[TARGET]',
        '🚨': '[ALERT]'
    }
    
    result = str(text)
    for unicode_char, replacement in replacements.items():
        result = result.replace(unicode_char, replacement)
    
    # Remove any remaining non-ASCII characters
    result = result.encode('ascii', errors='ignore').decode('ascii')
    return result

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
        
        # Get geolocation information
        geo_info = get_geolocation(client_ip)
        print(f"[!] Attacker Location: {geo_info}")
        logging.info(f"Attacker Geolocation: {geo_info}")
        
        # Get VirusTotal threat intelligence
        vt_info = get_virustotal_info(client_ip)
        print(f"[!] Threat Intelligence: {vt_info}")
        logging.info(f"VirusTotal Analysis: {vt_info}")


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

        # Fake file contents for cat command
        fake_contents = {
            'mail.txt': 'From: boss@company.com\nSubject: Urgent - Server Access\nPlease update the server passwords ASAP.\n\nJohn,\nWe need to change all admin passwords by end of week.\nCurrent temp password is: temp123\n\nRegards,\nIT Security Team',
            'resume.docx': 'John Doe\nSenior System Administrator\nExperience: 10 years\nSkills: Linux, Windows, Network Security\nEmail: john.doe@company.com\nPhone: (555) 123-4567',
            'todo.txt': '1. Update firewall rules\n2. Backup database to /backup/db_backup.sql\n3. Change admin passwords\n4. Review security logs\n5. Install security patches\n6. Update SSH keys',
            'ideas.md': '# Project Ideas\n\n## Security Improvements\n- Implement 2FA\n- Update password policy\n- Regular security audits\n\n## Infrastructure\n- Migrate to cloud\n- Setup monitoring\n- Automate backups',
            'main.py': '#!/usr/bin/env python3\nimport os\nimport sys\n\n# Database connection\nDB_PASSWORD = "secret123"\nAPI_KEY = "sk-1234567890abcdef"\n\ndef main():\n    print("Application started")\n    # Connect to database\n    connect_db()\n\nif __name__ == "__main__":\n    main()',
            'requirements.txt': 'flask==2.0.1\nrequests==2.25.1\npsycopg2==2.8.6\npandas==1.3.0\nnumpy==1.21.0',
            'index.html': '<!DOCTYPE html>\n<html>\n<head>\n    <title>Admin Panel</title>\n</head>\n<body>\n    <h1>Server Administration</h1>\n    <p>Welcome to the admin panel</p>\n    <!-- TODO: Add authentication -->\n</body>\n</html>',
            'style.css': 'body {\n    font-family: Arial, sans-serif;\n    background-color: #f0f0f0;\n}\n\n.admin-panel {\n    background: white;\n    padding: 20px;\n    border-radius: 5px;\n}',
            'app.js': 'const API_ENDPOINT = "https://api.company.com";\nconst SECRET_TOKEN = "abc123def456";\n\nfunction login(username, password) {\n    // Authentication logic\n    console.log("Login attempt:", username);\n}',
            'meeting_notes.docx': 'Meeting Notes - IT Security Review\nDate: 2024-01-15\n\nAttendees: John, Sarah, Mike\n\nAction Items:\n1. Review server access logs\n2. Update firewall rules\n3. Implement new backup strategy\n4. Schedule penetration testing\n\nNext meeting: 2024-01-22',
            'presentation.pptx': 'IT Infrastructure Overview\n\nSlide 1: Current Systems\n- Web servers: 5 instances\n- Database servers: 2 instances\n- Backup systems: Daily automated\n\nSlide 2: Security Measures\n- Firewall: pfSense\n- Monitoring: Nagios\n- Backup: rsync + encryption',
            'college.pdf': 'Computer Science Degree\nUniversity of Technology\nGraduated: 2015\nGPA: 3.8/4.0\n\nRelevant Coursework:\n- Network Security\n- Database Systems\n- Software Engineering\n- Cryptography',
            'budget.xlsx': 'IT Budget 2024\n\nHardware: $50,000\nSoftware Licenses: $25,000\nCloud Services: $30,000\nSecurity Tools: $15,000\nTraining: $10,000\n\nTotal: $130,000',
            'setup.exe': '[Binary file - Windows installer]\nSize: 45.2 MB\nVersion: 2.1.4\nDescription: System administration tools',
            'sample.zip': '[Archive file]\nContains:\n- config.ini\n- backup_script.sh\n- user_list.txt\nSize: 2.3 MB',
            'ebook.pdf': 'Advanced Linux Administration\nAuthor: Tech Publications\nPages: 450\n\nTable of Contents:\n1. System Configuration\n2. Network Management\n3. Security Hardening\n4. Performance Tuning'
        }

        # Session logging
        session_log = f"session_{client_ip}_{int(time.time())}.log"
        with open(session_log, 'w') as f:
            f.write(f"Session started: {datetime.now()}\n")
            f.write(f"Client: {client_ip}\n")
            f.write(f"Geolocation: {sanitize_unicode(geo_info)}\n")
            f.write(f"VirusTotal: {sanitize_unicode(vt_info)}\n\n")

        command_history = []

        while True:
            command_buffer = []
            cursor_pos = 0
            # Don't send empty string, it might cause issues
            # chan.send("")  # Wake up the client

            while True:
                data = chan.recv(1)  # Receive 1 byte at a time instead of 3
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
                response = "Available commands: ls, pwd, whoami, uname -a, uptime, cd, mkdir, rm, rmdir, cat, ifconfig, netstat, ps, su, wget, curl, id, history, env, sudo, crontab, logout, exit"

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

            # --- New Enhanced Commands ---
            elif command.startswith('cat '):
                filename = command.split(' ', 1)[1].strip()
                if filename in files.get(current_directory, []):
                    response = fake_contents.get(filename, f"Binary file {filename} (content not shown)")
                else:
                    response = f"cat: {filename}: No such file or directory"

            elif command == 'ifconfig' or command == 'ip addr':
                response = """eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500
        inet 192.168.1.100  netmask 255.255.255.0  broadcast 192.168.1.255
        inet6 fe80::a00:27ff:fe4e:66a1  prefixlen 64  scopeid 0x20<link>
        ether 08:00:27:4e:66:a1  txqueuelen 1000  (Ethernet)
        RX packets 1234567  bytes 987654321 (941.2 MiB)
        TX packets 654321   bytes 123456789 (117.7 MiB)"""

            elif command == 'netstat -an':
                response = """Active Internet connections (servers and established)
Proto Recv-Q Send-Q Local Address           Foreign Address         State
tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN
tcp        0      0 0.0.0.0:80              0.0.0.0:*               LISTEN
tcp        0      0 0.0.0.0:443             0.0.0.0:*               LISTEN
tcp        0      0 192.168.1.100:22        192.168.1.50:54321      ESTABLISHED
tcp        0      0 192.168.1.100:80        10.0.0.15:45678         TIME_WAIT"""

            elif command == 'ps aux' or command == 'ps -ef':
                response = """USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root         1  0.0  0.1  19356  1544 ?        Ss   Jan01   0:01 /sbin/init
root       123  0.0  0.2  12345  2048 ?        S    Jan01   0:00 /usr/sbin/sshd
www-data   456  0.1  1.5  45678  8192 ?        S    Jan01   0:05 /usr/sbin/apache2
mysql      789  0.2  3.2  98765 16384 ?        Sl   Jan01   0:15 /usr/sbin/mysqld
root      1001  0.0  0.1   5432  1024 pts/0    Ss   12:34   0:00 -bash
root      1234  0.0  0.1   7890  1536 pts/0    R+   12:45   0:00 ps aux"""

            elif command.startswith('su '):
                target_user = command.split(' ', 1)[1].strip() if len(command.split(' ')) > 1 else 'root'
                chan.send(f"Password: ")
                
                # Capture password attempt (without echo)
                password_buffer = []
                while True:
                    data = chan.recv(1)
                    if not data:
                        break
                    char = data.decode('utf-8', errors='ignore')
                    if char in ['\r', '\n']:
                        break
                    password_buffer.append(char)
                
                attempted_password = ''.join(password_buffer)
                log_msg = f"[SU_ATTEMPT] {client_ip} tried 'su {target_user}' with password: {attempted_password}"
                print(log_msg)
                logging.info(log_msg)
                chan.send(f"\r\nsu: Authentication failure\r\n")
                chan.send(prompt)
                continue

            elif command.startswith('wget ') or command.startswith('curl '):
                url = command.split(' ', 1)[1].strip()
                log_msg = f"[DOWNLOAD_ATTEMPT] {client_ip} tried to download: {url}"
                print(log_msg)
                logging.info(log_msg)
                if command.startswith('wget'):
                    response = f"--{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}--  {url}\nResolving hostname... failed: Name or service not known."
                else:
                    response = f"curl: (6) Could not resolve host: {url.split('/')[2] if '/' in url else url}"

            elif command == 'id':
                response = f"uid=1000({username}) gid=1000({username}) groups=1000({username}),4(adm),24(cdrom),27(sudo),30(dip)"

            elif command == 'history':
                if command_history:
                    response = "\n".join([f"  {i+1}  {cmd}" for i, cmd in enumerate(command_history[-20:])])
                else:
                    response = ""

            elif command == 'env':
                response = f"""PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games
HOME=/home/{username}
USER={username}
SHELL=/bin/bash
TERM=xterm-256color
LANG=en_US.UTF-8
PWD={current_directory}
LOGNAME={username}"""

            elif command == 'sudo -l':
                response = f"""Matching Defaults entries for {username} on honeypot:
    env_reset, mail_badpass, secure_path=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

User {username} may run the following commands on honeypot:
    (ALL : ALL) NOPASSWD: /bin/cat /etc/shadow
    (ALL) /usr/bin/systemctl restart apache2
    (ALL) /bin/mount, /bin/umount"""

            elif command == 'crontab -l':
                response = """# Edit this file to introduce tasks to be run by cron.
# m h  dom mon dow   command
0 2 * * * /home/admin/backup.sh > /dev/null 2>&1
*/5 * * * * /usr/bin/python3 /home/admin/monitor.py
30 1 * * 0 /usr/bin/find /tmp -type f -atime +7 -delete
0 0 1 * * /home/admin/monthly_report.sh"""

            elif command == 'df -h':
                response = """Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1        20G  8.5G   11G  45% /
tmpfs           2.0G     0  2.0G   0% /dev/shm
/dev/sda2       100G   45G   50G  48% /home
/dev/sda3        50G   12G   35G  26% /var"""

            elif command == 'free -h':
                response = """              total        used        free      shared  buff/cache   available
Mem:           4.0G        1.2G        1.5G         64M        1.3G        2.5G
Swap:          2.0G          0B        2.0G"""

            elif command == 'lscpu':
                response = """Architecture:        x86_64
CPU op-mode(s):      32-bit, 64-bit
Byte Order:          Little Endian
CPU(s):              4
On-line CPU(s) list: 0-3
Thread(s) per core:  2
Core(s) per socket:  2
Socket(s):           1
Vendor ID:           GenuineIntel
CPU family:          6
Model:               142
Model name:          Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz"""

            else:
                response = f"bash: {command}: command not found"

            # Log command to session file
            try:
                with open(session_log, 'a') as f:
                    f.write(f"{datetime.now().strftime('%H:%M:%S')} > {sanitize_unicode(command)}\n")
                    if response:
                        f.write(f"    Output: {sanitize_unicode(response[:100])}{'...' if len(response) > 100 else ''}\n")
            except:
                pass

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
