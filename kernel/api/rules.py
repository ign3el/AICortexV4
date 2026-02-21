"""
Custom Rules API
Manage cortexrules.md files (global and project-specific).
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
from kernel.core.rules_manager import get_rules_manager

router = APIRouter(prefix="/api/rules", tags=["rules"])

class RulesContent(BaseModel):
    content: str

@router.get("/global")
async def get_global_rules():
    """Get global cortexrules.md content."""
    mgr = get_rules_manager()
    content = mgr.get_global_rules()
    return {
        "path": str(mgr.global_rules_path),
        "content": content or "",
        "exists": content is not None
    }

@router.post("/global")
async def set_global_rules(data: RulesContent):
    """Set global cortexrules.md content."""
    mgr = get_rules_manager()
    try:
        mgr.set_global_rules(data.content)
        return {"status": "success", "path": str(mgr.global_rules_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/project")
async def get_project_rules(workspace: Optional[str] = None):
    """Get project-specific cortexrules.md content."""
    mgr = get_rules_manager()
    content = mgr.get_project_rules(workspace)
    
    path = None
    if workspace:
        from pathlib import Path
        path = str(Path(workspace) / "cortexrules.md")
    
    return {
        "path": path,
        "content": content or "",
        "exists": content is not None,
        "workspace": workspace
    }

@router.post("/project")
async def set_project_rules(data: RulesContent, workspace: str):
    """Set project-specific cortexrules.md content."""
    if not workspace:
        raise HTTPException(status_code=400, detail="workspace path required")
    
    mgr = get_rules_manager()
    try:
        mgr.set_project_rules(workspace, data.content)
        from pathlib import Path
        return {"status": "success", "path": str(Path(workspace) / "cortexrules.md")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/combined")
async def get_combined_rules(workspace: Optional[str] = None):
    """Get both global and project rules combined."""
    mgr = get_rules_manager()
    global_rules, project_rules, combined = mgr.get_combined_rules(workspace)
    
    return {
        "global": {
            "path": str(mgr.global_rules_path),
            "content": global_rules or "",
            "exists": global_rules is not None
        },
        "project": {
            "path": str(Path(workspace) / "cortexrules.md") if workspace else None,
            "content": project_rules or "",
            "exists": project_rules is not None
        },
        "combined": combined
    }
