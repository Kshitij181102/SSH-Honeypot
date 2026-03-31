# 🔐 Environment Configuration Guide

## Overview

The honeypot uses environment variables for configuration, stored in a `.env` file. This keeps sensitive API keys separate from the code.

## Quick Setup

### 1. Create .env File

```bash
# Copy the example file
cp .env.example .env
```

### 2. Edit .env File

Open `.env` in your text editor and configure:

```bash
# VirusTotal API Configuration
VIRUSTOTAL_API_KEY=your_actual_api_key_here
VIRUSTOTAL_ENABLED=True

# Honeypot Configuration
HOST=0.0.0.0
PORT=2222
LOGFILE=honeypot.log
HOST_KEY_FILE=server_rsa.key
```

## Configuration Options

### VirusTotal API

**VIRUSTOTAL_API_KEY**
- **Purpose**: API key for VirusTotal threat intelligence
- **Get Free Key**: https://www.virustotal.com/gui/join-us
- **Default**: `YOUR_VT_API_KEY_HERE` (disabled)
- **Example**: `VIRUSTOTAL_API_KEY=82939168c802f23bcbfdee9278e0dfa9098e1b9dae2ac224c851290b52da0722`

**VIRUSTOTAL_ENABLED**
- **Purpose**: Enable/disable VirusTotal lookups
- **Values**: `True` or `False`
- **Default**: `True`
- **Example**: `VIRUSTOTAL_ENABLED=False` (to disable)

### Network Configuration

**HOST**
- **Purpose**: IP address to bind the honeypot to
- **Values**: 
  - `0.0.0.0` - Listen on all interfaces (default)
  - `127.0.0.1` - Localhost only (testing)
  - `192.168.1.100` - Specific IP address
- **Default**: `0.0.0.0`
- **Example**: `HOST=192.168.1.100`

**PORT**
- **Purpose**: Port number for SSH honeypot
- **Values**: Any available port (1024-65535 recommended)
- **Default**: `2222`
- **Example**: `PORT=2223`
- **Note**: Avoid port 22 (real SSH)

### Logging Configuration

**LOGFILE**
- **Purpose**: Main log file location
- **Default**: `honeypot.log`
- **Example**: `LOGFILE=/var/log/honeypot/honeypot.log`

**HOST_KEY_FILE**
- **Purpose**: SSH host key file location
- **Default**: `server_rsa.key`
- **Example**: `HOST_KEY_FILE=/etc/honeypot/server_rsa.key`

## Getting VirusTotal API Key

### Step 1: Create Account
1. Visit https://www.virustotal.com/gui/join-us
2. Sign up with email
3. Verify your email address

### Step 2: Get API Key
1. Log in to VirusTotal
2. Click your profile icon (top right)
3. Select "API Key"
4. Copy your API key

### Step 3: Add to .env
```bash
VIRUSTOTAL_API_KEY=your_copied_api_key_here
```

### Free Tier Limits
- **Requests**: 1000 per day
- **Rate**: 4 requests per minute
- **Sufficient for**: Most honeypot deployments

## Configuration Examples

### Example 1: Full Setup with VirusTotal
```bash
# .env
VIRUSTOTAL_API_KEY=82939168c802f23bcbfdee9278e0dfa9098e1b9dae2ac224c851290b52da0722
VIRUSTOTAL_ENABLED=True
HOST=0.0.0.0
PORT=2222
LOGFILE=honeypot.log
HOST_KEY_FILE=server_rsa.key
```

### Example 2: Testing Without VirusTotal
```bash
# .env
VIRUSTOTAL_API_KEY=YOUR_VT_API_KEY_HERE
VIRUSTOTAL_ENABLED=False
HOST=127.0.0.1
PORT=2222
LOGFILE=honeypot.log
HOST_KEY_FILE=server_rsa.key
```

### Example 3: Production Deployment
```bash
# .env
VIRUSTOTAL_API_KEY=your_production_api_key
VIRUSTOTAL_ENABLED=True
HOST=0.0.0.0
PORT=2222
LOGFILE=/var/log/honeypot/honeypot.log
HOST_KEY_FILE=/etc/honeypot/server_rsa.key
```

