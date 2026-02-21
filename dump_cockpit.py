import sqlite3
import json

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM itemTable WHERE key = 'jlcodes.antigravity-cockpit'")
    row = cursor.fetchone()
    if row:
        val = row[0]
        try:
            parsed = json.loads(val)
            print(json.dumps(parsed, indent=2))
        except:
            print(val)
    else:
        print("Key not found")
    conn.close()
except Exception as e:
    print(f"Error: {e}")
