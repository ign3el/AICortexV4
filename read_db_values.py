import sqlite3
import os

db_path = os.path.expandvars(r'%APPDATA%\Antigravity\User\globalStorage\state.vscdb')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

keys = ['antigravityUnifiedStateSync.modelPreferences', 'antigravity_allowed_command_model_configs']

for key in keys:
    cursor.execute("SELECT value FROM ItemTable WHERE key = ?", (key,))
    row = cursor.fetchone()
    if row:
        print(f"--- {key} ---")
        print(row[0])
    else:
        print(f"--- {key} not found ---")

conn.close()
