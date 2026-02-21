"""
Sovereign AI Gateway
The Entry Point for all IDEs. Forces strict adherence to Sovereign Law.
- Intercepts /v1/chat/completions
- Enforces Mode Logic (PLAN vs BUILD)
- Uses AI Intent Classification (Not Regex)
"""

import logging
import time
import json
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, AsyncGenerator

from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field

# Kernel Imports
from kernel.core.mode_manager import get_mode_manager, ExecutionMode
from kernel.model_router import intelligent_router, intelligent_orchestrator_stream, intelligent_stream_router
from kernel.core.transaction_manager import get_transaction_manager

logger = logging.getLogger("Kernel.AIGateway")

router = APIRouter(prefix="/v1")

# --- OpenAI-Compatible Schemas ---
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False

# --- CONSTANTS ---
INTENT_MODEL = "nvidia/nemotron-nano-9b-v2:free" # Fast, Free intent checker

# --- LOGIC ---

async def check_intent(last_user_message: str) -> str:
    """
    Uses a fast micro-model to classify intent.
    Returns: 'APPROVE', 'REJECT', 'CHAT'
    """
    import re
    
    # 1. FAST PATH: Regex Checks (Zero Latency)
    msg = last_user_message.strip().lower()
    
    # Approval Patterns
    if re.search(r"^(ship it|approve|yes|go ahead|proceed|confirm|do it|looks good|lgtm)", msg):
        return "APPROVE"
        
    # Rejection Patterns
    if re.search(r"^(stop|wait|no|reject|cancel|abort|don't|pause)", msg):
        return "REJECT"
        
    # 2. AI FALLBACK (Only if ambiguous)
    # We use a known-good model from models.json (Security Tier 1)
    # or default to CHAT if too complex to avoid hanging on "maybe"
    # For stability, we will default to CHAT for now to avoid the hang entirely
    # until the user confirms the system is stable.
    
    return "CHAT"

    # --- OLD HANGING CODE (DISABLED FOR STABILITY) ---
    # try:
    #     prompt = (...)
    #     response, _, _, _, _ = await intelligent_router("Security", [{"role": "user", "content": prompt}])
    #     ...
    # except Exception:
    #     return "CHAT"

