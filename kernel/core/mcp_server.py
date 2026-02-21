"""MCP Server Module - Dual-mode HTTP + Stdio support

Migrated from kernel.py lines 3436-3548
Provides Model Context Protocol integration for external tool access.
"""

import os
import sys
import json
import uuid
import asyncio
import logging
from typing import Dict, Any, Optional

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import MCP
from mcp.server.lowlevel import Server as MCPServer
import mcp.types as types
from mcp.server.stdio import stdio_server

# Import config
from kernel.config import KERNEL_VERSION, CORTEX_PORT

# Import execution (will be available after executor is loaded)
logger = logging.getLogger("AgenticCortex.MCP")


class MCPKernelServer:
    """MCP Server for Agentic Cortex Kernel - Dual-mode (HTTP + Stdio) support."""
    
    def __init__(self):
        self.app = MCPServer("Agentic Cortex Kernel")
        self._setup_tools()
        self._execution_streams: Dict[str, asyncio.Queue] = {}
        
    def _setup_tools(self):
        """Setup MCP tool handlers."""
        
        @self.app.list_tools()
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
                            "agent_name": {"type": "string"},
                            "task": {"type": "string"},
                            "tools_requested": {"type": "array", "items": {"type": "string"}},
                            "async_mode": {"type": "boolean", "description": "If true, returns immediately with execution_id. default false."},
                            "context": {"type": "object"}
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
                            "execution_id": {"type": "string", "description": "UUID returned by run_agent"}
                        },
                        "required": ["execution_id"]
                    }
                ),
                types.Tool(
                    name="get_mode",
                    description="Get the current Sovereign Mode (PLAN or BUILD).",
                    inputSchema={"type": "object", "properties": {}}
                ),
                types.Tool(
                    name="set_mode",
                    description="Request a mode switch (e.g. to BUILD). Audit reason required.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "mode": {"type": "string", "enum": ["PLAN", "BUILD"]},
                            "reason": {"type": "string"}
                        },
                        "required": ["mode", "reason"]
                    }
                )
            ]
        
        @self.app.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            return await self._handle_tool_call(name, arguments)
    
    async def _handle_tool_call(self, name: str, arguments: dict) -> list[types.TextContent]:
        """Handle MCP tool calls."""
        
        if name == "ping":
            return [types.TextContent(type="text", text=f"pong (kernel version: {KERNEL_VERSION})")]
        
        if name == "read_agent_logs":
            execution_id = arguments.get("execution_id")
            history = await self._get_execution_history(execution_id)
            return [types.TextContent(type="text", text=json.dumps(history))]
        
        if name == "get_mode":
            from kernel.core.mode_manager import get_mode_manager
            return [types.TextContent(type="text", text=get_mode_manager().get_mode().value)]

        if name == "set_mode":
            from kernel.core.mode_manager import get_mode_manager, ExecutionMode
            mgr = get_mode_manager()
            target = arguments.get("mode")
            reason = arguments.get("reason", "MCP Agent Request")
            mgr.set_mode(ExecutionMode(target), reason=reason, actor="MCP_Agent")
            return [types.TextContent(type="text", text=f"Mode switched to {target}")]

        if name == "run_agent":
            return await self._handle_run_agent(arguments)
        
        raise ValueError(f"Unknown tool: {name}")
    
    async def _handle_run_agent(self, arguments: dict) -> list[types.TextContent]:
        """Handle run_agent tool execution."""
        agent_name = arguments.get("agent_name")
        task = arguments.get("task")
        tools = arguments.get("tools_requested", [])
        context = arguments.get("context", {})
        async_mode = arguments.get("async_mode", False)
        
        try:
            # Generate execution ID
            execution_id = str(uuid.uuid4())
            
            # Create execution stream queue
            queue = asyncio.Queue()
            self._execution_streams[execution_id] = queue
            
            # Import execution function (lazy to avoid circular imports)
            from kernel.core.executor import execute_agent, ExecutionEventManager
            
            # Create event manager
            manager = ExecutionEventManager(execution_id, task, agent_name)
            
            # Run in background
            asyncio.create_task(
                self._run_agent_background(
                    execution_id=execution_id,
                    agent_name=agent_name,
                    task=task,
                    tools=tools,
                    context=context,
                    manager=manager
                )
            )
            
            # Async return
            if async_mode:
                return [types.TextContent(type="text", text=json.dumps({
                    "status": "queued",
                    "execution_id": execution_id,
                    "message": "Execution started."
                }))]
            
            # Block and wait for completion
            return await self._wait_for_completion(execution_id)
            
        except Exception as e:
            logger.error(f"MCP run_agent error: {e}")
            return [types.TextContent(type="text", text=f"### [KERNEL MCP ERROR]\n\n{str(e)}")]
    
    async def _run_agent_background(self, execution_id: str, agent_name: str, task: str, 
                                   tools: list, context: dict, manager):
        """Run agent in background and stream events to queue."""
        from kernel.core.executor import execute_agent
        
        try:
            result = await execute_agent(
                agent_name=agent_name,
                task=task,
                tools=tools,
                context=context,
                manager=manager
            )
            
            # Emit completion event
            manager.mark_complete(success=(result.get("status") == "success"), result=result)
            
        except Exception as e:
            logger.error(f"Background execution error: {e}")
            manager.mark_complete(success=False, result={"status": "failure", "error": str(e)})
        
        finally:
            # Cleanup queue after a delay
            await asyncio.sleep(60)
            if execution_id in self._execution_streams:
                del self._execution_streams[execution_id]
    
    async def _wait_for_completion(self, execution_id: str) -> list[types.TextContent]:
        """Wait for agent completion and return final rendering."""
        queue = self._execution_streams.get(execution_id)
        if not queue:
            return [types.TextContent(type="text", text="Error: Execution stream not initialized.")]
        
        final_rendering = "Execution finished without a final report."
        
        try:
            while True:
                # Timeout after 5 minutes
                msg_json = await asyncio.wait_for(queue.get(), timeout=300.0)
                msg_data = json.loads(msg_json)
                
                # Update rendering snapshot
                if msg_data.get("rendering"):
                    final_rendering = msg_data["rendering"]
                
                # Check for completion
                payload = msg_data.get("payload", {})
                if payload.get("event") == "AGENT_COMPLETED":
                    break
                    
        except asyncio.TimeoutError:
            final_rendering = f"### [TIMEOUT]\n\nExecution {execution_id} hung for more than 5 minutes."
        
        return [types.TextContent(type="text", text=final_rendering)]
    
    async def _get_execution_history(self, execution_id: str) -> Dict[str, Any]:
        """Get execution history for an execution ID."""
        try:
            # Try to get from state manager
            from kernel.state import state
            
            # Check active executions
            if execution_id in state.execution_managers:
                manager = state.execution_managers[execution_id]
                return {
                    "execution_id": execution_id,
                    "status": "running",
                    "agent": manager.agent_name if hasattr(manager, 'agent_name') else 'unknown',
                    "task": manager.task if hasattr(manager, 'task') else 'unknown'
                }
            
            # Check finished pipelines
            for pipeline in state.finished_pipelines:
                if pipeline.get("execution_id") == execution_id:
                    return {
                        "execution_id": execution_id,
                        "status": "completed",
                        "result": pipeline
                    }
            
            return {"execution_id": execution_id, "status": "not_found"}
            
        except Exception as e:
            logger.error(f"Error getting execution history: {e}")
            return {"execution_id": execution_id, "status": "error", "error": str(e)}
    
    async def run_stdio(self):
        """Run MCP server in stdio mode (for dual-mode operation)."""
        async with stdio_server() as (read_stream, write_stream):
            logger.info("MCP Stdio Server starting...")
            await self.app.run(read_stream, write_stream, self.app.create_initialization_options())


