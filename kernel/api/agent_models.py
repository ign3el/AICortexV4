"""
Agent Models API
Configure which models each agent uses.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional, Dict, Any
from kernel.core.agent_model_manager import get_agent_model_manager

router = APIRouter(prefix="/api/agent-models", tags=["agent-models"])

class AgentModelUpdate(BaseModel):
    category: Optional[str] = None
    model_override: Optional[str] = None

@router.get("/config")
async def get_agent_models_config():
    """Get all agent model configurations."""
    mgr = get_agent_model_manager()
    return {"agents": mgr.get_all_agents()}

@router.get("/{agent_name}")
async def get_agent_model(agent_name: str):
    """Get model configuration for a specific agent."""
    mgr = get_agent_model_manager()
    config = mgr.get_agent_config(agent_name)
    
    if config is None:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_name}")
    
    return {"agent": agent_name, "config": config}

@router.post("/{agent_name}")
async def update_agent_model(agent_name: str, update: AgentModelUpdate):
    """Update model configuration for a specific agent."""
    mgr = get_agent_model_manager()
    try:
        mgr.update_agent_model(
            agent_name,
            category=update.category,
            model_override=update.model_override
        )
        return {"status": "success", "agent": agent_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/config")
async def update_all_agent_models(agents: Dict[str, Any] = Body(...)):
    """Update all agent model configurations."""
    mgr = get_agent_model_manager()
    try:
        mgr.update_all_agents(agents)
        return {"status": "success", "message": "All agent models updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
