import sqlite3
import json
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

def find_active_model():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Search all entries for model IDs or session state
        cursor.execute("SELECT key, value FROM itemTable")
        rows = cursor.fetchall()
        
        for key, value in rows:
            val_str = str(value)
            if "Gemini 3 Flash" in val_str or "activeModel" in key or "session" in key.lower():
                 print(f"\nKey: {key}")
                 try:
                     parsed = json.loads(value)
                     # Filter noise
                     if isinstance(parsed, dict) and "telemetry" in str(parsed).lower():
                         continue
                     print(json.dumps(parsed, indent=2))
                 except:
                     print(value[:500])
        
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    find_active_model()
