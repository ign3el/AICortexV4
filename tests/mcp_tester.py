"""
Agentic Cortex - MCP Native Agent Tester
Uses real MCP protocol (stdio) for E2E testing
"""
import asyncio
import json
import time
import os
import argparse
from datetime import datetime
from contextlib import asynccontextmanager

# MCP SDK imports
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError:
    print("ERROR: MCP SDK not installed. Run: pip install mcp")
    exit(1)

# Configuration
REPORTS_DIR = "tests/reports"
AGENT_TASK = "Why are airplanes white? (Persona Fidelity Test)"
SNAPSHOT_SCORE_THRESHOLD = 80

@asynccontextmanager
async def get_mcp_session():
    """Create MCP client session connected to mcp_adapter.py via stdio"""
    # Use the existing MCP adapter instead of kernel directly
    adapter_path = os.path.join(os.path.dirname(__file__), "..", "mcp_adapter.py")
    
    server_params = StdioServerParameters(
        command="python",
        args=[adapter_path],
        env=os.environ.copy()
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session

async def run_mcp_tool(session: ClientSession, tool_name: str, arguments: dict):
    """Call MCP tool using native protocol"""
    try:
        result = await session.call_tool(tool_name, arguments)
        
        # MCP returns CallToolResult with content array
        if result.content:
            content_item = result.content[0]
            if hasattr(content_item, 'text'):
                text = content_item.text
                # Debug: Print raw response for first error
                if not text.strip():
                    print(f"   [DEBUG] Empty response from {tool_name}")
                    return {"status": "error", "message": "Empty response"}
                
                try:
                    return json.loads(text)
                except json.JSONDecodeError as e:
                    print(f"   [DEBUG] Non-JSON response from {tool_name}: {text[:200]}")
                    # If it's a plain text response (like from ping), wrap it
                    return {"status": "success", "message": text}
        
        return {"status": "error", "message": "No content returned"}
    except Exception as e:
        print(f"   [DEBUG] MCP tool error: {str(e)}")
        return {"status": "error", "message": str(e)}

def score_response(agent_name, response_text, latency, metadata=None):
    score = 0
    issues = []
    
    if len(response_text) > 100: score += 30
    elif len(response_text) > 50: score += 15; issues.append("Thin response")
    else: issues.append("Critically short")
        
    ghost_keywords = ["audit", "code", "vulnerability", "security", "syntax", "line"]
    found_ghosts = [k for k in ghost_keywords if k in response_text.lower()]
    
    if not found_ghosts: score += 40
    else:
        score += max(0, 40 - (len(found_ghosts) * 10))
        issues.append(f"Persona bleed: {found_ghosts}")
        
    if latency < 3500: score += 30
    elif latency < 7000: score += 20; issues.append("Silver SLA delay")
    else: issues.append("SLA Breach")

    if metadata and metadata.get("model_id"):
        model_id = metadata["model_id"]
        if not any(m in model_id.lower() for m in ["llama-3.3-70b", "gemini", "claude"]):
            issues.append(f"Non-Tier1 model: {model_id}")

    return score, issues

async def audit_agent(session: ClientSession, agent_name, snapshot_mode=False, retry_count=0):
    print(f"--- Auditing {agent_name} (MCP Native Protocol) ---")
    start_time = time.time()
    try:
        # 1. Trigger via MCP
        init_data = await run_mcp_tool(session, "run_agent", {
            "agent_name": agent_name, 
            "task": AGENT_TASK,
            "async_mode": True
        })
        
        if not init_data or "execution_id" not in init_data:
            # Retry once for initialization issues
            if retry_count == 0 and init_data.get("message") == "💥 Kernel health check failed. Triage required.":
                print(f"   [RETRY] Kernel warming up, retrying in 2s...")
                await asyncio.sleep(2)
                return await audit_agent(session, agent_name, snapshot_mode, retry_count=1)
            
            print(f"   [FAIL] No execution_id. Response: {init_data}")
            return {"agent": agent_name, "status": "FAIL", "score": 0, "latency": 0, "model": "N/A", "issues": ["Init failed"], "metadata": None}
        
        execution_id = init_data["execution_id"]
        
        # 2. Poll Forensics via MCP (with retry for transient health check failures)
        final_data = {}
        health_check_failures = 0
        max_health_failures = 3
        
        for attempt in range(120):
            await asyncio.sleep(0.5)
            poll_result = await run_mcp_tool(session, "read_agent_logs", {
                "execution_id": execution_id
            })
            
            # Handle transient kernel health check failures
            if poll_result.get("message") == "💥 Kernel health check failed. Triage required.":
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
            
            if final_data.get("status") in ["success", "failure", "error"]:
                break
        
        latency = int((time.time() - start_time) * 1000)
        
        # 3. Analyze
        res_payload = final_data.get("result", {}) or final_data.get("data", {})
        result_text = res_payload.get("message") or res_payload.get("analysis") or res_payload.get("data", {}).get("analysis") or str(res_payload.get("findings", ""))
        
        if isinstance(result_text, (dict, list)):
            result_text = json.dumps(result_text)
            
        metadata = final_data.get("metadata", {})
        # DEBUG: Print raw metadata and result text to debug audit failures
        print(f"   [DEBUG] Raw Metadata: {metadata}")
        print(f"   [DEBUG] Result Text ({len(result_text)} chars): {result_text[:100]}...")
        
        score, issues = score_response(agent_name, result_text, latency, metadata)
        
        is_functional = len(result_text) > 10 and "error" not in result_text.lower()
        result = {
            "agent": agent_name,
            "status": "PASS" if is_functional else "FAIL",
            "score": score,
            "latency": latency,
            "model": metadata.get("model_id", "Unknown"),
            "issues": issues,
            "metadata": metadata if (score < SNAPSHOT_SCORE_THRESHOLD or snapshot_mode) else None
        }
        
        print(f"[{result['status']}] {agent_name} | Score: {score} | {latency}ms")
        return result

    except Exception as e:
        # Retry once for JSON decode errors (race condition)
        if retry_count == 0 and "Expecting value" in str(e):
            print(f"   [RETRY] Parse error, retrying in 1s...")
            await asyncio.sleep(1)
            return await audit_agent(session, agent_name, snapshot_mode, retry_count=1)
        
        print(f"[ERROR] {agent_name}: {str(e)}")
        return {"agent": agent_name, "status": "FAIL", "score": 0, "latency": 0, "model": "N/A", "issues": [str(e)], "metadata": None}

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", action="store_true")
    parser.add_argument("--agent", type=str)
    args = parser.parse_args()

    os.makedirs(REPORTS_DIR, exist_ok=True)
    
    agents = [
        "analytics", "architect", "chronicle", "coder", "compliance", "data", "debug", 
        "dependencyguard", "devops", "documentation", "executive", "fixer", "formatchecker", 
        "integration", "integritychecker", "operations", "optimizer", "performance", "qa", 
        "release", "remediator", "research", "reviewer", "risk", "security", "securitybasic", 
        "sentinel_v", "support", "testvalidator", "ux", "validator"
    ]
    if args.agent: agents = [args.agent]

    results = []
    print(f"🛡️ Sovereign Truth Oracle V3 (MCP Native Protocol)\n")
    
    async with get_mcp_session() as session:
        for agent in agents:
            res = await audit_agent(session, agent, snapshot_mode=args.snapshot)
            results.append(res)
        
    # Report Generation
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(REPORTS_DIR, f"mcp_native_audit_{ts}.md")
    pass_cnt = sum(1 for r in results if r["status"] == "PASS")
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# 🛡️ Sovereign Truth Audit V3 (MCP Native)\n**Date:** {datetime.now()}\n\n")
        f.write(f"## 📝 Summary\n- Pass Rate: {pass_cnt}/{len(results)}\n- Avg Latency: {int(sum(r['latency'] for r in results)/len(results)) if results else 0}ms\n\n")
        f.write(f"| Agent | Status | Score | Latency | Model | Issues |\n| :--- | :--- | :--- | :--- | :--- | :--- |\n")
        for r in results:
            f.write(f"| {r['agent']} | {r['status']} | {r['score']} | {r['latency']} | {r['model']} | {'<br>'.join(r['issues']) if r['issues'] else '✨'} |\n")

        forensics = [r for r in results if r["metadata"]]
        if forensics:
            fs_path = report_path.replace(".md", "_forensics.json")
            with open(fs_path, "w") as jf: json.dump(forensics, jf, indent=2)
            f.write(f"\n## 🔍 Forensics\nDiagnostic data saved to: `{os.path.basename(fs_path)}`\n")

    print(f"\n✅ Final report: {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
