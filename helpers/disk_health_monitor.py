import os
import re
import json
import time
import logging
import subprocess
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime
from pathlib import Path
import socket
import psutil

class DiskHealthMonitor:
    def __init__(self, config: Dict[str, Any], telegram_notifier=None):
        """Initialize the disk health monitor.
        
        Args:
            config: The configuration dictionary
            telegram_notifier: Optional telegram notifier instance
        """
        self.start_time = time.time()
        self.config = config
        self.hostname = socket.gethostname()
        self.logger = logging.getLogger(__name__)
        
        # Use provided telegram notifier or None
        self.telegram = telegram_notifier
        
        # Setup paths for reports (use log_directory from config)
        log_dir = Path(self.config.get('log_directory', 'logs'))
        self.report_dir = log_dir / 'disk_health'
        os.makedirs(self.report_dir, exist_ok=True)
        
    def _run_command(self, command: List[str]) -> Tuple[bool, str]:
        """Run a shell command and return the output."""
        try:
            self.logger.debug(f"Running command: {' '.join(command)}")
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return True, result.stdout
            else:
                self.logger.warning(f"Command failed with code {result.returncode}: {result.stderr}")
                return False, result.stderr
        except Exception as e:
            self.logger.error(f"Error executing command: {str(e)}")
            return False, str(e)

    def check_raid_status(self) -> Dict[str, Any]:
        """Check the status of software RAID arrays."""
        try:
            # Check if mdadm is installed
            success, _ = self._run_command(["which", "mdadm"])
            if not success:
                return {
                    "success": False,
                    "error": "mdadm not installed",
                    "arrays": []
                }
            
            # Get list of RAID arrays
            success, mdstat = self._run_command(["cat", "/proc/mdstat"])
            if not success:
                return {
                    "success": False,
                    "error": "Failed to read /proc/mdstat",
                    "arrays": []
                }
            
            # Parse mdstat output to get array names
            array_names = []
            for line in mdstat.splitlines():
                if re.match(r'^md\d+\s+:', line):
                    array_name = line.split(':')[0].strip()
                    array_names.append(array_name)
            
            if not array_names:
                return {
                    "success": True,
                    "arrays": [],
                    "message": "No RAID arrays found"
                }
            
            # Get detailed info for each array
            arrays = []
            for array_name in array_names:
                success, detail = self._run_command(["mdadm", "--detail", f"/dev/{array_name}"])
                if success:
                    # Extract array information
                    array_info = {
                        "name": array_name,
                        "state": "unknown",
                        "level": "unknown",
                        "devices": [],
                        "degraded": False
                    }
                    
                    # Parse the detail output
                    for line in detail.splitlines():
                        line = line.strip()
                        
                        # Get array state
                        if "State :" in line:
                            array_info["state"] = line.split(":", 1)[1].strip()
                            if "degraded" in array_info["state"].lower():
                                array_info["degraded"] = True
                        
                        # Get RAID level
                        elif "Raid Level :" in line:
                            array_info["level"] = line.split(":", 1)[1].strip()
                        
                        # Get array devices
                        elif re.match(r'^\s*\d+\s+\d+\s+\d+\s+\d+\s+/dev/[a-zA-Z0-9]+', line):
                            parts = line.split()
                            device = parts[-1]
                            state = "active"
                            if "[F]" in line:  # Failed disk
                                state = "failed"
                            elif "[S]" in line:  # Spare disk
                                state = "spare"
                            
                            array_info["devices"].append({
                                "device": device,
                                "state": state
                            })
                    
                    arrays.append(array_info)
                else:
                    arrays.append({
                        "name": array_name,
                        "state": "error",
                        "error": f"Failed to get details: {detail}",
                        "degraded": True
                    })
            
            # Determine overall RAID health
            any_degraded = any(array["degraded"] for array in arrays)
            
            return {
                "success": True,
                "healthy": not any_degraded,
                "arrays": arrays
            }
            
        except Exception as e:
            self.logger.error(f"Error checking RAID status: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "arrays": []
            }

    def check_disk_smart(self) -> Dict[str, Any]:
        """Check SMART status of physical disks."""
        try:
            # Check if smartctl is installed
            success, _ = self._run_command(["which", "smartctl"])
            if not success:
                return {
                    "success": False,
                    "error": "smartctl not installed",
                    "disks": []
                }
            
            # Get list of physical disks
            disks = []
            success, lsblk_output = self._run_command(["lsblk", "-d", "-o", "NAME,TYPE", "--json"])
            
            if success:
                lsblk_data = json.loads(lsblk_output)
                for device in lsblk_data.get("blockdevices", []):
                    if device["type"] == "disk" and not device["name"].startswith(("loop", "sr")):
                        disks.append(device["name"])
            else:
                # Fallback to simpler detection if lsblk fails
                success, ls_output = self._run_command(["ls", "/dev/sd*"])
                if success:
                    for line in ls_output.splitlines():
                        if re.match(r'/dev/sd[a-z]$', line):
                            disks.append(line.split('/')[-1])
            
            # Check SMART status for each disk
            disk_status = []
            for disk in disks:
                disk_info = {
                    "device": f"/dev/{disk}",
                    "smart_supported": False,
                    "smart_enabled": False,
                    "smart_healthy": False,
                    "attributes": []
                }
                
                # Check if SMART is supported
                success, output = self._run_command(["smartctl", "-i", f"/dev/{disk}"])
                if success:
                    if "SMART support is: Available" in output:
                        disk_info["smart_supported"] = True
                    
                    if "SMART support is: Enabled" in output:
                        disk_info["smart_enabled"] = True
                
                # Get SMART health status
                if disk_info["smart_supported"] and disk_info["smart_enabled"]:
                    success, health = self._run_command(["smartctl", "-H", f"/dev/{disk}"])
                    if success:
                        disk_info["smart_healthy"] = "PASSED" in health or "OK" in health
                    
                    # Get important SMART attributes
                    success, attrs = self._run_command(["smartctl", "-A", f"/dev/{disk}"])
                    if success:
                        # Extract key attributes
                        important_attrs = [
                            "Reallocated_Sector_Ct",
                            "Current_Pending_Sector",
                            "Offline_Uncorrectable",
                            "UDMA_CRC_Error_Count",
                            "Temperature_Celsius"
                        ]
                        
                        for line in attrs.splitlines():
                            for attr in important_attrs:
                                if attr in line:
                                    parts = re.split(r'\s+', line.strip())
                                    if len(parts) >= 10:
                                        raw_value = parts[9]
                                        disk_info["attributes"].append({
                                            "name": attr,
                                            "value": raw_value
                                        })
                
                disk_status.append(disk_info)
            
            # Determine overall disk health
            all_healthy = all(
                (not disk["smart_supported"]) or 
                (not disk["smart_enabled"]) or 
                disk["smart_healthy"] 
                for disk in disk_status
            )
            
            return {
                "success": True,
                "healthy": all_healthy,
                "disks": disk_status
            }
            
        except Exception as e:
            self.logger.error(f"Error checking SMART status: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "disks": []
            }

    def check_disk_space(self) -> Dict[str, Any]:
        """Check available disk space on all mounted filesystems."""
        try:
            partitions = psutil.disk_partitions(all=False)
            
            filesystem_status = []
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    
                    filesystem_status.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "fstype": partition.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent_used": usage.percent,
                        "warning": usage.percent > self.config.get("disk_space_warning_threshold", 80)
                    })
                except PermissionError:
                    # Skip file systems we can't access
                    continue
            
            # Determine if any filesystem is nearly full
            any_warnings = any(fs["warning"] for fs in filesystem_status)
            
            return {
                "success": True,
                "healthy": not any_warnings,
                "filesystems": filesystem_status
            }
            
        except Exception as e:
            self.logger.error(f"Error checking disk space: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "filesystems": []
            }

    def check_io_stats(self) -> Dict[str, Any]:
        """Check disk I/O statistics."""
        try:
            # Get disk I/O counters
            io_counters = psutil.disk_io_counters(perdisk=True)
            
            disk_io = []
            for disk_name, counters in io_counters.items():
                # Skip non-physical disks
                if disk_name.startswith(("loop", "dm-")):
                    continue
                
                disk_io.append({
                    "device": disk_name,
                    "read_count": counters.read_count,
                    "write_count": counters.write_count,
                    "read_bytes": counters.read_bytes,
                    "write_bytes": counters.write_bytes,
                    "read_time": counters.read_time,
                    "write_time": counters.write_time
                })
            
            return {
                "success": True,
                "io_stats": disk_io
            }
            
        except Exception as e:
            self.logger.error(f"Error checking I/O stats: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "io_stats": []
            }

    def run_health_check(self) -> Dict[str, Any]:
        """Run all disk health checks and compile results."""
        report = {
            "hostname": self.hostname,
            "timestamp": datetime.now().isoformat(),
            "success": True,
            "healthy": True,
            "start_time": self.start_time,
            "end_time": time.time(),
            "checks": {}
        }
        
        # Check RAID status
        raid_status = self.check_raid_status()
        report["checks"]["raid"] = raid_status
        if not raid_status.get("success", False) or not raid_status.get("healthy", True):
            report["healthy"] = False
        
        # Check disk SMART status
        smart_status = self.check_disk_smart()
        report["checks"]["smart"] = smart_status
        if not smart_status.get("success", False) or not smart_status.get("healthy", True):
            report["healthy"] = False
        
        # Check disk space
        space_status = self.check_disk_space()
        report["checks"]["disk_space"] = space_status
        if not space_status.get("success", False) or not space_status.get("healthy", True):
            report["healthy"] = False
        
        # Check I/O stats (informational only)
        io_stats = self.check_io_stats()
        report["checks"]["io_stats"] = io_stats
        
        # Save the report
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        report_path = os.path.join(self.report_dir, f"disk_health_{timestamp}.json")
        
        try:
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            self.logger.info(f"Saved report to {report_path}")
        except Exception as e:
            self.logger.error(f"Failed to save report: {str(e)}")
        
        return report

    def format_telegram_report(self, report: Dict[str, Any]) -> str:
        """Format the health check report for Telegram."""
        try:
            # Start with emojis and server info
            status_emoji = "✅" if report.get("healthy", False) else "❌"
            message = f"{status_emoji} *Disk Health Report*\n\n"
            message += f"*Server:* `{self.hostname}`\n"
            message += f"*Time:* `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`\n\n"
            
            # Add overall status
            health_status = "HEALTHY" if report.get("healthy", False) else "ISSUES DETECTED"
            message += f"*Status:* `{health_status}`\n\n"
            
            # RAID status
            raid_status = report["checks"].get("raid", {})
            if raid_status.get("success", False):
                if "arrays" in raid_status and raid_status["arrays"]:
                    message += "*RAID Status:*\n"
                    for array in raid_status["arrays"]:
                        array_emoji = "✅" if not array.get("degraded", False) else "❌"
                        message += f"{array_emoji} {array['name']}: `{array.get('state', 'Unknown')}`\n"
                        
                        # Show devices with issues
                        problem_devices = []
                        for device in array.get("devices", []):
                            if device.get("state", "") != "active":
                                problem_devices.append(f"{device['device']} ({device['state']})")
                        
                        if problem_devices:
                            message += f"   Issues: {', '.join(problem_devices)}\n"
                else:
                    message += "*RAID Status:* No arrays found\n"
            else:
                message += f"*RAID Status:* Error - {raid_status.get('error', 'Unknown error')}\n"
            
            message += "\n"
            
            # SMART Status
            smart_status = report["checks"].get("smart", {})
            if smart_status.get("success", False):
                if "disks" in smart_status and smart_status["disks"]:
                    message += "*SMART Status:*\n"
                    for disk in smart_status["disks"]:
                        if disk["smart_supported"] and disk["smart_enabled"]:
                            disk_emoji = "✅" if disk["smart_healthy"] else "❌"
                            message += f"{disk_emoji} {disk['device']}: `{'HEALTHY' if disk['smart_healthy'] else 'FAILING'}`\n"
                            
                            # Show important attributes with issues
                            for attr in disk.get("attributes", []):
                                if attr["name"] == "Temperature_Celsius" and attr["value"] != "0":
                                    message += f"   Temp: {attr['value']}°C\n"
                                elif attr["name"] != "Temperature_Celsius" and int(attr["value"]) > 0:
                                    message += f"   {attr['name']}: {attr['value']}\n"
                        else:
                            message += f"⚠️ {disk['device']}: SMART not available\n"
                else:
                    message += "*SMART Status:* No disks found\n"
            else:
                message += f"*SMART Status:* Error - {smart_status.get('error', 'Unknown error')}\n"
            
            message += "\n"
            
            # Disk space
            space_status = report["checks"].get("disk_space", {})
            if space_status.get("success", False):
                message += "*Disk Space:*\n"
                
                # Show filesystems with high usage first
                filesystems = sorted(
                    space_status.get("filesystems", []),
                    key=lambda x: x.get("percent_used", 0),
                    reverse=True
                )
                
                for fs in filesystems[:5]:  # Show top 5 by usage
                    fs_emoji = "⚠️" if fs.get("warning", False) else "✅"
                    message += f"{fs_emoji} {fs['mountpoint']}: `{fs['percent_used']}%` used "
                    message += f"({fs['used_gb']}/{fs['total_gb']} GB)\n"
                
                if len(filesystems) > 5:
                    message += f"...and {len(filesystems) - 5} more filesystems\n"
            else:
                message += f"*Disk Space:* Error - {space_status.get('error', 'Unknown error')}\n"
            
            # Duration
            duration = report["end_time"] - report["start_time"]
            message += f"\n_Report generated in {duration:.1f} seconds_"
            
            return message
        except Exception as e:
            self.logger.error(f"Error formatting Telegram report: {str(e)}")
            # Fallback to simpler report
            health_status = "HEALTHY" if report.get("healthy", False) else "ISSUES DETECTED"
            return f"Disk Health Report: {health_status} on {self.hostname}"

    def send_report(self, report: Dict[str, Any]) -> bool:
        """Send the health check report via Telegram."""
        if not self.telegram:
            self.logger.warning("No Telegram notifier provided, skipping notification")
            return False
            
        try:
            message = self.format_telegram_report(report)
            
            # Only send complete report if there are issues or if configured to send always
            if (not report.get("healthy", False)) or self.config.get("always_send_report", False):
                return self.telegram.send_message(message, parse_mode="Markdown")
            # Otherwise send a simple "all healthy" message if not in quiet mode
            elif not self.config.get("quiet_when_healthy", False):
                simple_message = f"✅ Disk health check on {self.hostname} completed: All systems healthy"
                return self.telegram.send_message(simple_message)
            # In quiet mode and healthy, don't send anything
            else:
                self.logger.info("System healthy and quiet_when_healthy enabled. Not sending notification.")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to send report: {str(e)}")
            return False


def process_disk_health_check(config: Dict[str, Any], db=None, notifier=None) -> bool:
    """Process disk health check as a standalone function.
    
    Args:
        config: Configuration dictionary
        db: Optional database helper
        notifier: Optional telegram notifier
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Initialize the monitor
        monitor = DiskHealthMonitor(config=config, telegram_notifier=notifier)
        
        # Run the health check
        report = monitor.run_health_check()
        
        # Send notification if necessary
        if notifier:
            monitor.send_report(report)
            
        # Log to database if available
        # if db:
        #     db.log_health_check(
        #         check_type="disk_health",
        #         start_time=report["start_time"],
        #         report_path=os.path.join(monitor.report_dir, f"disk_health_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.json"),
        #         success=report["success"],
        #         healthy=report["healthy"],
        #         report=report
        #     )
            
        return report["success"]
    except Exception as e:
        logging.error(f"Error in disk health check: {str(e)}")
        return False