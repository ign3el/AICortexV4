"""State Management Module for Agentic Cortex Kernel

This module encapsulates all global state to eliminate race conditions
and improve maintainability. All state access goes through StateManager.
"""

import os
import json
import asyncio
import threading
import concurrent.futures
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger("AgenticCortex.State")


class StateManager:
    """
    Centralized state management for the Agentic Cortex kernel.
    
    Encapsulates all global mutable state with thread-safe access.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern to ensure single state instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        # Core state containers
        self.finished_pipelines: List[Dict[str, Any]] = []
        self.api_call_log: List[Dict[str, Any]] = []
        self.execution_managers: Dict[str, Any] = {}
        self.agent_model_stats: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.workflow_cache: Dict[str, Dict[str, Any]] = {}
        
        # Request tracking
        self.global_request_counts = {"gemini": 0, "sonnet": 0, "flash": 0, "other": 0}
        
        # Hot-reload tracking
        self.workflow_mtimes: Dict[str, float] = {}
        self.agent_mtimes: Dict[str, float] = {}
        self.ai_mcp_mtime: float = 0
        self.base_agent_mtime: float = 0
        self.agent_memory_mtime: float = 0
        self.policy_checker_mtime: float = 0
        self.model_router_mtime: float = 0
        self.response_cache_mtime: float = 0
        self.ui_renderer_mtime: float = 0
        
        # Threading
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=32)
        self.global_loop: Optional[asyncio.AbstractEventLoop] = None
        
        # Locks
        self.telemetry_lock = threading.Lock()
        self.import_lock = threading.Lock()
        self.workflow_cache_lock = threading.Lock()
        self.state_lock = asyncio.Lock()
        self.event_lock = threading.Lock()
        self.stream_lock = threading.Lock()
        
        # Configuration
        self.cortex_home = os.environ.get("CORTEX_HOME", "C:\\AICortexV4")
        self.state_file = os.path.join(self.cortex_home, "data", "kernel_state.json")
        self.max_pipelines = 100
        self.max_api_logs = 5000
        
        self._initialized = True
        logger.info("✅ StateManager initialized")
    
    # === Pipeline Management ===
    
    def add_pipeline(self, pipeline_data: Dict[str, Any]) -> None:
        """Add a completed pipeline to history."""
        with self.telemetry_lock:
            self.finished_pipelines.append(pipeline_data)
            # Trim old entries
            while len(self.finished_pipelines) > self.max_pipelines:
                self.finished_pipelines.pop(0)
    
    def get_pipelines(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent pipelines."""
        with self.telemetry_lock:
            return self.finished_pipelines[-limit:]
    
    def clear_pipelines(self) -> None:
        """Clear all pipeline history."""
        with self.telemetry_lock:
            self.finished_pipelines.clear()
    
    # === API Call Logging ===
    
    def log_api_call(self, agent_name: str, model: str, tokens_used: int, 
                     status: str = "success", error: Optional[str] = None) -> None:
        """Log an API call with telemetry."""
        with self.telemetry_lock:
            entry = {
                "timestamp": datetime.now().isoformat(),
                "agent": agent_name,
                "model": model,
                "tokens": tokens_used,
                "status": status,
                "error": error
            }
            self.api_call_log.append(entry)
            
            # Update agent stats
            if agent_name not in self.agent_model_stats:
                self.agent_model_stats[agent_name] = {}
            if model not in self.agent_model_stats[agent_name]:
                self.agent_model_stats[agent_name][model] = {"calls": 0, "tokens": 0, "errors": 0}
            
            self.agent_model_stats[agent_name][model]["calls"] += 1
            self.agent_model_stats[agent_name][model]["tokens"] += tokens_used
            if error:
                self.agent_model_stats[agent_name][model]["errors"] += 1
            
            # Trim old entries
            while len(self.api_call_log) > self.max_api_logs:
                self.api_call_log.pop(0)
    
    def get_api_logs(self, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get recent API call logs."""
        with self.telemetry_lock:
            return self.api_call_log[-limit:]
    
    def get_agent_stats(self, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for an agent or all agents."""
        with self.telemetry_lock:
            if agent_name:
                return self.agent_model_stats.get(agent_name, {"calls": 0, "tokens": 0, "errors": 0})
            return dict(self.agent_model_stats)
    
    def clear_api_logs(self) -> None:
        """Clear all API logs."""
        with self.telemetry_lock:
            self.api_call_log.clear()
            self.agent_model_stats.clear()
    
    # === Execution Manager Tracking ===
    
    def register_execution_manager(self, execution_id: str, manager: Any) -> None:
        """Register an execution manager for tracking."""
        self.execution_managers[execution_id] = manager
    
    def get_execution_manager(self, execution_id: str) -> Optional[Any]:
        """Get an execution manager by ID."""
        return self.execution_managers.get(execution_id)
    
    def remove_execution_manager(self, execution_id: str) -> None:
        """Remove an execution manager."""
        if execution_id in self.execution_managers:
            del self.execution_managers[execution_id]
    
    def get_active_executions(self) -> Dict[str, Any]:
        """Get all active execution managers."""
        return dict(self.execution_managers)
    
    # === Workflow Cache ===
    
    def cache_workflow(self, workflow_id: str, workflow_data: Dict[str, Any]) -> None:
        """Cache a workflow definition."""
        with self.workflow_cache_lock:
            self.workflow_cache[workflow_id] = workflow_data
    
    def get_cached_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get a cached workflow."""
        with self.workflow_cache_lock:
            return self.workflow_cache.get(workflow_id)
    
    # === Persistence ===
    
    async def save_to_disk(self) -> bool:
        """Save current state to disk."""
        try:
            with self.telemetry_lock:
                state = {
                    "finished_pipelines": self.finished_pipelines[-100:],
                    "api_log": self.api_call_log[-1000:],
                    "agent_model_stats": self.agent_model_stats,
                    "saved_at": datetime.now().isoformat(),
                    "version": "4.3.1"
                }
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            
            # Write with temp file for atomic operation
            temp_file = f"{self.state_file}.tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2)
            
            os.replace(temp_file, self.state_file)
            logger.debug("💾 State saved to disk")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save state: {e}")
            return False
    
    async def load_from_disk(self) -> bool:
        """Load state from disk."""
        try:
            if not os.path.exists(self.state_file):
                logger.info("No state file found, starting fresh")
                return False
            
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            with self.telemetry_lock:
                self.finished_pipelines = state.get("finished_pipelines", [])
                self.api_call_log = state.get("api_log", [])
                self.agent_model_stats = state.get("agent_model_stats", {})
            
            logger.info(f"📂 State restored: {len(self.api_call_log)} API logs, "
                       f"{len(self.finished_pipelines)} pipelines")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load state: {e}")
            return False
    
    # === Hot-Reload Tracking ===
    
    def update_mtime(self, component: str, mtime: float) -> None:
        """Update modification time for a component."""
        if component == "workflow":
            # Update specific workflow mtime
            pass
        elif hasattr(self, f"{component}_mtime"):
            setattr(self, f"{component}_mtime", mtime)
    
    def get_mtime(self, component: str) -> float:
        """Get modification time for a component."""
        attr_name = f"{component}_mtime"
        return getattr(self, attr_name, 0)
    
    # === Factory Reset ===
    
    async def factory_reset(self) -> bool:
        """Reset all state to initial values."""
        try:
            with self.telemetry_lock:
                self.finished_pipelines.clear()
                self.api_call_log.clear()
                self.agent_model_stats.clear()
            
            self.execution_managers.clear()
            self.workflow_cache.clear()
            
            # Clear mtime tracking
            self.workflow_mtimes.clear()
            self.agent_mtimes.clear()
            self.ai_mcp_mtime = 0
            self.base_agent_mtime = 0
            
            # Remove state file
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
            
            logger.info("🔄 Factory reset completed")
            return True
            
        except Exception as e:
            logger.error(f"Factory reset failed: {e}")
            return False
    
    # === Request Counting ===
    
    def increment_request_count(self, model_type: str) -> None:
        """Increment request counter for a model type."""
        with self.telemetry_lock:
            if model_type in self.global_request_counts:
                self.global_request_counts[model_type] += 1
            else:
                self.global_request_counts["other"] += 1
    
    def get_request_counts(self) -> Dict[str, int]:
        """Get all request counts."""
        with self.telemetry_lock:
            return dict(self.global_request_counts)
    
    def reset_request_counts(self) -> None:
        """Reset all request counts."""
        with self.telemetry_lock:
            for key in self.global_request_counts:
                self.global_request_counts[key] = 0


# Global instance for easy access
state = StateManager()
