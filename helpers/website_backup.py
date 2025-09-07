import os
import time
import logging
import tarfile
from datetime import datetime
from typing import List, Dict, Any, Tuple
from .ssh_helper import SSHHelper

class WebsiteBackup:
    def __init__(self, host: str, username: str, key_path: str, 
                 port: int = 22, sudo_password: str = None, temp_dir: str = None):
        self.host = host
        self.username = username
        self.key_path = key_path
        self.port = port
        self.sudo_password = sudo_password
        self.temp_dir = temp_dir
        self.logger = logging.getLogger(__name__)

    def create_backup(self, target_name: str, paths: List[str]) -> Tuple[bool, Dict[str, Any]]:
        """
        Create a backup of the specified paths on the remote server.
        Returns (success, report)
        """
        start_time = time.time()
        report = {
            "target_name": target_name,
            "type": "website",
            "start_time": start_time,
            "files_processed": 0,
            "total_size": 0,
            "errors": [],
            "success": False
        }

        try:
            # Create temporary directory for this backup
            temp_backup_dir = os.path.join(self.temp_dir, f"website_{target_name}_{int(start_time)}")
            os.makedirs(temp_backup_dir, exist_ok=True)

            # Connect to remote server
            with SSHHelper(
                host=self.host,
                username=self.username,
                key_path=self.key_path,
                port=self.port,
                sudo_password=self.sudo_password
            ) as ssh:
                # Create temporary directory on remote server
                remote_temp = f"/tmp/backup_{int(start_time)}"
                ssh.execute_command(f"mkdir -p {remote_temp}", use_sudo=True)

                # Copy each path to temporary directory
                for path in paths:
                    try:
                        # Create directory structure
                        ssh.execute_command(f"mkdir -p {remote_temp}{path}", use_sudo=True)
                        
                        # Copy files using rsync
                        cmd = f"rsync -avz {path}/ {remote_temp}{path}/"
                        exit_code, stdout, stderr = ssh.execute_command(cmd, use_sudo=True)
                        
                        if exit_code != 0:
                            report["errors"].append(f"Failed to copy {path}: {stderr}")
                            continue
                        
                        # Count files in the copied directory
                        cmd = f"find {remote_temp}{path} -type f | wc -l"
                        exit_code, stdout, stderr = ssh.execute_command(cmd)
                        if exit_code == 0:
                            report["files_processed"] += int(stdout.strip())
                    except Exception as e:
                        report["errors"].append(f"Error processing {path}: {str(e)}")

                # Create tar archive on remote server
                remote_tar = f"{remote_temp}.tar.gz"
                cmd = f"tar -czf {remote_tar} -C {remote_temp} ."
                exit_code, stdout, stderr = ssh.execute_command(cmd, use_sudo=True)
                
                if exit_code != 0:
                    report["errors"].append(f"Failed to create tar archive: {stderr}")
                    return False, report

                # Download the tar archive
                local_tar = os.path.join(temp_backup_dir, f"{target_name}.tar.gz")
                if not ssh.get_file(remote_tar, local_tar):
                    report["errors"].append("Failed to download tar archive")
                    return False, report

                # Clean up remote temporary files
                ssh.execute_command(f"rm -rf {remote_temp} {remote_tar}", use_sudo=True)

            # Update report
            report["end_time"] = time.time()
            report["total_size"] = os.path.getsize(local_tar)
            report["success"] = len(report["errors"]) == 0
            report["backup_path"] = local_tar

            return report["success"], report

        except Exception as e:
            report["errors"].append(str(e))
            report["end_time"] = time.time()
            return False, report

    def cleanup_old_backups(self, target_name: str, keep_count: int) -> List[str]:
        """
        Remove old backup files, keeping only the specified number of most recent ones.
        Returns list of removed backup paths.
        """
        try:
            # List all backup files for this target
            backup_pattern = f"website_{target_name}_*.tar.gz"
            backup_files = [f for f in os.listdir(self.temp_dir) if f.startswith(f"website_{target_name}") and f.endswith(".tar.gz")]
            
            if len(backup_files) <= keep_count:
                return []

            # Sort by modification time (newest first)
            backup_files.sort(key=lambda x: os.path.getmtime(os.path.join(self.temp_dir, x)), reverse=True)
            
            # Remove old backups
            removed = []
            for old_backup in backup_files[keep_count:]:
                backup_path = os.path.join(self.temp_dir, old_backup)
                try:
                    os.remove(backup_path)
                    removed.append(backup_path)
                except Exception as e:
                    self.logger.error(f"Failed to remove old backup {old_backup}: {str(e)}")
            
            return removed
        except Exception as e:
            self.logger.error(f"Failed to cleanup old backups: {str(e)}")
            return [] 