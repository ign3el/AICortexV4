import sys
import requests
import json
import os
import subprocess
from dotenv import load_dotenv

# Load CORTEX_HOME and CORTEX_PORT
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

def run_sentinel():
    """Run the sentinel prober if it hasn't run in this session."""
    sig_path = os.path.join(os.environ.get("TEMP", "/tmp"), "cortex_session.json")
    if not os.path.exists(sig_path):
        probe_path = os.path.join(os.path.dirname(__file__), "ac-probe.py")
        try:
             # Run probe script
             subprocess.run([sys.executable, probe_path, os.getcwd()], check=False)
        except Exception as e:
             print(f"[SENTINEL ERROR] Prober failed: {e}")

def get_session_context():
    """Load pre-detected skills and stack info."""
    sig_path = os.path.join(os.environ.get("TEMP", "/tmp"), "cortex_session.json")
    if os.path.exists(sig_path):
        try:
            with open(sig_path, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"skills": ["clean-code"], "stack": []}

def print_help():
    """Prints the detailed help message for the CLI."""
    print("Agentic Cortex (ac) CLI - v4.0")
    print("\nUsage: ac <verb> <task_description>")
    print("\nOptions:")
    print("  --help, -h    Show this help message and exit.")
    print("\nVerbs (Commands):")
    print("  code          General purpose code generation and modification. The default and most common verb.")
    print("  fast          Quick code generation, optimized for speed.")
    print("  fix           Analyzes and fixes errors or bugs in a piece of code.")
    print("  map           High-level architectural analysis. Use this to understand code structure or relationships.")
    print("  vibe          Modifies code to match a specific style, tone, or 'vibe'. Useful for refactoring and linting.")

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ['--help', '-h']:
        print_help()
        return

    verb = sys.argv[1]
    task = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else "No description"
    
    # 1. Run Sentinel (Session Check)
    run_sentinel()
    session_ctx = get_session_context()
    
    port = os.getenv("CORTEX_PORT", "8888")
    kernel_url = f"http://localhost:{port}/run/task"
    
    payload = {
        "description": task,
        "is_code_modification": True if verb in ["code", "fix", "vibe"] else False,
        "context": {
            "verb": verb,
            "project_path": os.getcwd(),
            "skills": session_ctx.get("skills", []),
            "stack": session_ctx.get("stack", [])
        }
    }
    
    print(f"🚀 Dispatching V4.0 '{verb}' task for Agentic Cortex...")
    try:
        response = requests.post(kernel_url, json=payload)
        if response.status_code == 200:
            print(f"✅ Kernel Accepted Task. Execution ID: {response.json().get('execution_id')}")
        else:
            print(f"❌ Kernel Error ({response.status_code}): {response.text}")
    except Exception as e:
        print(f"❌ Failed to reach Kernel: {e}")

if __name__ == "__main__":
    main()
