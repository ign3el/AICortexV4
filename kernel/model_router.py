"""
Kernel Model Router (V4.3 Sovereign)
Implements Provider-Agnostic "Tiered Waterfall" Routing with hot-loadable config.
"""

import os
import sys
import json
import asyncio
import logging
from typing import List, Dict, Tuple, Any, Optional
from datetime import datetime
from dotenv import load_dotenv
from openai import AsyncOpenAI, APITimeoutError, RateLimitError, APIConnectionError, APIError

# Setup Logging
logger = logging.getLogger("Kernel.ModelRouter")

# Load Environment Variables
load_dotenv()

# --- CONFIG LOADING (V4.3 Sovereign) ---
PROJECT_ROOT = os.getenv("CORTEX_HOME", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
MODELS_CONFIG_FILE = os.path.join(PROJECT_ROOT, "registry", "models.json")

MODEL_MAP = {}
_LAST_MODIFIED = 0

def load_models_config():
    """Loads model configuration from JSON file."""
    global MODEL_MAP, _LAST_MODIFIED
    try:
        if os.path.exists(MODELS_CONFIG_FILE):
            mtime = os.path.getmtime(MODELS_CONFIG_FILE)
            if mtime > _LAST_MODIFIED:
                with open(MODELS_CONFIG_FILE, 'r') as f:
                    MODEL_MAP = json.load(f)
                _LAST_MODIFIED = mtime
                logger.info(f"🌊 CONFIG: Sovereign models.json loaded from {MODELS_CONFIG_FILE}")
        else:
            logger.warning(f"⚠️ CONFIG: models.json not found at {MODELS_CONFIG_FILE}. Using empty map.")
    except Exception as e:
        logger.error(f"❌ CONFIG ERROR: Failed to load models.json: {e}")

# Initial Load
load_models_config()

# --- PROVIDER CLIENTS ---
# --- CLIENT CACHING (V4.4 Optimization) ---
_CLIENT_CACHE = {} # Key: (provider, api_key_hash)

async def close_all_clients():
    """Cleanup routine for shutdown."""
    for key, client in _CLIENT_CACHE.items():
        try:
            await client.close()
        except: pass
    _CLIENT_CACHE.clear()
    logger.info("🔌 ROUTER: Closed all persistent AI connections.")

def get_client(provider: str, model_id: str = None):
    """Factory to get the cached async client for a provider."""
    provider = provider.lower()
    
    # 1. Determine Credentials
    api_key = None
    base_url = None
    
    if provider == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY")
        base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        
    elif provider == "huggingface":
        api_key = os.getenv("HUGGINGFACE_API_KEY")
        base_url = os.getenv("HUGGINGFACE_BASE_URL", "https://router.huggingface.co/v1")

    elif provider == "anthropic":
        api_key = os.getenv("ANTHROPIC_API_KEY")
        base_url = "https://api.anthropic.com/v1"
        
    elif provider == "google":
        api_key = os.getenv("GEMINI_API_KEY")
        base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        
    else: # Generic / Local
        env_prefix = provider.upper().replace("-", "_")
        api_key = os.getenv(f"{env_prefix}_API_KEY", "sk-no-key-required")
        base_url = os.getenv(f"{env_prefix}_BASE_URL")

    if not api_key and provider != "native": 
        return None

    # 2. Check Cache
    cache_key = (provider, api_key, base_url)
    if cache_key in _CLIENT_CACHE:
        return _CLIENT_CACHE[cache_key]

    # 3. Create New Persistent Client
    if base_url:
        logger.info(f"🔌 ROUTER: Initializing persistent client for '{provider}'...")
        client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        _CLIENT_CACHE[cache_key] = client
        return client
            
    return None

async def warmup_providers():
    """Background task to perform SSL handshake with primary providers."""
    load_models_config()
    logger.info("🔥 WARMUP: Initiating background connection priming...")
    
    # Identify unique providers in Tier 1
    providers = set()
    for cat, cfg in MODEL_MAP.items():
        if "tier1_primary" in cfg:
            providers.add(cfg["tier1_primary"].get("provider"))
            
    for p in providers:
        if p and p != "native":
            client = get_client(p)
            if client:
                try:
                    # Lightweight 'list models' or similar to trigger handshake
                    # We don't need a real completion, just the TCP setup
                    # Note: OpenRouter specific header ping or just init is often enough
                    # But sending a dummy request ensures full SSL path.
                    await client.models.list() 
                    logger.info(f"🔥 WARMUP: {p} Connected & Ready.")
                except Exception as e:
                     logger.warning(f"❄️ WARMUP FAILED for {p}: {e}")

# --- QUOTA MANAGEMENT ---
DAILY_API_USAGE = {
    "count": 0,
    "last_reset": datetime.now().strftime("%Y-%m-%d")
}

def check_daily_quota_reset():
    """Resets quota at 4AM UAE (UTC+4)."""
    now = datetime.now()
    if now.hour >= 4:
        today_str = now.strftime("%Y-%m-%d")
        if DAILY_API_USAGE["last_reset"] != today_str:
            DAILY_API_USAGE["count"] = 0
            DAILY_API_USAGE["last_reset"] = today_str

# V4.2/4.3 Stats
AGENT_MODEL_STATS = {}
PROVIDER_TELEMETRY = {} # { "provider_name": { "remaining": 0, "reset_in": 0, "last_latency": 0 } }

def _format_model_name(model_id: str) -> str:
    """Convert model ID to human-readable name."""
    if "deepseek-r1" in model_id.lower(): return "DeepSeek R1"
    if "qwen3-coder" in model_id.lower(): return "Qwen 3 Coder"
    if "llama-3.3" in model_id: return "Llama 3.3 70B"
    if "sonnet" in model_id.lower(): return "Claude 3.5 Sonnet"
    if "flash" in model_id.lower(): return "Gemini Flash"
    if "native" in model_id: return "Native IDE Fallback"
    return model_id.split("/")[-1].split(":")[0].replace("-", " ").title()

def get_model_for_agent(agent_role: str, tier: str = "tier1_primary") -> str:
    """Helper to retrieve the model ID for a specific agent and tier without execution."""
    load_models_config()
    agent_key = str(agent_role).lower()
    config = MODEL_MAP.get("default")
    
    for cat, cfg in MODEL_MAP.items():
        if agent_key in [a.lower() for a in cfg.get("agents", [])]:
            config = cfg
            break
    
    # Normalize tier names
    tier_map = {
        "tier1_primary": "tier1_primary",
        "tier2_fallback": "tier2_fallback",
        "tier3_safety": "tier3_safety",
        "Tier 1 (Free)": "tier1_primary",
        "Tier 2 (Fallback)": "tier2_fallback",
        "Tier 3 (Safety)": "tier3_safety"
    }
    tier_key = tier_map.get(tier, "tier1_primary")
    
    tier_cfg = config.get(tier_key) if config else None
    return tier_cfg.get("model", "unknown") if tier_cfg else "unknown"

async def intelligent_router(agent_role: str, messages: List[Dict[str, str]], context: Dict[str, Any] = None) -> Tuple[str, str, int, bool, Dict[str, Any]]:
    """
    V4.3 Sovereign 3-Tier Waterfall Router.
    Supports multi-provider failover and returns detailed metadata.
    """
    load_models_config() # Hot-reload check
    
    agent_key = str(agent_role).lower()
    config = MODEL_MAP.get("default")
    category = "default"
    
    for cat, cfg in MODEL_MAP.items():
        if agent_key in [a.lower() for a in cfg.get("agents", [])]:
            config = cfg
            category = cat
            break
            
    if not config:
        return ("ERROR: Agent role not found in model map.", "error", 0, False, {})

    tiers = ["tier1_primary", "tier2_fallback", "tier3_safety"]
    attempts = []
    
    for tier in tiers:
        tier_cfg = config.get(tier)
        if not tier_cfg: continue
        
        provider = tier_cfg.get("provider", "native")
        model_id = tier_cfg.get("model", "unknown")
        tier_map_timeouts = {
            "tier1_primary": 60.0,
            "tier2_fallback": 60.0,
            "tier3_safety": 300.0  # Extended for Orchestrator Handoff
        }
        timeout = tier_cfg.get("timeout") or tier_map_timeouts.get(tier, 30.0)
        
        attempt_meta = {"tier": tier, "model": model_id, "provider": provider}
        
        if provider == "native":
             logger.info(f"🏠 ROUTER: Engaging Native IDE Direct Lane (T3) for {agent_role}")
             
             # V5.7 Native Delegation Strategy (IO Handoff)
             # Signal the Orchestrator (User/AI) to take over execution.
             logger.warning(f"⏩ ROUTER: Delegating {agent_role} to Orchestrator (IO Handoff)...")
             
             request_payload = {
                 "role": agent_role,
                 "messages": messages,
                 "context": context or {}
             }
             
             # 1. Print Signal (Orchestrator watches for this)
             print(f"\n<<ORCHESTRATOR_REQUEST>>\n{json.dumps(request_payload)}\n<<END_REQUEST>>\n", flush=True)
             print("\n[ORCHESTRATOR INSTRUCTION]: Generate response and append '<<RESUME_KERNEL>>' on a new line to submit.\n", flush=True)
             
             # 2. Block for Input (Multiline Loop)
             logger.warning("⏳ ROUTER: Waiting for Orchestrator/User Input (Sentinel: <<RESUME_KERNEL>>)...")
             try:
                 lines = []
                 while True:
                     # Use run_in_executor for async-safe read
                     loop = asyncio.get_running_loop()
                     line = await loop.run_in_executor(None, sys.stdin.readline)
                     
                     if not line or "<<RESUME_KERNEL>>" in line:
                         break
                     lines.append(line)
                     
                 response_content = "".join(lines).strip()
                 
             except Exception as e:
                 logger.error(f"❌ ROUTER: Standard Input failed: {e}")
                 attempts.append({**attempt_meta, "status": "error", "error": f"Stdin Error: {e}"})
                 continue

             logger.info("✅ ROUTER: Orchestrator Responded.")
             
             # 3. Return as valid response
             attempts.append({**attempt_meta, "status": "success", "latency": 999.0}) 
             
             return (response_content, "Native Orchestrator", 0, True, {
                 "attempts": attempts,
                 "tier_used": "tier3_safety",
                 "latency_sec": 0,
                 "delegated": True
             })

        client = get_client(provider, model_id=model_id)
        if not client:
            logger.warning(f"⚠️ ROUTER: Provider '{provider}' not configured (Missing Key). Skipping to next tier...")
            attempts.append({**attempt_meta, "status": "error", "error": "Missing API Key"})
            continue

        try:
            logger.info(f"🌊 ROUTER: Attempting {tier} ({model_id} via {provider}) for {agent_role}...")
            
            # Provider-specific body optimization
            extra_body = {}
            if provider == "openrouter":
                extra_body["transforms"] = ["middle-out"]
                extra_body["provider"] = {
                    "ignore": ["ModelRun"],
                    "allow_fallbacks": True
                }
                
            temperature = 0.0 if category in ["hard_coding", "security_audit"] else 0.4

            start_t = datetime.now()
            # [Optimization] Persistent Connection (Do not use async with here)
            response = await client.chat.completions.with_raw_response.create(
                model=model_id,
                messages=messages,
                timeout=timeout,
                temperature=temperature,
                extra_body=extra_body
            )
            latency = (datetime.now() - start_t).total_seconds()
            
            # Extract headers for telemetry
            headers = response.headers
            if provider == "openrouter":
                remaining = headers.get("x-ratelimit-remaining")
                reset = headers.get("x-ratelimit-reset")
                if remaining is not None:
                    PROVIDER_TELEMETRY[provider] = {
                        "remaining": int(remaining),
                        "reset": reset,
                        "last_latency": latency,
                        "timestamp": datetime.now().isoformat()
                    }

            # Unpack response
            parsed_response = response.parse()
            response = parsed_response
            
            model_display = _format_model_name(model_id)
            logger.info(f"✅ {tier.upper()} SUCCESS: {model_display}")
            
            # Use safe extraction immediately
            content = ""
            if hasattr(response, 'choices') and response.choices and len(response.choices) > 0:
                content = response.choices[0].message.content or ""
            
            # Stats & Quota
            check_daily_quota_reset()
            DAILY_API_USAGE["count"] += 1
            
            if agent_role not in AGENT_MODEL_STATS:
                AGENT_MODEL_STATS[agent_role] = {}
            AGENT_MODEL_STATS[agent_role][model_display] = AGENT_MODEL_STATS[agent_role].get(model_display, 0) + 1
            
            is_free = ":free" in model_id.lower() or "free" in model_display.lower()
            
            attempts.append({**attempt_meta, "status": "success", "latency": latency})
            metadata = {
                "attempts": attempts,
                "retries": len(attempts) - 1,
                "tier_used": tier,
                "latency_sec": latency,
                "raw_messages": messages, # V4.5 Trace Transparency
                "raw_response": content
            }
            
            tokens = 0
            if hasattr(response, 'usage') and response.usage:
                tokens = getattr(response.usage, 'total_tokens', 0)
            
            return (content, model_display, tokens, is_free, metadata)

        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            logger.warning(f"⚠️ {tier.upper()} FAILED ({model_id}): {type(e).__name__}: {e}. Failing over...")
            
            # Capture headers even on error if possible
            if hasattr(e, "response") and hasattr(e.response, "headers"):
                headers = e.response.headers
                if provider == "openrouter":
                    remaining = headers.get("x-ratelimit-remaining")
                    reset = headers.get("x-ratelimit-reset")
                    if remaining is not None:
                         PROVIDER_TELEMETRY[provider] = {
                            "remaining": int(remaining),
                            "reset": reset,
                            "last_latency": 0.1, # Estimated
                            "timestamp": datetime.now().isoformat(),
                            "status": "error"
                        }

            logger.debug(f"Traceback: {tb}")
            attempts.append({**attempt_meta, "status": "error", "error": str(e)})
            
    return ("ERROR: All model tiers failed for this request.", "error", 0, False, {"attempts": attempts})

async def intelligent_orchestrator_stream(agent_role: str, messages: List[Dict[str, str]], context: Dict[str, Any] = None, intent: str = "brainstorm", stage: str = "brainstorm", model_id: str = None):
    """
    V5.5 Advanced Orchestrator Stream.
    Wraps raw tokens into the rich V5.5 JSON payload format.
    """
    from datetime import datetime
    
    # Map agent roles to colors
    color_map = {
        "Orchestrator": "blue",
        "Architect": "green",
        "Coder": "green",
        "Kernel": "orange",
        "Support": "pastel"
    }
    color = color_map.get(agent_role, "gray")
    
    async for event in intelligent_stream_router(agent_role, messages, context, model_id=model_id):
        if event["event"] == "done":
            # Pass through done event data if needed or just skip
            continue
            
        if event["event"] == "error":
            yield {
                "token": f"❌ Error: {event.get('data', 'Unknown error')}",
                "type": "error",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "visual": {"color": "red", "emoji": "⚠️"}
            }
            continue

        if event["event"] == "status":
            yield {
                "token": event.get("data", ""),
                "type": "status",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "visual": {"color": "pastel", "emoji": "⚙️", "style": "italic"}
            }
            continue
            
        if event["event"] in ["thought", "answer"]:
            payload = {
                "token": event["data"],
                "intent": intent,
                "type": event["event"],
                "stage": stage,
                "agent": agent_role,
                "workflow": context.get("workflow", "General") if context else "General",
                "files": context.get("files", []) if context else [],
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "visual": {
                    "color": color,
                    "style": "italic" if event["event"] == "thought" else "normal",
                    "emoji": "💡" if "brainstorm" in intent else "⚡",
                    "prefix": f"{agent_role}:" if agent_role != "Orchestrator" else None,
                    "indent": 0
                }
            }
            yield payload

async def intelligent_stream_router(agent_role: str, messages: List[Dict[str, str]], context: Dict[str, Any] = None, model_id: str = None):
    """
    V4.3 Sovereign 3-Tier Waterfall Streaming Router.
    Async generator yielding token events.
    Yields: {"event": "thought" | "answer" | "status" | "done", "data": str}
    """
    load_models_config()
    
    agent_key = str(agent_role).lower()
    config = MODEL_MAP.get("default")
    category = "default"
    
    for cat, cfg in MODEL_MAP.items():
        if agent_key in [a.lower() for a in cfg.get("agents", [])]:
            config = cfg
            category = cat
            break
            
    if not config:
        yield {"event": "error", "data": "Agent role not found"}
        return

    # --- USER MODEL OVERRIDE (V5.6) ---
    if model_id and model_id not in ["sovereign-orchestrator", "default"]:
        print(f"🌊 [ROUTER] User Override: {model_id}", flush=True)
        # If user explicitly selected a model, skip the waterfall and try it directly
        provider = "openrouter" # Default for most slugs
        if "/" not in model_id: 
            # Try to resolve short name via models.json
            resolved = False
            for cat, cfg in MODEL_MAP.items():
                for tier in ["tier1_primary", "tier2_fallback"]:
                    t_cfg = cfg.get(tier)
                    if t_cfg and model_id in t_cfg.get("model", ""):
                        model_id = t_cfg.get("model")
                        provider = t_cfg.get("provider", "openrouter")
                        resolved = True
                        break
                if resolved: break
            
            if not resolved:
                provider = "native"
        
        elif "google/" in model_id: provider = "google"
        
        # We'll just pass it through the existing try block by shrinking our tiers
        # T1: Exact match, T2: Stripped match (no :free)
        tiers = [{"provider": provider, "model": model_id, "timeout": 60.0}]
        if ":free" in model_id:
            tiers.append({"provider": provider, "model": model_id.replace(":free", ""), "timeout": 60.0})
    else:
        # Standard Waterfall
        raw_tiers = ["tier1_primary", "tier2_fallback", "tier3_safety"]
        tiers = []
        for t in raw_tiers:
            t_cfg = config.get(t)
            if t_cfg: tiers.append(t_cfg)

    for tier_cfg in tiers:
        provider = tier_cfg.get("provider", "native")
        model_id_to_use = tier_cfg.get("model", "unknown")
        timeout = tier_cfg.get("timeout", 30.0)
        
        if provider == "native":
             # Skip native provider when called from web gateway (no stdin available)
             if context and context.get("gateway"):
                 logger.warning(f"⏩ STREAM: Skipping native provider (web context) - continuing to next tier...")
                 continue
                 
             logger.warning(f"⏩ STREAM: Delegating {agent_role} to Orchestrator (IO Handoff)...")
             
             request_payload = {
                 "role": agent_role,
                 "messages": messages,
                 "context": context or {},
                 "stream": True
             }
             
             # 1. Signal
             print(f"\n<<ORCHESTRATOR_STREAM_REQUEST>>\n{json.dumps(request_payload)}\n<<END_REQUEST>>\n", flush=True)
             print("\n[STREAM ORCHESTRATOR INSTRUCTION]: Generate response and append '<<RESUME_KERNEL>>' on a new line to submit.\n", flush=True)
             
             # 2. Block for Input
             try:
                 lines = []
                 while True:
                     loop = asyncio.get_running_loop()
                     line = await loop.run_in_executor(None, sys.stdin.readline)
                     
                     if not line or "<<RESUME_KERNEL>>" in line:
                         break
                     lines.append(line)
                     
                 response_content = "".join(lines).strip()
                 
                 # Yield the response as a single 'answer' event
                 yield {"event": "answer", "data": response_content}
                 yield {"event": "done", "data": "finished", "model": "Native Orchestrator"}
                 return
                 
             except Exception as e:
                 logger.error(f"❌ STREAM: Delegation failed: {e}")
                 continue

        client = get_client(provider, model_id=model_id_to_use)
        if not client:
            logger.error(f"❌ STREAM: Could not get client for provider '{provider}'")
            continue

        try:
            logger.info(f"🌊 STREAM: Attempting {provider} -> {model_id_to_use}...")
            yield {"event": "status", "data": f"Engaging {provider}:{model_id_to_use}..."}
            
            extra_body = {}
            if provider == "openrouter":
                extra_body["transforms"] = ["middle-out"]
                extra_body["provider"] = {
                    "ignore": ["ModelRun"],
                    "allow_fallbacks": True
                }
                
            # Adjust temperature based on model type
            is_reasoning_model = any(x in model_id_to_use.lower() for x in ["r1", "deepseek", "thinking", "reasoning"])
            if is_reasoning_model:
                temperature = 0.7  # Balanced temp for reasoning - good balance of quality and length
                logger.info(f"🧠 REASONING MODEL DETECTED: {model_id_to_use}, using temp={temperature}")
                # Enable reasoning for OpenRouter
                if provider == "openrouter":
                    extra_body["reasoning"] = {
                        "effort": "high",
                        "include": True
                    }
                    logger.info(f"🧠 REASONING ENABLED for {model_id_to_use}")
            else:
                temperature = 0.0 if category in ["hard_coding", "security_audit"] else 0.4

            # Track thought state (for R1 tags)
            is_thinking = False
            
            # [Optimization] Persistent Connection
            stream = await client.chat.completions.create(
                model=model_id_to_use,
                messages=messages,
                timeout=timeout,
                temperature=temperature,
                extra_body=extra_body,
                stream=True
            )
            
            # Track thought state (for R1 tags)
            is_thinking = False
            thought_content = ""

            async for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta

                    # Handle reasoning content (OpenRouter reasoning effort)
                    if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                        reasoning = delta.reasoning_content
                        # Clean up newlines within the reasoning
                        cleaned = reasoning.replace('\n', ' ')
                        yield {"event": "thought", "data": cleaned}
                        continue

                    # Handle regular content
                    if hasattr(delta, 'content') and delta.content:
                        content = delta.content

                        # Handle thinking tags
                        if "<thought>" in content or "<think>" in content:
                            is_thinking = True
                            content = content.replace("<thought>", "").replace("<think>", "")

                        if "</thinking>" in content or "</thought>" in content:
                            is_thinking = False
                            # Yield the part before the tag as thought
                            if "</thinking>" in content:
                                parts = content.split("</thinking>")
                            else:
                                parts = content.split("</thought>")

                            if parts[0].strip():
                                yield {"event": "thought", "data": parts[0].strip()}
                            # Content after closing tag goes to answer
                            if len(parts) > 1 and parts[1].strip():
                                yield {"event": "answer", "data": parts[1]}
                            continue

                        if is_thinking:
                            cleaned = content.replace('\n', ' ')
                            yield {"event": "thought", "data": cleaned}
                        else:
                            yield {"event": "answer", "data": content}

            # Successfully finished a stream
            yield {"event": "done", "data": "finished", "model": _format_model_name(model_id_to_use)}
            return

        except Exception as e:
            logger.warning(f"⚠️ STREAM FAILED ({model_id_to_use}): {e}. Failing over...")
            continue
            
    yield {"event": "error", "data": "All model tiers failed"}
