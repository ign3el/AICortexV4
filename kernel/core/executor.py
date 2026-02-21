"""Core Agent Executor Module

Extracted from kernel.py - Handles agent execution with hot-reload, caching, batching, and telemetry.
"""

import os
import sys
import time
import asyncio
import importlib
import inspect
import threading
import traceback
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

# Import config
from kernel.config import REGISTRY_DIR, PROJECT_ROOT, AUDIT_LOG

# Import state
try:
    from kernel.state import state
except ImportError:
    state = None

# Module-level MTIME tracking (mutable globals)
AI_MCP_MTIME = 0
BASE_AGENT_MTIME = 0
AGENT_MTIMES = {}
AGENT_MEMORY_MTIME = 0
POLICY_CHECKER_MTIME = 0
RESPONSE_CACHE_MTIME = 0
UI_RENDERER_MTIME = 0
MODEL_ROUTER_MTIME = 0

# Import utilities
from kernel.utils.security import enforce_permission, enforce_policies

logger = logging.getLogger("AgenticCortex.Executor")

# Import lock for thread-safe module loading
IMPORT_LOCK = threading.Lock()

# Cache references (initialized lazily)
_learner_memory = None

def get_cache():
    """Get response cache instance."""
    try:
        from registry.response_cache import get_cache as _get_cache
        return _get_cache()
    except Exception as e:
        logger.debug(f"Cache not available: {e}")
        return None

def get_batcher():
    """Get batcher instance for transparent batching."""
    try:
        # Try to import batcher - may not exist in all setups
        from registry.batcher import get_batcher as _get_batcher
        return _get_batcher()
    except ImportError:
        # Batcher module doesn't exist yet
        return None
    except Exception as e:
        logger.debug(f"Batcher not available: {e}")
        return None

def log_api_call(agent_name: str, model: str, tokens_used: int, status: str = "success", 
                 request_payload: Optional[Dict] = None, response_payload: Optional[Dict] = None, mode: str = "single") -> bool:
    """Log API call with telemetry and quota tracking.
    
    Returns True if call was logged successfully, False if quota exceeded.
    """
    try:
        # Check quota using telemetry service
        from kernel.services.telemetry import telemetry_collector
        
        # Log with quota tracking (returns False if quota exceeded)
        quota_ok = telemetry_collector.log_api_call(agent_name, model, tokens_used, status, mode)
        
        if not quota_ok:
            logger.warning(f"API call from {agent_name} blocked - daily quota exceeded")
            return False
        
        # Also log to state manager for dashboard
        if state:
            state.log_api_call(agent_name, model, tokens_used, status)
        
        return True
    except Exception as e:
        logger.error(f"Failed to log API call: {e}")
        return False

class ExecutionEventManager:
    """Manages execution events and progress tracking."""
    
    def __init__(self, execution_id: str, task: str, agent_name: str, display_steps: Optional[List[str]] = None):
        self.execution_id = execution_id
        self.task = task
        self.agent_name = agent_name
        self.display_steps = display_steps or ["init", "exec", "finish"]
        self.steps = []
        self.current_step = 0
        self.metadata = {
            "started_at": datetime.now().isoformat(),
            "agent": agent_name,
            "task_preview": str(task)[:100]
        }
    
    def emit(self, event_type: str, data: Dict[str, Any]):
        """Emit an execution event."""
        event = {
            "type": event_type,
            "data": data,
            "timestamp": datetime.now().isoformat(),
            "execution_id": self.execution_id
        }
        self.steps.append(event)
        
        # Broadcast to SSE listeners
        try:
            from kernel.api.events import broadcast_event
            broadcast_event(event_type, {**data, "execution_id": self.execution_id})
        except Exception:
            pass
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "execution_id": self.execution_id,
            "agent_name": self.agent_name,
            "steps": self.steps,
            "metadata": self.metadata
        }

