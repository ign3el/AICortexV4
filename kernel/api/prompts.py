"""
System Prompts API
Manage and customize system prompts for each execution mode.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional, Dict, Any
from kernel.core.prompt_manager import get_prompt_manager

router = APIRouter(prefix="/api/prompts", tags=["prompts"])

class PromptUpdate(BaseModel):
    description: Optional[str] = None
    custom: Optional[str] = None

@router.get("/all")
async def get_all_prompts():
    """Get all system prompts for all modes."""
    mgr = get_prompt_manager()
    return {"prompts": mgr.get_all_prompts()}

@router.get("/{mode}")
async def get_mode_prompt(mode: str):
    """Get system prompt for a specific mode."""
    mgr = get_prompt_manager()
    prompt = mgr.get_mode_prompt(mode.upper())
    return {"mode": mode.upper(), "prompt": prompt}

@router.post("/{mode}")
async def update_mode_prompt(mode: str, update: PromptUpdate):
    """Update system prompt for a specific mode."""
    mgr = get_prompt_manager()
    try:
        mgr.update_mode_prompt(
            mode.upper(),
            description=update.description,
            custom=update.custom
        )
        return {"status": "success", "mode": mode.upper()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reset")
async def reset_prompts_to_defaults():
    """Reset all prompts to default values."""
    mgr = get_prompt_manager()
    try:
        mgr.reset_to_defaults()
        return {"status": "success", "message": "All prompts reset to defaults"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
