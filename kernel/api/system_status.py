"""
System Status API
Real-time kernel health, stats, and diagnostics.
"""

from fastapi import APIRouter
import psutil
import os
from datetime import datetime
from pathlib import Path

router = APIRouter(prefix="/api/status", tags=["status"])

@router.get("/health")
async def get_system_health():
    """Get comprehensive system health status."""
    process = psutil.Process(os.getpid())
    
    return {
        "status": "online",
        "uptime_seconds": (datetime.now() - datetime.fromtimestamp(process.create_time())).total_seconds(),
        "memory": {
            "rss_mb": process.memory_info().rss / 1024 / 1024,
            "percent": process.memory_percent()
        },
        "cpu_percent": process.cpu_percent(interval=0.1),
        "threads": process.num_threads(),
        "open_files": len(process.open_files()),
        "connections": len(process.connections())
    }

@router.get("/logs")
async def get_recent_logs(lines: int = 50):
    """Get recent kernel logs."""
    log_path = Path(__file__).parent.parent / "logs" / "service.log"
    
    if not log_path.exists():
        return {"logs": [], "message": "No log file found"}
    
    try:
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            return {"logs": [line.strip() for line in recent_lines]}
    except Exception as e:
        return {"logs": [], "error": str(e)}

@router.get("/config/paths")
async def get_config_paths():
    """Get all configuration file paths."""
    kernel_path = Path(__file__).parent.parent
    
    return {
        "kernel_root": str(kernel_path),
        "config_dir": str(kernel_path / "config"),
        "brain_dir": str(kernel_path.parent / "brain"),
        "registry_dir": str(kernel_path.parent / "registry"),
        "logs_dir": str(kernel_path / "logs"),
        "files": {
            "models": str(kernel_path.parent / "registry" / "models.json"),
            "tool_permissions": str(kernel_path / "config" / "tool_permissions.json"),
            "system_prompts": str(kernel_path / "config" / "system_prompts.json"),
            "agent_models": str(kernel_path / "config" / "agent_models.json"),
            "mcp_servers": str(kernel_path / "config" / "mcp_servers.json")
        }
    }
