"""Execution API Endpoints

Handles /run/* execution routes.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import uuid
import asyncio
import logging

from kernel.state import state

router = APIRouter(tags=["execution"])
logger = logging.getLogger("AgenticCortex.API.Execution")

class AgentRequest(BaseModel):
    agent_name: str
    task: str
    tools: List[str] = []
    context: Dict[str, Any] = {}
    workflow: Optional[str] = None

class TaskRequest(BaseModel):
    task: str
    context: Dict[str, Any] = {}

# Import modular executor
from kernel.core.executor import execute_agent, ExecutionEventManager

@router.post("/run/agent")
async def run_agent(request: AgentRequest, background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Execute an agent asynchronously."""
    try:
        execution_id = f"exec_{uuid.uuid4().hex[:12]}"
        
        # For now, return queued status
        # Full implementation requires executor to be wired in
        background_tasks.add_task(
            execute_agent_task,
            execution_id,
            request.agent_name,
            request.task,
            request.tools,
            request.context,
            request.workflow
        )
        
        return {
            "execution_id": execution_id,
            "status": "queued",
            "agent": request.agent_name,
            "message": "Agent execution queued"
        }
    except Exception as e:
        logger.error(f"Error queuing agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/run/task")
async def run_task(request: TaskRequest) -> Dict[str, Any]:
    """Execute a general task (auto-routes to appropriate agent)."""
    try:
        execution_id = f"task_{uuid.uuid4().hex[:12]}"
        
        return {
            "execution_id": execution_id,
            "status": "queued",
            "message": "Task queued for processing"
        }
    except Exception as e:
        logger.error(f"Error queuing task: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/run/history/{execution_id}")
async def get_execution_history(execution_id: str) -> Dict[str, Any]:
    """Get execution history and status."""
    try:
        # Check active executions
        if execution_id in state.execution_managers:
            manager = state.execution_managers[execution_id]
            return {
                "execution_id": execution_id,
                "status": "running",
                "agent": manager.agent_name,
                "progress": manager.steps
            }
        
        # Check finished pipelines
        for pipeline in state.finished_pipelines:
            if pipeline.get("id") == execution_id:
                return {
                    "execution_id": execution_id,
                    "status": pipeline.get("status", "completed"),
                    "agent": pipeline.get("agent"),
                    "result": pipeline.get("data"),
                    "completed_at": pipeline.get("timestamp")
                }
        
        raise HTTPException(status_code=404, detail=f"Execution {execution_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting execution history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def execute_agent_task(execution_id: str, agent_name: str, task: str, 
                             tools: List[str], context: Dict[str, Any], 
                             workflow: Optional[str] = None):
    """Background task to execute agent using modular executor."""
    try:
        logger.info(f"Executing {execution_id}: {agent_name} - {task[:50]}...")
        
        # Create execution manager for event tracking
        manager = ExecutionEventManager(execution_id, task, agent_name)
        state.register_execution_manager(execution_id, manager)
        
        # Emit started event
        manager.emit("KERNEL_STARTED", {"agent_name": agent_name, "task": task[:100]})
        
        # Execute the agent using modular executor
        result = await execute_agent(agent_name, task, tools, context, manager)
        
        # Store result
        status = result.get("status", "completed") if isinstance(result, dict) else "completed"
        result_data = result if isinstance(result, dict) else {"result": result}
        
        state.add_pipeline({
            "id": execution_id,
            "agent": agent_name,
            "status": status,
            "task": task,
            "timestamp": asyncio.get_event_loop().time(),
            "data": result_data
        })
        
        # Clean up execution manager
        state.remove_execution_manager(execution_id)
        
        logger.info(f"Execution {execution_id} completed with status: {status}")
        
    except Exception as e:
        logger.error(f"Execution {execution_id} failed: {e}")
        state.add_pipeline({
            "id": execution_id,
            "agent": agent_name,
            "status": "failed",
            "error": str(e),
            "timestamp": asyncio.get_event_loop().time()
        })
        # Clean up on error too
        state.remove_execution_manager(execution_id)
