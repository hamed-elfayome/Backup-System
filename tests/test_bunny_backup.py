#!/usr/bin/env python3
import os
import sys
import json
import time
import logging
import tarfile
import datetime
import requests
import urllib.parse
from pathlib import Path
from typing import Dict, Any

# Add the project root directory to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# Import after adding to path
from backup_system.helpers.bunny_backup import BunnyBackup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_bunny.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_config() -> Dict[str, Any]:
    """Load configuration from config.json."""
    try:
        config_path = Path(__file__).parent.parent / 'config.json'
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load config.json: {str(e)}")
        sys.exit(1)

def load_targets() -> Dict[str, Any]:
    """Load targets from targets.json."""
    try:
        targets_path = Path(__file__).parent.parent / 'targets.json'
        with open(targets_path, 'r') as f:
            data = json.load(f)
            # Ensure we're getting the 'targets' array from the JSON
            if isinstance(data, dict) and 'targets' in data:
                return data['targets']
            return data  # If it's already an array
    except Exception as e:
        logging.error(f"Failed to load targets.json: {str(e)}")
        sys.exit(1)

def list_remote_files(storage_zone: str, access_key: str, path: str = "") -> Dict[str, Any]:
    """List files/directories at the given path in the storage zone."""
    try:
        # Construct URL (ensure trailing slash for directory listing)
        encoded_path = ""
        if path:
            # Split path into components and encode each one separately
            path_parts = path.strip('/').split('/')
            encoded_path = '/'.join(urllib.parse.quote(part) for part in path_parts)
        
        if encoded_path:
            url = f"https://storage.bunnycdn.com/{storage_zone}/{encoded_path}/"
        else:
            url = f"https://storage.bunnycdn.com/{storage_zone}/"
        
        headers = {"AccessKey": access_key}
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {str(e)}")
        if hasattr(e.response, 'text'):
            logger.error(f"Response: {e.response.text}")
        return []
    except Exception as e:
        logger.error(f"Failed to list directory: {str(e)}")
        return []

def main():
    """Main test function."""
    try:
        # Load configuration
        config = load_config()
        targets = load_targets()
        
        # Find Bunny target
        bunny_target = next((t for t in targets if t['type'] == 'bunny'), None)
        if not bunny_target:
            logging.error("No Bunny target found in targets.json")
            return 1
            
        logging.info(f"Found Bunny target: {bunny_target['name']}")
        
        # Test direct API access first
        logging.info("Testing direct API access...")
        logging.info(f"Storage Zone: {bunny_target['credentials']['storage_zone']}")
        logging.info(f"Access Key: {bunny_target['credentials']['access_read_key'][:8]}...")
        
        # Test direct API call
        url = f"https://storage.bunnycdn.com/{bunny_target['credentials']['storage_zone']}/"
        headers = {"AccessKey": bunny_target['credentials']['access_read_key']}
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        items = response.json()
        
        logging.info(f"Found {len(items)} files/directories in storage zone")
        for item in items[:5]:  # Show first 5 items
            logging.info(f"Sample item: {item.get('ObjectName')} (IsDirectory: {item.get('IsDirectory', False)})")
        
        # Initialize backup helper
        logging.info("Starting backup test...")
        backup = BunnyBackup(target=bunny_target, config=config)
        
        # Run backup
        result = backup.run()
        
        if not result['success']:
            logging.error(f"Backup failed: {result.get('error', 'Unknown error')}")
            if 'error' in result:
                logging.error(f"Error details: {result['error']}")
            return 1
            
        logging.info(f"Backup completed successfully!")
        logging.info(f"Files processed: {result['files_processed']}")
        logging.info(f"Total size: {result['total_size'] / (1024*1024):.2f} MB")
        logging.info(f"Archive path: {result['archive_path']}")
        logging.info(f"Time taken: {result['time_taken']:.2f} seconds")
        
        return 0
        
    except Exception as e:
        logging.error(f"Test failed: {str(e)}")
        import traceback
        logging.error(traceback.format_exc())
        return 1

if __name__ == "__main__":
    sys.exit(main()) 