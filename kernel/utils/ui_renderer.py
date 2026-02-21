
from typing import List, Dict, Any, Optional

class TaskReportRenderer:
    """
    Emergency Stub for TaskReportRenderer.
    Restored to fix startup crash after file loss.
    """
    def __init__(self, task_name: str, agent_name: str, steps: List[str] = None, trace_id: str = None):
        self.task_name = task_name
        self.agent_name = agent_name
        self.steps = steps or ["init", "execute", "finish"]
        self.trace_id = trace_id
        self.workflow_structure = None
        self.step_order = [] # public attribute used by save_state
        self.artifact_store = [] # public attribute used by save_state
        self.results = {}
        
    def update_step(self, step_id: str, status: str):
        if step_id not in self.step_order:
            self.step_order.append(step_id)
            
    def add_error(self, error: Any):
        pass
        
    def set_result(self, result: Any):
        self.results = result
        if result:
            self.artifact_store.append(result)
        
    def mark_complete(self, success: bool = True):
        pass
        
    def render_chat_ui(self) -> str:
        return f"### Task: {self.task_name}\n**Agent:** {self.agent_name}\n**Status:** Running"
        
    def render_mermaid_graph(self) -> str:
        return "graph TD;\nStart --> Running;"
