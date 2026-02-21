"""Dashboard API Endpoints

All dashboard data endpoints migrated from kernel.py
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import json
import logging
import asyncio
import time

# Import config
from kernel.config import HOME_DIR, BRAIN_DIR, WORKFLOWS_DIR, LAW_FILE

# Import state
from kernel.state import state

# Import router functions
from kernel.model_router import intelligent_orchestrator_stream

# Import Registry Services
try:
    from registry.response_cache import get_cache
    from registry.task_batcher import get_batcher
    from registry.cost_predictor import predict_cost as predict_cost_impl
except ImportError:
    get_cache = lambda: None
    get_batcher = lambda: None
    predict_cost_impl = lambda x, y=None: {"error": "CostPredictor not found"}

router = APIRouter(prefix="/api", tags=["dashboard"])
logger = logging.getLogger("AgenticCortex.API.Dashboard")

@router.get("/logs/stream")
async def logs_stream(request: Request):
    """Alias for global events stream for dashboard logs."""
    from kernel.api.events import sse_events
    return await sse_events(request)

@router.get("/ai/stream")
async def ai_stream(
    prompt: str, 
    target: str = "chat-only", 
    model: str = "sovereign-orchestrator", 
    session_id: Optional[str] = None
):
    """Dashboard-specific AI streaming endpoint."""
    async def stream_generator():
        # Setup context
        context = {
            "session_id": session_id,
            "target": target,
            "source": "dashboard"
        }
        
        # Prepare messages
        messages = [{"role": "user", "content": prompt}]
        
        # Determine agent role
        agent_role = "Orchestrator"
        if target == "code": agent_role = "Coder"
        
        try:
            async for payload in intelligent_orchestrator_stream(
                agent_role, 
                messages, 
                context=context, 
                model_id=model
            ):
                yield f"data: {json.dumps(payload)}\n\n"
            
            # Final event
            yield "event: done\ndata: [DONE]\n\n"
            
        except Exception as e:
            logger.error(f"AI Stream Error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@router.get("/state")
async def get_state() -> Dict[str, Any]:
    """Get current kernel state."""
    return {
        "status": "online",
        "version": "4.3.1-modular",
        "timestamp": datetime.now().isoformat(),
        "pipelines": len(state.finished_pipelines),
        "api_calls": len(state.api_call_log),
        "active_executions": len(state.execution_managers)
    }

@router.get("/service")
async def get_service_status():
    """Get service status."""
    return {
        "service_name": "AgenticCortexV4",
        "status": "RUNNING",
        "version": "4.3.1-modular",
        "mode": "modular"
    }

@router.get("/knowledge")
async def get_knowledge() -> Dict[str, Any]:
    """Get knowledge base documents (JSON and Markdown)."""
    try:
        knowledge_dir = os.path.join(BRAIN_DIR, "knowledge")
        documents = []
        if os.path.exists(knowledge_dir):
            for f in os.listdir(knowledge_dir):
                if f.endswith((".json", ".md")):
                    documents.append({
                        "id": f, 
                        "name": f.replace(".json", "").replace(".md", ""), 
                        "type": "knowledge",
                        "ext": os.path.splitext(f)[1]
                    })
        return {"documents": documents}
    except Exception as e:
        logger.error(f"Error loading knowledge: {e}")
        return {"documents": [], "error": str(e)}

@router.get("/skills")
async def get_skills() -> Dict[str, Any]:
    """Get available skills (JSON and Markdown)."""
    try:
        skills_dir = os.path.join(BRAIN_DIR, "skills")
        skills = []
        if os.path.exists(skills_dir):
            for f in os.listdir(skills_dir):
                if f.endswith((".json", ".md")):
                    skills.append({
                        "id": f, 
                        "name": f.replace(".json", "").replace(".md", ""), 
                        "type": "skill",
                        "ext": os.path.splitext(f)[1]
                    })
        return {"skills": skills}
    except Exception as e:
        logger.error(f"Error loading skills: {e}")
        return {"skills": [], "error": str(e)}

@router.get("/protocols")
async def get_protocols() -> Dict[str, Any]:
    """Get SME protocols (JSON and Markdown)."""
    try:
        protocols_dir = os.path.join(BRAIN_DIR, "protocols")
        protocols = []
        if os.path.exists(protocols_dir):
            for f in os.listdir(protocols_dir):
                if f.endswith((".json", ".md")):
                    protocols.append({
                        "id": f, 
                        "name": f.replace(".json", "").replace(".md", ""), 
                        "type": "protocol",
                        "ext": os.path.splitext(f)[1]
                    })
        return {"protocols": protocols}
    except Exception as e:
        logger.error(f"Error loading protocols: {e}")
        return {"protocols": [], "error": str(e)}

@router.get("/artifacts")
async def get_artifacts() -> Dict[str, Any]:
    """Get mission artifacts."""
    try:
        artifacts_dir = os.path.join(HOME_DIR, "data", "artifacts")
        artifacts = []
        if os.path.exists(artifacts_dir):
            for f in os.listdir(artifacts_dir):
                artifacts.append({"id": f, "name": f, "type": "artifact"})
        return {"artifacts": artifacts}
    except Exception as e:
        logger.error(f"Error loading artifacts: {e}")
        return {"artifacts": [], "error": str(e)}

@router.get("/guardrails")
async def get_guardrails() -> Dict[str, Any]:
    """Get active guardrails/laws."""
    try:
        with open(LAW_FILE, 'r', encoding='utf-8') as f:
            laws = json.load(f)
        return {
            "laws": laws.get("enforcement_policies", {}),
            "security_level": "standard",
            "version": laws.get("version", "unknown")
        }
    except Exception as e:
        logger.error(f"Error loading laws: {e}")
        return {"laws": {}, "security_level": "standard", "error": str(e)}

@router.get("/config/models")
async def get_models_config():
    """Get models configuration."""
    try:
        models_file = os.path.join(HOME_DIR, "registry", "models.json")
        if os.path.exists(models_file):
            with open(models_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"Error loading models config: {e}")
        return {}

@router.get("/brain/content")
async def get_brain_content(path: str):
    """Read file content from brain directory."""
    try:
        # Prevent path traversal
        clean_path = os.path.normpath(path).lstrip(os.path.sep)
        full_path = os.path.join(BRAIN_DIR, clean_path)
        
        if not full_path.startswith(BRAIN_DIR):
             raise HTTPException(status_code=403, detail="Access denied")
             
        if not os.path.exists(full_path):
            raise HTTPException(status_code=404, detail="File not found")
            
        from fastapi.responses import FileResponse
        return FileResponse(full_path)
    except Exception as e:
        logger.error(f"Error reading brain content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/api_calls")
async def get_dashboard_api_calls(limit: int = 100):
    """Get recent API calls for dashboard usage tracking."""
    try:
        logs = state.get_api_logs(limit=limit)
        return {"status": "success", "log": logs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("/cache/stats")
async def get_cache_stats():
    """Get response cache performance metrics."""
    try:
        cache = get_cache()
        if cache:
            return {"status": "success", "cache_stats": cache.get_stats()}
        return {"status": "error", "message": "Cache not available"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("/batching/stats")
async def get_batching_stats():
    """Get task batching metrics."""
    try:
        batcher = get_batcher()
        if batcher:
            return {"status": "success", "batching_stats": batcher.get_stats()}
        return {"status": "error", "message": "Batcher not available"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("/predict-cost")
async def predict_cost(prompt: str):
    """Predict cost for a prompt before execution."""
    try:
        prediction = predict_cost_impl(prompt)
        return {"status": "success", "prediction": prediction}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("/telemetry")
async def get_telemetry():
    """Returns granular provider telemetry and rate limits."""
    try:
        # Fetch from telemetry service if available
        try:
            from kernel.services.telemetry import telemetry_collector
            quota = telemetry_collector.get_quota_status()
            api_calls = telemetry_collector.get_api_calls()
        except:
            quota = {}
            api_calls = []

        return {
            "status": "success",
            "providers": {},
            "agent_stats": state.agent_model_stats,
            "quota_status": quota,
            "recent_telemetry": api_calls[-20:]
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
