import sqlite3
import json
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

if not os.path.exists(db_path):
    print(f"Error: Database not found at {db_path}")
    exit(1)

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # List all keys to see what we have
    cursor.execute("SELECT key, value FROM itemTable")
    rows = cursor.fetchall()
    
    print(f"Found {len(rows)} entries in itemTable.")
    
    # Search for model related keys
    for key, value in rows:
        if any(x in key.lower() or x in str(value).lower() for x in ["gemini", "model", "provider", "cascade", "pinned"]):
            print(f"\nKey: {key}")
            try:
                # Try to pretty print if it's JSON
                parsed = json.loads(value)
                print(json.dumps(parsed, indent=2))
            except:
                print(value)
                
    conn.close()
except Exception as e:
    print(f"Error reading database: {e}")