### Example 4: Custom Port
```bash
# .env
VIRUSTOTAL_API_KEY=your_api_key
VIRUSTOTAL_ENABLED=True
HOST=0.0.0.0
PORT=2223
LOGFILE=honeypot.log
HOST_KEY_FILE=server_rsa.key
```

## Platform-Specific Setup

### Windows

```cmd
REM Copy example file
copy .env.example .env

REM Edit with Notepad
notepad .env

REM Or use any text editor
code .env
```

### Linux/macOS

```bash
# Copy example file
cp .env.example .env

# Edit with nano
nano .env

# Or use vim
vim .env

# Or use any text editor
code .env
```

## Security Best Practices

### ✅ DO:
- Keep `.env` file in `.gitignore` (already configured)
- Use different API keys for testing and production
- Restrict file permissions: `chmod 600 .env` (Linux/macOS)
- Rotate API keys periodically
- Use `.env.example` for documentation (no real keys)

### ❌ DON'T:
- Commit `.env` to version control
- Share your API keys publicly
- Use production keys in testing
- Store keys in code files

## Troubleshooting

### Issue: "VirusTotal lookup disabled (no API key)"

**Cause**: API key not configured or invalid

**Solution**:
```bash
# Check .env file exists
ls -la .env

# Verify API key is set
cat .env | grep VIRUSTOTAL_API_KEY

# Make sure it's not the default value
# Should NOT be: YOUR_VT_API_KEY_HERE
```

### Issue: "Permission denied" on .env file

**Solution (Linux/macOS)**:
```bash
chmod 644 .env
```

**Solution (Windows)**:
```cmd
icacls .env /grant %USERNAME%:F
```

### Issue: Changes not taking effect

**Solution**:
```bash
# Restart the honeypot
# Press Ctrl+C to stop
# Then start again
python honeypot.py
```

### Issue: .env file not found

**Solution**:
```bash
# Create from example
cp .env.example .env

# Or create manually
cat > .env << 'EOF'
VIRUSTOTAL_API_KEY=your_key_here
VIRUSTOTAL_ENABLED=True
HOST=0.0.0.0
PORT=2222
LOGFILE=honeypot.log
HOST_KEY_FILE=server_rsa.key
EOF
```

## Verifying Configuration

### Check if .env is loaded correctly:

```bash
# Start honeypot and check console output
python honeypot.py

# Should see:
# [+] SSH Honeypot listening on 0.0.0.0:2222
# (or your configured HOST:PORT)
```

### Test VirusTotal integration:

```bash
# Connect to honeypot
ssh -p 2222 admin@localhost

# Check console output for:
# [!] Threat Intelligence: [CLEAN] | Malicious: 0, Suspicious: 0
# (If you see this, VirusTotal is working)
```

## Environment Variables Priority

The honeypot loads configuration in this order:

1. **Environment variables** (if set in shell)
2. **.env file** (if exists)
3. **Default values** (hardcoded fallbacks)

Example:
```bash
# Override .env with environment variable
export PORT=3333
python honeypot.py
# Will use port 3333 instead of .env value
```

## Advanced: Multiple Environments

### Development (.env.dev)
```bash
VIRUSTOTAL_ENABLED=False
HOST=127.0.0.1
PORT=2222
LOGFILE=dev_honeypot.log
```

### Production (.env.prod)
```bash
VIRUSTOTAL_ENABLED=True
HOST=0.0.0.0
PORT=2222
LOGFILE=/var/log/honeypot/honeypot.log
```

### Usage:
```bash
# Development
cp .env.dev .env
python honeypot.py

# Production
cp .env.prod .env
python honeypot.py
```

## Summary

✅ **Created**: `.env` file with your configuration  
✅ **Added**: VirusTotal API key (optional)  
✅ **Configured**: Network and logging settings  
✅ **Secured**: File permissions and .gitignore  
✅ **Tested**: Configuration loads correctly  

**You're ready to run the honeypot! 🎉**

```bash
python honeypot.py
```

---

For more help, see:
- [README.md](README.md) - Full documentation
- [QUICK_START.md](QUICK_START.md) - Quick start guide
- [TESTING.md](TESTING.md) - Testing guide
