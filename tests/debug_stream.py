import asyncio
import os
import json
import sys

# Setup environment
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ["CORTEX_HOME"] = PROJECT_ROOT
from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

from kernel.model_router import intelligent_orchestrator_stream

async def debug_stream():
    prompt = "hi"
    model = "deepseek/deepseek-r1:free"
    agent_role = "Orchestrator"
    messages = [{"role": "user", "content": prompt}]
    context = {"source": "debug"}
    
    print(f"🚀 Starting stream for model: {model}...")
    
    try:
        count = 0
        async for payload in intelligent_orchestrator_stream(
            agent_role, 
            messages, 
            context=context, 
            model_id=model
        ):
            count += 1
            print(f"[{count}] Event: {json.dumps(payload, indent=2)}")
            
        if count == 0:
            print("⚠️ No events yielded!")
        else:
            print(f"✅ Stream finished with {count} events.")
            
    except Exception as e:
        print(f"❌ Stream crashed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_stream())
