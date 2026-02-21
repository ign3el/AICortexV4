"""
Sovereign Mode API
Endpoints for Manual Mode Control and Status.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from kernel.core.mode_manager import get_mode_manager, ExecutionMode

router = APIRouter(prefix="/api/mode", tags=["mode"])

class ModeSwitchRequest(BaseModel):
    mode: ExecutionMode
    reason: str

@router.get("/status")
async def get_mode_status():
    """Get current kernel mode."""
    mgr = get_mode_manager()
    return {
        "mode": mgr.get_mode(),
        "is_locked": mgr.get_mode() == ExecutionMode.PLAN
    }

@router.post("")
async def set_mode_simple(payload: dict = Body(...)):
    """
    Simple mode setter for UI (expects {mode: string}).
    """
    mgr = get_mode_manager()
    mode_str = payload.get("mode", "").upper()
    try:
        mode = ExecutionMode[mode_str]
        mgr.set_mode(mode, reason="UI Mode Toggle", actor="User")
        return {"status": "success", "mode": mode.value}
    except KeyError:
        raise HTTPException(status_code=400, detail=f"Invalid mode: {mode_str}")

@router.post("/switch")
async def switch_mode(req: ModeSwitchRequest):
    """
    Manually switch mode (Admin Override).
    """
    mgr = get_mode_manager()
    try:
        mgr.set_mode(req.mode, reason=req.reason, actor="API_Override")
        return {"status": "success", "mode": req.mode}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
@router.get("/history")
async def get_mode_history():
    """Get audit log of mode switches."""
    mgr = get_mode_manager()
    if hasattr(mgr, '_audit_log'):
        return mgr._audit_log
    return []

@router.post("/lock")
async def lock_mode():
    """Force switch to PLAN mode (Emergency Lock)."""
    mgr = get_mode_manager()
    mgr.set_mode(
        ExecutionMode.PLAN, 
        reason="Manual Lock Triggered", 
        actor="User_Override"
    )
    return {"status": "locked", "mode": "PLAN"}
