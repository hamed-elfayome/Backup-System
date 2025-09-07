# 📖 Usage Guide

This guide explains how to use the Backup System Automation for your daily backup and restore operations.

## 🚀 Quick Start

### Running a Manual Backup

```bash
# Run backup for all active targets
python3 main_backup.py

# Run backup with verbose output
python3 main_backup.py --verbose

# Run backup for specific target
python3 main_backup.py --target bunny-storage
```

### Interactive Restore

```bash
# Start interactive restore utility
python3 main_restore.py
```

### Health Check

```bash
# Run disk health monitoring
python3 helpers/disk_health_monitor.py
```

## 📋 Daily Operations

### Automated Backups

The system is designed to run automatically via cron jobs:

```bash
# Check cron job status
crontab -l

# View recent backup logs
tail -f /home/ubuntu/backup-logs/backup.log
```

### Manual Backup Operations

#### Full System Backup
```bash
# Backup all configured targets
python3 main_backup.py
```

#### Target-Specific Backup
```bash
# Backup only Bunny.net storage
python3 main_backup.py --target bunny-storage

# Backup only web server
python3 main_backup.py --target webserver1
```

#### Scheduled Backup Check
```bash
# Check if backups are scheduled correctly
python3 -c "
from helpers.db_helper import DatabaseHelper
db = DatabaseHelper()
schedules = db.get_backup_schedules()
for schedule in schedules:
    print(f'{schedule[\"name\"]}: {schedule[\"days\"]}')
"
```

## 🔄 Restore Operations

### Interactive Restore Process

1. **Start the restore utility**:
   ```bash
   python3 main_restore.py
   ```

2. **Select target**:
   ```
   Available targets:
   1. bunny-storage (bunny)
   2. webserver1 (website)
   
   Select target (number): 1
   ```

3. **Choose backup**:
   ```
   Available backups for bunny-storage:
   No.   Date       Time      Status   Size       
   1     2024-05-10  14:30:45   ✓       250.5MB
   2     2024-05-08  03:15:22   ✓       245.2MB
   3     2024-05-05  03:10:11   ✓       252.1MB
   
   Select backup to restore (number): 1
   ```

4. **Confirm restore**:
   ```
   Are you sure you want to restore backup for bunny-storage? (yes/no): yes
   ```

5. **Monitor progress**:
   ```
   Starting restore for bunny-storage...
   ████████████████████████████████████████ 100%
   ✓ Restore completed successfully!
   Files restored: 1,234
   Total size: 250.5MB
   Time taken: 45.2s
   ```

### Programmatic Restore

```python
from helpers.bunny_backup import BunnyBackup
from helpers.db_helper import DatabaseHelper

# Initialize components
db = DatabaseHelper()
backup = BunnyBackup(credentials)

# Get available backups
backups = db.get_backups_for_target("bunny-storage")

# Restore specific backup
backup_id = backups[0]['id']
success = backup.restore_backup(backup_id, "/restore/path")
```

## 📊 Monitoring and Health Checks

### Disk Health Monitoring

```bash
# Run comprehensive health check
python3 helpers/disk_health_monitor.py

# Check specific disk
python3 helpers/disk_health_monitor.py --disk /dev/sda

# Generate health report
python3 helpers/disk_health_monitor.py --report
```

### Health Check Output

```
🖥️  System Health Report - 2024-05-10 14:30:45
═══════════════════════════════════════════════════════════════

💾 Disk Usage:
   /dev/sda1 (/)      : 45.2% used (45.2GB / 100GB) ✅
   /dev/sda2 (/home)  : 78.5% used (157GB / 200GB) ⚠️

🔧 SMART Status:
   /dev/sda           : PASSED ✅
   /dev/sdb           : PASSED ✅

📊 System Resources:
   CPU Usage          : 12.5% ✅
   Memory Usage       : 68.2% ✅
   Load Average       : 0.85 ✅

🌡️  Temperature:
   CPU                : 45°C ✅
   Disk (/dev/sda)    : 38°C ✅

📈 Backup Status:
   Last Backup        : 2024-05-10 03:15:22 ✅
   Backup Size        : 250.5MB
   Next Backup        : 2024-05-11 03:00:00
```

### Log Monitoring

```bash
# Monitor backup logs in real-time
tail -f /home/ubuntu/backup-logs/backup.log

# Monitor restore logs
tail -f /home/ubuntu/backup-logs/restore.log

# Search for errors
grep -i error /home/ubuntu/backup-logs/*.log

# View recent activity
tail -n 100 /home/ubuntu/backup-logs/backup.log
```

## 📱 Notification Management

### Telegram Notifications

The system sends intelligent notifications for:

- ✅ **Backup Success**: Confirmation with file counts and sizes
- ❌ **Backup Failures**: Detailed error information
- 🔄 **Restore Operations**: Progress updates and completion
- 💾 **Disk Health Alerts**: Storage warnings and health issues
- 📊 **System Reports**: Daily/weekly summary reports

### Notification Examples

#### Backup Success
```
🛡️ Backup System - Success Report
═══════════════════════════════════════

✅ Backup completed successfully!

📊 Target: bunny-storage
📅 Date: 2024-05-10 14:30:45
📁 Files: 1,234 files backed up
💾 Size: 250.5MB
⏱️ Duration: 2m 15s

🎯 Next backup: 2024-05-11 03:00:00
```

