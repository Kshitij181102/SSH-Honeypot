# ⚡ Quick Start Guide

## 1️⃣ Install (30 seconds)

```bash
pip install -r requirements.txt

# Configure API key (optional)
cp .env.example .env
# Edit .env and add your VirusTotal API key
```

## 2️⃣ Start (5 seconds)

```bash
python honeypot.py
```

## 3️⃣ Test (1 minute)

**Open another terminal:**

```bash
ssh -p 2222 admin@localhost
```

**Password:** `admin123`

**Try these commands:**
```bash
whoami
ls
cd Documents
cat mail.txt
ps aux
exit
```

## 📋 Valid Logins

| User | Password |
|------|----------|
| admin | admin123 |
| user1 | password1 |
| test | testpass |

## 🔍 Check Logs

```bash
# Real-time
tail -f honeypot.log

# Session files
ls session_*.log
cat session_127.0.0.1_*.log
```

## 🌐 Remote Test

```bash
# From another machine
ssh -p 2222 admin@YOUR_IP
```

## 🛑 Stop

Press `Ctrl+C` in honeypot terminal

---

**That's it! You're now catching attackers! 🎣**

For detailed testing, see [TESTING.md](TESTING.md)
