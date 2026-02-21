"""
Tool Configuration API
Manage tool permissions and settings.
"""

from fastapi import APIRouter, HTTPException, Body
from kernel.core.tool_manager import get_tool_manager

router = APIRouter(prefix="/api/tools", tags=["tools"])

@router.get("/config")
async def get_tool_config():
    """Get current tool permission configuration."""
    mgr = get_tool_manager()
    return {
        "modes": mgr.get_modes_config(),
        "tools": mgr.get_all_tools()
    }

@router.post("/config")
async def update_tool_config(config: dict = Body(...)):
    """Update tool permission configuration."""
    mgr = get_tool_manager()
    
    try:
        # Update each mode's tools
        modes = config.get("modes", {})
        for mode_name, mode_config in modes.items():
            tools = mode_config.get("allowed_tools", [])
            mgr.update_mode_tools(mode_name, tools)
        
        # Reload to ensure consistency
        mgr.reload_config()
        
        return {"status": "success", "message": "Tool permissions updated and reloaded"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/allowed")
async def get_allowed_tools(mode: str):
    """Get tools allowed for a specific mode."""
    from kernel.core.mode_manager import ExecutionMode
    
    mgr = get_tool_manager()
    try:
        exec_mode = ExecutionMode[mode.upper()]
        allowed = mgr.get_allowed_tools(exec_mode)
        return {"mode": mode, "allowed_tools": allowed}
    except KeyError:
        raise HTTPException(status_code=400, detail=f"Invalid mode: {mode}")
