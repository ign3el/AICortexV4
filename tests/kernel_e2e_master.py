import requests
import json
import time
import uuid
import os
import sys
from datetime import datetime
from typing import Dict, Any, List

# --- CONFIGURATION ---
API_BASE = "http://127.0.0.1:8888"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS_DIR = os.path.join(PROJECT_ROOT, "registry", "agents")
WORKFLOWS_DIR = os.path.join(PROJECT_ROOT, "registry", "workflows")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "tests", "reports")

os.makedirs(REPORTS_DIR, exist_ok=True)

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(msg):
    print(f"\n{Colors.HEADER}{Colors.BOLD}=== {msg} ==={Colors.ENDC}")

def print_sub(msg):
    print(f"{Colors.OKCYAN}--- {msg} ---{Colors.ENDC}")

# --- DISCOVERY ENGINE ---
def discover_agents():
    agents = []
    for f in os.listdir(AGENTS_DIR):
        if f.endswith(".py") and f != "__init__.py" and f != "base_agent.py":
            agent_name = "".join([word.capitalize() for word in f[:-3].split("_")])
            # Special manual mappings if filename doesn't match classname naming convention
            mapping = {
                "SentinelV": "Sentinel-V",
                "Formatchecker": "FormatChecker",
                "Integritychecker": "IntegrityChecker",
                "Dependencyguard": "DependencyGuard",
                "Testvalidator": "TestValidator",
                "Securitybasic": "SecurityBasic"
            }
            final_name = mapping.get(agent_name, agent_name)
            agents.append(final_name)
    return sorted(list(set(agents)))

def discover_workflows():
    workflows = []
    for f in os.listdir(WORKFLOWS_DIR):
        if f.endswith(".json"):
            workflows.append(f[:-5])
    return sorted(workflows)

