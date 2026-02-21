import sqlite3
import json
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

def query_state():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Search for keys containing 'chat' or 'model'
        query = "SELECT key, value FROM itemTable WHERE key LIKE '%chat%' OR key LIKE '%model%' OR key LIKE '%cascade%'"
        cursor.execute(query)
        rows = cursor.fetchall()
        
        results = {}
        for key, value in rows:
            try:
                results[key] = json.loads(value)
            except:
                results[key] = value
        
        print(json.dumps(results, indent=2))
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    query_state()
