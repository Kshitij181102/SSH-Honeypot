# 🧪 Testing Guide for SSH Honeypot

## Quick Test Checklist

### ✅ Pre-Test Setup
- [ ] Python 3.7+ installed
- [ ] Dependencies installed (`pip install paramiko requests`)
- [ ] Port 2222 available
- [ ] Firewall allows port 2222 (if testing remotely)

### ✅ Basic Functionality Tests

#### 1. Start the Honeypot
```bash
python honeypot.py
```

**Expected Output:**
```
[+] Loading host key from: server_rsa.key
[+] SSH Honeypot listening on 0.0.0.0:2222
```

#### 2. Test Valid Login
```bash
ssh -p 2222 admin@localhost
# Password: admin123
```

**Expected:**
- Connection succeeds
- Welcome message appears
- Prompt shows: `admin@honeypot:/home$`

#### 3. Test Invalid Login
```bash
ssh -p 2222 admin@localhost
# Password: wrongpassword
```

**Expected:**
- Authentication fails
- Connection rejected

### ✅ Command Testing

Connect to honeypot and test each category:

#### File System Commands
```bash
ls                  # Should list: Documents Downloads Music Pictures Videos Projects Work
pwd                 # Should show: /home
cd Documents        # Should change directory
ls                  # Should list: mail.txt college.pdf resume.docx budget.xlsx
cat mail.txt        # Should show fake email content
cd ..               # Should go back to /home
mkdir test          # Should create directory
rmdir test          # Should remove directory
```

#### System Information
```bash
whoami              # Should show: admin
id                  # Should show user/group info
uname -a            # Should show fake Linux system info
uptime              # Should show fake uptime
ps aux              # Should show fake processes
free -h             # Should show fake memory info
df -h               # Should show fake disk usage
lscpu               # Should show fake CPU info
```

#### Network Commands
```bash
ifconfig            # Should show fake network interface
ip addr             # Should show fake IP addresses
netstat -an         # Should show fake network connections
```

#### Security Commands
```bash
sudo -l             # Should show fake sudo permissions
history             # Should show command history
env                 # Should show environment variables
crontab -l          # Should show fake cron jobs
```

#### Special Tests
```bash
su root             # Should prompt for password, then fail
# Enter any password - it will be logged

wget http://test.com/file.sh    # Should log URL, show error
curl http://test.com            # Should log URL, show error
```

### ✅ Logging Tests

#### Check Console Output
While connected, watch the honeypot console for:
- `[+] Connection from IP:PORT`
- `[!] Attacker Location: ...`
- `[!] Threat Intelligence: ...`
- `[AUTH] Login attempt with username: ... and password: ...`
- `[COMMAND] IP ran: command`
- `[-] Connection from IP:PORT closed`

#### Check Log Files
```bash
# Main log file
cat honeypot.log

# Should contain:
# - Connection timestamps
# - Geolocation data
# - VirusTotal results (if API key configured)
# - Login attempts
# - Commands executed

# Session log files
ls session_*.log
cat session_127.0.0.1_*.log

# Should contain:
# - Session start time
# - Client IP
# - Geolocation
# - All commands with timestamps
```

### ✅ Threat Intelligence Tests

#### With VirusTotal API Key
```python
# In honeypot.py, set:
VIRUSTOTAL_API_KEY = "your_actual_key"
VIRUSTOTAL_ENABLED = True
```

**Expected:**
- Console shows VirusTotal analysis
- Threat level displayed ([CLEAN], [SUSPICIOUS], [HIGH THREAT])
- Malicious/suspicious counts shown

#### Without VirusTotal API Key
```python
VIRUSTOTAL_ENABLED = False
```

**Expected:**
- No VirusTotal lookups
- Geolocation still works
- Everything else functions normally

### ✅ Multi-User Tests

Test all valid accounts:

```bash
# Test admin account
ssh -p 2222 admin@localhost
# Password: admin123

# Test user1 account
ssh -p 2222 user1@localhost
# Password: password1

# Test test account
ssh -p 2222 test@localhost
# Password: testpass
```

**Expected:**
- All accounts work
- Prompt shows correct username
- Commands work the same for all users

### ✅ Remote Connection Tests

From another machine on your network:

```bash
# Replace with your honeypot machine's IP
ssh -p 2222 admin@192.168.1.100
```

**Expected:**
- Connection works from remote machine
- Geolocation shows remote IP location
- All commands function normally

