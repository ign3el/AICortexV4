"""
Environment Configuration API
Manage .env file and environment variables.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Dict, Optional
from kernel.core.env_manager import get_env_manager

router = APIRouter(prefix="/api/env", tags=["environment"])

class EnvVar(BaseModel):
    key: str
    value: str

@router.get("/vars")
async def get_all_env_vars():
    """Get all environment variables from .env file."""
    mgr = get_env_manager()
    return {"vars": mgr.get_all_vars(), "path": str(mgr.env_path)}

@router.get("/vars/common")
async def get_common_env_vars():
    """Get common environment variables with defaults."""
    mgr = get_env_manager()
    return {"vars": mgr.get_common_vars(), "path": str(mgr.env_path)}

@router.get("/vars/{key}")
async def get_env_var(key: str):
    """Get a specific environment variable."""
    mgr = get_env_manager()
    value = mgr.get_var(key)
    
    if value is None:
        raise HTTPException(status_code=404, detail=f"Variable not found: {key}")
    
    return {"key": key, "value": value}

@router.post("/vars")
async def set_env_var(var: EnvVar):
    """Set or update an environment variable."""
    mgr = get_env_manager()
    try:
        mgr.set_var(var.key, var.value)
        return {"status": "success", "key": var.key}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/vars/{key}")
async def delete_env_var(key: str):
    """Delete an environment variable."""
    mgr = get_env_manager()
    try:
        mgr.delete_var(key)
        return {"status": "success", "key": key}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/vars/bulk")
async def update_all_env_vars(vars: Dict[str, str] = Body(...)):
    """Update all environment variables."""
    mgr = get_env_manager()
    try:
        mgr.update_all_vars(vars)
        return {"status": "success", "count": len(vars)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
