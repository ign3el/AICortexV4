import sqlite3
import json
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM itemTable")
    rows = cursor.fetchall()
    
    found = False
    for key, value in rows:
        val_str = str(value).lower()
        if "provider" in val_str or "custom" in val_str or "baseurl" in val_str:
            if "telemet" in val_str or "theme" in val_str:
                continue
            print(f"\nKey: {key}")
            try:
                parsed = json.loads(value)
                print(json.dumps(parsed, indent=2))
                found = True
            except:
                if len(str(value)) < 300:
                    print(value)
                    found = True
                
    if not found:
        print("No provider-related configurations found in itemTable.")
                
    conn.close()
except Exception as e:
    print(f"Error: {e}")