async def execute_agent(agent_name: str, task: str, tools: List[str], context: dict, manager: Optional[ExecutionEventManager] = None) -> dict:
    """
    Dynamically load and execute an agent from the registry.
    
    This is the main entry point for agent execution with support for:
    - Security enforcement (permissions & policies)
    - Response caching
    - Transparent batching
    - Self-healing on errors
    """
    # Enforce Security (Permissions)
    enforce_permission(agent_name, tools, context)
    
    # Enforce Sovereign Policies (Behavior)
    enforce_policies(agent_name, tools, context)

    # Mandatory Context Preparation (Safe code_content fallback)
    context.setdefault("code_content", context.get("generated_code") or context.get("code") or "")
    
    # Inject Event Publisher into agent context
    if manager:
        context["event_publisher"] = manager

    # V4.3 Fix: Safe log slice
    logger.info(f">>> EXECUTING AGENT: {agent_name} | Task: {str(task)[:50]}...")
    
    try:
        # --- RESPONSE CACHE CHECK ---
        cache = get_cache()
        cache_enabled = context.get("cache_enabled", True)
        
        if cache and cache_enabled:
            cached_result = cache.get(task, agent_name, context)
            if cached_result:
                logger.info(f"[CACHE HIT] Returning cached result for {agent_name}")
                hit_result = cached_result.copy()
                hit_result["_from_cache"] = True
                return hit_result
        
        # --- BATCHING CHECK ---
        batcher = get_batcher()
        batch_mode = context.get("batch_mode", True)
        
        if batcher and batch_mode:
            return await _execute_with_batching(agent_name, task, tools, context, manager, batcher)
        
        # --- FALLBACK STANDARD EXECUTION ---
        return await _execute_agent_impl(agent_name, task, tools, context, manager)

    except Exception as e:
        logger.warning(f"⚠️ SELF-HEAL: Execution error for {agent_name}: {e}. Triggering Diagnostic Loop...")
        return await _self_heal_and_retry(agent_name, task, tools, context, manager, e)

async def _execute_with_batching(agent_name: str, task: str, tools: List[str], context: dict, 
                                 manager: Optional[ExecutionEventManager], batcher) -> dict:
    """Execute with transparent batching support."""
    # Initialize final_results - used in batch processing
    final_results: List[Dict[str, Any]] = []
    
    batch_info = batcher.register_task(agent_name, task, context)
    is_orchestrator = batch_info.get("is_orchestrator", True)
    event = batch_info.get("event")
    task_data = batch_info.get("task_data")
    batch_key = batch_info.get("key")
    
    if is_orchestrator:
        # This thread is the orchestrator
        logger.info(f"[BATCHING] Thread {threading.get_ident()} is ORCHESTRATOR for {batch_key}")
        batch = batcher.collect_batch(batch_key)
        
        try:
            if not batch:
                return {"status": "failure", "message": "Batch collection failed"}
            
            if len(batch) == 1:
                # Graceful single task handling
                logger.info(f"[BATCHING] Executing single task gracefully for {agent_name}")
                result = await _execute_agent_impl(agent_name, task, tools, context, manager)
                batcher.distribute_results(batch, [result])
            else:
                # Real batch execution
                logger.info(f"[BATCHING] Executing batch of {len(batch)} tasks for {agent_name}")
                batch_prompt = batcher.create_batch_prompt(batch)
                
                batch_result_raw = await _execute_agent_impl(agent_name, batch_prompt, tools, context, manager)
                
                # Initialize final_results - will be populated if batch succeeds
                final_results: List[Dict[str, Any]] = []
                
                if batch_result_raw.get("status") == "success":
                    data = batch_result_raw.get("data", {})
                    raw_output = data.get("generated_code") or data.get("result") or batch_result_raw.get("message", "")
                    results = batcher.parse_batch_results(raw_output)
                    
                    shared_meta = {
                        "model_used": data.get("model_used") or batch_result_raw.get("model_name"),
                        "tokens_used": data.get("tokens_used", 0) // len(batch),
                        "execution_time_ms": batch_result_raw.get("execution_time_ms", 0) // len(batch)
                    }
                    
                    # Clear and populate final_results (initialized before if block)
                    final_results.clear()
                    for r in results:
                        r_data = r.get("data", {}) if isinstance(r, dict) else {}
                        if not r_data and isinstance(r, dict):
                            r_data = r
                        
                        m_name = r_data.get("model_used") or r_data.get("model_name") or shared_meta.get("model_used")
                        
                        flattened_data = {
                            **shared_meta,
                            **r_data,
                            "model_used": m_name,
                            "result": r.get("result", r)
                        }
                        r_norm = {"status": "success", "data": flattened_data}
                        final_results.append(r_norm)
                    
                    batcher.distribute_results(batch, final_results)
                    
                    # Log virtual API calls for batch members
                    for i, task_item in enumerate(batch):
                        if task_item != task_data:
                            try:
                                res_item = final_results[i] if i < len(final_results) else {}
                                item_data = res_item.get("data", {})
                                log_api_call(
                                    agent_name=agent_name,
                                    model=item_data.get("model_used", "Unknown"),
                                    tokens_used=item_data.get("tokens_used", 0),
                                    status="Success",
                                    request_payload={"agent_name": agent_name, "task": task_item["task"], "batched": True},
                                    response_payload={"status": "success", "data": item_data},
                                    mode="batch_member"
                                )
                            except: 
                                pass
                else:
                    batcher.distribute_results(batch, [batch_result_raw] * len(batch))
            
            # Orchestrator picks up its own result
            result = task_data["result"] if task_data and task_data.get("result") else (final_results[0] if final_results else {"status": "failure", "message": "Result mapping error"})
            return result
            
        except Exception as ex:
            logger.error(f"[BATCHING] Orchestrator CRITICAL error: {ex}")
            if 'batch' in locals():
                batcher.distribute_results(batch, [{"status": "failure", "message": f"Orchestrator error: {str(ex)}"}] * len(batch))
            return {"status": "failure", "message": str(ex)}
        finally:
            # Safety check: Wake up everyone
            if 'batch' in locals():
                for item in batch:
                    if item.get("event") and not item["event"].is_set():
                        item["event"].set()
    else:
        # This thread just waits for the orchestrator
        logger.info(f"[BATCHING] Thread {threading.get_ident()} WAITING for batch result ({batch_key})")
        if event:
            if not event.wait(timeout=120.0):
                return {"status": "failure", "message": "Batch execution timed out"}
        
        result = task_data.get("result", {"status": "failure", "message": "Batch coordination error"})
        return result

