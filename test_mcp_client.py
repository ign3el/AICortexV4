import subprocess
import sys
import json
import os
import time

def test_ping():
    print("🚀 Starting MCP Client Simulation...")
    
    # Path to adapter
    adapter_script = r"c:\AICortexV4\mcp_adapter.py"
    
    # Start the adapter process
    # detailed startup info
    print(f"   Target Adapter: {adapter_script}")
    
    process = subprocess.Popen(
        [sys.executable, adapter_script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=0 # Unbuffered
    )

    print("   Process started. Sending 'initialize'...")

    # 1. Initialize Request (Required by Protocol)
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05", # Example version
            "capabilities": {},
            "clientInfo": {"name": "TestClient", "version": "1.0"}
        }
    }
    
    process.stdin.write(json.dumps(init_request) + "\n")
    process.stdin.flush()
    
    # Read Initialize Response
    print("   Waiting for initialize response...")
    init_response = process.stdout.readline()
    print(f"   < {init_response.strip()}")
    
    # 2. Initialized Notification
    process.stdin.write(json.dumps({
        "jsonrpc": "2.0",
        "method": "notifications/initialized",
        "params": {}
    }) + "\n")
    process.stdin.flush()

    # 3. Call Tool (Ping)
    print("   Sending 'tools/call' (ping)...")
    ping_request = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "ping",
            "arguments": {}
        }
    }
    
    process.stdin.write(json.dumps(ping_request) + "\n")
    process.stdin.flush()
    
    # Read Ping Response
    print("   Waiting for ping response...")
    ping_response = process.stdout.readline()
    print(f"   < {ping_response.strip()}")
    
    # Parse Result
    try:
        data = json.loads(ping_response)
        if "result" in data:
            content = data["result"].get("content", [])
            text = content[0].get("text") if content else "No content"
            print(f"✅ SUCCESS: {text}")
        else:
            print(f"❌ ERROR: {data}")
    except Exception as e:
        print(f"❌ EXCEPTION: {e}")

    # Cleanup
    process.terminate()

if __name__ == "__main__":
    try:
        test_ping()
    except Exception as e:
        print(f"Test Failed: {e}")
