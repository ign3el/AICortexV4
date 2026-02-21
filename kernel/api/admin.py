"""Admin API Endpoints

Administrative endpoints for system management and manual reloads.
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import os

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/reload/json")
async def reload_json_configs() -> Dict[str, Any]:
    """Force reload all JSON configurations."""
    try:
        from kernel.services.hot_reload import get_hot_reload_manager
        manager = get_hot_reload_manager()
        if manager:
            await manager.force_reload_all()
            return {
                "status": "success",
                "message": "All JSON configurations reloaded",
                "files_reloaded": len(manager.json_caches)
            }
        else:
            return {
                "status": "error",
                "message": "Hot-reload manager not initialized"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reload failed: {str(e)}")

@router.post("/reload/modules")
async def reload_python_modules() -> Dict[str, Any]:
    """Force reload all Python modules."""
    try:
        from kernel.services.hot_reload import get_hot_reload_manager
        manager = get_hot_reload_manager()
        if manager:
            # Count Python files
            python_files = [p for p in manager.mtimes if p.endswith('.py')]
            
            for file_path in python_files:
                await manager._reload_python_module(file_path)
            
            return {
                "status": "success",
                "message": "All Python modules reloaded",
                "modules_reloaded": len(python_files)
            }
        else:
            return {
                "status": "error",
                "message": "Hot-reload manager not initialized"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reload failed: {str(e)}")

@router.post("/reload/all")
async def reload_all() -> Dict[str, Any]:
    """Force reload all configurations and modules."""
    try:
        from kernel.services.hot_reload import get_hot_reload_manager
        manager = get_hot_reload_manager()
        if manager:
            await manager.force_reload_all()
            return {
                "status": "success",
                "message": "All configurations and modules reloaded",
                "files_monitored": len(manager.mtimes),
                "json_cached": len(manager.json_caches)
            }
        else:
            return {
                "status": "error",
                "message": "Hot-reload manager not initialized"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reload failed: {str(e)}")

@router.get("/reload/status")
async def get_reload_status() -> Dict[str, Any]:
    """Get hot-reload manager status."""
    try:
        from kernel.services.hot_reload import get_hot_reload_manager
        manager = get_hot_reload_manager()
        if manager:
            status = await manager.get_status()
            return {
                "status": "success",
                "data": status
            }
        else:
            return {
                "status": "warning",
                "message": "Hot-reload manager not initialized yet"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")

@router.get("/system/info")
async def get_system_info() -> Dict[str, Any]:
    """Get comprehensive system information."""
    try:
        from kernel.services.hot_reload import get_hot_reload_manager
        from kernel.state import state
        
        manager = get_hot_reload_manager()
        
        info = {
            "status": "success",
            "system": {
                "cortex_home": os.environ.get('CORTEX_HOME', 'Unknown'),
                "kernel_version": "4.3.1-modular",
                "mode": "modular",
                "hot_reload": "active" if manager else "inactive"
            },
            "state": {
                "pipelines": len(state.finished_pipelines),
                "api_calls": len(state.api_call_log),
                "active_executions": len(state.execution_managers)
            } if state else None,
            "hot_reload": await manager.get_status() if manager else None
        }
        
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Info retrieval failed: {str(e)}")