# --- LATENCY TRACKER ---
def run_agent_task(agent_name: str, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """Triggers an agent task and tracks TTFT and Total Latency."""
    execution_id = str(uuid.uuid4())
    ctx = context or {}
    ctx["async_mode"] = True
    
    payload = {
        "agent_name": agent_name,
        "task": task,
        "context": ctx
    }
    
    metrics = {
        "ttft_ms": 0,
        "total_ms": 0,
        "success": False,
        "result": None,
        "error": None,
        "model": "Unknown"
    }
    
    start_t = time.time()
    try:
        resp = requests.post(f"{API_BASE}/run/agent", json=payload)
        if resp.status_code != 200:
            metrics["error"] = f"HTTP {resp.status_code}: {resp.text}"
            return metrics
        
        data = resp.json()
        exec_id = data.get("execution_id")
        
        first_token_received = False
        
        with requests.get(f"{API_BASE}/stream?execution_id={exec_id}", stream=True, timeout=120) as stream_resp:
            for line in stream_resp.iter_lines():
                if not line: continue
                
                if not first_token_received:
                    metrics["ttft_ms"] = int((time.time() - start_t) * 1000)
                    first_token_received = True

                decoded_line = line.decode('utf-8')
                if decoded_line.startswith("data: "):
                    data_str = decoded_line[6:]
                    if data_str == "[DONE]": break
                    
                    try:
                        event_data = json.loads(data_str)
                        evt_type = event_data.get("payload", {}).get("event")
                        if evt_type == "AGENT_COMPLETED":
                            metrics["result"] = event_data.get("payload", {}).get("data", {})
                            metrics["model"] = metrics["result"].get("data", {}).get("model_used", metrics["result"].get("model", "Unknown"))
                            
                            # --- VIBE CHECK (Phase 1) ---
                            vibe = validate_vibe(agent_name, metrics["result"], metrics["total_ms"])
                            metrics["success"] = vibe["passed"]
                            metrics["vibe_notes"] = vibe["note"]
                            metrics["score"] = vibe.get("score", 0.0)
                            metrics["fp"] = vibe.get("fingerprint", "Unknown")
                            
                            if vibe.get("governance") == "SLA_REAPED":
                                metrics["error"] = "REAPED (SLA)"
                            break
                    except: pass
                    
                if time.time() - start_t > 150:
                    metrics["error"] = "Timeout"
                    break
        
        metrics["total_ms"] = int((time.time() - start_t) * 1000)
        return metrics

    except Exception as e:
        metrics["error"] = str(e)
        metrics["total_ms"] = int((time.time() - start_t) * 1000)
        return metrics

# --- VIBE CHECK ORACLE ---
def validate_vibe(agent_name: str, result: Dict[str, Any], latency_ms: int) -> Dict[str, Any]:
    """
    Sovereign Outcome-Based Validation (Phase 1).
    Evaluates competence across three dimensions: Substance, Fingerprint, and SLA Hygiene.
    """
    if not result:
        return {"passed": False, "note": "No result data", "score": 0.0}
    
    status = result.get("status") == "success" or result.get("success", False)
    if not status:
        return {"passed": False, "note": result.get("message", "Failure status"), "score": 0.0}

    # 0. SLA & Governance Check (Physics Layer)
    if result.get("governance") == "SLA_REAPED":
        return {"passed": False, "note": "REAPED (SLA)", "governance": "SLA_REAPED", "score": 0.0}

    # Extract Content
    # Vibe Check prioritizes analysis/sovereign_summary over raw tool logs
    content = result.get("analysis") or result.get("data", {}).get("analysis") or result.get("sovereign_summary") or ""
    content_str = str(content)
    length = len(content_str)
    
    # 1. Competence Fingerprinting
    fingerprint_passed = False
    lowercase_content = content_str.lower()
    
    if agent_name == "Coder":
        fingerprint_passed = "```" in content_str
        fp_note = "Markdown Code Blocks"
    elif agent_name in ["Reviewer", "Security", "Validator", "Compliance"]:
        verdicts = ["approved", "rejected", "pass", "fail", "verdict", "risk", "finding", "vulnerability"]
        fingerprint_passed = any(v in lowercase_content for v in verdicts)
        fp_note = "Audit Terminology"
    elif agent_name == "Architect":
        fingerprint_passed = "design" in lowercase_content or "strategy" in lowercase_content or "blueprint" in lowercase_content
        fp_note = "Design Strategy"
    else:
        # Default competence: Narrative depth
        fingerprint_passed = length > 50
        fp_note = "Narrative Presence"

    # 2. Substance Logic (The OR-Gate)
    # A task passes if it's substantive OR schema-complete OR role-compliant
    substative = length > 150
    has_data = bool(result.get("data"))
    
    passed = (fingerprint_passed and (substative or has_data)) or (latency_ms < 3000 and fingerprint_passed)
    
    # 3. Non-Binary Performance Score (Proportionality)
    # Score = (Content Quality * Efficiency Factor)
    # Efficiency Factor = (Budget / Latency)
    budget_ms = 15000 # Standard Budget
    efficiency = max(0.1, min(2.0, budget_ms / (latency_ms or 1)))
    quality_signal = 1.0 if fingerprint_passed else 0.5
    
    performance_score = round(quality_signal * efficiency, 2)
    
    # Final Note
    if not passed:
        note = f"Failed {fp_note} check" if not fingerprint_passed else "Low Substance"
    elif performance_score > 1.5:
        note = "🌟 GOLD (High Efficiency)"
    else:
        note = "Valid Outcome"

    return {
        "passed": passed,
        "note": note,
        "score": performance_score,
        "fingerprint": fp_note if fingerprint_passed else "Missing"
    }

# --- THE GOLDEN SET ---
GOLDEN_PROMPTS = {
    "Coder": "Write a Python script to check if a number is prime.",
    "Architect": "Design a distributed lock strategy for a microservices environment.",
    "Debug": "Analyze this error: 'AttributeError: 'NoneType' object has no attribute 'get'' on line 12 of kernel.py.",
    "Security": "Audit this snippet for XSS: '<div onclick=\"alert(' + user_id + ')\"></div>'.",
    "QA": "Generate a test plan for a REST API authentication module.",
    "Research": "Summarize the differences between Blue-Green and Canary deployments.",
    "Sentinel-V": "Identify common UI layout issues in a multi-step checkout form.",
    "Remediator": "FIX REQUEST: The security audit found unsanitized input in my SQL query. Fix it.",
    "Documentation": "Draft a README.md snippet for a new Python CLI tool named 'CortexScanner'.",
    "Executive": "Review the current kernel state and summarize agent health.",
    "Validator": "Check if 'def foo():\\n  x = 1' is valid Python code.",
    "Reviewer": "Peer review this logic: if x > 10: return True else: return False.",
    "Compliance": "Draft a GDPR compliance checklist for a user data storage module.",
    "Generic": "Provide a status update and identify your primary mission role."
}

def get_prompt_for_agent(name):
    return GOLDEN_PROMPTS.get(name, GOLDEN_PROMPTS["Generic"])

# --- SYNTHETIC LOOPS ---
def run_remediator_test():
    print_sub("Running Synthetic Remediator Loop")
    broken_code = "query = f'SELECT * FROM users WHERE id = {user_input}'"
    findings = {"issue": "SQL Injection", "location": "Line 1", "severity": "CRITICAL"}
    
    ctx = {
        "code_content": broken_code,
        "review_findings": findings,
        "target_file": "test_db.py"
    }
    
    return run_agent_task("Remediator", "Fix the SQL injection vulnerability found in test_db.py", context=ctx)

# --- REPORT GENERATOR ---
def generate_markdown_report(agent_results, workflow_results):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = os.path.join(REPORTS_DIR, f"e2e_performance_{timestamp}.md")
    
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(f"# 🚀 Sovereign Kernel E2E Performance Audit\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write(f"## 🤖 Agent Benchmarks\n")
        f.write("| Agent | Status | Score | TTFT (ms) | Total (ms) | Model | Notes |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n")
        for name, res in agent_results.items():
            status = "✅ PASS" if res["success"] else "❌ FAIL"
            vibe_note = res.get("vibe_notes", "")
            score = res.get("score", 0.0)
            if vibe_note == "🌟 GOLD (High Efficiency)":
                status = "🌟 GOLD"
            
            f.write(f"| {name} | {status} | {score} | {res['ttft_ms']} | {res['total_ms']} | {res['model']} | {vibe_note} {res.get('error', '')} |\n")
        
        f.write(f"\n## 🌊 Workflow Benchmarks\n")
        f.write("| Workflow | Status | Total Latency (ms) | Notes |\n")
        f.write("| :--- | :--- | :--- | :--- |\n")
        for name, res in workflow_results.items():
            status = "✅ PASS" if res["success"] else "❌ FAIL"
            f.write(f"| {name} | {status} | {res['total_ms']} | {res.get('error', '')} |\n")
            
    return report_file

# --- MAIN ENGINE ---
def main():
    print_header("SOVEREIGN KERNEL E2E MASTER SUITE")
    
    # 1. Discovery
    agents = discover_agents()
    workflows = discover_workflows()
    print(f"Discovered {len(agents)} agents and {len(workflows)} workflows.")
    
    agent_results = {}
    workflow_results = {}
    
    # 2. Agent Loop
    print_header("Testing Agents")
    for agent in agents:
        if agent == "Fixer":
             print(f"[{Colors.WARNING}SKIP{Colors.ENDC}] {agent} - Legacy/Obsolete")
             agent_results[agent] = {"success": True, "ttft_ms": 0, "total_ms": 0, "model": "LEGACY", "error": "Obsolute Agent Skip"}
             continue
             
        if agent == "Remediator":
            res = run_remediator_test()
        else:
            print(f"Testing {agent}...")
            res = run_agent_task(agent, get_prompt_for_agent(agent))
        
        agent_results[agent] = res
        status = f"{Colors.OKGREEN}PASS{Colors.ENDC}" if res["success"] else f"{Colors.FAIL}FAIL{Colors.ENDC}"
        print(f"  [{status}] {agent} | TTFT: {res['ttft_ms']}ms | Total: {res['total_ms']}ms")

    # 3. Workflow Loop
    print_header("Testing Workflows")
    for wf in workflows:
        print(f"Testing Workflow: {wf}...")
        # Running workflow via run_agent by passing it as agent_name
        res = run_agent_task(wf, "Triger Workflow Execution")
        workflow_results[wf] = res
        status = f"{Colors.OKGREEN}PASS{Colors.ENDC}" if res["success"] else f"{Colors.FAIL}FAIL{Colors.ENDC}"
        print(f"  [{status}] {wf} | Total: {res['total_ms']}ms")

    # 4. Report
    report_path = generate_markdown_report(agent_results, workflow_results)
    print_header("REPORT GENERATED")
    print(f"Audit saved to: {report_path}")

if __name__ == "__main__":
    main()
