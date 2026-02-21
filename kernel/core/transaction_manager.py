"""
Sovereign Transaction Manager
Implements Atomic File Operations and SQLite Persistence.
Ensures that 'Builds' are all-or-nothing to prevent partial codebase corruption.
"""

import os
import shutil
import logging
import sqlite3
import json
import threading
from typing import List, Dict, Any, Optional
from datetime import datetime

# Config
from kernel.config import PROJECT_ROOT

logger = logging.getLogger("Kernel.TransactionManager")

STAGING_DIR = os.path.join(PROJECT_ROOT, ".cortex", "staging")
DB_PATH = os.path.join(PROJECT_ROOT, ".cortex", "sovereign.db")

class TransactionManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(TransactionManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self._ensure_dirs()
        self._init_db()
        self._active_transaction_id = None
        self._staged_ops = [] # List of operations in current transaction
        self._initialized = True
        logger.info("💾 TransactionManager Initialized (SQLite + Staging)")

    def _ensure_dirs(self):
        os.makedirs(STAGING_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    def _init_db(self):
        try:
            self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            cursor = self.conn.cursor()
            
            # Transactions Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id TEXT PRIMARY KEY,
                    status TEXT,
                    created_at TEXT,
                    completed_at TEXT,
                    operations TEXT
                )
            ''')
            
            # Persistent State Table (Key-Value Store)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TEXT
                )
            ''')
            self.conn.commit()
        except Exception as e:
            logger.error(f"❌ DB INIT FAILED: {e}")

    # --- KEY-VALUE STORE (Persistence) ---
    
    def get_state(self, key: str, default: Any = None) -> Any:
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT value FROM kv_store WHERE key = ?", (key,))
            row = cursor.fetchone()
            if row:
                return json.loads(row['value'])
            return default
        except Exception:
            return default

    def set_state(self, key: str, value: Any):
        try:
            val_str = json.dumps(value)
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO kv_store (key, value, updated_at) VALUES (?, ?, ?)",
                (key, val_str, datetime.now().isoformat())
            )
            self.conn.commit()
        except Exception as e:
            logger.error(f"State Save Error: {e}")

    # --- TRANSACTION LOGIC ---

    def begin_transaction(self) -> str:
        """Start a new atomic transaction context."""
        with self._lock:
            if self._active_transaction_id:
                # If one exists, we just attach to it (Nested transaction support simplified)
                return self._active_transaction_id
                
            tx_id = f"tx_{int(datetime.now().timestamp())}"
            self._active_transaction_id = tx_id
            self._staged_ops = []
            
            # Log to DB
            self.conn.cursor().execute(
                "INSERT INTO transactions (id, status, created_at) VALUES (?, ?, ?)",
                (tx_id, "PENDING", datetime.now().isoformat())
            )
            self.conn.commit()
            logger.info(f"🟢 TRANSACTION START: {tx_id}")
            return tx_id

    def stage_file_write(self, file_path: str, content: str):
        """
        Writes content to the STAGING DIRECTORY defined by transaction ID.
        Does NOT touch the real file yet.
        """
        if not self._active_transaction_id:
            # Auto-transaction for single ops: Start -> Stage -> Commit
            tx_id = self.begin_transaction()
            self.stage_file_write(file_path, content)
            self.commit_transaction()
            return

        tx_id = self._active_transaction_id
        
        # 1. Resolve Paths
        # Rel path from project root (remove drive letter or absolute prefix if needed)
        # Simplified: We assume file_path is absolute or relative to CORTEX_HOME
        # We handle absolute paths by stripping the drive/root to make them relative to staging
        from pathlib import Path
        try:
            # Handle absolute paths safely
            path_obj = Path(file_path)
            if path_obj.is_absolute():
                # On Windows: C:\Foo\Bar -> Foo\Bar
                # We use string manipulation to avoid 'different drive' errors
                rel_path = path_obj.as_posix().replace(":", "") 
                if rel_path.startswith("/"): rel_path = rel_path[1:]
            else:
                rel_path = file_path
                
            staging_path = os.path.join(STAGING_DIR, tx_id, rel_path)
            
            # 2. Write to Staging
            os.makedirs(os.path.dirname(staging_path), exist_ok=True)
            with open(staging_path, 'w', encoding='utf-8') as f:
                f.write(content)
                
            # 3. Log Operation
            op = {
                "type": "write", 
                "real_path": str(Path(file_path).resolve()), 
                "staged_path": staging_path,
                "timestamp": datetime.now().isoformat()
            }
            self._staged_ops.append(op)
            logger.info(f"📝 STAGED: {file_path} -> {staging_path}")
            
        except Exception as e:
            logger.error(f"Failed to stage file {file_path}: {e}")
            raise e

    def commit_transaction(self):
        """Finalize the transaction: Move Staged Files -> Real Files."""
        with self._lock:
            if not self._active_transaction_id:
                return
            
            tx_id = self._active_transaction_id
            logger.info(f"🔄 COMMITTING Transaction {tx_id}...")
            
            try:
                # Execute Moves
                for op in self._staged_ops:
                    if op["type"] == "write":
                        real_path = op["real_path"]
                        staged_path = op["staged_path"]
                        
                        if os.path.exists(staged_path):
                            # Backup existing (for rollback safety if this commit fails halfway)
                            self._backup_file(real_path)
                            
                            # Move Logic
                            os.makedirs(os.path.dirname(real_path), exist_ok=True)
                            shutil.copy2(staged_path, real_path) # Copy instead of move to keep staging for debug if needed
                            logger.info(f"  ✅ APPLIED: {real_path}")
                
                # Update DB
                ops_json = json.dumps(self._staged_ops)
                self.conn.cursor().execute(
                    "UPDATE transactions SET status = ?, completed_at = ?, operations = ? WHERE id = ?",
                    ("COMMITTED", datetime.now().isoformat(), ops_json, tx_id)
                )
                self.conn.commit()
                
                # Cleanup Staging Dir for this TX
                tx_dir = os.path.join(STAGING_DIR, tx_id)
                shutil.rmtree(tx_dir, ignore_errors=True)
                
                logger.info(f"🏁 TRANSACTION COMMITTED: {tx_id}")
                
            except Exception as e:
                logger.error(f"❌ COMMIT FAILED: {e}")
                self.rollback_transaction() # Auto-rollback on commit failure
                raise e
            finally:
                self._active_transaction_id = None
                self._staged_ops = []

    def rollback_transaction(self):
        """Discard changes in the current transaction."""
        with self._lock:
            if not self._active_transaction_id:
                return
            
            tx_id = self._active_transaction_id
            logger.warning(f"⏪ TRANSACTION ROLLBACK: {tx_id}")
            
            # Just delete the staging directory! Real files were never touched.
            tx_dir = os.path.join(STAGING_DIR, tx_id)
            if os.path.exists(tx_dir):
                shutil.rmtree(tx_dir, ignore_errors=True)
                logger.info(f"  🗑️ Discarded staging area: {tx_dir}")
            
            # Update DB
            self.conn.cursor().execute(
                "UPDATE transactions SET status = ?, completed_at = ? WHERE id = ?",
                ("ROLLED_BACK", datetime.now().isoformat(), tx_id)
            )
            self.conn.commit()
            
            self._active_transaction_id = None
            self._staged_ops = []

# Singleton
_tx_manager = TransactionManager()

def get_transaction_manager():
    return _tx_manager