### ✅ Stress Tests

#### Multiple Connections
Open 3-5 terminals and connect simultaneously:

```bash
# Terminal 1
ssh -p 2222 admin@localhost

# Terminal 2
ssh -p 2222 user1@localhost

# Terminal 3
ssh -p 2222 test@localhost
```

**Expected:**
- All connections accepted
- Each session independent
- No interference between sessions
- Separate session log files created

#### Rapid Commands
```bash
# Execute commands quickly
whoami; ls; pwd; cd Documents; ls; cat mail.txt; cd ..; ps aux; exit
```

**Expected:**
- All commands execute
- All logged correctly
- No crashes or errors

### ✅ Error Handling Tests

#### Invalid Commands
```bash
invalidcommand      # Should show: bash: invalidcommand: command not found
asdf                # Should show: bash: asdf: command not found
```

#### Invalid Paths
```bash
cd /nonexistent     # Should show error
cat fakefile.txt    # Should show: cat: fakefile.txt: No such file or directory
rm nonexistent.txt  # Should show: rm: cannot remove...
```

#### Edge Cases
```bash
cd                  # Should stay in current directory
ls -la              # Should work like ls
cat                 # Should show error (no file specified)
```

### ✅ Platform-Specific Tests

#### Windows
```cmd
python honeypot.py
# Test from PowerShell or CMD
ssh -p 2222 admin@localhost
```

#### Linux
```bash
python3 honeypot.py
# Test from terminal
ssh -p 2222 admin@localhost
```

#### macOS
```bash
python3 honeypot.py
# Test from terminal
ssh -p 2222 admin@localhost
```

### ✅ Cleanup Tests

#### Graceful Shutdown
```bash
# In honeypot console, press Ctrl+C
```

**Expected:**
- Shows: `[!] Shutting down honeypot...`
- Closes cleanly
- No error messages
- Log files preserved

#### Log Rotation
```bash
# After testing, check log file sizes
ls -lh honeypot.log
ls -lh session_*.log

# Clean up old logs
rm session_*.log
```

## 🐛 Common Issues During Testing

### Issue: "Address already in use"
**Solution:**
```bash
# Find process using port 2222
netstat -tulpn | grep 2222  # Linux
netstat -ano | findstr 2222  # Windows

# Kill the process or change PORT in honeypot.py
```

### Issue: "Permission denied"
**Solution:**
```bash
# Run with elevated privileges
sudo python3 honeypot.py  # Linux/macOS
# Run as Administrator on Windows
```

### Issue: "Connection refused"
**Solution:**
```bash
# Check firewall
sudo ufw allow 2222  # Linux
# Windows: Add firewall rule for port 2222

# Verify honeypot is running
ps aux | grep honeypot
```

### Issue: "Module not found"
**Solution:**
```bash
# Install dependencies
pip install paramiko requests

# Or use pip3
pip3 install paramiko requests
```

## 📊 Test Results Template

```
Test Date: ___________
Python Version: ___________
OS: ___________

✅ Honeypot starts successfully
✅ Valid login works
✅ Invalid login rejected
✅ File system commands work
✅ System info commands work
✅ Network commands work
✅ Security commands work
✅ Logging works correctly
✅ Session files created
✅ Geolocation works
✅ VirusTotal works (if configured)
✅ Multiple connections work
✅ Graceful shutdown works

Issues Found:
- None / [List any issues]

Notes:
[Any additional observations]
```

## 🎯 Advanced Testing Scenarios

### Automated Attack Simulation
```bash
# Create a test script
cat > test_attack.sh << 'EOF'
#!/bin/bash
for i in {1..10}; do
    sshpass -p "admin123" ssh -p 2222 -o StrictHostKeyChecking=no admin@localhost "whoami; ls; pwd; exit"
    sleep 2
done
EOF

chmod +x test_attack.sh
./test_attack.sh
```

### Credential Stuffing Test
```bash
# Test multiple wrong passwords
for pass in password123 admin root toor 123456; do
    sshpass -p "$pass" ssh -p 2222 admin@localhost 2>&1 | grep -i "permission"
done
```

### Performance Monitoring
```bash
# Monitor resource usage while honeypot runs
top -p $(pgrep -f honeypot.py)

# Or use htop
htop -p $(pgrep -f honeypot.py)
```

---

**Happy Testing! 🎉**

If you find any bugs or issues, document them and consider contributing fixes.