# Global instance
_mcp_server: Optional[MCPKernelServer] = None

def get_mcp_server() -> MCPKernelServer:
    """Get or create MCP server instance."""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = MCPKernelServer()
    return _mcp_server


async def run_dual_mode(http_app=None, host: str = "127.0.0.1", port: int = None):
    """Run both HTTP server and MCP stdio server.
    
    This is the main entry point for dual-mode operation.
    HTTP server runs in background, MCP runs in foreground.
    
    Args:
        http_app: FastAPI app instance (optional, will import from main if not provided)
        host: HTTP server host
        port: HTTP server port (defaults to CORTEX_PORT env var or 8888)
    """
    import uvicorn
    
    if port is None:
        port = int(os.getenv("CORTEX_PORT", CORTEX_PORT))
    
    # Import http app if not provided
    if http_app is None:
        from kernel.main import app as http_app
    
    # Configure uvicorn logging
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "()": "uvicorn.logging.DefaultFormatter",
                "fmt": "%(message)s",
                "use_colors": False,
            },
            "access": {
                "()": "uvicorn.logging.AccessFormatter",
                "fmt": '%(client_addr)s - "%(request_line)s" %(status_code)s',
                "use_colors": False,
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
            "access": {
                "formatter": "access",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
        },
        "loggers": {
            "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
            "uvicorn.error": {"level": "INFO"},
            "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
        },
    }
    
    # Start HTTP server in background
    config = uvicorn.Config(http_app, host=host, port=port, log_level="error", log_config=log_config)
    server = uvicorn.Server(config)
    asyncio.create_task(server.serve())
    logger.info(f"HTTP Server starting on port {port} (Background)")
    
    # Start MCP stdio server in foreground
    mcp = get_mcp_server()
    await mcp.run_stdio()


# For compatibility with direct imports
__all__ = ['MCPKernelServer', 'get_mcp_server', 'run_dual_mode']
