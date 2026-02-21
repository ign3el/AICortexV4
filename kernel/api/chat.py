"""Chat API Module - Conversation Threads and Executive Agent

Provides chat interface with Executive agent and thread management.
"""

import os
import sys
import json
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# In-memory thread storage (replace with persistent storage in production)
_threads: Dict[str, Dict[str, Any]] = {}

class MessageRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)

class MessageResponse(BaseModel):
    thread_id: str
    response: str
    timestamp: str

class ThreadInfo(BaseModel):
    thread_id: str
    created_at: str
    updated_at: str
    message_count: int


@router.post("/message", response_model=MessageResponse)
async def send_message(request: MessageRequest):
    """Send a message to the Executive agent."""
    try:
        # Generate or use existing thread ID
        thread_id = request.thread_id or str(uuid.uuid4())
        
        # Initialize thread if new
        if thread_id not in _threads:
            _threads[thread_id] = {
                "messages": [],
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        
        # Add user message
        _threads[thread_id]["messages"].append({
            "role": "user",
            "content": request.message,
            "timestamp": datetime.now().isoformat()
        })
        
        # Execute Executive agent
        from kernel.core.executor import execute_agent
        
        result = await execute_agent(
            agent_name="Executive",
            task=request.message,
            tools=[],
            context={"thread_id": thread_id, **request.context}
        )
        
        response_text = result.get("data", {}).get("response", result.get("message", "No response"))
        
        # Add assistant response
        _threads[thread_id]["messages"].append({
            "role": "assistant",
            "content": response_text,
            "timestamp": datetime.now().isoformat()
        })
        
        _threads[thread_id]["updated_at"] = datetime.now().isoformat()
        
        return MessageResponse(
            thread_id=thread_id,
            response=response_text,
            timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@router.get("/threads", response_model=List[ThreadInfo])
async def list_threads():
    """List all conversation threads."""
    return [
        ThreadInfo(
            thread_id=tid,
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            message_count=len(data["messages"])
        )
        for tid, data in _threads.items()
    ]


@router.get("/threads/{thread_id}")
async def get_thread(thread_id: str):
    """Get a specific thread with all messages."""
    if thread_id not in _threads:
        raise HTTPException(status_code=404, detail="Thread not found")
    
    return _threads[thread_id]
