import requests
import logging
import re
from typing import Optional, Dict, Any

class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.logger = logging.getLogger(__name__)

    def _escape_markdownv2(self, text: str) -> str:
        """Escape special characters for MarkdownV2 formatting."""
        # Characters that need to be escaped in MarkdownV2
        special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
        escaped_text = text
        for char in special_chars:
            escaped_text = escaped_text.replace(char, f'\\{char}')
        return escaped_text

    def send_message(self, message: str, parse_mode: Optional[str] = None) -> bool:
        """
        Send a message to the configured chat.
        Returns True if successful, False otherwise.
        """
        try:
            url = f"{self.base_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message
            }
            
            # Only add parse_mode if it's specified and the message contains formatting
            if parse_mode and any(char in message for char in ['*', '_', '`', '[']):
                data["parse_mode"] = parse_mode
            
            response = requests.post(url, data=data)
            
            if response.status_code == 400:
                # If the formatted message fails, try sending without formatting
                self.logger.warning("Formatted message failed, trying without formatting...")
                data["text"] = re.sub(r'[*_`\[\]]', '', message)  # Remove formatting characters
                data.pop("parse_mode", None)
                response = requests.post(url, data=data)
            
            response.raise_for_status()
            return True
        except Exception as e:
            self.logger.error(f"Failed to send Telegram message: {str(e)}")
            return False

    def format_backup_report(self, report: Dict[str, Any]) -> str:
        """Format a backup report into a readable message."""
        try:
            # Start with emojis (no escaping needed for emojis)
            message = "🔔 Backup Report\n\n"
            
            # Add target information (escape user-provided data)
            target_name = self._escape_markdownv2(str(report.get('target_name', 'Unknown')))
            target_type = self._escape_markdownv2(str(report.get('type', 'Unknown')))
            message += f"Target: {target_name}\n"
            message += f"Type: {target_type}\n"
            
            # Add timing information
            if 'start_time' in report and 'end_time' in report:
                duration = report['end_time'] - report['start_time']
                message += f"Duration: {duration:.1f} seconds\n"
            
            # Add file statistics
            if 'files_processed' in report:
                message += f"Files Processed: {report['files_processed']}\n"
            if 'total_size' in report:
                size_mb = report['total_size'] / (1024*1024)
                message += f"Total Size: {size_mb:.1f} MB\n"
            
            # Add success/failure status
            status = "✅ Success" if report.get('success', False) else "❌ Failed"
            message += f"Status: {status}\n"
            
            # Add error information if any
            if 'errors' in report and report['errors']:
                message += "\nErrors:\n"
                for error in report['errors'][:3]:  # Show first 3 errors
                    error_text = self._escape_markdownv2(str(error))
                    message += f"• {error_text}\n"
                if len(report['errors']) > 3:
                    message += f"• ... and {len(report['errors']) - 3} more errors\n"
            
            return message
        except Exception as e:
            self.logger.error(f"Error formatting backup report: {str(e)}")
            # Return a simple, unformatted message as fallback
            return f"🔔 Backup completed for {report.get('target_name', 'Unknown')}"

    def format_restore_report(self, report: Dict[str, Any]) -> str:
        """Format a restore report into a readable message."""
        try:
            # Start with emojis (no escaping needed for emojis)
            message = "🔄 Restore Report\n\n"
            
            # Add target information (escape user-provided data)
            target_name = self._escape_markdownv2(str(report.get('target_name', 'Unknown')))
            target_type = self._escape_markdownv2(str(report.get('type', 'Unknown')))
            message += f"Target: {target_name}\n"
            message += f"Type: {target_type}\n"
            
            # Add timing information
            if 'start_time' in report and 'end_time' in report:
                duration = report['end_time'] - report['start_time']
                message += f"Duration: {duration:.1f} seconds\n"
            
            # Add restore statistics
            if 'files_restored' in report:
                message += f"Files Restored: {report['files_restored']}\n"
            
            # Add success/failure status
            status = "✅ Success" if report.get('success', False) else "❌ Failed"
            message += f"Status: {status}\n"
            
            # Add error information if any
            if 'errors' in report and report['errors']:
                message += "\nErrors:\n"
                for error in report['errors'][:3]:  # Show first 3 errors
                    error_text = self._escape_markdownv2(str(error))
                    message += f"• {error_text}\n"
                if len(report['errors']) > 3:
                    message += f"• ... and {len(report['errors']) - 3} more errors\n"
            
            return message
        except Exception as e:
            self.logger.error(f"Error formatting restore report: {str(e)}")
            # Return a simple, unformatted message as fallback
            return f"🔄 Restore completed for {report.get('target_name', 'Unknown')}" 