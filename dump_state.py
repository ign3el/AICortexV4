import sqlite3
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"
output_path = r"C:\AICortexV4\state_dump.txt"

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM itemTable")
    rows = cursor.fetchall()
    
    with open(output_path, "w", encoding="utf-8") as f:
        for key, value in rows:
            f.write(f"KEY: {key}\n")
            f.write(f"VALUE: {value}\n")
            f.write("-" * 40 + "\n")
            
    print(f"Dumped {len(rows)} entries to {output_path}")
    conn.close()
except Exception as e:
    print(f"Error: {e}")
