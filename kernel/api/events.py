"""Events API Endpoints

Handles SSE streaming routes.
"""

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from typing import Dict, Any
import asyncio
import json
import logging
import time

from kernel.state import state

router = APIRouter(tags=["events"])
logger = logging.getLogger("AgenticCortex.API.Events")


# In-memory event queues for SSE
EVENT_QUEUES = []

# V4.5 Mode Broadcast Listener
async def _mode_listener():
    from kernel.core.mode_manager import get_mode_manager
    mgr = get_mode_manager()
    last_len = 0
    while True:
        # Simple polling for audit log changes (efficient enough for local)
        curr_len = len(mgr._audit_log)
        if curr_len > last_len:
            # Broadcast the new events
            for i in range(last_len, curr_len):
                entry = mgr._audit_log[i]
                broadcast_event("mode_change", entry)
            last_len = curr_len
        await asyncio.sleep(0.5)

# Start background listener on module load (or better, on app startup)
# Since we can't easily hook app startup from here, we'll start lazily on first connection
_listener_started = False

@router.get("/api/events")
async def sse_events(request: Request):
    """SSE stream for real-time events."""
    async def event_generator():
        global _listener_started
        if not _listener_started:
            asyncio.create_task(_mode_listener())
            _listener_started = True
            
        queue = asyncio.Queue()
        EVENT_QUEUES.append(queue)
        try:
            while True:
                if await request.is_disconnected():
                    break
                
                # Get data from queue
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=5.0)
                    yield f"data: {json.dumps(data)}\n\n"
                except asyncio.TimeoutError:
                    # Send heartbeat
                    yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': time.time()})}\n\n"
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"SSE Error: {e}")
        finally:
            if queue in EVENT_QUEUES:
                EVENT_QUEUES.remove(queue)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@router.get("/stream")
async def execution_stream(execution_id: str):
    """Stream execution updates for specific execution."""
    async def stream_generator():
        try:
            while True:
                # Check if execution is still running
                if execution_id not in state.execution_managers:
                    # Check if completed
                    for p in state.finished_pipelines:
                        if p.get("id") == execution_id:
                            yield f"data: {json.dumps({'status': 'completed', 'result': p})}\n\n"
                            return
                    
                    yield f"data: {json.dumps({'status': 'not_found'})}\n\n"
                    return
                
                # Get manager status
                manager = state.execution_managers.get(execution_id)
                if manager:
                    yield f"data: {json.dumps({'status': 'running', 'progress': manager.steps})}\n\n"
                
                await asyncio.sleep(1.0)
                
        except Exception as e:
            logger.error(f"Stream error for {execution_id}: {e}")
            yield f"data: {json.dumps({'status': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream"
    )

def broadcast_event(event_type: str, data: Dict[str, Any]):
    """Broadcast an event to all connected SSE clients."""
    message = {
        "type": event_type,
        "data": data,
        "timestamp": time.time()
    }
    
    for queue in EVENT_QUEUES:
        try:
            asyncio.create_task(queue.put(message))
        except Exception as e:
            logger.warning(f"Failed to broadcast to queue: {e}")
