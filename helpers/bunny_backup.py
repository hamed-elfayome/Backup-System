import os
import json
import time
import logging
import requests
import tarfile
from pathlib import Path
from typing import List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import threading
import urllib.parse
import sqlite3

class AtomicCounter:
    """Thread-safe counter for tracking progress"""
    def __init__(self):
        self.value = 0
        self._lock = threading.Lock()
    
    def increment(self):
        with self._lock:
            self.value += 1
            return self.value
    
    def get(self):
        with self._lock:
            return self.value

class BunnyBackup:
    def __init__(self, target: Dict[str, Any], config: Dict[str, Any]):
        self.target = target
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Extract credentials
        self.storage_zone = target['credentials']['storage_zone']
        self.access_read_key = target['credentials']['access_read_key']  # Read-only key for backup
        self.access_write_key = target['credentials']['access_write_key']  # Read-write key for restore
        self.host = target['credentials']['host']
        
        # Setup paths
        self.temp_dir = Path(config['temp_directory']) / target['name']
        self.backup_dir = Path(config['backup_directory']) / target['name']
        self.error_log = Path(config['log_directory']) / f"{target['name']}_errors.log"

        # Extract configuration parameters
        self.timeout = config.get('download_timeout', 60)  
        self.max_workers = config.get('max_workers', 10)  
        self.max_retries = config.get('max_retries', 3)  
        
        # Create directories if they don't exist
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize error log
        self.error_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self.error_log, 'w') as f:
            f.write(f"BunnyCDN Backup Errors - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
        
        # Initialize start time
        self.start_time = time.time()

    def _get_headers(self, read_only: bool = True) -> Dict[str, str]:
        """Get headers for Bunny.net API requests.
        
        Args:
            read_only: If True, use read-only key. If False, use read-write key.
        """
        return {
            "AccessKey": self.access_read_key if read_only else self.access_write_key,
            "Accept": "application/json"
        }

    def _list_remote(self, path: str = "") -> List[Dict[str, Any]]:
        """List files/directories at the given path in the storage zone."""
        try:
            # Construct URL (ensure trailing slash for directory listing)
            encoded_path = ""
            if path:
                # Split path into components and encode each one separately
                path_parts = path.strip('/').split('/')
                encoded_path = '/'.join(urllib.parse.quote(part) for part in path_parts)
            
            if encoded_path:
                url = f"https://storage.bunnycdn.com/{self.storage_zone}/{encoded_path}/"
            else:
                url = f"https://storage.bunnycdn.com/{self.storage_zone}/"
            
            # logging.info(f"Listing remote path: {url}")
            
            # Use read-only key for listing files
            headers = self._get_headers(read_only=True)
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            items = response.json()
            # logging.info(f"Found {len(items)} items in {path or 'root'}")
            
            return items
        except requests.exceptions.RequestException as e:
            self._log_error(path, "", f"API request failed: {str(e)}")
            if hasattr(e, 'response') and e.response:
                self._log_error(path, "", f"Response: {e.response.text}")
            return []
        except Exception as e:
            self._log_error(path, "", f"Failed to list directory: {str(e)}")
            return []

    def _log_error(self, dir_name, file_name, error_msg):
        """Log an error to the error log file."""
        with open(self.error_log, 'a') as f:
            f.write(f"Error downloading file: {os.path.join(dir_name, file_name)}\n")
            f.write(f"Error message: {error_msg}\n")
            f.write("-" * 80 + "\n")

    def _recurse_list(self, path: str = "", depth: int = 0, max_depth: int = None) -> List[Tuple[str, str]]:
        """Recursively collect all files in the storage zone under the given path."""
        if max_depth is not None and depth >= max_depth:
            return []
            
        # logging.info(f"Listing files in: {path or '(root)'}")
        
        try:
            items = self._list_remote(path)
            files = []
            directories = []
            
            for item in items:
                name = item["ObjectName"]
                is_dir = item.get("IsDirectory", False)
                # Determine full path relative to zone (no leading slash)
                rel_dir = path.strip("/") if path else ""
                
                if is_dir:
                    # Save directory for later processing
                    new_path = f"{rel_dir}/{name}" if rel_dir else name
                    directories.append((new_path, depth+1))
                else:
                    # Found a file
                    files.append((rel_dir, name))
            
            # Process directories with ThreadPoolExecutor for parallel directory listing
            if directories:
                with ThreadPoolExecutor(max_workers=min(self.max_workers, len(directories))) as executor:
                    futures = [executor.submit(self._recurse_list, d[0], d[1], max_depth) for d in directories]
                    for future in as_completed(futures):
                        try:
                            files.extend(future.result())
                        except Exception as e:
                            logging.error(f"Error in directory listing: {str(e)}")
            
            return files
            
        except Exception as e:
            logging.error(f"Error listing directory {path}: {str(e)}")
            return []

    def _download_file(self, dirpath: str, filename: str, temp_dir: Path) -> bool:
        """Download a single file from Bunny storage."""
        try:
            # Encode path components
            encoded_path = urllib.parse.quote(dirpath)
            encoded_filename = urllib.parse.quote(filename)
            
            # Construct URL with correct format
            url = f"https://storage.bunnycdn.com/{self.storage_zone}/{encoded_path}/{encoded_filename}"
            
            # Create local directory structure
            local_dir = temp_dir / dirpath
            local_dir.mkdir(parents=True, exist_ok=True)
            local_path = local_dir / filename
            
            # Download with retry logic
            max_retries = self.max_retries
            retry_delay = 1
            
            for attempt in range(max_retries):
                try:
                    response = requests.get(
                        url,
                        headers=self._get_headers(),
                        stream=True,
                        timeout=self.timeout
                    )
                    response.raise_for_status()
                    
                    # Save file
                    with open(local_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    
                    return True
                    
                except requests.exceptions.Timeout:
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay * (2 ** attempt))
                        continue
                    raise
                    
                except Exception as e:
                    self._log_error(dirpath, filename, str(e))
                    return False
                    
        except Exception as e:
            self._log_error(dirpath, filename, str(e))
            return False

    def _download_files_parallel(self, file_list: List[Tuple[str, str]], temp_dir: Path) -> bool:
        """Download files in parallel using ThreadPoolExecutor."""
        try:
            logging.info(f"Starting parallel download of {len(file_list)} files")
            
            # Create temp directory
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Download files in parallel
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                for dirpath, filename in file_list:
                    futures.append(executor.submit(self._download_file, dirpath, filename, temp_dir))
                
                # Wait for all downloads to complete
                for future in as_completed(futures):
                    try:
                        success = future.result()
                        if not success:
                            self._log_error("", "", "Failed to download file")
                            return False
                    except Exception as e:
                        self._log_error("", "", f"Download error: {str(e)}")
                        return False
            
            logging.info("All files downloaded successfully")
            return True
            
        except Exception as e:
            self._log_error("", "", f"Parallel download failed: {str(e)}")
            return False

    def _create_backup_archive(self, source_dir: Path) -> Path:
        """Create a tar.gz archive of the downloaded files."""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        archive_name = f"backup_{timestamp}.tar.gz"
        archive_path = self.backup_dir / archive_name
        
        logging.info(f"Creating backup archive: {archive_path}")
        
        try:
            with tarfile.open(archive_path, "w:gz") as tar:
                for root, dirs, files in os.walk(source_dir):
                    for file in files:
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, source_dir)
                        tar.add(full_path, arcname=rel_path)
            
            # Get archive size
            archive_size = os.path.getsize(archive_path)
            logging.info(f"Backup archive complete: {archive_path} ({archive_size/(1024*1024):.1f} MB)")
            return archive_path
            
        except Exception as e:
            logging.error(f"Error creating backup archive: {str(e)}")
            raise

    def _cleanup_old_backups(self):
        """Clean up old backups based on number_of_shots configuration."""
        try:
            # Get list of backup files
            backup_files = sorted(
                self.backup_dir.glob("*.tar.gz"),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            
            # Get number of shots from config
            number_of_shots = self.target.get('number_of_shots', 5)
            
            # Keep only the most recent number_of_shots backups
            if len(backup_files) > number_of_shots:
                # Get the database helper
                from helpers.db_helper import DBHelper
                db = DBHelper('backups.sqlite')
                
                # Mark old backups as inactive in the database
                for old_backup in backup_files[number_of_shots:]:
                    # Find the backup in the database by location
                    with sqlite3.connect('backups.sqlite') as conn:
                        cursor = conn.cursor()
                        cursor.execute('''
                            SELECT id FROM backup_history 
                            WHERE location = ?
                        ''', (str(old_backup),))
                        result = cursor.fetchone()
                        
                        if result:
                            backup_id = result[0]
                            db.mark_backup_inactive(backup_id)
                            logging.info(f"Marked backup {backup_id} as inactive")
                
                # Delete old backup files
                for old_backup in backup_files[number_of_shots:]:
                    try:
                        old_backup.unlink()
                        logging.info(f"Deleted old backup: {old_backup}")
                    except Exception as e:
                        self._log_error("", "", f"Failed to delete old backup {old_backup}: {str(e)}")
                        
        except Exception as e:
            self._log_error("", "", f"Error during backup cleanup: {str(e)}")

    def run(self) -> Dict[str, Any]:
        """Run the backup process."""
        try:
            # 1. Get full list of remote files
            logging.info("Listing files in storage zone...")
            remote_files = self._recurse_list()
            
            if not remote_files:
                logging.info("No files found in storage zone")
                return {
                    "success": False,
                    "error": "No files found in storage zone",
                    "files_processed": 0,
                    "total_size": 0,
                    "time_taken": time.time() - self.start_time,
                    "start_time": self.start_time,
                    "target_name": self.target['name'],
                    "type": self.target['type']
                }
            
            logging.info(f"Found {len(remote_files)} files to backup")
            
            # 2. Download files in parallel
            # logging.info("Starting parallel download...")
            temp_dir = self.temp_dir / f"temp_backup_{int(self.start_time)}"
            success = self._download_files_parallel(remote_files, temp_dir)
            
            if not success:
                return {
                    "success": False,
                    "error": "Failed to download files",
                    "files_processed": 0,
                    "total_size": 0,
                    "time_taken": time.time() - self.start_time,
                    "start_time": self.start_time,
                    "target_name": self.target['name'],
                    "type": self.target['type']
                }
            
            # 3. Create backup archive
            # logging.info("Creating backup archive...")
            archive_path = self._create_backup_archive(temp_dir)
            
            if not archive_path:
                return {
                    "success": False,
                    "error": "Failed to create backup archive",
                    "files_processed": 0,
                    "total_size": 0,
                    "time_taken": time.time() - self.start_time,
                    "start_time": self.start_time,
                    "target_name": self.target['name'],
                    "type": self.target['type']
                }
            
            # 4. Clean up old backups
            self._cleanup_old_backups()
            
            # 5. Clean up temp directory
            try:
                import shutil
                shutil.rmtree(temp_dir)
                logging.info(f"Cleaned up temp directory: {temp_dir}")
            except Exception as e:
                self._log_error("", "", f"Failed to clean up temp directory: {str(e)}")
            
            return {
                "success": True,
                "archive_path": str(archive_path),
                "files_processed": len(remote_files),
                "total_size": os.path.getsize(archive_path),
                "time_taken": time.time() - self.start_time,
                "start_time": self.start_time,
                "target_name": self.target['name'],
                "type": self.target['type']
            }
            
        except Exception as e:
            self._log_error("", "", f"Backup failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "files_processed": 0,
                "total_size": 0,
                "time_taken": time.time() - self.start_time,
                "start_time": self.start_time,
                "target_name": self.target['name'],
                "type": self.target['type']
            }