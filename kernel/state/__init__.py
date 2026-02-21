"""State Management Package

Handles all global state, persistence, and thread-safe access.
"""

from .manager import StateManager
from .persistence import StatePersistence
from .models import ExecutionState, AgentMetrics

state = StateManager()

__all__ = ['StateManager', 'StatePersistence', 'ExecutionState', 'AgentMetrics', 'state']
