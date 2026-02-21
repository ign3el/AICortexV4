import requests
import time
import random

API_URL = "http://localhost:8888/run/agent"

AGENTS = ["Architect", "Coder", "Reviewer", "Debugger", "Security"]
TASKS = [
    ("Analyze system architecture for security flaws","anthropic/claude-3-5-sonnet-latest"),
    ("Refactor login component to use hooks", "deepseek/deepseek-r1-0528:free"),
    ("Audit dependency tree for vulnerabilities", "anthropic/claude-3-opus"),
    ("Optimize database queries for dashboard", "meta-llama/llama-3.3-70b-instruct:free"),
    ("Draw dependency graph for new module", "openai/gpt-4-turbo")
]

def run_simulation():
    print("🚀 Starting Traffic Simulation (Nebula Protocol)...")
    
    for i in range(5):
        agent = random.choice(AGENTS)
        task_info = random.choice(TASKS)
        task_text = task_info[0]
        model_id = task_info[1]
        
        payload = {
            "agent_name": agent,
            "task": task_text,
            "context": {
                "simulation": True, 
                "batch_mode": True,
                "preferred_model": model_id,
                "forced_model": model_id # Force the kernel to pick this up
            }
        }
        
        print(f"[{i+1}/5] Dispatching {agent} using {model_id}...")
        try:
            res = requests.post(API_URL, json=payload, timeout=5)
            # print(f"   Status: {res.status_code}")
        except Exception as e:
            print(f"   Error: {e}")
            
        time.sleep(1)

    print("✅ Simulation Complete. Refresh Dashboard.")

if __name__ == "__main__":
    run_simulation()
