"""
Agentic Cortex - MCP Native Workflow Tester
Uses real MCP protocol (stdio) for E2E workflow testing
"""
import os
import json
import time
import asyncio
import argparse
from typing import Dict, Any
from contextlib import asynccontextmanager

# MCP SDK imports
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError:
    print("ERROR: MCP SDK not installed. Run: pip install mcp")
    exit(1)

CORTEX_HOME = os.environ.get("CORTEX_HOME", "c:\\AICortexV4")
WORKFLOWS_DIR = os.path.join(CORTEX_HOME, "registry", "workflows")
REPORTS_DIR = os.path.join(CORTEX_HOME, "tests", "reports")

@asynccontextmanager
async def get_mcp_session():
    """Create MCP client session connected to mcp_adapter.py via stdio"""
    # Use the existing MCP adapter instead of kernel directly
    adapter_path = os.path.join(CORTEX_HOME, "mcp_adapter.py")
    
    server_params = StdioServerParameters(
        command="python",
        args=[adapter_path],
        env=os.environ.copy()
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session

async def run_mcp_tool(session: ClientSession, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Call MCP tool using native protocol"""
    try:
        result = await session.call_tool(tool_name, arguments)
        
        # MCP returns CallToolResult with content array
        if result.content:
            content_item = result.content[0]
            if hasattr(content_item, 'text'):
                return json.loads(content_item.text)
        
        return {"status": "failure", "error": "No content returned"}
    except Exception as e:
        return {"status": "failure", "error": str(e)}

async def audit_workflow(session: ClientSession, workflow_name: str, retry_count=0):
    print(f"--- Auditing Workflow: {workflow_name} ---")
    start_time = time.time()
    
    try:
        # Trigger Workflow via MCP
        init_data = await run_mcp_tool(session, "run_agent", {
            "agent_name": "executive",
            "task": f"Test Execution of {workflow_name} workflow",
            "workflow": workflow_name,
            "async_mode": True
        })
        
        if "execution_id" not in init_data:
            # Retry once for initialization/parse errors
            if retry_count == 0 and ("error" in init_data or "Expecting value" in str(init_data)):
                print(f"   [RETRY] Init error, retrying in 2s...")
                await asyncio.sleep(2)
                return await audit_workflow(session, workflow_name, retry_count=1)
            
            print(f"[FAIL] {workflow_name}: No execution_id returned. {init_data}")
            return {"workflow": workflow_name, "status": "FAIL", "reason": "Init failed", "steps": 0}
            
        execution_id = init_data["execution_id"]
        print(f"   Started ID: {execution_id}")
        
        # Poll for completion via MCP (with retry for transient health check failures)
        final_data = {}
        health_check_failures = 0
        max_health_failures = 3
        
        for attempt in range(600):  # 300 seconds max
            await asyncio.sleep(0.5)
            poll_result = await run_mcp_tool(session, "read_agent_logs", {
                "execution_id": execution_id
            })
            
            # Handle transient kernel health check failures or empty responses
            if poll_result.get("message") == "💥 Kernel health check failed. Triage required." or poll_result.get("status") == "error":
                health_check_failures += 1
                if health_check_failures <= max_health_failures:
                    print(f"   [RETRY] Kernel busy, retrying poll ({health_check_failures}/{max_health_failures})...")
                    await asyncio.sleep(1)
                    continue
                else:
                    # Too many failures, give up
                    final_data = poll_result
                    break
            
            # Valid response
            final_data = poll_result
            health_check_failures = 0  # Reset counter on success
            
            status = final_data.get("status")
            if status in ["success", "failure", "error"]:
                break
        
        latency = int((time.time() - start_time) * 1000)
        
        status = final_data.get("status", "timeout")
        steps_completed = len(final_data.get("result", {}).get("steps", []) or [])
        
        print(f"[{status.upper()}] {workflow_name} | Latency: {latency}ms | Steps: {steps_completed}")
        
        return {
            "workflow": workflow_name,
            "status": "PASS" if status == "success" else "FAIL",
            "latency": latency,
            "steps": steps_completed,
            "error": final_data.get("error") or final_data.get("result", {}).get("message")
        }

    except Exception as e:
        # Retry once for exceptions
        if retry_count == 0:
            print(f"   [RETRY] Exception, retrying in 2s...")
            await asyncio.sleep(2)
            return await audit_workflow(session, workflow_name, retry_count=1)
        
        print(f"[ERROR] {workflow_name}: {e}")
        return {"workflow": workflow_name, "status": "FAIL", "reason": str(e), "steps": 0}

async def main():
    parser = argparse.ArgumentParser(description="Workflow Verification Tester (MCP Native)")
    parser.add_argument("--workflow", type=str, help="Specific workflow to test (e.g., 'bench')")
    args = parser.parse_args()

    if not os.path.exists(WORKFLOWS_DIR):
        print(f"Directory not found: {WORKFLOWS_DIR}")
        return

    files = [f for f in os.listdir(WORKFLOWS_DIR) if f.endswith(".json")]
    
    if args.workflow:
        target = f"{args.workflow}.json"
        if target in files:
            files = [target]
        else:
            print(f"Workflow '{args.workflow}' not found.")
            return

    results = []
    print(f"🔄 Running MCP Native verification for {len(files)} workflows...\n")
    
    async with get_mcp_session() as session:
        for f in files:
            workflow_name = f.replace(".json", "")
            res = await audit_workflow(session, workflow_name)
            results.append(res)
        
    # Generate Report
    report_path = os.path.join(REPORTS_DIR, f"workflow_mcp_native_{int(time.time())}.md")
    with open(report_path, "w", encoding='utf-8') as f:
        f.write(f"# 🔄 Workflow Audit Report (MCP Native)\n\n")
        f.write("| Workflow | Status | Latency | Steps | Error |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for r in results:
            f.write(f"| {r['workflow']} | {r['status']} | {r.get('latency',0)}ms | {r.get('steps', 0)} | {r.get('error', '')} |\n")
    
    pass_count = sum(1 for r in results if r["status"] == "PASS")
    print(f"\n✅ Results: {pass_count}/{len(results)} workflows passed")
    print(f"📄 Report saved to: {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
