import sqlite3
import re
import os

db_path = r"C:\Users\sahte\AppData\Roaming\Antigravity\User\globalStorage\state.vscdb"

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM itemTable")
    rows = cursor.fetchall()
    
    url_pattern = re.compile(r'https?://[^\s<>"]+|localhost:\d+')
    
    for key, value in rows:
        val_str = str(value)
        urls = url_pattern.findall(val_str)
        if urls:
            # Filter out telemetry and common stuff
            if any(x in val_str.lower() for x in ["telemet", "theme", "vscode.dev", "github.com", "google.com", "open-vsx.org"]):
                continue
            print(f"\nKey: {key}")
            for url in urls:
                print(f"  URL: {url}")
                
    conn.close()
except Exception as e:
    print(f"Error: {e}")
