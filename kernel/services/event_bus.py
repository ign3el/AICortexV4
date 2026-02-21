"""EventBus Module - Unified Event System

Provides centralized event publishing/subscribing for:
- Execution events
- Log streaming  
- Dashboard updates
"""

import os
import sys
import json
import asyncio
import logging
from typing import Dict, Any, List, Callable, Optional
from datetime import datetime

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logger = logging.getLogger("AgenticCortex.EventBus")


class EventBus:
    """Centralized event bus for kernel-wide event distribution."""
    
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._queues: List[asyncio.Queue] = []
        self._lock = asyncio.Lock()
    
    def subscribe(self, event_type: str, callback: Callable):
        """Subscribe to an event type."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: str, callback: Callable):
        """Unsubscribe from an event type."""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [c for c in self._subscribers[event_type] if c != callback]
    
    async def publish(self, event_type: str, data: Any):
        """Publish an event to all subscribers."""
        event = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        # Call synchronous subscribers
        if event_type in self._subscribers:
            for callback in self._subscribers[event_type]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        asyncio.create_task(callback(event))
                    else:
                        callback(event)
                except Exception as e:
                    logger.error(f"Event callback error: {e}")
        
        # Send to all registered queues (for SSE)
        async with self._lock:
            payload = json.dumps(event)
            for queue in self._queues:
                try:
                    queue.put_nowait(payload)
                except asyncio.QueueFull:
                    pass
    
    def register_queue(self, queue: asyncio.Queue):
        """Register a queue for SSE broadcasting."""
        if queue not in self._queues:
            self._queues.append(queue)
    
    def unregister_queue(self, queue: asyncio.Queue):
        """Unregister a queue."""
        if queue in self._queues:
            self._queues.remove(queue)


# Global instance
event_bus = EventBus()


__all__ = ['EventBus', 'event_bus']
