import sqlite3
import json
from datetime import datetime
import os

class DBHelper:
    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database with required tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create backup_history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS backup_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    target_id INTEGER NOT NULL,
                    target_name TEXT NOT NULL,
                    start_time TIMESTAMP NOT NULL,
                    end_time TIMESTAMP,
                    location TEXT NOT NULL,
                    success BOOLEAN DEFAULT FALSE,
                    active BOOLEAN DEFAULT TRUE,
                    report TEXT
                )
            ''')
            
            # Create restore_history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS restore_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    backup_history_id INTEGER NOT NULL,
                    end_time TIMESTAMP NOT NULL,
                    success BOOLEAN DEFAULT FALSE,
                    report TEXT,
                    FOREIGN KEY (backup_history_id) REFERENCES backup_history(id)
                )
            ''')
            
            conn.commit()

    def log_backup(self, target_id, target_name, start_time, location, success, report):
        """Log a backup operation to the database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO backup_history 
                (target_id, target_name, start_time, end_time, location, success, active, report)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                target_id,
                target_name,
                start_time,
                datetime.now().isoformat(),
                location,
                success,
                True,  # New backups are active by default
                json.dumps(report)
            ))
            conn.commit()
            return cursor.lastrowid

    def mark_backup_inactive(self, backup_id):
        """Mark a backup as inactive."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE backup_history 
                SET active = FALSE 
                WHERE id = ?
            ''', (backup_id,))
            conn.commit()

    def get_backup_history(self, target_id=None, limit=10, active_only=True):
        """Retrieve backup history, optionally filtered by target_id and active status."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if target_id:
                if active_only:
                    cursor.execute('''
                        SELECT * FROM backup_history 
                        WHERE target_id = ? AND active = TRUE
                        ORDER BY start_time DESC 
                        LIMIT ?
                    ''', (target_id, limit))
                else:
                    cursor.execute('''
                        SELECT * FROM backup_history 
                        WHERE target_id = ? 
                        ORDER BY start_time DESC 
                        LIMIT ?
                    ''', (target_id, limit))
            else:
                if active_only:
                    cursor.execute('''
                        SELECT * FROM backup_history 
                        WHERE active = TRUE
                        ORDER BY start_time DESC 
                        LIMIT ?
                    ''', (limit,))
                else:
                    cursor.execute('''
                        SELECT * FROM backup_history 
                        ORDER BY start_time DESC 
                        LIMIT ?
                    ''', (limit,))
            return cursor.fetchall()

    def log_restore(self, backup_history_id, success, report):
        """Log a restore operation to the database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO restore_history 
                (backup_history_id, end_time, success, report)
                VALUES (?, ?, ?, ?)
            ''', (
                backup_history_id,
                datetime.now().isoformat(),
                success,
                json.dumps(report)
            ))
            conn.commit()
            return cursor.lastrowid

    def get_restore_history(self, backup_history_id=None, limit=10):
        """Retrieve restore history, optionally filtered by backup_history_id."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if backup_history_id:
                cursor.execute('''
                    SELECT * FROM restore_history 
                    WHERE backup_history_id = ? 
                    ORDER BY end_time DESC 
                    LIMIT ?
                ''', (backup_history_id, limit))
            else:
                cursor.execute('''
                    SELECT * FROM restore_history 
                    ORDER BY end_time DESC 
                    LIMIT ?
                ''', (limit,))
            return cursor.fetchall() 