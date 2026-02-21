"""Telemetry Collector Service

Collects and aggregates metrics, logs, and API usage with daily quota management.
Merged from api_usage_tracker.py - Daily reset at 4AM UAE Time.
"""

import os
import sys
import json
import logging
from typing import Dict, Any, List
from datetime import datetime, time, timezone, timedelta
from pathlib import Path

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# UAE timezone is UTC+4
UAE_TZ = timezone(timedelta(hours=4))
DAILY_LIMIT = 1000
RESET_HOUR = 4  # 4AM UAE time
USAGE_FILE = Path(PROJECT_ROOT) / "logs" / "api_usage.json"

logger = logging.getLogger("AgenticCortex.Telemetry")


class APIQuotaManager:
    """Manages daily API quota with UAE timezone reset at 4AM."""
    
    def __init__(self):
        self.usage_file = USAGE_FILE
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Create usage file if it doesn't exist."""
        if not self.usage_file.exists():
            self.usage_file.parent.mkdir(parents=True, exist_ok=True)
            self._write_usage({
                "current_count": 0,
                "daily_limit": DAILY_LIMIT,
                "last_reset": datetime.now(UAE_TZ).isoformat(),
                "reset_time_uae": f"{RESET_HOUR:02d}:00",
                "timezone": "Asia/Dubai (UTC+4)"
            })
    
    def _read_usage(self):
        """Read current usage data."""
        try:
            with open(self.usage_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading usage file: {e}")
            return {
                "current_count": 0,
                "daily_limit": DAILY_LIMIT,
                "last_reset": datetime.now(UAE_TZ).isoformat(),
                "reset_time_uae": f"{RESET_HOUR:02d}:00",
                "timezone": "Asia/Dubai (UTC+4)"
            }
    
    def _write_usage(self, data):
        """Write usage data to file."""
        try:
            with open(self.usage_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error writing usage file: {e}")
    
    def _should_reset(self, last_reset_str):
        """Check if we should reset based on 4AM UAE time."""
        try:
            last_reset = datetime.fromisoformat(last_reset_str)
            now_uae = datetime.now(UAE_TZ)
            
            # Get today's 4AM UAE time
            today_reset = now_uae.replace(hour=RESET_HOUR, minute=0, second=0, microsecond=0)
            
            # If we're past 4AM today and last reset was before today's 4AM, reset
            if now_uae >= today_reset and last_reset < today_reset:
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error checking reset: {e}")
            return True  # Reset on error
    
    def increment(self, count=1):
        """Increment API call counter and return current usage."""
        data = self._read_usage()
        
        # Check if we need to reset
        if self._should_reset(data.get("last_reset")):
            data["current_count"] = 0
            data["last_reset"] = datetime.now(UAE_TZ).isoformat()
            logger.info("API quota reset at 4AM UAE time")
        
        # Increment counter
        data["current_count"] += count
        self._write_usage(data)
        
        return data
    
    def get_usage(self):
        """Get current usage without incrementing."""
        data = self._read_usage()
        
        # Check if we need to reset
        if self._should_reset(data.get("last_reset")):
            data["current_count"] = 0
            data["last_reset"] = datetime.now(UAE_TZ).isoformat()
            self._write_usage(data)
        
        return data
    
    def is_limit_exceeded(self):
        """Check if daily limit is exceeded."""
        data = self.get_usage()
        return data["current_count"] >= data["daily_limit"]
    
    def get_remaining(self):
        """Get remaining API calls for today."""
        data = self.get_usage()
        return max(0, data["daily_limit"] - data["current_count"])


class TelemetryCollector:
    """Collects system metrics, performance data, and API usage."""
    
    def __init__(self):
        self.metrics = []
        self.api_calls = []
        self.quota_manager = APIQuotaManager()
    
    def record_metric(self, name: str, value: Any, metadata: Dict[str, Any] = None):
        """Record a metric."""
        self.metrics.append({
            "name": name,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        })
    
    def get_metrics(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent metrics."""
        return self.metrics[-limit:]
    
    def log_api_call(self, agent_name: str, model: str, tokens_used: int, 
                     status: str = "success", mode: str = "single") -> bool:
        """Log an API call with quota tracking and telemetry.
        
        This method combines the old api_tracker functionality with telemetry logging.
        Returns True if call was logged successfully, False if quota exceeded.
        """
        try:
            # Check quota first
            if self.quota_manager.is_limit_exceeded():
                logger.warning(f"API quota exceeded! Call from {agent_name} blocked.")
                return False
            
            # Increment quota
            usage = self.quota_manager.increment()
            
            # Record in telemetry
            self.api_calls.append({
                "agent": agent_name,
                "model": model,
                "tokens": tokens_used,
                "status": status,
                "mode": mode,
                "timestamp": datetime.now().isoformat(),
                "daily_count": usage["current_count"],
                "remaining": usage["daily_limit"] - usage["current_count"]
            })
            
            # Log at info level
            logger.info(f"API Call: {agent_name} -> {model} ({tokens_used} tokens) "
                       f"[Daily: {usage['current_count']}/{usage['daily_limit']}]")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to log API call: {e}")
            return False
    
    def get_api_calls(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent API calls."""
        return self.api_calls[-limit:]
    
    def get_quota_status(self) -> Dict[str, Any]:
        """Get current quota status."""
        return self.quota_manager.get_usage()
    
    def get_remaining_quota(self) -> int:
        """Get remaining API calls for today."""
        return self.quota_manager.get_remaining()
    
    def is_quota_exceeded(self) -> bool:
        """Check if daily quota is exceeded."""
        return self.quota_manager.is_limit_exceeded()


# Global instances for backward compatibility
telemetry_collector = TelemetryCollector()
api_tracker = telemetry_collector.quota_manager  # Backward compatibility


__all__ = [
    'TelemetryCollector', 
    'APIQuotaManager', 
    'telemetry_collector', 
    'api_tracker',
    'UAE_TZ',
    'DAILY_LIMIT',
    'RESET_HOUR'
]