async def _self_heal_and_retry(agent_name: str, task: str, tools: List[str], context: dict,
                               manager: Optional[ExecutionEventManager], original_error: Exception) -> dict:
    """Attempt self-healing diagnostic and retry."""
    try:
        # Call Debug Agent to analyze the error
        debug_context = context.copy()
        debug_context["error_traceback"] = traceback.format_exc()
        debug_context["offending_agent"] = agent_name
        debug_context["failed_task"] = task
        
        diagnosis_prompt = f"The agent '{agent_name}' failed while performing task: '{task}'. Error: {original_error}. Analyze the traceback and provide a specific correction or missing context to allow a successful retry."
        
        # Use router for diagnosis
        try:
            from kernel.model_router import intelligent_router
            router_res = await intelligent_router("Debug", [{"role": "user", "content": diagnosis_prompt}], debug_context)
            diagnosis = router_res[0] if router_res else None
            
            if diagnosis and "[FALLBACK_TO_NATIVE]" not in diagnosis:
                logger.info(f"🩹 SELF-HEAL SUCCESS: Diagnosis received. Retrying...")
                context["remedy_context"] = diagnosis
                # Retry the execution once with the new context
                return await execute_agent(agent_name, task, tools, context, manager)
        except Exception as router_err:
            logger.debug(f"Router diagnosis failed: {router_err}")
            
    except Exception as heal_error:
        logger.error(f"❌ SELF-HEAL FAILED: Could not recover. Diagnostic error: {heal_error}")
    
    return {"status": "failure", "message": f"Execution error: {str(original_error)}"}

