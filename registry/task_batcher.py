import threading
import time
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import logging
import hashlib

logger = logging.getLogger(__name__)

@dataclass
class BatchConfig:
    """Batch processing configuration."""
    max_batch_size: int = 5          # Maximum tasks per batch
    wait_time_seconds: int = 1.0     # Wait for more similar tasks (Reduced for responsiveness)
    max_queue_size: int = 20         # Maximum queued tasks per agent
    enable_batching: bool = True     # Toggle batching on/off


class TaskBatcher:
    """
    Thread-safe batch processing system for similar tasks.
    Coordinates multiple threads to group work transparently.
    """
    
    def __init__(self, config: BatchConfig = None):
        """Initialize task batcher."""
        self.config = config or BatchConfig()
        self.lock = threading.Lock()
        
        # Per-agent task queues: agent_key -> List of TaskGroup
        # agent_key is agent:domain:complexity
        self.queues: Dict[str, List[Dict[str, Any]]] = {}
        
        # Orchestrator flags: agent_key -> bool
        self.orchestrators: Dict[str, bool] = {}
        
        # Statistics
        self.stats = {
            "total_tasks_processed": 0,
            "total_tasks_batched": 0,
            "batches_created": 0,
            "cost_savings_percent": 0.0
        }
    
    def get_agent_key(self, agent_name: str, task: str) -> str:
        """Generate a grouping key for tasks."""
        complexity = self._estimate_complexity(task)
        domain = self._extract_domain(task)
        return f"{agent_name.lower()}:{domain}:{complexity}"

    def register_task(self, agent_name: str, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Registers a task and returns coordination info.
        
        Returns:
            Dict with 'is_orchestrator', 'event', 'task_data'
        """
        if not self.config.enable_batching:
            return {"is_orchestrator": True, "event": None}

        key = self.get_agent_key(agent_name, task)
        
        with self.lock:
            if key not in self.queues:
                self.queues[key] = []
            
            self.stats["total_tasks_processed"] += 1
            queue = self.queues[key]
            
            # If queue full, fallback to immediate execution (as orchestrator)
            if len(queue) >= self.config.max_queue_size:
                return {"is_orchestrator": True, "event": None}

            event = threading.Event()
            task_data = {
                "task": task,
                "context": context,
                "event": event,
                "result": None,
                "timestamp": time.time()
            }
            queue.append(task_data)
            
            # Determine if this thread should be the orchestrator
            is_orchestrator = False
            if not self.orchestrators.get(key, False):
                self.orchestrators[key] = True
                is_orchestrator = True
            
            return {
                "is_orchestrator": is_orchestrator,
                "event": event,
                "task_data": task_data,
                "key": key
            }

    def collect_batch(self, key: str) -> List[Dict[str, Any]]:
        """Orchestrator: Wait and collect tasks for a batch."""
        # Initial wait
        time.sleep(self.config.wait_time_seconds)
        
        try:
            with self.lock:
                queue = self.queues.get(key, [])
                if not queue:
                    return []
                    
                # Take up to max_batch_size
                batch = queue[:self.config.max_batch_size]
                self.queues[key] = queue[self.config.max_batch_size:]
                
                # Statistics
                if len(batch) > 1:
                    self.stats["batches_created"] += 1
                    self.stats["total_tasks_batched"] += len(batch)
                
                return batch
        finally:
            with self.lock:
                self.orchestrators[key] = False
                logger.debug(f"[BATCHER] Orchestrator released for {key}")

    def distribute_results(self, batch: List[Dict[str, Any]], results: List[Dict[str, Any]]):
        """Orchestrator: Send results back to waiting threads."""
        for i, task_data in enumerate(batch):
            if i < len(results):
                task_data["result"] = results[i]
            else:
                task_data["result"] = {"status": "failure", "message": "No result returned for this task in batch."}
            
            if task_data["event"]:
                task_data["event"].set()

    def create_batch_prompt(self, batch: List[Dict[str, Any]]) -> str:
        """Create optimized prompt for batch execution."""
        prompt_lines = [
            "Process the following RELATED tasks in sequence:",
            "Return results as JSON array with one result per task.",
            ""
        ]
        for i, task_data in enumerate(batch, 1):
            task = task_data["task"]
            prompt_lines.append(f"{i}. {task}")
            prompt_lines.append("")
        
        prompt_lines.extend([
            "Output format (JSON):",
            "```json",
            "[",
            "  { \"task_number\": 1, \"result\": \"...\", \"status\": \"success\" },",
            "  { \"task_number\": 2, \"result\": \"...\", \"status\": \"success\" }",
            "]",
            "```"
        ])
        return "\n".join(prompt_lines)

    def parse_batch_results(self, batch_response: str) -> List[Dict[str, Any]]:
        """Parse results from batch execution."""
        import json
        import re
        
        try:
            # Try finding JSON block
            json_match = re.search(r'```json\n(.*?)\n```', batch_response, re.DOTALL)
            raw_json = json_match.group(1) if json_match else batch_response
            results = json.loads(raw_json)
            if isinstance(results, list):
                return results
        except:
            pass
        
        # Fallback
        return [{"result": batch_response, "status": "success"}]

    
    def _estimate_complexity(self, task: str) -> str:
        """Estimate task complexity."""
        task_lower = task.lower()
        if any(kw in task_lower for kw in ["simple", "small", "quick", "minor"]):
            return "simple"
        elif any(kw in task_lower for kw in ["complex", "large", "refactor"]):
            return "complex"
        return "medium"
    
    def _extract_domain(self, task: str) -> str:
        """Extract task domain (frontend, backend, database, etc)."""
        task_lower = task.lower()
        
        if any(kw in task_lower for kw in ["react", "css", "html", "frontend", "ui", "component"]):
            return "frontend"
        elif any(kw in task_lower for kw in ["backend", "api", "server", "route"]):
            return "backend"
        elif any(kw in task_lower for kw in ["database", "sql", "query", "schema"]):
            return "database"
        elif any(kw in task_lower for kw in ["test", "validation", "coverage"]):
            return "testing"
        else:
            return "general"
    
    def _generate_task_id(self, task: str) -> str:
        """Generate unique task ID."""
        return hashlib.md5(task.encode()).hexdigest()[:8]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get batching statistics."""
        return {
            **self.stats,
            "average_batch_size": (
                self.stats["total_tasks_batched"] / self.stats["batches_created"]
                if self.stats["batches_created"] > 0 else 0
            ),
            "batching_efficiency": (
                self.stats["total_tasks_batched"] / (self.stats["total_tasks_processed"] or 1)
            )
        }


# Global instance
_batcher_instance: Optional[TaskBatcher] = None

def get_batcher() -> TaskBatcher:
    """Get global batcher instance."""
    global _batcher_instance
    if _batcher_instance is None:
        _batcher_instance = TaskBatcher()
    return _batcher_instance
