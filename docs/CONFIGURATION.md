# ⚙️ Configuration Guide

This guide provides comprehensive information about configuring the Backup System for your specific needs.

## 📋 Configuration Files

The system uses two main configuration files:

- **`config.json`**: System-wide settings and preferences
- **`targets.json`**: Backup target definitions and schedules

## 🔧 System Configuration (config.json)

### Basic Structure

```json
{
  "backup_directory": "/path/to/backups",
  "temp_directory": "/path/to/temp",
  "log_directory": "/path/to/logs",
  "db_path": "/path/to/backups.sqlite",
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

### Configuration Parameters

#### Directory Settings

| Parameter | Description | Default | Example |
|-----------|-------------|---------|---------|
| `backup_directory` | Main backup storage location | Required | `/home/ubuntu/backups` |
| `temp_directory` | Temporary files during backup | Required | `/tmp/backup-system` |
| `log_directory` | Log files storage | Required | `/home/ubuntu/backup-logs` |
| `db_path` | SQLite database location | Required | `/home/ubuntu/backup-system/backups.sqlite` |

#### Telegram Notifications

| Parameter | Description | Required | Example |
|-----------|-------------|----------|---------|
| `bot_token` | Telegram bot token | Yes | `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz` |
| `chat_id` | Telegram chat ID | Yes | `123456789` |

#### Performance Settings

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `max_workers` | Parallel backup threads | 10 | 1-50 |
| `health_max_workers` | Health check threads | 2 | 1-10 |
| `download_timeout` | Download timeout (seconds) | 120 | 30-600 |
| `max_retries` | Retry attempts on failure | 3 | 1-10 |

#### Monitoring Settings

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `disk_space_warning_threshold` | Disk usage warning (%) | 85 | 50-95 |
| `always_send_report` | Send reports even on success | true | true/false |
| `quiet_when_healthy` | Reduce notifications when healthy | false | true/false |

## 🎯 Backup Targets Configuration (targets.json)

### Target Types

The system supports multiple backup target types:

1. **Bunny.net Storage Zones** (`bunny`)
2. **Web Servers** (`website`)
3. **Local File Systems** (`local`)

### Common Target Properties

```json
{
  "id": 1,
  "name": "target-name",
  "type": "target-type",
  "days": ["Mon", "Wed", "Fri"],
  "number_of_shots": 7,
  "active": true
}
```

| Property | Description | Required | Options |
|----------|-------------|----------|---------|
| `id` | Unique target identifier | Yes | Integer |
| `name` | Human-readable target name | Yes | String |
| `type` | Backup target type | Yes | `bunny`, `website`, `local` |
| `days` | Backup schedule days | Yes | `["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]` |
| `number_of_shots` | Retention count | Yes | Integer (1-365) |
| `active` | Enable/disable target | Yes | `true`/`false` |

## 🌐 Bunny.net Storage Configuration

### Credentials Structure

```json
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
```

### Bunny.net Parameters

| Parameter | Description | Required | Example |
|-----------|-------------|----------|---------|
| `storage_zone` | Bunny.net storage zone name | Yes | `my-storage-zone` |
| `access_read_key` | Read access key | Yes | `abc123def456...` |
| `access_write_key` | Write access key | Yes | `xyz789uvw012...` |
| `host` | Bunny.net API host | Yes | `storage.bunnycdn.com` |

### Getting Bunny.net Credentials

1. **Log in to Bunny.net Dashboard**
2. **Navigate to Storage → Storage Zones**
3. **Select your storage zone**
4. **Go to Settings → API**
5. **Copy the Access Key and Storage Zone name**

## 🖥️ Web Server Configuration

### SSH-Based Server Backup

```json
{
  "id": 2,
  "name": "webserver1",
  "type": "website",
  "credentials": {
    "host": "192.168.1.100",
    "user": "ubuntu",
    "port": "22",
    "key": "/home/ubuntu/.ssh/id_rsa",
    "sudo_password": "your_sudo_password"
  },
  "paths": [
    "/var/www",
    "/etc/nginx",
    "/etc/php",
    "/var/lib/mysql"
  ],
  "days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
  "number_of_shots": 7,
  "active": true
}
```

### Web Server Parameters

| Parameter | Description | Required | Example |
|-----------|-------------|----------|---------|
| `host` | Server IP or hostname | Yes | `192.168.1.100` |
| `user` | SSH username | Yes | `ubuntu` |
| `port` | SSH port | No | `22` (default) |
| `key` | SSH private key path | Yes | `/home/ubuntu/.ssh/id_rsa` |
| `sudo_password` | Sudo password | Yes | `your_password` |
| `paths` | Directories to backup | Yes | `["/var/www", "/etc/nginx"]` |

### SSH Key Setup

1. **Generate SSH Key Pair**:
   ```bash
   ssh-keygen -t rsa -b 4096 -C "backup@yourdomain.com"
   ```

2. **Copy Public Key to Server**:
   ```bash
   ssh-copy-id -i ~/.ssh/id_rsa.pub user@server-ip
   ```

3. **Test Connection**:
   ```bash
   ssh -i ~/.ssh/id_rsa user@server-ip
   ```

## 📁 Local File System Configuration

### Local Directory Backup

```json
{
  "id": 3,
  "name": "local-files",
  "type": "local",
  "credentials": {
    "source_paths": [
      "/home/ubuntu/documents",
      "/home/ubuntu/projects"
    ],
    "exclude_patterns": [
      "*.tmp",
      "*.log",
      ".git/"
    ]
  },
  "days": ["Sun"],
  "number_of_shots": 30,
  "active": true
}
```

### Local Backup Parameters

| Parameter | Description | Required | Example |
|-----------|-------------|----------|---------|
| `source_paths` | Directories to backup | Yes | `["/home/user/docs"]` |
| `exclude_patterns` | Files to exclude | No | `["*.tmp", ".git/"]` |

## 📅 Schedule Configuration

### Day Options

```json
"days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
```

### Schedule Examples

#### Daily Backups
```json
"days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
```

#### Weekday Backups
```json
"days": ["Mon", "Tue", "Wed", "Thu", "Fri"]
```

#### Weekly Backups
```json
"days": ["Sun"]
```

#### Multiple Times Per Week
```json
"days": ["Mon", "Wed", "Fri"]
```

## 🔄 Retention Policies

### Number of Shots

The `number_of_shots` parameter controls how many backup copies to retain:

```json
"number_of_shots": 7  // Keep 7 backup copies
```

### Retention Examples

| Schedule | Shots | Retention Period |
|----------|-------|------------------|
| Daily | 7 | 1 week |
| Daily | 30 | 1 month |
| Daily | 90 | 3 months |
| Weekly | 12 | 3 months |
| Weekly | 52 | 1 year |

## 🔐 Security Best Practices

### File Permissions

```bash
# Secure configuration files
chmod 600 config.json
chmod 600 targets.json

# Secure SSH keys
chmod 600 /path/to/private/key
chmod 644 /path/to/public/key
```

### Credential Management

1. **Use Environment Variables** (Optional):
   ```bash
   export BUNNY_ACCESS_KEY="your_key_here"
   export TELEGRAM_BOT_TOKEN="your_token_here"
   ```

2. **Separate Credentials File**:
   ```json
   {
     "credentials": {
       "bunny_access_key": "${BUNNY_ACCESS_KEY}",
       "telegram_bot_token": "${TELEGRAM_BOT_TOKEN}"
     }
   }
   ```

### Network Security

- Use SSH keys instead of passwords
- Restrict SSH access by IP
- Use VPN for remote server access
- Enable firewall rules

## 📊 Advanced Configuration

### Custom Backup Paths

```json
{
  "paths": [
    "/var/www/html",
    "/etc/nginx/sites-available",
    "/etc/nginx/sites-enabled",
    "/var/lib/mysql",
    "/home/ubuntu/.ssh"
  ]
}
```

### Exclusion Patterns

```json
{
  "exclude_patterns": [
    "*.tmp",
    "*.log",
    "*.cache",
    ".git/",
    "node_modules/",
    "vendor/",
    "*.sql.gz"
  ]
}
```

### Performance Tuning

```json
{
  "max_workers": 20,           // Increase for faster backups
  "download_timeout": 300,     // Increase for slow connections
  "max_retries": 5,            // Increase for unreliable networks
  "health_max_workers": 4      // Increase for multiple disks
}
```

## 🧪 Configuration Testing

### Validate Configuration

```bash
# Test configuration syntax
python3 -c "
import json
with open('config.json') as f:
    config = json.load(f)
    print('✓ config.json is valid')

with open('targets.json') as f:
    targets = json.load(f)
    print('✓ targets.json is valid')
"
```

### Test Connections

```bash
# Test Bunny.net connection
python3 -c "
from helpers.bunny_backup import BunnyBackup
backup = BunnyBackup()
print('✓ Bunny.net connection successful')
"

# Test SSH connection
python3 -c "
from helpers.ssh_helper import SSHHelper
ssh = SSHHelper()
print('✓ SSH connection successful')
"
```

## 🔄 Configuration Updates

### Hot Reloading

The system automatically reloads configuration on each backup run. No restart required.

### Configuration Validation

The system validates configuration files on startup and reports any issues.

## 📚 Configuration Examples

### Complete Example: Multi-Target Setup

```json
{
  "targets": [
    {
      "id": 1,
      "name": "bunny-storage",
      "type": "bunny",
      "credentials": {
        "storage_zone": "my-storage-zone",
        "access_read_key": "abc123...",
        "access_write_key": "xyz789...",
        "host": "storage.bunnycdn.com"
      },
      "days": ["Mon", "Wed", "Fri"],
      "number_of_shots": 7,
      "active": true
    },
    {
      "id": 2,
      "name": "webserver",
      "type": "website",
      "credentials": {
        "host": "192.168.1.100",
        "user": "ubuntu",
        "key": "/home/ubuntu/.ssh/id_rsa",
        "sudo_password": "password"
      },
      "paths": ["/var/www", "/etc/nginx"],
      "days": ["Tue", "Thu"],
      "number_of_shots": 14,
      "active": true
    },
    {
      "id": 3,
      "name": "local-docs",
      "type": "local",
      "credentials": {
        "source_paths": ["/home/ubuntu/documents"],
        "exclude_patterns": ["*.tmp", ".git/"]
      },
      "days": ["Sun"],
      "number_of_shots": 30,
      "active": true
    }
  ]
}
```

---

**Configuration complete! Your backup system is ready to protect your data according to your specifications.**
