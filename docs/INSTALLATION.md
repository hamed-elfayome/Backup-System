# 📖 Installation Guide

This guide provides step-by-step instructions for installing and setting up the Comprehensive Backup System.

## 📋 Prerequisites

Before installing, ensure you have:

- **Operating System**: Linux (Ubuntu 20.04+ recommended)
- **Python**: Version 3.8 or higher
- **Memory**: Minimum 512MB RAM
- **Storage**: Sufficient disk space for backups and temporary files
- **Network**: Internet connection for cloud backups and notifications

## 🚀 Installation Steps

### 1. System Package Installation

Install required system packages:

```bash
# Update package list
sudo apt-get update

# Install essential packages
sudo apt-get install -y \
    python3-pip \
    python3-dev \
    smartmontools \
    libssl-dev \
    libffi-dev \
    build-essential \
    rsync \
    curl \
    wget
```

### 2. Clone the Repository

```bash
# Clone the repository
git clone https://github.com/yourusername/backup-system-automation.git
cd backup-system-automation

# Verify installation
ls -la
```

### 3. Python Dependencies

Install Python packages:

```bash
# Install dependencies
pip3 install -r requirements.txt

# Verify installation
python3 -c "import paramiko, requests, rich, psutil; print('All dependencies installed successfully!')"
```

### 4. Set Up Directory Structure

Create necessary directories:

```bash
# Create backup directories
sudo mkdir -p /home/ubuntu/backups
sudo mkdir -p /home/ubuntu/backup-logs
sudo mkdir -p /tmp/backup-system

# Set proper permissions
sudo chown -R ubuntu:ubuntu /home/ubuntu/backups
sudo chown -R ubuntu:ubuntu /home/ubuntu/backup-logs
sudo chmod 755 /home/ubuntu/backups
sudo chmod 755 /home/ubuntu/backup-logs
```

### 5. Make Scripts Executable

```bash
# Make main scripts executable
chmod +x main_backup.py
chmod +x main_restore.py
chmod +x helpers/disk_health_monitor.py

# Verify permissions
ls -la main_*.py
```

## ⚙️ Configuration Setup

### 1. Create Configuration Files

```bash
# Copy example configurations
cp config.json.example config.json
cp targets.json.example targets.json

# Edit configurations
nano config.json
nano targets.json
```

### 2. Basic Configuration (config.json)

```json
{
  "backup_directory": "/home/ubuntu/backups",
  "temp_directory": "/tmp/backup-system",
  "log_directory": "/home/ubuntu/backup-logs",
  "db_path": "/home/ubuntu/backup-system/backups.sqlite",
  "telegram": {
    "bot_token": "YOUR_TELEGRAM_BOT_TOKEN",
    "chat_id": "YOUR_TELEGRAM_CHAT_ID"
  },
  "disk_space_warning_threshold": 85,
  "always_send_report": true,
  "quiet_when_healthy": false,
  "download_timeout": 120,
  "max_retries": 3,
  "max_workers": 10,
  "health_max_workers": 2
}
```

### 3. Backup Targets (targets.json)

#### Bunny.net Storage Zone Example
```json
{
  "targets": [
    {
      "id": 1,
      "name": "bunny-storage",
      "type": "bunny",
      "credentials": {
        "storage_zone": "YOUR_STORAGE_ZONE_NAME",
        "access_read_key": "YOUR_BUNNY_READ_KEY",
        "access_write_key": "YOUR_BUNNY_WRITE_KEY",
        "host": "storage.bunnycdn.com"
      },
      "days": ["Mon", "Wed", "Fri"],
      "number_of_shots": 7,
      "active": true
    }
  ]
}
```

#### Web Server Example
```json
{
  "targets": [
    {
      "id": 2,
      "name": "webserver1",
      "type": "website",
      "credentials": {
        "host": "YOUR_SERVER_IP_OR_HOSTNAME",
        "user": "YOUR_SSH_USERNAME",
        "port": "22",
        "key": "PATH_TO_PRIVATE_KEY_FILE",
        "sudo_password": "YOUR_SUDO_PASSWORD"
      },
      "paths": [
        "/var/www",
        "/etc/nginx",
        "/etc/php"
      ],
      "days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
      "number_of_shots": 7,
      "active": true
    }
  ]
}
```

## 🔐 Security Configuration

### 1. File Permissions