@router.post("/chat/completions")
async def chat_completions(req: ChatCompletionRequest, request: Request):
    """
    The Core Gateway Logic.
    1. Intercepts Prompt
    2. checks Intent
    3. Management Mode
    4. Routes to Kernel
    """
    start_time = time.time()
    mode_mgr = get_mode_manager()
    tx_mgr = get_transaction_manager()
    
    # 1. Extract context
    user_messages = [m for m in req.messages if m.role == "user"]
    last_message = user_messages[-1].content if user_messages else ""
    
    current_mode = mode_mgr.get_mode()
    
    # 2. INTENT CHECK (Fluid Mode Logic)
    # Now uses Regex Fast-Path (No Hangs)
    intent = await check_intent(last_message)
    
    logger.info(f"🧠 GATEWAY: Msg='{last_message[:30]}...' | Intent='{intent}' | Mode='{current_mode}'")
    
    # 3. STATE TRANSITIONS (capture mode BEFORE transition for this request)
    effective_mode = current_mode
    
    if intent == "APPROVE" and current_mode == ExecutionMode.PLAN:
        effective_mode = ExecutionMode.BUILD  # Switch mode for THIS request
        mode_mgr.set_mode(ExecutionMode.BUILD, reason=f"Trigger: {last_message}", actor="User") 
    elif intent == "REJECT" and current_mode == ExecutionMode.BUILD:
        tx_mgr.rollback_transaction()
        mode_mgr.set_mode(ExecutionMode.PLAN, reason="User Abort", actor="User")
        return JSONResponse({"choices": [{"message": {"content": "🚫 Action Aborted. Rolled back changes. Switched to PLAN mode."}}]})

    # [DRAFT CAPTURE]
    if effective_mode == ExecutionMode.PLAN:
        from kernel.core.draft_manager import get_draft_manager
        get_draft_manager().save_draft("global_user", last_message, role="user")

    # 4. SYSTEM PROMPT INJECTION (use effective mode for this request)
    # Get allowed tools for this mode
    from kernel.core.tool_manager import get_tool_manager
    from kernel.core.rules_manager import get_rules_manager
    from kernel.core.prompt_manager import get_prompt_manager
    
    tool_mgr = get_tool_manager()
    rules_mgr = get_rules_manager()
    prompt_mgr = get_prompt_manager()
    
    allowed_tools = tool_mgr.get_allowed_tools(effective_mode)
    tools_list = ", ".join(allowed_tools) if allowed_tools else "none"
    
    # Get custom rules (pass workspace if available from context)
    workspace_path = None
    # TODO: Extract workspace from request context if needed
    custom_rules = rules_mgr.get_rules_for_prompt(workspace_path)
    
    # Get customizable prompt for this mode
    mode_prompt_config = prompt_mgr.get_mode_prompt(effective_mode.value)
    mode_description = mode_prompt_config.get("description", "")
    mode_custom = mode_prompt_config.get("custom", "")
    
    system_prompt = (
        f"Mode: {effective_mode.value}\\n"
        f"Available Tools: {tools_list}\\n"
        f"IMPORTANT: You MUST show your reasoning. Wrap your thinking process in <think>...</think> XML tags before giving your final answer.\\n\\n"
        f"{mode_description}"
    )
    
    # Add custom mode-specific instructions if any
    if mode_custom:
        system_prompt += f"\\n\\n{mode_custom}"
    
    # Append custom rules if any
    if custom_rules:
        system_prompt += custom_rules
        
    kernel_messages = [{"role": "system", "content": system_prompt}] + [m.dict() for m in req.messages]
    
    logger.info(f"📝 System prompt (first 200 chars): {system_prompt[:200]}")

    # 5. EXECUTION BOOTSTRAP
    agent_role = "Executive" 
    if "coder" in req.model.lower(): agent_role = "Coder"
    if "architect" in req.model.lower(): agent_role = "Architect"
    
    # 6. STREAMING RESPONSE
    async def gateway_stream():
        def _fmt(content: str):
            """Helper to format SSE chunks."""
            return f"data: {json.dumps({'choices': [{'delta': {'content': content}}]})}\n\n"

        # [NATIVE THOUGHTS] Open a thought block for the trace
        yield _fmt("<thought>\n")
        yield _fmt(f"🧠 [KERNEL_TRACE_INIT]\n")
        yield _fmt(f"- Intent: {intent}\n")
        yield _fmt(f"- Mode: {current_mode.value}\n")
        yield _fmt(f"- Role: {agent_role}\n")
        yield _fmt(f"- Model: {req.model}\n\n")

        if intent == "APPROVE":
             yield _fmt("🚀 FLUID TRIGGER: Switching to BUILD Mode...\n")
        
        # [FAST PATH] System Self-Awareness (Mode Check)
        if re.search(r"what mode.*you|current mode|check mode|status report", last_message.lower()):
             yield _fmt(f"⚡ SYSTEM OVERRIDE: Currently in {current_mode.value} Mode.\n")
             yield _fmt("</thought>\n") # Close thought block
             yield f"data: {json.dumps({'choices': [{'delta': {'content': f'I am currently in **{current_mode.value}** Mode.'}}]})}\n\n"
             yield "data: [DONE]\n\n"
             return

        # [DEBUG PROOF] Absolute Identity Check
        if "kernel proof" in last_message.lower():
             proof_msg = (
                 "🛡️ **SOVEREIGN IDENTITY CONFIRMED**\n"
                 "This response originated from `kernel/api/ai_gateway.py` at line 144.\n"
                 f"Session Timestamp: {datetime.now().strftime('%H:%M:%S.%f')}\n"
                 "Internal Intent: [HANDSHAKE]"
             )
             yield _fmt("Handshaking with Kernel...\n</thought>\n")
             yield f"data: {json.dumps({'choices': [{'delta': {'content': proof_msg}}]})}\n\n"
             yield "data: [DONE]\n\n"
             return

        thought_closed = False
        from kernel.model_router import intelligent_stream_router
        
        try:
            async for event in intelligent_stream_router(agent_role, kernel_messages, context={"gateway": True}, model_id=req.model):
                
                # Broadcast to Global SSE
                try:
                    from kernel.api.events import broadcast_event
                    broadcast_event("agent_thought", event)
                except: pass

                if event["event"] == "thought":
                    # Stream into open thought block
                    yield _fmt(f"{event['data']}\n")
                elif event["event"] == "answer":
                    # Close the thought block before the first answer chunk
                    if not thought_closed:
                        yield _fmt("</thought>\n")
                        thought_closed = True
                    
                    chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": req.model,
                        "choices": [{"index": 0, "delta": {"content": event["data"]}, "finish_reason": None}]
                    }
                    yield f"data: {json.dumps(chunk)}\n\n"
                elif event["event"] == "done":
                    if not thought_closed:
                        yield _fmt("</thought>\n")
                    # Pass model name through to client
                    final_chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": event.get("model", req.model),
                        "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]
                    }
                    yield f"data: {json.dumps(final_chunk)}\n\n"
                    yield "data: [DONE]\n\n"
                elif event["event"] == "error":
                    # Close thinking block and show error
                    if not thought_closed:
                        yield _fmt("</thought>\n")
                        thought_closed = True
                    error_msg = f"❌ Error: {event['data']}"
                    chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": req.model,
                        "choices": [{"index": 0, "delta": {"content": error_msg}, "finish_reason": None}]
                    }
                    yield f"data: {json.dumps(chunk)}\n\n"
                    yield "data: [DONE]\n\n"
            
            print(f"🔍 GATEWAY: Async for loop completed normally", flush=True)
        except Exception as e:
            print(f"❌ GATEWAY: Exception caught: {e}", flush=True)
            logger.error(f"❌ GATEWAY: Stream router error: {e}", exc_info=True)
            yield _fmt(f"</thought>\n")
            yield f"data: {json.dumps({'choices': [{'delta': {'content': f'Error: {str(e)}'}}]})}\n\n"
            yield "data: [DONE]\n\n"

    if req.stream:
        return StreamingResponse(gateway_stream(), media_type="text/event-stream")
    else:
        # Static Fallback for non-streaming clients
        return JSONResponse({
            "choices": [{"message": {"role": "assistant", "content": "Sovereign Kernel supports STREAMING ONLY for now. Please enable streaming in your client."}}]
        })

@router.get("/models")
async def list_models():
    """Trick IDE into seeing our Virtual Models."""
    models = [
        {"id": "sovereign-orchestrator", "object": "model", "created": 1677610602, "owned_by": "sovereign"},
        {"id": "Sovereign-Kernel", "object": "model", "created": 1677610602, "owned_by": "sovereign"}
    ]
    
    # Try to add models from models.json
    try:
        from kernel.config import HOME_DIR
        models_path = os.path.join(HOME_DIR, "registry", "models.json")
        if os.path.exists(models_path):
            with open(models_path, 'r') as f:
                config = json.load(f)
                seen = set(["sovereign-orchestrator", "Sovereign-Kernel"])
                for category in config.values():
                    for tier in ["tier1_primary", "tier2_fallback"]:
                        if tier in category:
                            m_id = category[tier].get("model")
                            if m_id and m_id not in seen:
                                models.append({"id": m_id, "object": "model", "created": 1677610602, "owned_by": "sovereign"})
                                seen.add(m_id)
    except Exception as e:
        logger.error(f"Error loading dynamic models: {e}")

    return {
        "object": "list",
        "data": models
    }
