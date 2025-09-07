#!/usr/bin/env python3
import sys
import json
import logging
from pathlib import Path

# Add the parent directory to Python path
sys.path.append(str(Path(__file__).parent.parent))

from helpers.telegram_notifier import TelegramNotifier

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_config():
    """Load configuration from config.json."""
    try:
        config_path = Path(__file__).parent.parent / 'config.json'
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load config.json: {str(e)}")
        sys.exit(1)

def main():
    """Test Telegram notifications."""
    try:
        # Load configuration
        config = load_config()
        
        # Initialize Telegram notifier
        notifier = TelegramNotifier(
            bot_token=config['telegram']['bot_token'],
            chat_id=config['telegram']['chat_id']
        )
        
        # Test 1: Simple message
        logger.info("Test 1: Sending simple message...")
        success = notifier.send_message("🔔 Test message from backup system")
        if success:
            logger.info("Test 1: Message sent successfully!")
        else:
            logger.error("Test 1: Failed to send message")
        
        # Test 2: Formatted message with special characters
        logger.info("Test 2: Sending formatted message with special characters...")
        test_report = {
            "target_name": "test_target (with special chars: _*[]()~`>#+-=|{}.!)",
            "type": "test_type",
            "start_time": 1234567890,
            "end_time": 1234567990,
            "files_processed": 10,
            "total_size": 1024 * 1024,  # 1MB
            "success": True,
            "errors": [
                "Error 1: File not found",
                "Error 2: Permission denied",
                "Error 3: Connection timeout"
            ]
        }
        message = notifier.format_backup_report(test_report)
        success = notifier.send_message(message, parse_mode='Markdown')
        if success:
            logger.info("Test 2: Formatted message sent successfully!")
        else:
            logger.error("Test 2: Failed to send formatted message")
        
        # Test 3: Restore report
        logger.info("Test 3: Sending restore report...")
        restore_report = {
            "target_name": "test_target",
            "type": "restore",
            "start_time": 1234567890,
            "end_time": 1234567990,
            "files_restored": 5,
            "success": True
        }
        message = notifier.format_restore_report(restore_report)
        success = notifier.send_message(message, parse_mode='Markdown')
        if success:
            logger.info("Test 3: Restore report sent successfully!")
        else:
            logger.error("Test 3: Failed to send restore report")
            
    except Exception as e:
        logger.error(f"Error in test script: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main() 