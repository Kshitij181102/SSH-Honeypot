# 📁 Project Structure

## Overview

This document describes all files in the SSH Honeypot project and their purposes.

## Core Files

### `honeypot.py`
**Main application file**
- SSH honeypot server implementation
- Handles connections, authentication, and command processing
- Integrates VirusTotal and geolocation APIs
- Logs all attacker activity

### `.env`
**Environment configuration (DO NOT COMMIT)**
- Contains API keys and sensitive configuration
- Loaded at runtime by honeypot.py
- Already in .gitignore for security
- **Your actual API keys go here**

### `.env.example`
**Environment configuration template**
- Example configuration file
- Safe to commit (no real keys)
- Copy this to create your .env file
- Documents all available configuration options

## Configuration Files

### `requirements.txt`
**Python dependencies**
- Lists all required packages
- Install with: `pip install -r requirements.txt`
- Includes: paramiko, requests

### `.gitignore`
**Git ignore rules**
- Prevents committing sensitive files (.env, logs, keys)
- Excludes Python cache and temporary files
- Keeps repository clean

## Documentation Files

### `README.md`
**Main documentation**
- Project overview and features
- Installation instructions
- Usage guide and testing
- Configuration examples
- Deployment options
- Troubleshooting

### `QUICK_START.md`
**Quick reference guide**
- 3-step setup process
- Valid login credentials
- Basic testing commands
- Log checking commands
- Perfect for getting started fast

### `TESTING.md`
**Comprehensive testing guide**
- Complete test checklist
- Command testing by category
- Logging verification
- Multi-user testing
- Stress testing scenarios
- Platform-specific tests
- Troubleshooting common issues

### `ENV_SETUP.md`
**Environment configuration guide**
- Detailed .env file setup
- VirusTotal API key instructions
- Configuration options explained
- Security best practices
- Multiple environment examples
- Troubleshooting configuration issues

### `PROJECT_STRUCTURE.md`
**This file**
- Documents all project files
- Explains file purposes
- Provides quick reference

## Generated Files (Not in Git)

### `honeypot.log`
**Main log file**
- All honeypot activity
- Connection logs
- Authentication attempts
- Commands executed
- Threat intelligence data
- Auto-generated when honeypot runs

### `session_*.log`
**Individual session logs**
- One file per connection
- Format: `session_IP_TIMESTAMP.log`
- Contains complete session recording
- Includes geolocation and threat data
- Auto-generated for each connection

### `server_rsa.key`
**SSH host key**
- RSA private key for SSH server
- Auto-generated on first run
- Required for SSH protocol
- Keep secure (already in .gitignore)

## Directory Structure

```
ssh-honeypot/
├── honeypot.py              # Main application
├── .env                     # Your configuration (not in git)
├── .env.example             # Configuration template
├── requirements.txt         # Python dependencies
├── .gitignore              # Git ignore rules
│
├── README.md               # Main documentation
├── QUICK_START.md          # Quick start guide
├── TESTING.md              # Testing guide
├── ENV_SETUP.md            # Environment setup guide
├── PROJECT_STRUCTURE.md    # This file
│
├── honeypot.log            # Main log (generated)
├── session_*.log           # Session logs (generated)
├── server_rsa.key          # SSH key (generated)
│
├── .kiro/                  # Kiro IDE configuration
├── .vscode/                # VS Code settings
└── __pycache__/            # Python cache
```

## File Categories

### 📝 Documentation (Commit These)
- README.md
- QUICK_START.md
- TESTING.md
- ENV_SETUP.md
- PROJECT_STRUCTURE.md

### 🔧 Configuration (Commit These)
- .env.example
- requirements.txt
- .gitignore

### 💻 Code (Commit These)
- honeypot.py

### 🔐 Secrets (DO NOT Commit)
- .env
- server_rsa.key
- *.pem

### 📊 Logs (DO NOT Commit)
- honeypot.log
- session_*.log

### 🗑️ Generated (DO NOT Commit)
- __pycache__/
- *.pyc
- tempCodeRunnerFile.py

## Quick Reference

### What to Edit

**For API Keys:**
→ Edit `.env`

**For User Accounts:**
→ Edit `honeypot.py` (SSHServer class)

**For Network Settings:**
→ Edit `.env` (HOST, PORT)

**For Fake Files:**
→ Edit `honeypot.py` (fake_contents dictionary)

### What to Read

**Getting Started:**
→ Read `QUICK_START.md`

**Full Documentation:**
→ Read `README.md`

**Configuration Help:**
→ Read `ENV_SETUP.md`

**Testing Help:**
→ Read `TESTING.md`

**File Overview:**
→ Read `PROJECT_STRUCTURE.md` (this file)

### What to Run

**Install Dependencies:**
```bash
pip install -r requirements.txt
```

**Configure Environment:**
```bash
cp .env.example .env
# Edit .env with your API key
```

**Start Honeypot:**
```bash
python honeypot.py
```

**Test Connection:**
```bash
ssh -p 2222 admin@localhost
```

## File Sizes (Approximate)

| File | Size | Type |
|------|------|------|
| honeypot.py | ~30 KB | Code |
| README.md | ~9 KB | Docs |
| TESTING.md | ~9 KB | Docs |
| ENV_SETUP.md | ~8 KB | Docs |
| QUICK_START.md | ~1 KB | Docs |
| PROJECT_STRUCTURE.md | ~4 KB | Docs |
| .env.example | ~300 B | Config |
| requirements.txt | ~100 B | Config |
| .gitignore | ~300 B | Config |

## Maintenance

### Regular Tasks

**Clean Old Logs:**
```bash
# Remove logs older than 30 days
find . -name "session_*.log" -mtime +30 -delete
```

**Backup Logs:**
```bash
# Archive logs
tar -czf logs_backup_$(date +%Y%m%d).tar.gz *.log session_*.log
```

**Update Dependencies:**
```bash
pip install --upgrade -r requirements.txt
```

### Before Committing

✅ Check .env is not included
✅ Check no log files included
✅ Check no SSH keys included
✅ Update documentation if needed
✅ Test changes work

```bash
# Verify what will be committed
git status
git diff

# Check .gitignore is working
git check-ignore .env
git check-ignore honeypot.log
```

## Summary

**Total Files (Core):** 9
- 1 Python script
- 5 Documentation files
- 3 Configuration files

**Generated Files:** 3+
- 1 Main log
- Multiple session logs
- 1 SSH key

**Total Project Size:** ~60 KB (without logs)

---

**Need help? Check the relevant documentation file above! 📚**
