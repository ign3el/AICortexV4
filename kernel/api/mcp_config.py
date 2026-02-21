"""
MCP Configuration API
Manage Model Context Protocol server configurations.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from kernel.core.mcp_config_manager import get_mcp_config_manager

router = APIRouter(prefix="/api/mcp", tags=["mcp"])

class MCPServer(BaseModel):
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = {}
    disabled: Optional[bool] = False

@router.get("/servers")
async def get_mcp_servers():
    """Get all MCP server configurations."""
    mgr = get_mcp_config_manager()
    return {"servers": mgr.get_all_servers()}

@router.post("/servers")
async def update_mcp_servers(servers: Dict[str, Any] = Body(...)):
    """Update all MCP server configurations."""
    mgr = get_mcp_config_manager()
    try:
        mgr.update_servers(servers)
        return {"status": "success", "message": "MCP servers updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/servers/{name}")
async def add_mcp_server(name: str, server: MCPServer):
    """Add a new MCP server."""
    mgr = get_mcp_config_manager()
    try:
        mgr.add_server(name, server.command, server.args, server.env)
        return {"status": "success", "name": name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/servers/{name}")
async def remove_mcp_server(name: str):
    """Remove an MCP server."""
    mgr = get_mcp_config_manager()
    try:
        mgr.remove_server(name)
        return {"status": "success", "name": name}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/servers/{name}/toggle")
async def toggle_mcp_server(name: str, enabled: bool = Body(..., embed=True)):
    """Enable or disable an MCP server."""
    mgr = get_mcp_config_manager()
    try:
        mgr.toggle_server(name, enabled)
        return {"status": "success", "name": name, "enabled": enabled}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
