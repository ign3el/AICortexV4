"""State Models Module

Pydantic models for state structures.
"""

from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from datetime import datetime


class ExecutionState(BaseModel):
    """Model for execution state."""
    execution_id: str
    agent_name: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None


class AgentMetrics(BaseModel):
    """Model for agent performance metrics."""
    agent_name: str
    total_calls: int = 0
    total_tokens: int = 0
    error_count: int = 0
    avg_latency_ms: float = 0.0
    models_used: List[str] = []
