import paramiko
import os
from typing import Optional, Tuple, List
import logging

class SSHHelper:
    def __init__(self, host: str, username: str, key_path: str, 
                 port: int = 22, timeout: int = 30, sudo_password: Optional[str] = None):
        self.host = host
        self.username = username
        # Make key path absolute if it's not already
        self.key_path = os.path.abspath(key_path) if not os.path.isabs(key_path) else key_path
        self.port = port
        self.timeout = timeout
        self.sudo_password = sudo_password
        self.client = None
        self.logger = logging.getLogger(__name__)

    def connect(self) -> bool:
        """Establish SSH connection to the remote server."""
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Check if key file exists
            if not os.path.exists(self.key_path):
                self.logger.error(f"SSH key file not found: {self.key_path}")
                return False
            
            # Load the private key
            key = paramiko.RSAKey.from_private_key_file(self.key_path)
            
            # Connect to the server
            self.client.connect(
                hostname=self.host,
                username=self.username,
                pkey=key,
                port=self.port,
                timeout=self.timeout
            )
            return True
        except Exception as e:
            self.logger.error(f"SSH connection failed: {str(e)}")
            return False

    def disconnect(self):
        """Close the SSH connection."""
        if self.client:
            self.client.close()
            self.client = None

    def execute_command(self, command: str, use_sudo: bool = False) -> Tuple[int, str, str]:
        """
        Execute a command on the remote server.
        Returns (exit_code, stdout, stderr)
        """
        if not self.client:
            if not self.connect():
                return -1, "", "Connection failed"

        try:
            if use_sudo and self.sudo_password:
                command = f'echo "{self.sudo_password}" | sudo -S {command}'
            
            stdin, stdout, stderr = self.client.exec_command(command)
            exit_code = stdout.channel.recv_exit_status()
            
            return exit_code, stdout.read().decode(), stderr.read().decode()
        except Exception as e:
            self.logger.error(f"Command execution failed: {str(e)}")
            return -1, "", str(e)

    def copy_file(self, local_path: str, remote_path: str) -> bool:
        """Copy a file from local to remote using SFTP."""
        if not self.client:
            if not self.connect():
                return False

        try:
            sftp = self.client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            return True
        except Exception as e:
            self.logger.error(f"File copy failed: {str(e)}")
            return False

    def get_file(self, remote_path: str, local_path: str) -> bool:
        """Copy a file from remote to local using SFTP."""
        if not self.client:
            if not self.connect():
                return False

        try:
            sftp = self.client.open_sftp()
            sftp.get(remote_path, local_path)
            sftp.close()
            return True
        except Exception as e:
            self.logger.error(f"File retrieval failed: {str(e)}")
            return False

    def list_directory(self, remote_path: str) -> List[str]:
        """List contents of a remote directory."""
        if not self.client:
            if not self.connect():
                return []

        try:
            sftp = self.client.open_sftp()
            files = sftp.listdir(remote_path)
            sftp.close()
            return files
        except Exception as e:
            self.logger.error(f"Directory listing failed: {str(e)}")
            return []

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect() 