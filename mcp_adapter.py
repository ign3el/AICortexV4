import sys
import os
import asyncio
import json
from datetime import datetime
import uuid

# -- CORTEX V4.3 SOVEREIGN CONFIGURATION --
# Absolute CORTEX_HOME path per user specification
CORTEX_HOME = os.getenv("CORTEX_HOME", "C:\\AICortexV4")
PORT = os.getenv("CORTEX_PORT", "8888")
KERNEL_PORT = PORT
KERNEL_EXEC_URL = f"http://127.0.0.1:{PORT}/run/agent"
KERNEL_STREAM_URL = f"http://127.0.0.1:{PORT}/stream"
KERNEL_HEALTH_URL = f"http://127.0.0.1:{PORT}/health"

# Path standardization for Windows
os.makedirs(CORTEX_HOME, exist_ok=True)
os.makedirs(os.path.join(CORTEX_HOME, "logs"), exist_ok=True)

# RULE 1 & 3: STDERR LOGGING ONLY
def log_mcp(message: str):
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_line = f"[{timestamp}] {message}\n"
    sys.stderr.write(log_line)
    sys.stderr.flush()
    try:
        with open(os.path.join(CORTEX_HOME, "logs", "mcp_adapter_debug.log"), "a", encoding="utf-8") as f:
            f.write(log_line)
    except:
        pass

# -- LOW LEVEL MCP SERVER --
try:
    from mcp.server.lowlevel import Server
    import mcp.types as types
    from mcp.server.stdio import stdio_server
except ImportError:
    log_mcp("FATAL: mcp package not found.")
    sys.exit(1)

app = Server("Agentic Cortex Kernel")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="ping",
            description="Simple health check",
            inputSchema={"type": "object", "properties": {}}
        ),
        types.Tool(
            name="run_agent",
            description="Triggers agent execution asynchronously with optional workflow routing.",
            inputSchema={
                "type": "object",
                "properties": {
                    "agent_name": {"type": "string", "description": "Name of agent to execute"},
                    "task": {"type": "string", "description": "Task description"},
                    "workflow": {"type": "string", "description": "Optional workflow name to execute (e.g., 'code_review_pipeline')"},
                    "tools_requested": {"type": "array", "items": {"type": "string"}, "description": "Optional tools/capabilities"},
                    "async_mode": {"type": "boolean", "description": "If true, returns immediately with execution_id. polling required. default false."},
                    "context": {"type": "object", "description": "Optional execution context with metadata"}
                },
                "required": ["agent_name", "task"]
            }
        ),
        types.Tool(
            name="read_agent_logs",
            description="Polls execution status and logs for a running agent. Use with async_mode=True.",
            inputSchema={
                "type": "object",
                "properties": {
                    "execution_id": {"type": "string", "description": "UUID returned by run_agent"},
                    "last_step_count": {"type": "integer", "description": "Optional cursor"}
                },
                "required": ["execution_id"]
            }
        )
    ]