#### Backup Failure
```
🚨 Backup System - Failure Alert
═══════════════════════════════════════

❌ Backup failed!

📊 Target: bunny-storage
📅 Date: 2024-05-10 14:30:45
⚠️ Error: Connection timeout to Bunny.net API

🔧 Action Required: Check network connection and API credentials
```

#### Disk Health Warning
```
⚠️ Backup System - Disk Health Alert
═══════════════════════════════════════

💾 Disk space warning!

📊 Disk: /dev/sda2 (/home)
📈 Usage: 85.2% (170.4GB / 200GB)
⚠️ Threshold: 85%

🔧 Action Required: Free up disk space or expand storage
```

### Customizing Notifications

```json
{
  "telegram": {
    "bot_token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID"
  },
  "always_send_report": true,
  "quiet_when_healthy": false
}
```

## 🔧 Advanced Operations

### Database Management

```python
from helpers.db_helper import DatabaseHelper

db = DatabaseHelper()

# Get backup history
history = db.get_backup_history(limit=10)

# Get target statistics
stats = db.get_target_statistics("bunny-storage")

# Clean old backups
db.cleanup_old_backups(days=30)
```

### Custom Backup Scripts

```python
#!/usr/bin/env python3
"""
Custom backup script for specific requirements.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from helpers.bunny_backup import BunnyBackup
from helpers.telegram_notifier import TelegramNotifier

def custom_backup():
    """Run custom backup with specific parameters."""
    
    # Initialize components
    backup = BunnyBackup(credentials)
    notifier = TelegramNotifier()
    
    try:
        # Run backup
        result = backup.backup_files("/custom/path", "remote/path")
        
        if result:
            notifier.send_success("Custom backup completed successfully!")
        else:
            notifier.send_error("Custom backup failed!")
            
    except Exception as e:
        notifier.send_error(f"Custom backup error: {e}")

if __name__ == "__main__":
    custom_backup()
```

### Backup Verification

```bash
# Verify backup integrity
python3 -c "
from helpers.db_helper import DatabaseHelper
db = DatabaseHelper()
backups = db.get_backups_for_target('bunny-storage')
for backup in backups:
    print(f'Backup {backup[\"id\"]}: {backup[\"status\"]} - {backup[\"size\"]}MB')
"
```

## 🛠️ Troubleshooting

### Common Issues

#### Backup Failures

1. **Check network connectivity**:
   ```bash
   ping storage.bunnycdn.com
   curl -I https://storage.bunnycdn.com/
   ```

2. **Verify credentials**:
   ```bash
   python3 -c "
   from helpers.bunny_backup import BunnyBackup
   backup = BunnyBackup(credentials)
   print('Credentials test:', backup.test_connection())
   "
   ```

3. **Check disk space**:
   ```bash
   df -h
   du -sh /home/ubuntu/backups/*
   ```

#### Restore Issues

1. **Check backup availability**:
   ```bash
   python3 -c "
   from helpers.db_helper import DatabaseHelper
   db = DatabaseHelper()
   backups = db.get_backups_for_target('bunny-storage')
   print(f'Available backups: {len(backups)}')
   "
   ```

2. **Verify restore permissions**:
   ```bash
   ls -la /restore/destination/
   ```

#### Notification Issues

1. **Test Telegram bot**:
   ```bash
   python3 -c "
   from helpers.telegram_notifier import TelegramNotifier
   notifier = TelegramNotifier()
   notifier.send_message('Test message')
   "
   ```

2. **Check bot configuration**:
   ```bash
   curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getMe"
   ```

### Log Analysis

```bash
# Find errors in logs
grep -i "error\|failed\|exception" /home/ubuntu/backup-logs/*.log

# Check backup frequency
grep "Backup completed" /home/ubuntu/backup-logs/backup.log | tail -10

# Monitor disk usage over time
grep "Disk usage" /home/ubuntu/backup-logs/backup.log | tail -20
```

## 📈 Performance Optimization

### Backup Performance

```json
{
  "max_workers": 20,
  "download_timeout": 300,
  "max_retries": 5
}
```

### Storage Optimization

```bash
# Clean old backups
python3 -c "
from helpers.db_helper import DatabaseHelper
db = DatabaseHelper()
db.cleanup_old_backups(days=30)
"

# Compress old backups
find /home/ubuntu/backups -name "*.backup" -mtime +7 -exec gzip {} \;
```

## 🔒 Security Operations

### Credential Management

```bash
# Secure configuration files
chmod 600 config.json
chmod 600 targets.json

# Rotate SSH keys
ssh-keygen -t rsa -b 4096 -f ~/.ssh/backup_key_new
```

### Access Control

```bash
# Restrict backup directory access
chmod 750 /home/ubuntu/backups
chown ubuntu:ubuntu /home/ubuntu/backups

# Secure log files
chmod 640 /home/ubuntu/backup-logs/*.log
```

## 📚 Best Practices

### Daily Operations

1. **Monitor logs daily** for errors and warnings
2. **Check disk space** regularly
3. **Verify backup completion** via notifications
4. **Test restore procedures** monthly
5. **Update credentials** as needed

### Weekly Operations

1. **Review backup statistics** and trends
2. **Clean up old backups** according to retention policy
3. **Check system health** and performance
4. **Update documentation** if needed

### Monthly Operations

1. **Test complete restore** procedures
2. **Review and update** backup schedules
3. **Analyze backup patterns** and optimize
4. **Update system dependencies**

---

**Your backup system is now ready for reliable data protection!**
