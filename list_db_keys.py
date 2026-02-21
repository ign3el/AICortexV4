import sqlite3
import os

db_path = os.path.expandvars(r'%APPDATA%\Antigravity\User\globalStorage\state.vscdb')
if not os.path.exists(db_path):
    print(f"Error: {db_path} does not exist")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("SELECT key FROM ItemTable")
    rows = cursor.fetchall()
    for row in rows:
        key = row[0]
        if 'model' in key.lower() or 'provider' in key.lower() or 'agCockpit' in key:
            print(key)
except Exception as e:
    print(f"Error: {e}")

conn.close()
