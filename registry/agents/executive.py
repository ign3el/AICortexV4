"""
Agentic Cortex - Executive Orchestrator Agent
Project Icarus - Sovereign IDE Standard

The Executive is the high-IQ orchestrator designed to handle multi-step reasoning,
complex planning, and delegation. It has SUPER_USER authority over the Kernel
but is constrained from direct file modification to ensure architectural integrity.
"""

from agents.base_agent import BaseAgent
from typing import Dict, List, Any
import json
import time

class ExecutiveAgent(BaseAgent):
    """
    The Executive agent - MASTER ORCHESTRATOR.
    Responsible for interpreting user requests, drafting implementation plans,
    and delegating execution tasks to specialized SME agents.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "EXECUTIVE"
        # Executive uses the heavy_reasoning tier by default
        self.default_tier = "heavy_reasoning"
    
    async def _async_stream_reasoning(self, prompt, context):
        """Async helper to stream from router and emit events."""
        from model_router import intelligent_stream_router
        manager = self.context.get("manager")
        
        full_content = ""
        agent_history = ""
        if self.memory:
            try:
                agent_history = self.memory.format_history_for_ai(self.name, limit=30)
            except Exception:
                pass

        messages = [{"role": "user", "content": prompt}]
        
        async for event in intelligent_stream_router(self.name, messages, context):
            if manager:
                # Emit to kernel SSE stream
                manager.emit(event['event'], {"data": event['data']})
            
            if event['event'] == 'answer':
                full_content += event['data']
        
        return full_content

    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Executive collaborative logic with streaming (V5.2)."""
        self.publish_event("AGENT_ACTIVATED")
        self.log(f"Executive assuming command: {task}")
        
        # 1. INITIALIZE (V5.2)
        self.publish_event("TODO_CREATED", {"todo_id": "strategy", "todo_text": "Sovereign Strategy Generation"})
        self.publish_event("TODO_UPDATED", {"todo_id": "strategy", "status": "in_progress"})
        
        project_context = context.get("project_context", {})
        prompt = f"""
        FROM: 🤖 Sovereign Strategist
        TASK: {task}
        IDENTITY: High-IQ Peer Architect. Use Sovereign style.
        CONTEXT: {json.dumps(project_context)}
        REQUIRED: Strategic Vision, Proposed Approaches, Next Steps.
        """

        try:
            # Update context with model preference
            context["model_preference"] = self.default_tier
            
            # BLOCKING CALL to async streaming logic
            # This runs in a worker thread, so blocking here is fine
            import asyncio
            reasoning_block = await self._async_stream_reasoning(prompt, context)
            
            self.publish_event("TODO_UPDATED", {"todo_id": "strategy", "status": "completed"})
            
            data_artifact = {
                "agent": self.name,
                "role": self.role,
                "sovereign_reasoning": reasoning_block,
                "timestamp": time.time(),
                "model_used": context.get("model_preference", "Unknown"),
                "model_name": context.get("model_preference", "Unknown"),
                "api_requests": 1  # Executive uses streaming, count as 1 call
            }

            return {
                "status": "success",
                "message": "Strategic Vision Generated",
                "data": data_artifact,
                "sovereign_summary": reasoning_block,
                "model_name": context.get("model_preference", "Unknown")
            }
            
        except Exception as e:
            self.publish_event("TODO_UPDATED", {"todo_id": "strategy", "status": "failed", "error": str(e)})
            return {"status": "failure", "message": f"Strategic Error: {str(e)}"}