async def verify_kernel_health():
    """RULE AC-V3-ROUTING-001: Pre-execution health check (Async)"""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(KERNEL_HEALTH_URL, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                return resp.status == 200
    except Exception:
        return False

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    # V4.0 Sovereign Enforcement Point (Phase 5)
    # Only check health for run_agent (not for polling operations)
    if name == "run_agent":
        if not await verify_kernel_health():
            return [types.TextContent(type="text", text="💥 Kernel health check failed. Triage required.")]
    
    if name == "ping":
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://127.0.0.1:{PORT}/health", timeout=2) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return [types.TextContent(type="text", text=f"pong (kernel version: {data.get('version')})")]
                    return [types.TextContent(type="text", text=f"ping failed: status {resp.status}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"ping error: {str(e)}")]
        
    if name == "read_agent_logs":
        execution_id = arguments.get("execution_id")
        last_step_count = arguments.get("last_step_count", 0)
        
        url = f"http://127.0.0.1:{PORT}/run/history/{execution_id}"
        import aiohttp
        try:
             async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=5) as resp:
                     if resp.status == 200:
                         data = await resp.json()
                         status = data.get("status")
                         todos = data.get("todos", [])

                         # V5.9 Fix: Result is stored in 'data' field in FINISHED_PIPELINES
                         result = data.get("result") or data.get("data")
                         metadata = data.get("metadata", {})
                         
                         return [types.TextContent(type="text", text=json.dumps({
                             "status": status,
                             "todos": todos, 
                             "result": result,
                             "metadata": metadata
                         }))]
                     elif resp.status == 404:
                         return [types.TextContent(type="text", text=json.dumps({"status": "not_found", "message": "Execution ID not found"}))]
                     else:
                         return [types.TextContent(type="text", text=json.dumps({"status": "error", "message": f"HTTP {resp.status}"}))]
                         
        except Exception as e:
            return [types.TextContent(type="text", text=json.dumps({"status": "error", "message": str(e)}))]

    if name == "run_agent":
        agent_name = arguments.get("agent_name")
        task = arguments.get("task")
        workflow = arguments.get("workflow")  # Optional workflow parameter
        tools = arguments.get("tools_requested", [])
        context = arguments.get("context", {})
        async_mode = arguments.get("async_mode") or context.get("async_mode", False)
        
        # execution logic
        execution_id = str(uuid.uuid4())
        context["execution_id"] = execution_id
        if async_mode:
            context["async_mode"] = True
        
        workflow_note = f" | Workflow: {workflow}" if workflow else ""
        log_mcp(f"🚀 START: {agent_name} [{execution_id}]{workflow_note} (Async={async_mode})")
        
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                # 1. Trigger Execution
                payload = {
                    "agent_name": agent_name, 
                    "task": task,
                    "tools_requested": tools, 
                    "context": context
                }
                if workflow:
                    payload["workflow"] = workflow
                    
                log_mcp(f"POSTing to {KERNEL_EXEC_URL}...")
                
                # Load API Key from environment
                api_key = os.getenv("CORTEX_API_KEY", "sovereign-9988-auth")
                headers = {"Authorization": f"Bearer {api_key}"}
                
                try:
                    async with session.post(KERNEL_EXEC_URL, json=payload, headers=headers, timeout=30) as resp:
                        if resp.status != 200:
                            err_text = await resp.text()
                            log_mcp(f"Kernel rejected execution: {err_text}")
                            return [types.TextContent(type="text", text=json.dumps({"status": "kernel_rejected", "message": err_text}))]
                        
                        resp_data = await resp.json()
                        
                        # --- ASYNC RETURN ---
                        if async_mode:
                             return [types.TextContent(type="text", text=json.dumps({
                                 "status": "queued",
                                 "execution_id": resp_data.get("execution_id", execution_id),
                                 "message": "Execution started."
                             }))]

                except asyncio.TimeoutError:
                     return [types.TextContent(type="text", text=json.dumps({"status": "timeout", "message": "Kernel handshake timeout"}))]

                # 2. BLOCKING STREAM (Legacy Behavior)
                stream_url = f"{KERNEL_STREAM_URL}?execution_id={execution_id}"
                log_mcp(f"waiting for stream: {stream_url}")
                
                final_output = []
                async with session.get(stream_url, timeout=30) as stream_resp:
                    loop_count = 0
                    async for line in stream_resp.content:
                        loop_count += 1
                        if loop_count > 1000: raise RuntimeError("Loop depth exceeded")
                        
                        line = line.decode('utf-8').strip()
                        if line.startswith("data: "):
                            data_str = line[6:]
                            try:
                                event_data = json.loads(data_str)
                                payload = event_data.get("payload", {})
                                if payload.get("event") == "AGENT_COMPLETED":
                                    rendering = event_data.get("rendering", "")
                                    return [types.TextContent(type="text", text=rendering)]
                            except: pass
                            
                    return [types.TextContent(type="text", text="Execution finished without strict completion event.")]

        except Exception as e:
            return [types.TextContent(type="text", text=json.dumps({"status": "failure", "message": str(e)}))]

    raise ValueError(f"Unknown tool: {name}")

async def main():
    async with stdio_server() as (read_stream, write_stream):
        log_mcp("🚀 MCP Adapter starting on stdio (Sovereign V4.3 Protocol)")
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        log_mcp(f"💥 SOVEREIGN KERNEL FAILURE: {e}")
        sys.exit(1)