async def _execute_agent_impl(agent_name: str, task: str, tools: List[str], context: Dict[str, Any], 
                              manager: Optional[ExecutionEventManager] = None) -> Dict[str, Any]:
    """
    Internal helper for single agent runs with full telemetry and hot-reloading.
    """
    try:
        # Standard execution path determination
        module_name_stem = str(agent_name).lower()
        agent_file = os.path.join(REGISTRY_DIR, "agents", f"{module_name_stem}.py")
        is_custom_agent = os.path.exists(agent_file)
        
        full_module_name = f"agents.{module_name_stem}" if is_custom_agent else "agents.base_agent"
        
        t0 = time.time()
        
        # --- HOT RELOAD CHECK ---
        hot_reload_triggered = await _check_hot_reload(agent_name, agent_file, full_module_name, is_custom_agent)
        
        t1 = time.time()
        if t1 - t0 > 0.1:
            logger.info(f"⏱️ [PERF] Hot Reload Check: {int((t1-t0)*1000)}ms")
        
        # --- RESPONSE CACHE CHECK ---
        cache = get_cache()
        cache_enabled = context.get("cache_enabled", True)
        
        # Bypass cache if code just changed
        if hot_reload_triggered:
            logger.info(f"⚡ CACHE BYPASS: Code changed for {agent_name}, forcing fresh execution.")
            cache_enabled = False
        
        if cache and cache_enabled:
            cached_result = cache.get(task, agent_name, context)
            if cached_result:
                logger.info(f"[CACHE HIT] Returning cached result for {agent_name}")
                hit_result = cached_result.copy()
                hit_result["_from_cache"] = True
                return hit_result
        
        # --- LEARNER INJECTION ---
        kb_injected = []
        try:
            from registry.agent_memory import AgentMemoryWithKB
            memory = AgentMemoryWithKB(AUDIT_LOG)
            kb_context = memory.get_knowledge_context(task)
            if kb_context:
                logger.info(f"📚 LEARNER: Injected relevant KB context for {agent_name}")
                kb_injected = [f"KB_CONTEXT_{len(kb_context)} chars"]
                context["_kb_injected"] = kb_injected
                context["_original_task"] = task
                task = f"{kb_context}\n\nRELEVANT KNOWLEDGE APPLIED. NOW PERFORM TASK:\n{task}"
        except Exception as kb_err:
            logger.debug(f"Learner Injection skip: {kb_err}")
        
        # --- MODEL ROUTING ---
        use_model_router = context.get("use_model_router", False)
        if use_model_router:
            try:
                t_router_start = time.time()
                from kernel.model_router import get_model_for_agent
                model_name = get_model_for_agent(agent_name, "Tier 1 (Free)")
                context["model_preference"] = model_name
                logger.info(f"⏱️ [PERF] Model Router: {int((time.time() - t_router_start) * 1000)}ms")
            except Exception as e:
                logger.warning(f"[MODEL_ROUTER] Fallback: {e}")
        
        # --- AGENT EXECUTION ---
        with IMPORT_LOCK:
            module = importlib.import_module(full_module_name)
            
            # V5.6 FIX: Case-insensitive agent class lookup
            agent_class = None
            possible_names = [
                f"{agent_name[0].upper()}{agent_name[1:]}Agent",
                f"{agent_name.upper()}Agent",
                f"{agent_name.replace('_', '').title()}Agent",
            ]
            
            # Try case-insensitive search
            for attr_name in dir(module):
                if attr_name.lower() == f"{agent_name.replace('_', '').replace('-', '')}agent".lower():
                    agent_class = getattr(module, attr_name)
                    break
            
            # Fallback to possible names
            if not agent_class:
                for name in possible_names:
                    agent_class = getattr(module, name, None)
                    if agent_class:
                        break
            
            # Final fallback to BaseAgent
            if not agent_class:
                logger.warning(f"Could not find agent class for '{agent_name}', falling back to BaseAgent")
                agent_class = getattr(module, "BaseAgent")
        
        # Create and run agent
        agent_instance = agent_class(name=agent_name, context=context)
        start_time = time.time()
        
        # V4.3 Pure Async Refactor
        if inspect.iscoroutinefunction(agent_instance.run):
            result = await agent_instance.run(task, tools, context)
        else:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, agent_instance.run, task, tools, context)
        
        exec_time = int((time.time() - start_time) * 1000)
        logger.info(f"⏱️ [PERF] Agent Execution ({agent_name}): {exec_time}ms")
        
        if isinstance(result, dict):
            result["execution_time_ms"] = exec_time
        
        # --- CACHE RESULT ---
        if cache and cache_enabled and isinstance(result, dict) and result.get("status") == "success":
            cache.set(task, agent_name, context, result)
        
        # --- TELEMETRY & API LOGGING ---
        if isinstance(result, dict):
            try:
                data = result.get("data", {})
                model_used = data.get("model_used") or data.get("model_name", "Unknown")
                tokens_used = data.get("tokens_used", 0)
                
                log_api_call(
                    agent_name=agent_name,
                    model=model_used,
                    tokens_used=tokens_used,
                    status="success" if result.get("status") == "success" else "error"
                )
            except Exception as tel_err:
                logger.warning(f"Telemetry error: {tel_err}")
        
        # --- AUTO-DOCUMENTATION (Chronicle) ---
        if result and result.get("status") == "success":
            try:
                # Spawn Chronicle agent for documentation (fire and forget)
                asyncio.create_task(_spawn_chronicle(agent_name, task, result, context))
            except Exception as chronicle_err:
                logger.debug(f"Chronicle spawn error: {chronicle_err}")
        
        return result if isinstance(result, dict) else {"status": "success", "result": result, "execution_time_ms": exec_time}
        
    except Exception as e:
        logger.error(f"Execution error in _execute_agent_impl: {e}")
        return {"status": "failure", "message": f"Execution error: {str(e)}"}


