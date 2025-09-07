#!/usr/bin/env python3
import os
import sys
import json
import time
import logging
import tarfile
import datetime
import urllib.parse
from typing import Dict, Any, List, Optional
from helpers.bunny_backup import BunnyBackup
from helpers.website_backup import WebsiteBackup
from helpers.db_helper import DBHelper
from helpers.telegram_notifier import TelegramNotifier
import requests
from pathlib import Path
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn, TimeElapsedColumn
from rich.console import Console
from rich.panel import Panel
from rich import print as rprint

# Configure logging
script_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(script_dir, 'logs', 'restore.log')
os.makedirs(os.path.dirname(log_path), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_path),
        # logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Rich console
console = Console()

def load_config() -> Dict[str, Any]:
    """Load configuration from config.json."""
    try:
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, 'config.json')
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load config.json: {str(e)}")
        sys.exit(1)

def load_targets() -> Dict[str, Any]:
    """Load targets from targets.json."""
    try:
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        targets_path = os.path.join(script_dir, 'targets.json')
        with open(targets_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load targets.json: {str(e)}")
        sys.exit(1)

def get_available_backups(db: DBHelper, target_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Get list of available backups from the database."""
    backups = db.get_backup_history(target_id=target_id, active_only=True)
    return [
        {
            'id': b[0],
            'target_id': b[1],
            'target_name': b[2],
            'start_time': b[3],
            'location': b[5],
            'success': b[6],
            'active': b[7]
        }
        for b in backups
    ]

def restore_bunny_backup(backup_path: str, target: Dict[str, Any], 
                        config: Dict[str, Any], db: DBHelper, 
                        notifier: TelegramNotifier) -> bool:
    """Restore a Bunny.net storage backup."""
    start_time = time.time()
    report = {
        "target_name": target['name'],
        "type": target['type'],
        "start_time": start_time,
        "files_restored": 0,
        "total_size": 0,
        "errors": [],
        "success": False
    }

    try:
        # Initialize Bunny backup helper
        backup = BunnyBackup(target=target, config=config)
        logger.info(f"Initialized Bunny backup helper for {target['name']}")

        # Verify backup file exists
        if not os.path.exists(backup_path):
            error_msg = f"Backup file not found: {backup_path}"
            logger.error(error_msg)
            report["errors"].append(error_msg)
            return False

        # Extract backup to temporary directory
        temp_dir = Path(config['temp_directory']) / f"restore_{int(start_time)}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created temporary directory: {temp_dir}")

        with console.status("[bold green]Extracting backup archive...") as status:
            try:
                with tarfile.open(backup_path, 'r:gz') as tar:
                    tar.extractall(path=temp_dir)
                logger.info(f"Extracted backup to {temp_dir}")
            except Exception as e:
                error_msg = f"Failed to extract backup: {str(e)}"
                logger.error(error_msg)
                report["errors"].append(error_msg)
                return False

        # Collect all files to restore
        files_to_restore = []
        total_size = 0
        for root, _, files in os.walk(temp_dir):
            for file in files:
                local_path = os.path.join(root, file)
                remote_path = os.path.relpath(local_path, temp_dir)
                file_size = os.path.getsize(local_path)
                files_to_restore.append((local_path, remote_path, file_size))
                total_size += file_size

        # Show only one progress bar for the overall operation, not per file
        console.print("[cyan]Starting restore operation...")
        
        # Create a single progress bar for the overall operation
        with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]Restoring files... {task.completed}/{task.total}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeRemainingColumn(),
            TimeElapsedColumn(),
            console=console,
            transient=False,  # Keep the progress bar visible
            refresh_per_second=5  # Limit refresh rate to avoid flickering
        ) as progress:
            restore_task = progress.add_task("[cyan]Overall Progress", total=len(files_to_restore))
            
            # Process all files with a single progress bar
            for local_path, remote_path, file_size in files_to_restore:
                try:
                    # Log only to file, not console (to avoid cluttering the progress display)
                    # logger.info(f"Uploading {remote_path}")
                    
                    # Upload file to Bunny storage
                    url = f"https://storage.bunnycdn.com/{target['credentials']['storage_zone']}/{urllib.parse.quote(remote_path)}"
                    
                    with open(local_path, 'rb') as f:
                        response = requests.put(
                            url, 
                            headers=backup._get_headers(read_only=False), 
                            data=f,
                            timeout=30
                        )
                        response.raise_for_status()
                    
                    report["files_restored"] += 1
                    report["total_size"] += file_size
                    
                except Exception as e:
                    error_msg = f"Failed to restore {remote_path}: {str(e)}"
                    if hasattr(e, 'response') and e.response is not None:
                        error_msg += f"\nResponse: {e.response.text}"
                    logger.error(error_msg)
                    report["errors"].append(error_msg)
                
                # Update overall progress
                progress.update(restore_task, advance=1)

        # Clean up temporary directory
        with console.status("[bold yellow]Cleaning up temporary files...") as status:
            try:
                import shutil
                shutil.rmtree(temp_dir)
                logger.info(f"Cleaned up temp directory: {temp_dir}")
            except Exception as e:
                error_msg = f"Failed to clean up temp directory: {str(e)}"
                logger.error(error_msg)
                report["errors"].append(error_msg)

        # Update report
        report["end_time"] = time.time()
        report["time_taken"] = report["end_time"] - report["start_time"]
        report["success"] = len(report["errors"]) == 0
        
        # Log to database
        db.log_restore(
            backup_history_id=target['id'],
            success=report["success"],
            report=report
        )
        
        # Send notification
        message = notifier.format_restore_report(report)
        notifier.send_message(message, parse_mode='Markdown')
        
        # Display final status
        if report["success"]:
            console.print(Panel.fit(
                f"[green]✓ Restore completed successfully!\n"
                f"Files restored: {report['files_restored']}\n"
                f"Total size: {report['total_size']/1024:.1f}KB\n"
                f"Time taken: {report['time_taken']:.1f}s",
                title="Restore Status",
                border_style="green"
            ))
        else:
            console.print(Panel.fit(
                f"[red]✗ Restore completed with errors\n"
                f"Files restored: {report['files_restored']}\n"
                f"Errors: {len(report['errors'])}\n"
                f"Check logs for details",
                title="Restore Status",
                border_style="red"
            ))
        
        return report["success"]
        
    except Exception as e:
        error_msg = f"Error restoring Bunny backup: {str(e)}"
        logger.error(error_msg)
        report["errors"].append(error_msg)
        report["end_time"] = time.time()
        report["time_taken"] = report["end_time"] - report["start_time"]
        report["success"] = False
        
        # Log error to database
        db.log_restore(
            backup_history_id=target['id'],
            success=False,
            report=report
        )
        
        # Send error notification
        message = notifier.format_restore_report(report)
        notifier.send_message(message, parse_mode='Markdown')
        
        # Display error status
        console.print(Panel.fit(
            f"[red]✗ Fatal error during restore\n"
            f"Error: {str(e)}\n"
            f"Check logs for details",
            title="Restore Status",
            border_style="red"
        ))
        
        return False

def restore_website_backup(backup_path: str, target: Dict[str, Any], 
                          config: Dict[str, Any], db: DBHelper, 
                          notifier: TelegramNotifier) -> bool:
    """Restore a website server backup."""
    start_time = time.time()
    report = {
        "target_name": target['name'],
        "type": "website",
        "start_time": start_time,
        "files_restored": 0,
        "errors": [],
        "success": False
    }

    try:
        # Initialize website backup helper
        backup = WebsiteBackup(
            host=target['credentials']['host'],
            username=target['credentials']['user'],
            key_path=target['credentials']['key'],
            port=int(target['credentials'].get('port', 22)),
            sudo_password=target['credentials'].get('sudo_password'),
            temp_dir=config['temp_directory']
        )

        # Connect to remote server
        with backup.ssh_helper as ssh:
            # Create temporary directory on remote server
            remote_temp = f"/tmp/restore_{int(start_time)}"
            ssh.execute_command(f"mkdir -p {remote_temp}", use_sudo=True)

            # Upload backup file
            remote_backup = f"{remote_temp}/backup.tar.gz"
            if not ssh.copy_file(backup_path, remote_backup):
                report["errors"].append("Failed to upload backup file")
                return False

            # Extract backup
            cmd = f"tar -xzf {remote_backup} -C {remote_temp}"
            exit_code, stdout, stderr = ssh.execute_command(cmd, use_sudo=True)
            if exit_code != 0:
                report["errors"].append(f"Failed to extract backup: {stderr}")
                return False

            # Restore files to their original locations
            for path in target['paths']:
                try:
                    # Create directory if it doesn't exist
                    ssh.execute_command(f"mkdir -p {path}", use_sudo=True)

                    # Copy files from temporary directory
                    cmd = f"rsync -avz {remote_temp}/{os.path.basename(path)}/ {path}/"
                    exit_code, stdout, stderr = ssh.execute_command(cmd, use_sudo=True)
                    
                    if exit_code != 0:
                        report["errors"].append(f"Failed to restore {path}: {stderr}")
                        continue

                    # Count restored files
                    cmd = f"find {path} -type f | wc -l"
                    exit_code, stdout, stderr = ssh.execute_command(cmd)
                    if exit_code == 0:
                        report["files_restored"] += int(stdout.strip())

                except Exception as e:
                    report["errors"].append(f"Error restoring {path}: {str(e)}")

            # Clean up temporary files
            ssh.execute_command(f"rm -rf {remote_temp}", use_sudo=True)

        # Update report
        report["end_time"] = time.time()
        report["success"] = len(report["errors"]) == 0

        # Log to database
        db.log_restore(
            backup_history_id=backup_path,
            success=report["success"],
            report=report
        )

        # Send notification
        message = notifier.format_restore_report(report)
        notifier.send_message(message, parse_mode='Markdown')

        return report["success"]

    except Exception as e:
        report["errors"].append(str(e))
        report["end_time"] = time.time()
        return False

def main():
    """Main restore routine."""
    try:
        # Load configuration
        config = load_config()
        targets = load_targets()
        
        # Initialize helpers
        db = DBHelper(config['db_path'])
        notifier = TelegramNotifier(
            bot_token=config['telegram']['bot_token'],
            chat_id=config['telegram']['chat_id']
        )

        # Display available targets
        print("\nAvailable targets:")
        for i, target in enumerate(targets['targets'], 1):
            print(f"{i}. {target['name']} ({target['type']})")

        # Get target selection
        while True:
            try:
                target_choice = int(input("\nSelect target (number): "))
                if 1 <= target_choice <= len(targets['targets']):
                    selected_target = targets['targets'][target_choice - 1]
                    break
                print("Invalid selection. Please try again.")
            except ValueError:
                print("Please enter a valid number.")

        # Get list of available backups for selected target
        backups = get_available_backups(db, target_id=selected_target['id'])
        if not backups:
            print(f"\nNo backups available for {selected_target['name']}.")
            sys.exit(1)

        # Display available backups for selected target
        print(f"\nAvailable backups for {selected_target['name']}:")
        print("-" * 80)
        print(f"{'No.':<4} {'Date':<20} {'Time':<10} {'Status':<8} {'Size':<10}")
        print("-" * 80)
        
        for i, backup in enumerate(backups, 1):
            # Convert timestamp to readable format
            backup_time = datetime.datetime.fromtimestamp(backup['start_time'])
            date_str = backup_time.strftime('%Y-%m-%d')
            time_str = backup_time.strftime('%H:%M:%S')
            
            # Check if backup file exists
            file_exists = os.path.exists(backup['location'])
            status = "✓" if file_exists else "✗"
            
            # Get file size if exists
            if file_exists:
                size_bytes = os.path.getsize(backup['location'])
                if size_bytes < 1024 * 1024:  # Less than 1MB
                    size_str = f"{size_bytes/1024:.1f}KB"
                else:
                    size_str = f"{size_bytes/(1024*1024):.1f}MB"
            else:
                size_str = "N/A"
            
            print(f"{i:<4} {date_str:<20} {time_str:<10} {status:<8} {size_str:<10}")

        # Get backup selection
        while True:
            try:
                backup_choice = int(input("\nSelect backup to restore (number): "))
                if 1 <= backup_choice <= len(backups):
                    selected_backup = backups[backup_choice - 1]
                    
                    # Verify backup file exists
                    if not os.path.exists(selected_backup['location']):
                        print(f"\nError: Backup file not found: {selected_backup['location']}")
                        continue
                        
                    break
                print("Invalid selection. Please try again.")
            except ValueError:
                print("Please enter a valid number.")

        # Confirm restoration
        confirm = input(f"\nAre you sure you want to restore backup for {selected_target['name']}? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Restore cancelled.")
            sys.exit(0)

        # Perform restore
        print(f"\nStarting restore for {selected_target['name']}...")
        
        if selected_target['type'] == 'bunny':
            success = restore_bunny_backup(
                selected_backup['location'],
                selected_target,
                config,
                db,
                notifier
            )
        elif selected_target['type'] == 'website':
            success = restore_website_backup(
                selected_backup['location'],
                selected_target,
                config,
                db,
                notifier
            )
        else:
            print(f"Unknown target type: {selected_target['type']}")
            sys.exit(1)

        if success:
            print("\nRestore completed successfully!")
        else:
            print("\nRestore completed with errors. Check the logs for details.")

    except Exception as e:
        logger.error(f"Fatal error in restore routine: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()