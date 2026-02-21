"""
Sovereign Mode Manager
The iron-clad State Machine enforcing the PLAN vs BUILD separation.
"""

import enum
import logging
import threading
import time
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger("Kernel.ModeManager")

class ExecutionMode(str, enum.Enum):
    PLAN = "PLAN"       # Read-Only, Thinking, Drafts
    BUILD = "BUILD"     # Read-Write, Execution, Commits
    REVIEW = "REVIEW"   # Audit, Verification

class ModeViolation(Exception):
    """Raised when an action is forbidden in the current mode."""
    pass

class ModeManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ModeManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self._current_mode = ExecutionMode.PLAN
        self._last_activity = time.time()
        self._auto_lock_timeout = 300  # 5 minutes
        self._audit_log = []
        self._initialized = True
        
        # Load persisted state
        try:
            from kernel.core.transaction_manager import get_transaction_manager
            tx_mgr = get_transaction_manager()
            stored = tx_mgr.get_state("kernel_mode")
            if stored and stored in ExecutionMode.__members__:
                self._current_mode = ExecutionMode(stored)
                logger.info(f"🔄 RESTORED STATE: Mode is {self._current_mode}")
        except Exception as e:
            logger.warning(f"Failed to restore mode persistence: {e}")
        
        # Start auto-lock monitor (daemon thread)
        self._monitor_thread = threading.Thread(target=self._auto_lock_monitor, daemon=True)
        self._monitor_thread.start()
        
        logger.info(f"🛡️ ModeManager Initialized: Mode={self._current_mode.value}")

    def get_mode(self) -> ExecutionMode:
        self._last_activity = time.time() # Activity bump
        return self._current_mode

    def set_mode(self, mode: ExecutionMode, reason: str, actor: str = "system"):
        """Explicitly switch modes with an audit trail."""
        with self._lock:
            old_mode = self._current_mode
            self._current_mode = mode
            self._last_activity = time.time()
            
            entry = {
                "timestamp": datetime.now().isoformat(),
                "old_mode": old_mode,
                "new_mode": mode,
                "reason": reason,
                "actor": actor
            }
            self._audit_log.append(entry)
            
            # Persist State
            try:
                from kernel.core.transaction_manager import get_transaction_manager
                tx_mgr = get_transaction_manager()
                tx_mgr.set_state("kernel_mode", mode.value)
            except Exception as e:
                logger.error(f"Persistence Failed: {e}")
            
            logger.info(f"🔄 MODE SWITCH: {old_mode} -> {mode} | Reason: {reason}")
            
            # Trigger Event Broadcast (to be wired to SSE)
            # from kernel.api.events import broadcast_event
            # broadcast_event("mode_change", entry)

    def check_permission(self, tool_name: str, context: Dict[str, Any] = None):
        """
        The Enforcement Gate.
        Raises ModeViolation if the tool is forbidden in the current mode.
        """
        self._last_activity = time.time()
        
        # Safe Tools (Always Allowed)
        if tool_name in ["read_file", "search_files", "grep_search", "list_dir", "view_file", "view_code_item"]:
            return

        # Write Tools (Forbidden in PLAN)
        write_tools = {"write_file", "replace_file_content", "multi_replace_file_content", "delete_file", "write_to_file", "run_command"}
        
        if self._current_mode == ExecutionMode.PLAN:
            if tool_name in write_tools:
                logger.warning(f"⛔ MODE VIOLATION: Attempted '{tool_name}' in PLAN mode.")
                raise ModeViolation(
                    f"Action '{tool_name}' is FORBIDDEN in PLAN mode. "
                    "You must switch to BUILD mode (Trigger: 'Ship it') to execute."
                )

    def _auto_lock_monitor(self):
        """Background thread to revert to PLAN mode after inactivity."""
        while True:
            time.sleep(10)
            if self._current_mode == ExecutionMode.BUILD:
                elapsed = time.time() - self._last_activity
                if elapsed > self._auto_lock_timeout:
                    logger.info("⏳ AUTO-LOCK: Inactivity timeout. Reverting to PLAN mode.")
                    self.set_mode(ExecutionMode.PLAN, "Auto-lock due to inactivity")

# Singleton Accessor
_manager = ModeManager()

def get_mode_manager():
    return _manager

mode_manager = _manager