async def _spawn_chronicle(agent_name: str, task: str, result: Dict[str, Any], context: Dict[str, Any]):
    """Spawn Chronicle agent for auto-documentation (fire and forget)."""
    try:
        # Filter unpicklable objects from context
        safe_context = {k: v for k, v in context.items() 
                       if k not in ["event_publisher", "agent_memory", "ai_server", "lock", "event"]}
        
        chronicle_task = (
            f"Document this execution:\n"
            f"Agent: {agent_name}\n"
            f"Task: {task}\n"
            f"Result Status: {result.get('status')}\n"
            f"Context Keys: {list(safe_context.keys())}\n"
            f"Create a brief summary for the knowledge base."
        )
        
        # Import and execute Chronicle (don't wait for result)
        from kernel.core.executor import execute_agent
        asyncio.create_task(execute_agent(
            agent_name="Chronicle",
            task=chronicle_task,
            tools=[],
            context={"auto_spawned": True, **safe_context}
        ))
        
        logger.info(f"📚 Chronicle spawned to document {agent_name} execution")
    except Exception as e:
        logger.debug(f"Chronicle documentation error: {e}")


async def _check_hot_reload(agent_name: str, agent_file: str, full_module_name: str, is_custom_agent: bool) -> bool:
    """Check and perform hot reload if files have changed."""
    hot_reload_triggered = False
    
    # Check AI Interface
    try:
        ai_mcp_file = os.path.join(REGISTRY_DIR, "ai_mcp.py")
        if os.path.exists(ai_mcp_file):
            curr_ai_mtime = os.path.getmtime(ai_mcp_file)
            global AI_MCP_MTIME
            if curr_ai_mtime > AI_MCP_MTIME:
                logger.info("🔥 HOT RELOAD: Detected changes in ai_mcp interface. Reloading...")
                with IMPORT_LOCK:
                    if "ai_mcp" in sys.modules:
                        importlib.reload(sys.modules["ai_mcp"])
                    AI_MCP_MTIME = curr_ai_mtime
                    hot_reload_triggered = True
    except Exception as e:
        logger.warning(f"AI_MCP hot reload check failed: {e}")
    
    # Check BaseAgent
    try:
        base_agent_file = os.path.join(REGISTRY_DIR, "agents", "base_agent.py")
        if os.path.exists(base_agent_file):
            curr_base_mtime = os.path.getmtime(base_agent_file)
            global BASE_AGENT_MTIME
            if curr_base_mtime > BASE_AGENT_MTIME:
                logger.info("🔥 HOT RELOAD: Detected changes in BaseAgent. Reloading...")
                with IMPORT_LOCK:
                    if "agents.base_agent" in sys.modules:
                        importlib.reload(sys.modules["agents.base_agent"])
                    BASE_AGENT_MTIME = curr_base_mtime
                    hot_reload_triggered = True
    except Exception as e:
        logger.warning(f"BaseAgent hot reload check failed: {e}")
    
    # Check Specific Agent
    if is_custom_agent:
        try:
            current_mtime = os.path.getmtime(agent_file)
            last_mtime = AGENT_MTIMES.get(agent_name, 0)
            
            if current_mtime > last_mtime:
                logger.info(f"🔥 HOT RELOAD: Detected changes in {agent_name} agent. Reloading module...")
                with IMPORT_LOCK:
                    # Reload BaseAgent first
                    if "agents.base_agent" in sys.modules:
                        importlib.reload(sys.modules["agents.base_agent"])
                    
                    if full_module_name in sys.modules:
                        importlib.reload(sys.modules[full_module_name])
                    
                    AGENT_MTIMES[agent_name] = current_mtime
                    hot_reload_triggered = True
        except Exception as hr_err:
            logger.warning(f"Hot reload check failed for {agent_name}: {hr_err}")
    
    return hot_reload_triggered

# Export main function
__all__ = ['execute_agent', 'ExecutionEventManager']
