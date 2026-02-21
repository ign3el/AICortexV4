"""Logging Utilities Module - Audit Cache and SSE Logging

Provides:
- AuditCache: Circular buffer for recent audit logs
- SSELoggingHandler: Real-time log streaming via SSE
"""

import os
import sys
import json
import logging
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import deque

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


class AuditCache:
    """Thread-safe circular buffer for recent audit logs."""
    
    def __init__(self, max_size: int = 50):
        self._cache = deque(maxlen=max_size)
        self._lock = threading.Lock()
    
    def add(self, entry: Dict[str, Any]):
        """Add entry to audit cache."""
        with self._lock:
            entry["timestamp"] = datetime.now().isoformat()
            self._cache.append(entry)
    
    def get_recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent audit entries."""
        with self._lock:
            return list(self._cache)[-limit:]
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all cached entries."""
        with self._lock:
            return list(self._cache)


class SSELoggingHandler(logging.Handler):
    """Logging handler that broadcasts to SSE streams."""
    
    def __init__(self, event_publisher=None):
        super().__init__()
        self.event_publisher = event_publisher
        self.setLevel(logging.INFO)
    
    def emit(self, record: logging.LogRecord):
        """Emit log record to SSE."""
        try:
            event_data = {
                "type": "log",
                "level": record.levelname,
                "message": self.format(record),
                "logger": record.name,
                "timestamp": datetime.now().isoformat()
            }
            
            # Broadcast to SSE if publisher available
            if self.event_publisher:
                asyncio.create_task(self.event_publisher(event_data))
        except Exception:
            self.handleError(record)


# Global instances
audit_cache = AuditCache()


def setup_logging(sse_publisher=None) -> logging.Logger:
    """Setup unified logging with multiple handlers."""
    logger = logging.getLogger("AgenticCortex")
    logger.setLevel(logging.INFO)
    
    # Remove existing handlers
    logger.handlers = []
    
    # Console handler
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console.setFormatter(formatter)
    logger.addHandler(console)
    
    # SSE handler (if publisher provided)
    if sse_publisher:
        sse_handler = SSELoggingHandler(sse_publisher)
        sse_handler.setFormatter(formatter)
        logger.addHandler(sse_handler)
    
    return logger


__all__ = ['AuditCache', 'SSELoggingHandler', 'audit_cache', 'setup_logging']
