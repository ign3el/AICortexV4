import requests
import json
import sys
import os

# --- CONFIG ---
URL = "http://localhost:8888/v1/chat/completions"
HEADERS = {
    "Authorization": "Bearer sovereign-9988-auth",
    "Content-Type": "application/json"
}

def stream_kernel(prompt, model="gpt-4"):
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True
    }
    
    try:
        response = requests.post(URL, headers=HEADERS, json=data, stream=True, timeout=60)
        
        if response.status_code != 200:
            print(f"❌ KERNEL ERROR {response.status_code}: {response.text}")
            return

        for line in response.iter_lines():
            if line:
                raw = line.decode('utf-8')
                if raw.startswith("data: "):
                    payload = raw.replace("data: ", "")
                    if payload == "[DONE]": 
                        break
                    try:
                        chunk = json.loads(payload)
                        content = chunk["choices"][0]["delta"].get("content", "")
                        print(content, end="", flush=True)
                    except:
                        pass
    except Exception as e:
        print(f"\n❌ BRIDGE ERROR: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python kernel_bridge.py \"<prompt>\"")
        sys.exit(1)
    
    user_prompt = sys.argv[1]
    stream_kernel(user_prompt)
