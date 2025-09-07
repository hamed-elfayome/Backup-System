#!/usr/bin/env python3
import os
import sys
import json
import time
import logging
import datetime
from typing import Dict, Any
from helpers.bunny_backup import BunnyBackup
from helpers.website_backup import WebsiteBackup
from helpers.db_helper import DBHelper
from helpers.telegram_notifier import TelegramNotifier
from helpers.disk_health_monitor import process_disk_health_check

# Configure logging
script_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(script_dir, 'logs', 'backup.log')
os.makedirs(os.path.dirname(log_path), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_path),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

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

def should_run_today(target: Dict[str, Any]) -> bool:
    """Check if backup should run today for this target."""
    if not target.get('active', False):
        return False
    
    today = datetime.datetime.now().strftime('%a')
    return today in target.get('days', [])

def process_bunny_target(target: Dict[str, Any], config: Dict[str, Any], 
                        db: DBHelper, notifier: TelegramNotifier) -> bool:
    """Process a Bunny.net storage target."""
    try:
        # Initialize Bunny backup helper
        backup = BunnyBackup(target=target, config=config)
        
        # Run backup
        report = backup.run()
        
        # Log to database
        db.log_backup(
            target_id=target['id'],
            target_name=target['name'],
            start_time=report['start_time'],
            location=report['archive_path'],
            success=report['success'],
            report=report
        )
        
        # Send notification
        message = notifier.format_backup_report(report)
        notifier.send_message(message, parse_mode='Markdown')
        
        return report['success']
    except Exception as e:
        logger.error(f"Error processing Bunny target {target['name']}: {str(e)}")
        return False

def process_website_target(target: Dict[str, Any], config: Dict[str, Any], 
                          db: DBHelper, notifier: TelegramNotifier) -> bool:
    """Process a website server target."""
    try:
        backup = WebsiteBackup(
            host=target['credentials']['host'],
            username=target['credentials']['user'],
            key_path=target['credentials']['key'],
            port=int(target['credentials'].get('port', 22)),
            sudo_password=target['credentials'].get('sudo_password'),
            temp_dir=config['temp_directory']
        )
        
        success, report = backup.create_backup(target['name'], target['paths'])
        
        # Log to database
        db.log_backup(
            target_id=target['id'],
            target_name=target['name'],
            start_time=report['start_time'],
            location=report['backup_path'],
            success=success,
            report=report
        )
        
        # Send notification
        message = notifier.format_backup_report(report)
        notifier.send_message(message, parse_mode='Markdown')
        
        # Cleanup old backups
        backup.cleanup_old_backups(target['name'], target['number_of_shots'])
        
        return success
    except Exception as e:
        logger.error(f"Error processing website target {target['name']}: {str(e)}")
        return False

def main():
    """Main backup routine."""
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

        logger.info("Running disk health check...")
        disk_health_success = process_disk_health_check(config, db, notifier)
        if not disk_health_success:
            logger.warning("Disk health check reported issues, but continuing with backup process")
        
        # Process each target
        success_count = 0
        total_targets = 0
        
        for target in targets['targets']:
            if not should_run_today(target):
                logger.info(f"Skipping target {target['name']} - not scheduled for today")
                continue
            
            total_targets += 1
            logger.info(f"Processing target: {target['name']}")
            
            if target['type'] == 'bunny':
                success = process_bunny_target(target, config, db, notifier)
            elif target['type'] == 'website':
                success = process_website_target(target, config, db, notifier)
            else:
                logger.error(f"Unknown target type: {target['type']}")
                continue
            
            if success:
                success_count += 1
        
        # Send final summary
        summary = f"Backup Summary:\n\n"
        summary += f"Total targets processed: {total_targets}\n"
        summary += f"Successful backups: {success_count}\n"
        summary += f"Failed backups: {total_targets - success_count}\n"
        
        notifier.send_message(summary)
        
    except Exception as e:
        logger.error(f"Fatal error in main backup routine: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main() 