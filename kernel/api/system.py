"""System API Endpoints

Handles health, config, and system routes.
"""

from fastapi import APIRouter
from typing import Dict, Any
from datetime import datetime
import os
import time
import logging

from kernel.config import HOME_DIR, KERNEL_VERSION

router = APIRouter(tags=["system"])
logger = logging.getLogger("AgenticCortex.API.System")

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "online",
        "version": "4.3.1-modular",
        "kernel_version": "V4.3 Sovereign",
        "timestamp": datetime.now().isoformat(),
        "mode": "modular",
        "features": {
            "state_management": True,
            "security_enforcement": True,
            "api_modular": True
        }
    }

@router.get("/api/modular/status")
async def modular_status() -> Dict[str, Any]:
    """Check modular system status."""
    return {
        "status": "operational",
        "phase": "2-complete",
        "version": "4.3.1-modular",
        "architecture": "modular",
        "kernel_mode": "bridged",
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/api/service")
async def get_service_status():
    """Get detailed service status."""
    try:
        import psutil
        process = psutil.Process(os.getpid())
        return {
            "service_name": "AgenticCortexV4",
            "status": "RUNNING",
            "uptime_s": time.time() - process.create_time(),
            "memory_mb": process.memory_info().rss / 1024 / 1024,
            "cpu_percent": psutil.cpu_percent(),
            "version": KERNEL_VERSION,
            "mode": "modular"
        }
    except Exception as e:
        logger.warning(f"Could not get detailed service stats: {e}")
        return {
            "service_name": "AgenticCortexV4",
            "status": "RUNNING",
            "version": KERNEL_VERSION,
            "mode": "modular"
        }
