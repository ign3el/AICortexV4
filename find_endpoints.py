import sqlite3
import json
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM itemTable")
    rows = cursor.fetchall()
    
    for key, value in rows:
        val_str = str(value).lower()
        if "http" in val_str or "key" in val_str or "auth" in val_str or "token" in val_str:
            print(f"\nKey: {key}")
            try:
                parsed = json.loads(value)
                # Filter out clearly irrelevant telemetry/theme stuff to keep output manageable
                keys = str(parsed).lower()
                if "telemet" in keys or "theme" in keys:
                     continue
                print(json.dumps(parsed, indent=2))
            except:
                if len(str(value)) < 500:
                    print(value)
                else:
                    print(str(value)[:500] + "...")
                
    conn.close()
except Exception as e:
    print(f"Error: {e}")
