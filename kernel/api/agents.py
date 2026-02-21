"""Agent API Endpoints

Handles all /api/agents/* routes.
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import os
import json
import logging

from kernel.config import REGISTRY_DIR
from kernel.state import state

router = APIRouter(prefix="/api/agents", tags=["agents"])
logger = logging.getLogger("AgenticCortex.API.Agents")

@router.get("")
async def list_agents() -> Dict[str, Any]:
    """List all available agents."""
    try:
        agents_dir = os.path.join(REGISTRY_DIR, "agents")
        agents = []
        
        if os.path.exists(agents_dir):
            for f in os.listdir(agents_dir):
                if f.endswith(".py") and not f.startswith("_"):
                    agent_name = f.replace(".py", "")
                    agents.append({
                        "name": agent_name,
                        "enabled": True,
                        "type": "specialized"
                    })
        
        return {"agents": agents, "count": len(agents)}
    except Exception as e:
        logger.error(f"Error listing agents: {e}")
        return {"agents": [], "count": 0, "error": str(e)}

@router.get("/{agent_name}/history")
async def get_agent_history(agent_name: str) -> Dict[str, Any]:
    """Get execution history for an agent."""
    try:
        # Filter pipelines by agent name
        history = [
            p for p in state.finished_pipelines 
            if p.get("agent") == agent_name
        ]
        return {
            "agent": agent_name,
            "history": history[-50:],  # Last 50 executions
            "total": len(history)
        }
    except Exception as e:
        logger.error(f"Error getting history for {agent_name}: {e}")
        return {"agent": agent_name, "history": [], "error": str(e)}

@router.get("/{agent_name}/metrics")
async def get_agent_metrics(agent_name: str) -> Dict[str, Any]:
    """Get performance metrics for an agent."""
    try:
        stats = state.get_agent_stats(agent_name)
        return {
            "agent": agent_name,
            **stats
        }
    except Exception as e:
        logger.error(f"Error getting metrics for {agent_name}: {e}")
        return {"agent": agent_name, "calls": 0, "tokens": 0, "errors": 0}

@router.get("/{agent_name}")
async def get_agent_details(agent_name: str) -> Dict[str, Any]:
    """Get detailed information about an agent."""
    try:
        agent_file = os.path.join(REGISTRY_DIR, "agents", f"{agent_name}.py")
        
        if not os.path.exists(agent_file):
            raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")
        
        # Read agent file to get docstring
        with open(agent_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract docstring
        docstring = ""
        if '"""' in content:
            parts = content.split('"""')
            if len(parts) >= 3:
                docstring = parts[1]
        
        return {
            "name": agent_name,
            "docstring": docstring,
            "file": agent_file,
            "exists": True
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting details for {agent_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
