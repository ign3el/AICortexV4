import requests
import json
import os

url = "http://localhost:8888/v1/chat/completions"
headers = {
    "Authorization": "Bearer sovereign-9988-auth",
    "Content-Type": "application/json"
}
data = {
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "HOW ARE YOU?"}],
    "stream": True
}

try:
    print(f"📡 Sending request to {url}...")
    response = requests.post(url, headers=headers, json=data, stream=True, timeout=60)
    
    print(f"Status: {response.status_code}")
    print("-" * 30)
    
    for line in response.iter_lines():
        if line:
            raw = line.decode('utf-8')
            if raw.startswith("data: "):
                payload = raw.replace("data: ", "")
                if payload == "[DONE]": 
                    print("\n" + "-" * 30 + "\n✅ STREAM COMPLETE")
                    break
                try:
                    chunk = json.loads(payload)
                    content = chunk["choices"][0]["delta"].get("content", "")
                    print(content, end="", flush=True)
                except:
                    pass
except Exception as e:
    print(f"\n❌ Error: {e}")