```bash
# Secure configuration files
chmod 600 config.json
chmod 600 targets.json

# Secure SSH keys (if using)
chmod 600 /path/to/your/private/key
```

### 2. Telegram Bot Setup

1. **Create a Telegram Bot**:
   - Message [@BotFather](https://t.me/botfather) on Telegram
   - Use `/newbot` command
   - Follow instructions to get your bot token

2. **Get Chat ID**:
   - Message your bot
   - Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   - Find your chat ID in the response

3. **Update Configuration**:
   ```json
   "telegram": {
     "bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
     "chat_id": "123456789"
   }
   ```

## 🕐 Automated Scheduling

### Set Up Cron Job

```bash
# Open crontab
crontab -e

# Add backup schedule (daily at 3 AM)
0 3 * * * /usr/bin/python3 /home/ubuntu/backup-system-automation/main_backup.py

# Add disk health check (daily at 2 AM)
0 2 * * * /usr/bin/python3 /home/ubuntu/backup-system-automation/helpers/disk_health_monitor.py
```

### Alternative: Systemd Service

Create a systemd service for more advanced scheduling:

```bash
# Create service file
sudo nano /etc/systemd/system/backup-system.service
```

```ini
[Unit]
Description=Backup System Service
After=network.target

[Service]
Type=oneshot
User=ubuntu
WorkingDirectory=/home/ubuntu/backup-system-automation
ExecStart=/usr/bin/python3 /home/ubuntu/backup-system-automation/main_backup.py
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# Create timer file
sudo nano /etc/systemd/system/backup-system.timer
```

```ini
[Unit]
Description=Run Backup System daily
Requires=backup-system.service

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable backup-system.timer
sudo systemctl start backup-system.timer
```

## ✅ Verification

### 1. Test Configuration

```bash
# Test configuration files
python3 -c "
import json
with open('config.json') as f:
    config = json.load(f)
    print('✓ Configuration file is valid')
"

python3 -c "
import json
with open('targets.json') as f:
    targets = json.load(f)
    print('✓ Targets file is valid')
"
```

### 2. Test Backup

```bash
# Run a test backup
python3 main_backup.py

# Check logs
tail -f /home/ubuntu/backup-logs/backup.log
```

### 3. Test Restore

```bash
# Test restore functionality
python3 main_restore.py
```

### 4. Test Notifications

```bash
# Test Telegram notifications
python3 -c "
from helpers.telegram_notifier import TelegramNotifier
notifier = TelegramNotifier()
notifier.send_message('Test message from backup system')
"
```

## 🔧 Troubleshooting

### Common Issues

1. **Permission Denied**:
   ```bash
   sudo chown -R ubuntu:ubuntu /home/ubuntu/backup-system-automation
   chmod +x main_*.py
   ```

2. **Python Dependencies Missing**:
   ```bash
   pip3 install --upgrade pip
   pip3 install -r requirements.txt
   ```

3. **SSH Connection Issues**:
   ```bash
   # Test SSH connection
   ssh -i /path/to/key user@hostname
   
   # Check SSH key permissions
   chmod 600 /path/to/private/key
   ```

4. **Bunny.net API Issues**:
   ```bash
   # Test API connection
   curl -H "AccessKey: YOUR_ACCESS_KEY" \
        "https://storage.bunnycdn.com/YOUR_STORAGE_ZONE/"
   ```

### Log Files

Check these log files for troubleshooting:

- **Backup Logs**: `/home/ubuntu/backup-logs/backup.log`
- **Restore Logs**: `/home/ubuntu/backup-logs/restore.log`
- **System Logs**: `/var/log/syslog`
- **Cron Logs**: `/var/log/cron.log`

## 📚 Next Steps

After successful installation:

1. **Read the [Configuration Guide](CONFIGURATION.md)** for advanced settings
2. **Check the [Usage Guide](USAGE.md)** for operational procedures
3. **Review [Troubleshooting](TROUBLESHOOTING.md)** for common issues
4. **Set up monitoring** and notifications
5. **Test your backup and restore procedures**

## 🆘 Getting Help

If you encounter issues:

1. Check the [Troubleshooting Guide](TROUBLESHOOTING.md)
2. Review log files for error messages
3. Search existing [GitHub Issues](https://github.com/yourusername/backup-system-automation/issues)
4. Create a new issue with detailed information

---

**Installation complete! Your backup system is ready to protect your data.**
